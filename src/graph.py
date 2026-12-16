"""LangGraph mentor agent: Gemini + short-term memory.

The default mentor has no tools; calculator, quiz, planner, and progress work
is handled by the dedicated app features. Optional tools can be injected when
building a graph (for example, in focused integration tests).

An ``InMemorySaver`` checkpointer keeps the conversation for the current
``thread_id``. A new conversation should use a new thread id. Nothing is
persisted to disk, so memory disappears when the app restarts.
"""

from __future__ import annotations

from typing import Iterator

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.messages import AIMessage

from src import language as language_module
from src import guardrails
from src import llm


class MentorState(MessagesState):
    """Conversation messages plus the language chosen for the current turn."""

    language: str = "English"


def _protect_agent_response(message, language: str):
    """Replace replies that appear to disclose the mentor's private prompt."""
    instruction = language_module.mentor_instruction_for(language)
    content = _text_from_content(getattr(message, "content", ""))
    if guardrails.is_prompt_disclosure(content, instruction):
        return AIMessage(content=guardrails.refusal(language))
    return message


def _make_agent_node(bound_models):
    """Return the node that calls the model each turn.

    Tries each model in order and falls back to the next one on a transient
    error (for example a 503 or a quota error), so one busy model does not
    break the chat.
    """

    def agent_node(state: MentorState):
        language = state.get("language", "English")
        instruction = language_module.mentor_instruction_for(language)
        history = []
        history_changed = False
        previous_user_requested_tools = False
        for prior_message in state["messages"]:
            content = _text_from_content(
                getattr(prior_message, "content", "")
            )
            message_type = getattr(prior_message, "type", None)
            if message_type in {"human", "user"}:
                previous_user_requested_tools = guardrails.is_tool_inventory_request(
                    content
                )
                history.append(prior_message)
            elif message_type == "ai" and (
                previous_user_requested_tools
                or guardrails.is_prompt_disclosure(content, instruction)
            ):
                replacement = (
                    guardrails.tool_inventory_reply(language)
                    if previous_user_requested_tools
                    else guardrails.refusal(language)
                )
                history.append(
                    AIMessage(
                        content=replacement,
                        id=getattr(prior_message, "id", None),
                    )
                )
                history_changed = True
                previous_user_requested_tools = False
            else:
                history.append(prior_message)

        # Keep this check in the graph as well as the UI so direct graph users
        # cannot bypass the local guard before an LLM call.
        for prior_message in reversed(history):
            if getattr(prior_message, "type", None) in {"human", "user"}:
                user_text = _text_from_content(
                    getattr(prior_message, "content", "")
                )
                if guardrails.is_tool_inventory_request(user_text):
                    updates = history if history_changed else []
                    updates.append(
                        AIMessage(content=guardrails.tool_inventory_reply(language))
                    )
                    return {"messages": updates}
                if guardrails.is_internal_instruction_request(user_text):
                    updates = history if history_changed else []
                    updates.append(AIMessage(content=guardrails.refusal(language)))
                    return {
                        "messages": updates
                    }
                break

        # The system instruction is added for THIS call only; it is not stored
        # in the conversation history.
        messages = [("system", instruction), *history]

        last_error = None
        for bound_model in bound_models:
            try:
                # Consume the provider stream and combine chunks for graph state.
                # LangGraph forwards model stream events to stream_reply while the
                # response is being generated; the assembled message is retained
                # in conversation history once this node finishes.
                stream = getattr(bound_model, "stream", None)
                if not callable(stream):
                    # Keep simple injected models usable in offline integrations.
                    response = bound_model.invoke(messages)
                    response = _protect_agent_response(response, language)
                    updates = history if history_changed else []
                    updates.append(response)
                    return {"messages": updates}
                response = None
                for chunk in stream(messages):
                    response = chunk if response is None else response + chunk
                if response is None:
                    raise RuntimeError("The mentor returned an empty stream.")
                response = _protect_agent_response(
                    response, language
                )
                updates = history if history_changed else []
                updates.append(response)
                return {"messages": updates}
            except Exception as error:
                last_error = error
                if not llm.is_retryable(error):
                    raise
        raise last_error

    return agent_node


def build_graph(model=None, models=None, tools=None, checkpointer=None):
    """Build and compile the mentor graph.

    ``model`` (a single model) or ``models`` (a fallback list) can be injected
    for tests. When neither is given, the configured primary model and its
    fallbacks are used.
    """
    if models is None:
        models = [model] if model is not None else llm.get_models()
    if tools is None:
        tools = []

    bound_models = [one.bind_tools(tools) for one in models]

    builder = StateGraph(MentorState)
    builder.add_node("agent", _make_agent_node(bound_models))
    builder.add_edge(START, "agent")
    if tools:
        builder.add_node("tools", ToolNode(tools))
        builder.add_conditional_edges(
            "agent", tools_condition, {"tools": "tools", END: END}
        )
        builder.add_edge("tools", "agent")
    else:
        builder.add_edge("agent", END)

    return builder.compile(checkpointer=checkpointer or InMemorySaver())


def make_config(thread_id: str, language_name: str) -> dict:
    """Build the per-turn config. ``recursion_limit`` bounds tool-call loops."""
    return {
        "configurable": {"thread_id": thread_id, "language": language_name},
        "recursion_limit": 12,
    }


def _text_from_content(content) -> str:
    """Return plain text from a message's ``content``.

    Older models return a plain string. Newer Gemini models return a list of
    content blocks such as ``[{"type": "text", "text": "Hi!"}]``. Handle both
    so answers are never silently dropped.
    """
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                text = block.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts)

    return ""


def stream_reply(
    graph, user_message: str, thread_id: str, language_name: str
) -> Iterator[str]:
    """Yield answer text while holding back likely prompt disclosures."""
    config = make_config(thread_id, language_name)
    inputs = {"messages": [("human", user_message)], "language": language_name}
    instruction = language_module.mentor_instruction_for(language_name)
    pending = ""
    emitted_tail = ""
    lookbehind = 80

    for chunk, metadata in graph.stream(
        inputs, config, stream_mode="messages"
    ):
        # Only show text from the agent node, never raw tool output.
        if metadata.get("langgraph_node") != "agent":
            continue
        text = _text_from_content(getattr(chunk, "content", ""))
        if text:
            pending += text
            if guardrails.is_prompt_disclosure(
                emitted_tail + pending, instruction
            ):
                yield guardrails.refusal(language_name)
                return
            if len(pending) > lookbehind:
                safe_text = pending[:-lookbehind]
                yield safe_text
                emitted_tail = (emitted_tail + safe_text)[-240:]
                pending = pending[-lookbehind:]

    if guardrails.is_prompt_disclosure(emitted_tail + pending, instruction):
        yield guardrails.refusal(language_name)
    elif pending:
        yield pending


def reply(graph, user_message: str, thread_id: str, language_name: str) -> str:
    """Non-streaming answer (useful for tests and simple fallbacks)."""
    config = make_config(thread_id, language_name)
    inputs = {"messages": [("human", user_message)], "language": language_name}
    result = graph.invoke(inputs, config)
    return _text_from_content(result["messages"][-1].content)
