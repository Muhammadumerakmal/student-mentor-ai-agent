"""LangGraph mentor workflow with semantic input and output review."""

from __future__ import annotations

from typing import Iterator

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from src import guardrails, language as language_module, llm


class MentorState(MessagesState):
    """Conversation state with model-review routing metadata."""

    language: str
    review_verdict: str


def _text_from_content(content) -> str:
    """Normalize plain text and Gemini text content blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block if isinstance(block, str) else block.get("text", "")
            for block in content
            if isinstance(block, str) or isinstance(block, dict)
        )
    return ""


def _make_input_review_node(model):
    def review_input(state: MentorState):
        latest_user = next(
            (
                message for message in reversed(state.get("messages", []))
                if getattr(message, "type", None) in {"human", "user"}
            ),
            None,
        )
        if latest_user is None:
            return {"review_verdict": "ERROR"}
        try:
            result = guardrails.review(
                model,
                "input",
                _text_from_content(latest_user.content),
                language_name=state.get("language", "English"),
            )
            return {"review_verdict": result.verdict}
        except guardrails.GuardrailReviewError:
            return {"review_verdict": "ERROR"}
    return review_input


def _make_agent_node(bound_models, reviewer):
    def call_mentor_and_review(state: MentorState):
        instruction = language_module.mentor_instruction_for(
            state.get("language", "English")
        )
        messages = [("system", instruction), *state["messages"]]
        last_error = None
        for model in bound_models:
            try:
                response = model.invoke(messages)
                if getattr(response, "tool_calls", None):
                    # Tool-call messages are an internal control signal. A model
                    # may attach unreviewed prose to one, so never pass that
                    # prose through the graph's streamed output channel.
                    return {"messages": [response.model_copy(update={"content": ""})]}
                language = state.get("language", "English")
                try:
                    verdict = guardrails.review(
                        reviewer,
                        "output",
                        _text_from_content(response.content),
                        protected_context=language_module.mentor_instruction_for(language),
                        language_name=language,
                    )
                except guardrails.GuardrailReviewError:
                    verdict = None
                if verdict and verdict.verdict == "ALLOW":
                    reviewed = response
                elif verdict and verdict.verdict == "BLOCK":
                    reviewed = AIMessage(content=guardrails.blocked_message(language))
                elif verdict:
                    reviewed = AIMessage(content=guardrails.uncertain_message(language))
                else:
                    reviewed = AIMessage(content=guardrails.review_message(language))
                return {"messages": [reviewed]}
            except Exception as error:
                last_error = error
                if not llm.is_retryable(error):
                    raise
        raise last_error
    return call_mentor_and_review


def _input_route(state: MentorState) -> str:
    return "agent" if state.get("review_verdict") == "ALLOW" else "input_blocked"


def _blocked_input_node(state: MentorState):
    language = state.get("language", "English")
    message = (guardrails.blocked_message(language)
               if state.get("review_verdict") == "BLOCK"
               else guardrails.uncertain_message(language)
               if state.get("review_verdict") == "REVIEW"
               else guardrails.review_message(language))
    return {"messages": [AIMessage(content=message)]}


def _agent_route(state: MentorState) -> str:
    last = state["messages"][-1]
    if getattr(last, "type", None) == "ai" and getattr(last, "tool_calls", None):
        return "tools"
    return "end"


def build_graph(model=None, models=None, tools=None, checkpointer=None, reviewer=None):
    """Build the Mentor graph; models/checkpointer/tools are injectable offline."""
    if models is None:
        models = [model] if model is not None else llm.get_models()
    if tools is None:
        tools = []
    bound_models = [one.bind_tools(tools) for one in models]

    builder = StateGraph(MentorState)
    reviewer_models = [reviewer] if reviewer is not None else models
    builder.add_node("input_review", _make_input_review_node(reviewer_models))
    builder.add_node("input_blocked", _blocked_input_node)
    builder.add_node("reviewed_response", _make_agent_node(bound_models, reviewer_models))
    builder.add_edge(START, "input_review")
    builder.add_conditional_edges(
        "input_review", _input_route,
        {"agent": "reviewed_response", "input_blocked": "input_blocked"},
    )
    builder.add_edge("input_blocked", END)
    if tools:
        builder.add_node("tools", ToolNode(tools))
        builder.add_conditional_edges(
            "reviewed_response", _agent_route,
            {"tools": "tools", "end": END},
        )
        builder.add_edge("tools", "reviewed_response")
    else:
        builder.add_edge("reviewed_response", END)
    return builder.compile(checkpointer=checkpointer or InMemorySaver())


def make_config(thread_id: str, language_name: str) -> dict:
    """Build graph config. Production callers must authorize thread ownership."""
    if not isinstance(thread_id, str) or not thread_id.strip():
        raise ValueError("A non-empty thread ID is required.")
    return {
        "configurable": {"thread_id": thread_id, "language": language_name},
        "recursion_limit": 12,
    }


def stream_reply(graph, user_message: str, thread_id: str, language_name: str) -> Iterator[str]:
    """Display the final reviewed answer in chunks after the graph finishes.

    LangGraph message streaming also reports nested model calls made by the
    output reviewer. Buffering the completed graph result prevents reviewer
    verdicts or unreviewed answer tokens from reaching the chat transcript.
    """
    config = make_config(thread_id, language_name)
    inputs = {"messages": [("human", user_message)], "language": language_name}
    result = graph.invoke(inputs, config)
    answer = _text_from_content(result["messages"][-1].content)
    for offset in range(0, len(answer), 32):
        yield answer[offset:offset + 32]


def reply(graph, user_message: str, thread_id: str, language_name: str) -> str:
    """Return the final graph response after review."""
    config = make_config(thread_id, language_name)
    inputs = {"messages": [("human", user_message)], "language": language_name}
    result = graph.invoke(inputs, config)
    return _text_from_content(result["messages"][-1].content)
