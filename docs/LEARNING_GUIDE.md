# LEARNING GUIDE — Student Mentor AI

A beginner-friendly walkthrough of every important concept, file, decision, and data flow in this project. Written so you can **explain, demonstrate, debug, and defend** the project in an interview or presentation.

> **How to use this guide:** Read it in order the first time. Every section has the same shape:
> simple English → Roman Urdu → where it is used → real code from this project → why it matters → a common mistake → interview Q&A.
> All code excerpts are copied from the actual implementation.

---

## Table of contents

1. Python concepts used
2. OOP: classes, objects, methods, inheritance
3. Streamlit and its execution model
4. LangChain models and messages
5. Prompts and structured output
6. Pydantic schemas and validation
7. Tools and tool calling
8. Agents and their execution flow
9. LangGraph and conversation memory
10. Streaming and asynchronous programming
11. Gemini API integration
12. Safe calculator implementation
13. Quiz generation and scoring
14. JSON storage and progress tracking
15. Error handling and testing
16. Complete project architecture
17. Data flow from user input to final response
18. Important technical decisions and trade-offs

---

## 1. Python concepts used

**Simple English.** The project uses everyday Python: functions, dictionaries and lists, type hints, `pathlib` paths, context managers (`with`), decorators (`@tool`, `@st.cache_resource`), generators (`yield`), exceptions, and f-strings. Nothing exotic.

**Roman Urdu.** Is project mein aam Python use hua hai: functions, dictionaries aur lists, type hints, `pathlib` paths, `with` blocks, decorators, generators (`yield`), exceptions aur f-strings. Koi mushkil ya advanced trick nahi hai.

**Where it is used.** Everywhere. A good sample is input validation and a generator.

Real code — a function with type hints and a tuple return:

```python
def validate_user_input(text) -> tuple[bool, str]:
    if not isinstance(text, str) or not text.strip():
        return False, "Please type something first."

    cleaned = text.strip()
    if len(cleaned) > config.MAX_INPUT_CHARS:
        return (
            False,
            f"Please keep your message under {config.MAX_INPUT_CHARS} characters.",
        )
    return True, cleaned
```

Real code — a generator that yields tokens lazily:

```python
def stream_reply(graph, user_message: str, thread_id: str, language_name: str) -> Iterator[str]:
    config = make_config(thread_id, language_name)
    inputs = {"messages": [("human", user_message)], "language": language_name}

    for chunk, metadata in graph.stream(inputs, config, stream_mode="messages"):
        if metadata.get("langgraph_node") != "agent":
            continue
        content = getattr(chunk, "content", "")
        if isinstance(content, str) and content:
            yield content
```

Real code — a decorator turning a function into a LangChain tool:

```python
@tool
def calculator_tool(expression: str) -> str:
    """Evaluate a simple arithmetic expression. ..."""
    try:
        return format_result(safe_evaluate(expression))
    except CalculatorError as error:
        return f"Calculator error: {error}"
```

**Why it matters.** These are the building blocks everything else sits on. Generators let answers appear gradually; decorators attach behaviour (tool schemas, caching) without rewriting functions; type hints make code readable and catch mistakes early.

**Common mistake.** Using `eval()` for arithmetic (dangerous), mutating a default argument (`def f(x=[])`), or forgetting `.strip()` so spaces count as valid input.

**Interview Q&A.**
- *Q: What is a generator?* A: A function that uses `yield` and produces values one at a time instead of building a whole list. `stream_reply` yields tokens so the UI can render them progressively.
- *Q: What is a decorator?* A: A function that wraps another function to add behaviour. `@tool` adds a name, description, and argument schema so an LLM can call it.
- *Q: Why type hints if Python doesn't enforce them?* A: They document intent and enable tooling. They also help libraries like Pydantic and LangChain.

---

## 2. OOP: classes, objects, methods, inheritance

**Simple English.** A class is a blueprint; an object is one instance built from it. Methods are functions belonging to a class. Inheritance lets a class reuse another class's behaviour. This project uses classes mainly for **data models** (Pydantic) and **custom errors**.

**Roman Urdu.** Class ek blueprint hai, object us se bana hua ek instance. Methods class ke andar ke functions hote hain. Inheritance se ek class doosri class ki behaviour reuse karti hai. Yahan classes mostly data models (Pydantic) aur custom errors ke liye hain.

**Where it is used.**
- `QuizQuestion`, `Quiz`, `StudyTask`, `StudyPlan` inherit from Pydantic's `BaseModel`.
- `MentorState` inherits from LangGraph's `MessagesState`.
- `MissingAPIKeyError`, `CalculatorError`, `QuizGenerationError`, `PlanGenerationError` inherit from built-in exceptions.

Real code — a class with a validation method (method + inheritance):

```python
class QuizQuestion(BaseModel):
    """One multiple-choice question."""

    question: str = Field(min_length=1)
    options: list[str] = Field(min_length=2)
    correct_index: int = Field(ge=0)

    @model_validator(mode="after")
    def _index_must_point_to_an_option(self):
        if self.correct_index >= len(self.options):
            raise ValueError("correct_index must point to an existing option")
        return self
```

Real code — inheritance for a graph state:

```python
class MentorState(MessagesState):
    """Conversation messages plus the language chosen for the current turn."""

    language: str = "English"
```

Real code — custom exceptions:

```python
class CalculatorError(ValueError):
    """Raised for empty, malformed, or unsafe expressions."""
```

**Why it matters.** Models guarantee data shape. Inheritance lets us extend `MessagesState` with one extra field and reuse built-in error behaviour while giving each error a meaningful name.

**Common mistake.** Confusing the class (blueprint) with an instance (`Quiz(...)`). Another mistake: a validator that only *prints* instead of raising `ValueError`, so invalid data slips through.

**Interview Q&A.**
- *Q: Why subclass `MessagesState`?* A: `MessagesState` already defines the `messages` channel with the right reducer; we add a `language` field and inherit everything else.
- *Q: Why custom exception classes?* A: Callers can catch specific failures (`except CalculatorError`) and the UI can show the right message.
- *Q: Is a Pydantic model "just" a class?* A: It is a class, but Pydantic adds validation, parsing, and a typed constructor.

---

## 3. Streamlit and its execution model

**Simple English.** Streamlit reruns your script **top to bottom on every interaction**. It is not a traditional request/response web framework. To keep data between reruns you use `st.session_state`. To keep expensive objects (like our LangGraph graph) you use `st.cache_resource`.

**Roman Urdu.** Streamlit har interaction par poora script **upar se neeche dobara chalata hai**. Data rerun ke baad bachane ke liye `st.session_state` use hota hai. Mehnge objects (jaise hamara LangGraph graph) ke liye `st.cache_resource`.

**Where it is used.** `app.py`, `src/ui/sidebar.py`, `src/ui/chat.py`.

Real code — entry point:

```python
def main() -> None:
    st.set_page_config(page_title="Student Mentor AI", page_icon="🎓", layout="wide")
    st.title("🎓 Student Mentor AI")
    st.caption("Your study companion — English / Roman Urdu")

    sidebar.init_session_state()
    sidebar.render_sidebar()

    mentor_tab, calc_tab, quiz_tab, planner_tab, progress_tab = st.tabs(
        ["Mentor", "Calculator", "Quiz", "Planner", "Progress"]
    )
    ...
```

Real code — session state defaults:

```python
def init_session_state() -> None:
    if "language" not in st.session_state:
        st.session_state["language"] = config.DEFAULT_LANGUAGE
    if "thread_id" not in st.session_state:
        st.session_state["thread_id"] = str(uuid.uuid4())
    if "messages" not in st.session_state:
        st.session_state["messages"] = []
```

Real code — caching the graph so memory survives reruns:

```python
@st.cache_resource
def _get_mentor_graph():
    return graph_module.build_graph()
```

**Why it matters.** Without `session_state`, the language choice and transcript vanish on every click. Without `cache_resource`, a new graph (and new memory) would be built on every rerun, so the mentor would appear to forget immediately.

**Common mistake.** Storing state in module-level variables (shared and lost unpredictably). Or calling `build_graph()` directly inside `render()` so a new checkpointer is created each rerun.

**Interview Q&A.**
- *Q: How does Streamlit remember state?* A: `st.session_state`, a per-session dictionary that survives reruns.
- *Q: Difference between `st.session_state` and `st.cache_resource`?* A: `session_state` is per user session and holds small data; `cache_resource` is process-wide and holds expensive shared objects like the compiled graph.
- *Q: What happens to memory on app restart?* A: The process dies, `cache_resource` is cleared, and the `InMemorySaver` is gone — so memory is lost. That is the intended behaviour.

---

## 4. LangChain models and messages

**Simple English.** LangChain gives a common interface to chat models. You create a model and send it a list of **messages**: a `system` message (instructions), `human` messages (the user), and `ai` messages (the model's replies). The model returns an `AIMessage`.

**Roman Urdu.** LangChain chat models ke liye ek common interface deta hai. Aap model ko messages ki list bhejte hain: `system` (instructions), `human` (user), aur `ai` (model ka jawab). Model `AIMessage` return karta hai.

**Where it is used.** `src/llm.py` (model creation) and `src/graph.py` (messages).

Real code — creating the model:

```python
def get_model():
    return init_chat_model(
        f"google_genai:{config.MODEL_ID}",
        api_key=get_api_key(),
        temperature=config.TEMPERATURE,
    )
```

Real code — building the messages for one turn:

```python
def agent_node(state: MentorState):
    instruction = language_module.instruction_for(state.get("language", "English"))
    # The system instruction is added for THIS call only; it is not stored
    # in the conversation history.
    messages = [("system", instruction), *state["messages"]]
    response = model_with_tools.invoke(messages)
    return {"messages": [response]}
```

**Why it matters.** The system message sets the role and language. Passing prior messages is what gives the model context. The tuple form `("human", "...")` is a shorthand LangChain converts into a message object.

**Common mistake.** Sending only the latest question and expecting memory (the model has no memory by itself). Or storing the system message inside the history every turn, which pollutes the conversation.

**Interview Q&A.**
- *Q: What is the difference between a system and a human message?* A: System = instructions/role; human = user input. The model treats them with different priorities.
- *Q: Does the model remember previous calls?* A: No. Memory comes from sending history back — here via the LangGraph checkpointer.
- *Q: What does `temperature=0.3` do?* A: Lower values make output more focused and repeatable; higher values make it more creative.

---

## 5. Prompts and structured output

**Simple English.** A prompt is the instruction you send. For quizzes and plans we do not want free text — we want a typed object. LangChain's `with_structured_output(Schema)` asks the model to return data matching a Pydantic schema, and gives you a validated object.

**Roman Urdu.** Prompt woh instruction hai jo aap bhejte hain. Quiz aur plan ke liye hum free text nahi chahte — humein typed object chahiye. `with_structured_output(Schema)` model se kehata hai ke data Pydantic schema ke mutabiq return kare, aur aapko validated object mil jata hai.

**Where it is used.** `src/tools/quiz.py` and `src/tools/planner.py`.

Real code — quiz prompt:

```python
def build_quiz_messages(topic: str, language_name: str, num_questions: int = DEFAULT_QUESTION_COUNT):
    instruction = language_module.instruction_for(language_name)
    system = (
        f"You are a quiz generator for students. {instruction} "
        f"Create exactly {num_questions} multiple-choice questions about '{topic}'. "
        "Each question must have 4 answer options and exactly one correct answer. "
        "Set correct_index to the zero-based index of the correct option."
    )
    human = f"Generate a {num_questions}-question quiz about: {topic}"
    return [("system", system), ("human", human)]
```

Real code — structured generation:

```python
structured = model.with_structured_output(Quiz)
messages = build_quiz_messages(topic, language_name, num_questions)
return llm.invoke_with_retry(structured, messages)
```

**Why it matters.** Structured output removes fragile text parsing. If the model returns something wrong, Pydantic raises a validation error we can retry or report.

**Common mistake.** Parsing JSON out of free text with string slicing (breaks easily). Or assuming the model always obeys — always validate.

**Interview Q&A.**
- *Q: What is structured output?* A: The model is constrained (via the provider's schema support) to return data matching a schema; LangChain parses and validates it into a Pydantic object.
- *Q: What if the model returns an invalid index?* A: `QuizQuestion`'s validator raises, `generate_quiz` retries once, then shows a friendly error.
- *Q: Why put the language instruction inside the system prompt?* A: So the same request produces English or Roman Urdu consistently.

---

## 6. Pydantic schemas and validation

**Simple English.** Pydantic models describe the shape of data and validate it automatically. `Field(...)` adds rules like minimum length. A `model_validator` checks rules that involve multiple fields (for example, the correct answer index must exist).

**Roman Urdu.** Pydantic models data ka shape batate hain aur automatically validate karte hain. `Field(...)` se rules lagte hain (jaise minimum length). `model_validator` un rules ke liye hai jo kai fields par depend karte hain (jaise correct answer index options ke andar hona chahiye).

**Where it is used.** `src/models.py`.

Real code:

```python
class QuizQuestion(BaseModel):
    question: str = Field(min_length=1)
    options: list[str] = Field(min_length=2)
    correct_index: int = Field(ge=0)

    @model_validator(mode="after")
    def _index_must_point_to_an_option(self):
        if self.correct_index >= len(self.options):
            raise ValueError("correct_index must point to an existing option")
        return self
```

Real code — plan models:

```python
class StudyTask(BaseModel):
    task_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    day: int = Field(ge=1)

class StudyPlan(BaseModel):
    plan_id: str = Field(min_length=1)
    goal: str = Field(min_length=1)
    tasks: list[StudyTask] = Field(min_length=1)
```

**Why it matters.** The AI is not trusted blindly. Validation turns bad data into a clear error at the boundary, before it reaches the UI or storage.

**Common mistake.** Using a validator that logs instead of raising, or forgetting that `bool` is a subclass of `int` (we explicitly reject booleans in the calculator).

**Interview Q&A.**
- *Q: Difference between `Field` constraints and a validator?* A: `Field` handles single-field constraints; a validator handles cross-field logic.
- *Q: Why separate draft models for the plan?* A: The model should not invent IDs. We ask for titles and days (`StudyPlanDraft`) and create stable IDs ourselves.
- *Q: What happens on invalid data?* A: Pydantic raises `ValidationError`; `generate_quiz`/`generate_plan` retry once, then raise a friendly domain error.

---

## 7. Tools and tool calling

**Simple English.** A tool is a normal Python function marked with `@tool`. Its docstring becomes the description the model reads. The model can decide to call a tool when it needs help (here: arithmetic). LangChain sends the tool's result back to the model.

**Roman Urdu.** Tool ek aam Python function hai jise `@tool` se mark kiya jata hai. Iska docstring model ke liye description ban jata hai. Model zarurat par tool call karta hai (yahan: calculation). LangChain tool ka result model ko wapas bhejta hai.

**Where it is used.** `src/tools/calculator.py` (tool) and `src/graph.py` (binding).

Real code — the tool:

```python
@tool
def calculator_tool(expression: str) -> str:
    """Evaluate a simple arithmetic expression.

    Supports numbers, parentheses, and the operators + - * / // % **.
    Returns the result as text, or a short error message.
    """
    try:
        return format_result(safe_evaluate(expression))
    except CalculatorError as error:
        return f"Calculator error: {error}"
```

Real code — binding it to the model:

```python
model_with_tools = model.bind_tools(tools)
```

**Why it matters.** The model is good at language but should not be trusted for exact arithmetic. A deterministic tool gives exact answers, and it is the same safe evaluator the calculator panel uses.

**Common mistake.** Making a tool raise an exception (it crashes the agent loop) instead of returning an error string. Or giving it no docstring, so the model does not know when to use it.

**Interview Q&A.**
- *Q: How does the model know what a tool does?* A: From the tool's name and docstring (the description).
- *Q: Why return an error string instead of raising?* A: So the agent can recover and tell the user, instead of aborting the conversation.
- *Q: Why not let the LLM compute math?* A: LLMs can make arithmetic mistakes; a deterministic function is exact and testable.

---

## 8. Agents and their execution flow

**Simple English.** An "agent" is a loop: the model decides something, a tool runs, and the model looks at the result before answering. In LangGraph this is a small graph with conditional edges. We cap the loop with `recursion_limit`.

**Roman Urdu.** Agent ek loop hai: model faisla karta hai, tool chalta hai, model result dekh kar jawab deta hai. LangGraph mein ye chhota graph hota hai conditional edges ke saath. Loop ko `recursion_limit` se limit karte hain.

**Where it is used.** `src/graph.py`.

Real code — the graph:

```python
def build_graph(model=None, tools=None, checkpointer=None):
    model = model or llm.get_model()
    if tools is None:
        tools = [calculator_tool]

    model_with_tools = model.bind_tools(tools)

    builder = StateGraph(MentorState)
    builder.add_node("agent", _make_agent_node(model_with_tools))
    builder.add_node("tools", ToolNode(tools))

    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    builder.add_edge("tools", "agent")

    return builder.compile(checkpointer=checkpointer or InMemorySaver())
```

Real code — bounding the loop:

```python
def make_config(thread_id: str, language_name: str) -> dict:
    return {
        "configurable": {"thread_id": thread_id, "language": language_name},
        "recursion_limit": 12,
    }
```

**Why it matters.** Tool-using agents can loop forever if the model keeps requesting tools. `recursion_limit` guarantees termination. `tools_condition` is the standard helper that routes to `tools` when the last message contains tool calls, otherwise to `END`.

**Common mistake.** No recursion limit (runaway loop and cost). Or forgetting the edge from `tools` back to `agent`, so the tool result is never seen.

**Interview Q&A.**
- *Q: What does `tools_condition` do?* A: It checks the last AI message; if it has `tool_calls`, route to the tools node, otherwise finish.
- *Q: What happens after a tool runs?* A: Control goes back to the agent, which sees the tool output and produces the final answer.
- *Q: How is the loop bounded?* A: `recursion_limit=12` in the run config.

---

## 9. LangGraph and conversation memory

**Simple English.** A checkpointer saves the graph's state after each step, keyed by `thread_id`. Reusing the same `thread_id` continues the conversation. A new conversation uses a new `thread_id`. `InMemorySaver` keeps state in memory only, so it disappears on restart.

**Roman Urdu.** Checkpointer har step ke baad graph ki state save karta hai, `thread_id` ke against. Same `thread_id` dobara use karne se conversation continue hoti hai. Naya conversation = naya `thread_id`. `InMemorySaver` state sirf memory mein rakhta hai, is liye restart par khatam ho jati hai.

**Where it is used.** `src/graph.py`, `src/ui/sidebar.py` (thread id creation).

Real code — state + compile with checkpointer:

```python
class MentorState(MessagesState):
    language: str = "English"

# ...
return builder.compile(checkpointer=checkpointer or InMemorySaver())
```

Real code — per-turn config:

```python
config = {
    "configurable": {"thread_id": thread_id, "language": language_name},
    "recursion_limit": 12,
}
```

Real code — new thread id at startup:

```python
if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = str(uuid.uuid4())
```

**Why it matters.** Memory is a core feature (FR-5). The checkpointer is the mechanism; `thread_id` is the scope. Because we cache the compiled graph with `st.cache_resource`, the same in-memory store survives reruns but not restarts — exactly the requirement.

**Common mistake.** Reusing one `thread_id` for every new chat (old messages leak in). Or creating a new checkpointer on each rerun (memory instantly lost). Or expecting `InMemorySaver` to persist to disk (it does not).

**Interview Q&A.**
- *Q: What is short-term memory here?* A: The messages stored by the checkpointer for the current `thread_id`.
- *Q: Why does memory not persist across restarts?* A: `InMemorySaver` lives in the process memory; a restart starts a new process.
- *Q: What would you change for persistent memory?* A: Swap in a database-backed checkpointer (e.g. SQLite/Postgres). That was out of scope.

> Note on the "New conversation" button: it clears the transcript **and** assigns a fresh `thread_id`, so the next conversation starts with empty memory (AC-6).

---

## 10. Streaming and asynchronous programming

**Simple English.** Streaming means showing the answer while it is still being generated. Our graph exposes a **synchronous generator**; Streamlit's `st.write_stream` consumes it and updates the page token by token. This project does **not** use `async`/`await`.

**Roman Urdu.** Streaming ka matlab jawab banate waqt hi dikhana. Hamara graph ek **synchronous generator** deta hai; Streamlit ka `st.write_stream` usay token-by-token dikhata hai. Is project mein `async`/`await` use nahi hua.

**Where it is used.** `src/graph.py` (`stream_reply`) and `src/ui/chat.py`.

Real code:

```python
for chunk, metadata in graph.stream(inputs, config, stream_mode="messages"):
    if metadata.get("langgraph_node") != "agent":
        continue
    content = getattr(chunk, "content", "")
    if isinstance(content, str) and content:
        yield content
```

```python
token_stream = graph_module.stream_reply(...)
answer = st.write_stream(token_stream)
```

**Why it matters.** Long answers feel instant and responsive. Filtering on `langgraph_node == "agent"` hides raw tool output.

**Common mistake.** Building the whole answer first and then displaying it (no streaming). Or mixing `async` generators with synchronous Streamlit calls. Or showing tool-call chunks as if they were answers.

**Interview Q&A.**
- *Q: Sync vs async here?* A: We use synchronous generators because Streamlit renders synchronously and the workload is simple. Async would help with many concurrent requests.
- *Q: What is `stream_mode="messages"`?* A: LangGraph emits message chunks as nodes run; metadata tells you which node produced each chunk.
- *Q: Why filter on the node?* A: To show only the agent's text, not tool internals.

---

## 11. Gemini API integration

**Simple English.** We read `GOOGLE_API_KEY` from `.env`, create a Gemini chat model through LangChain, and retry transient errors like `503` with exponential backoff. The model id is configurable so an invalid default can be fixed without code changes.

**Roman Urdu.** Hum `GOOGLE_API_KEY` `.env` se padhte hain, LangChain ke zariye Gemini chat model banate hain, aur `503` jaise temporary errors ko exponential backoff ke saath retry karte hain. Model id configurable hai taake galat default ko code badle baghair theek kiya ja sake.

**Where it is used.** `src/llm.py`, `src/config.py`.

Real code — key + model:

```python
def get_api_key() -> str:
    key = os.getenv("GOOGLE_API_KEY")
    if not key:
        raise MissingAPIKeyError(
            "No Gemini API key found. Add GOOGLE_API_KEY to your .env file ..."
        )
    return key

def get_model():
    return init_chat_model(
        f"google_genai:{config.MODEL_ID}",
        api_key=get_api_key(),
        temperature=config.TEMPERATURE,
    )
```

Real code — retry with backoff:

```python
def invoke_with_retry(runnable, payload, sleep_func: Callable[[float], None] = time.sleep):
    attempts = config.RETRY_MAX_ATTEMPTS
    last_error = None
    for attempt in range(attempts):
        try:
            return runnable.invoke(payload)
        except Exception as error:
            last_error = error
            if not is_retryable(error) or attempt == attempts - 1:
                raise
            delay = config.RETRY_BASE_DELAY_SECONDS * (2 ** attempt)
            sleep_func(delay)
```

**Why it matters.** Provider outages and rate limits are normal. Retrying transient errors makes the app reliable. Reading the key from the environment keeps secrets out of code. `sleep_func` injection lets tests run instantly.

**Common mistake.** Hardcoding the key, committing `.env`, logging the key, or retrying non-retryable errors like `401` forever.

**Interview Q&A.**
- *Q: Where is the API key stored?* A: In `.env` (git-ignored), loaded with `python-dotenv`.
- *Q: What errors are retried?* A: Transient ones (503, 429/rate limit, timeout). Auth errors are not.
- *Q: How do tests avoid the network?* A: They inject a fake runnable/model and a fake `sleep_func`.

---

## 12. Safe calculator implementation

**Simple English.** We parse the expression with Python's `ast` module and walk the tree, allowing only numbers, arithmetic operators, unary plus/minus, and parentheses. Everything else (names, calls, imports) is rejected. We never call `eval()`.

**Roman Urdu.** Hum expression ko Python ke `ast` module se parse karte hain aur tree mein sirf numbers, arithmetic operators, unary plus/minus aur brackets allow karte hain. Baqi sab (names, calls, imports) reject hota hai. `eval()` bilkul use nahi hota.

**Where it is used.** `src/tools/calculator.py` (both the panel and the agent tool use it).

Real code:

```python
def safe_evaluate(expression: str):
    if not isinstance(expression, str) or not expression.strip():
        raise CalculatorError("Please enter a math expression.")
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise CalculatorError("That expression is too long.")
    try:
        parsed = ast.parse(expression, mode="eval")
    except SyntaxError as error:
        raise CalculatorError("That is not a valid math expression.") from error
    return _evaluate_node(parsed.body)
```

```python
def _evaluate_node(node: ast.AST):
    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise CalculatorError("Only numbers are allowed.")
        return value

    if isinstance(node, ast.BinOp):
        operator_type = type(node.op)
        operation = _BINARY_OPERATORS.get(operator_type)
        if operation is None:
            raise CalculatorError("That operator is not allowed.")
        left = _evaluate_node(node.left)
        right = _evaluate_node(node.right)
        if operator_type in (ast.Div, ast.FloorDiv, ast.Mod) and right == 0:
            raise CalculatorError("Cannot divide by zero.")
        ...
        return operation(left, right)

    if isinstance(node, ast.UnaryOp):
        ...

    raise CalculatorError("Only simple arithmetic is allowed.")
```

**Why it matters.** `eval("__import__('os').system('rm -rf')")` would be catastrophic. Parsing with `ast` and **allowing only known-safe nodes** (an allowlist) prevents code execution. We also guard divide-by-zero and huge exponents.

**Common mistake.** Using a blocklist (blocking `__` but missing other tricks). Allowlisting is safer. Another mistake: no exponent guard, so `9 ** 999999` hangs.

**Interview Q&A.**
- *Q: Why is AST safer than `eval`?* A: `eval` executes arbitrary Python. `ast` lets us inspect the structure and reject anything not on our allowlist before computing.
- *Q: Why allowlist rather than blocklist?* A: Attackers find new bypasses; allowing only what is needed is far safer.
- *Q: How is the same code used twice?* A: The panel calls `safe_evaluate` directly; the agent calls `calculator_tool`, which wraps the same function.

---

## 13. Quiz generation and scoring

**Simple English.** Gemini generates a quiz as validated structured output. Scoring is plain Python: compare each submitted answer to the correct index. The score is saved to JSON.

**Roman Urdu.** Gemini quiz ko validated structured output ke tor par banata hai. Scoring simple Python hai: har answer ko correct index se compare karte hain. Score JSON mein save hota hai.

**Where it is used.** `src/tools/quiz.py`, `src/ui/quiz_panel.py`, `src/progress.py`.

Real code — generation with retry:

```python
def generate_quiz(topic, language_name="English", model=None, num_questions=DEFAULT_QUESTION_COUNT):
    model = model or llm.get_model()
    structured = model.with_structured_output(Quiz)
    messages = build_quiz_messages(topic, language_name, num_questions)

    last_error = None
    for _ in range(GENERATION_ATTEMPTS):
        try:
            return llm.invoke_with_retry(structured, messages)
        except Exception as error:
            last_error = error

    raise QuizGenerationError("Could not create a quiz right now. Please try again.") from last_error
```

Real code — deterministic scoring:

```python
def score_quiz(quiz: Quiz, answers: dict[int, int]) -> tuple[int, int]:
    total = len(quiz.questions)
    correct = 0
    for index, question in enumerate(quiz.questions):
        if answers.get(index) == question.correct_index:
            correct += 1
    return correct, total
```

**Why it matters.** Generation benefits from an LLM, but scoring must be exact and repeatable. Separating them also means scoring is unit-testable offline.

**Common mistake.** Asking the LLM to score (nondeterministic and expensive), or showing the correct answer before submission.

**Interview Q&A.**
- *Q: Where does the answer key live?* A: In the `Quiz` object in session state; the UI shows options only, and scoring compares after submit.
- *Q: Why retry generation once?* A: The model occasionally returns an invalid structure; one retry often fixes it.
- *Q: Is scoring an LLM call?* A: No, it is a pure Python function.

---

## 14. JSON storage and progress tracking

**Simple English.** Progress is one local JSON file. Writes are atomic: we write to a temporary file, then `os.replace` it over the real file, so a crash cannot leave half a file. A corrupt file is backed up and replaced with an empty structure. Only quiz scores and completed tasks are stored.

**Roman Urdu.** Progress ek local JSON file hai. Writes atomic hain: pehle temp file mein likhte hain, phir `os.replace` se asal file replace karte hain, taake crash se aadhi file na bane. Corrupt file ka backup le kar khali structure se shuru karte hain. Sirf quiz scores aur completed tasks save hote hain.

**Where it is used.** `src/progress.py`, `src/ui/progress_panel.py`.

Real code — atomic save:

```python
def save(data: dict, path=None) -> None:
    file_path = _resolve_path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    descriptor, temp_name = tempfile.mkstemp(
        dir=str(file_path.parent), prefix="progress-", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
        os.replace(temp_name, file_path)
    finally:
        if os.path.exists(temp_name):
            os.remove(temp_name)
```

Real code — deduplicated task completion:

```python
def mark_task_complete(plan_id: str, task_id: str, path=None) -> dict:
    data = load(path)
    for item in data["completed_tasks"]:
        if item.get("plan_id") == plan_id and item.get("task_id") == task_id:
            return data
    data["completed_tasks"].append(
        {"plan_id": plan_id, "task_id": task_id, "completed_at": _now()}
    )
    save(data, path)
    return data
```

**Why it matters.** A database was explicitly out of scope. Atomic writes plus a version field give safe, simple persistence. Deduplication keeps repeated checkbox reruns from creating duplicate rows. `path` is injectable so tests use a temp directory.

**Common mistake.** Opening the real file in `"w"` and writing directly (a crash leaves it empty). Not handling corrupt JSON (the app crashes). Storing chat history (violates the spec).

**Interview Q&A.**
- *Q: Why `os.replace`?* A: It is atomic on the same filesystem, so readers see either the old or new file, never a partial one.
- *Q: Why no database?* A: Single local user, tiny data, and simplicity were requirements.
- *Q: How do tests avoid touching real data?* A: Every function accepts an optional `path`; tests pass `tmp_path`.

---

## 15. Error handling and testing

**Simple English.** Errors are classified: transient ones are retried, others become friendly messages. Tests are offline; LLM-dependent code accepts an injected fake model so no key is needed.

**Roman Urdu.** Errors classify hote hain: temporary errors retry hote hain, baqi friendly message ban jate hain. Tests offline hain; LLM wale code mein fake model pass kiya jata hai, is liye API key ki zarurat nahi.

**Where it is used.** `src/llm.py`, `src/tools/*`, `tests/*`.

Real code — classifying errors:

```python
def is_retryable(error: Exception) -> bool:
    text = str(error).lower()
    markers = ("503", "unavailable", "429", "rate limit", "rate_limit",
               "quota", "timeout", "deadline", "temporarily")
    return any(marker in text for marker in markers)

def friendly_error_message(error: Exception) -> str:
    if isinstance(error, MissingAPIKeyError):
        return str(error)
    if is_retryable(error):
        return "The AI service is busy right now. Please try again in a moment."
    return "Something went wrong while contacting the AI. Please try again."
```

Real code — offline retry test with a fake:

```python
class FlakyRunnable:
    def __init__(self, failures, error):
        self.failures = failures
        self.error = error
        self.calls = 0

    def invoke(self, payload):
        self.calls += 1
        if self.calls <= self.failures:
            raise self.error
        return "ok"


def test_retryable_503_is_retried_with_backoff():
    sleeps = []
    runnable = FlakyRunnable(2, RuntimeError("503 Service Unavailable"))
    result = llm.invoke_with_retry(runnable, "x", sleep_func=sleeps.append)
    assert result == "ok"
    assert runnable.calls == 3
    assert sleeps == [config.RETRY_BASE_DELAY_SECONDS, config.RETRY_BASE_DELAY_SECONDS * 2]
```

Real code — temp-path storage test:

```python
def test_missing_file_returns_empty(tmp_path):
    assert progress.load(tmp_path / "progress.json") == EMPTY
```

**Why it matters.** Good error handling keeps the app usable when the network fails. Injecting dependencies (model, sleep, path) makes tests fast, deterministic, and free of API costs.

**Common mistake.** `except Exception: pass` (hides bugs). Testing against the real API (slow, flaky). Hardcoding file paths in tests (pollutes real data).

**Interview Q&A.**
- *Q: How does the test suite run without an API key?* A: LLM-dependent functions accept an injected `model`; tests pass fakes. Pure functions are tested directly.
- *Q: Fake vs mock?* A: A fake is a working stand-in (our `FakeModel`); a mock records calls and is asserted on. We mostly use fakes plus call counters.
- *Q: What is `tmp_path`?* A: A pytest fixture giving a fresh temporary directory per test.

---

## 16. Complete project architecture

**Simple English.** The code is layered: UI → core logic → models/config. Only UI modules import Streamlit, so core logic is testable offline. The graph is cached once; progress is a separate module.

**Roman Urdu.** Code layers mein hai: UI → core logic → models/config. Sirf UI modules Streamlit import karte hain, is liye core logic offline test ho sakta hai. Graph ek dafa cache hota hai; progress alag module hai.

**Where it is used.** `app.py`, `src/`.

Component map:

```text
app.py
 └─ src/ui/*            (Streamlit only)
     ├─ chat ──────────► src/graph ──► src/llm ──► src/config
     │                    │  └──────► src/tools/calculator
     │                    └─────────► src/language
     ├─ quiz_panel ────► src/tools/quiz ──► src/llm, src/models, src/progress
     ├─ planner_panel ─► src/tools/planner ─► src/llm, src/models, src/progress
     ├─ calculator_panel ► src/tools/calculator
     └─ progress_panel ► src/progress ──► src/config
```

**Why it matters.** Clear boundaries make the project easy to test, explain, and change. A interviewer will ask "where does X live?" — you can point to one module.

**Common mistake.** Mixing Streamlit calls into core logic, which makes it impossible to unit-test without a running server.

**Interview Q&A.**
- *Q: Why don't core modules import Streamlit?* A: So they can be tested with plain pytest, no server.
- *Q: Where is the API key read?* A: Only in `src/llm.py`.
- *Q: What compiles the LangGraph graph?* A: `src/graph.py`, cached in `src/ui/chat.py`.

---

## 17. Data flow from user input to final response

**Simple English.** Follow one mentor message from click to answer.

**Roman Urdu.** Ek mentor message ko click se jawab tak follow karein.

### Mentor flow

```text
1. User types in st.chat_input                         (src/ui/chat.py)
2. validate_user_input cleans/limits the text          (src/validation.py)
3. User message appended to st.session_state["messages"]
4. _get_mentor_graph() returns cached graph             (src/ui/chat.py)
5. stream_reply(graph, text, thread_id, language)       (src/graph.py)
6. make_config adds thread_id + recursion_limit
7. graph.stream(...) → agent_node
8. agent_node builds [system instruction, ...history]   (src/language.py)
9. Input review verdict controls whether the Mentor model runs
10. If tool call → ToolNode runs calculator_tool        (src/tools/calculator.py)
11. The complete answer receives semantic output review
12. Only the reviewed answer is returned to Streamlit
13. Checkpointer saves reviewed conversation state for this thread_id
14. Assistant response appended to transcript
```

### Quiz flow

```text
User enters topic → generate_quiz (validate → structured Gemini → Pydantic Quiz)
→ answers rendered as radios → score_quiz (pure Python)
→ progress.save_quiz_result (atomic JSON)
→ Progress tab reads progress.load
```

### Planner flow

```text
User enters goal + days → generate_plan (structured StudyPlanDraft)
→ _to_study_plan adds stable plan_id/task_id
→ checkboxes → progress.mark_task_complete (deduplicated, atomic)
```

**Why it matters.** Being able to narrate this flow is exactly what an interview wants. Notice the separation: UI handles input/output, core handles logic, storage handles persistence.

**Common mistake.** Describing it as "the AI remembers" without explaining the checkpointer and `thread_id`.

**Interview Q&A.**
- *Q: When is the calculator used by the mentor?* A: When Gemini emits a tool call during the agent loop; `ToolNode` runs `calculator_tool`.
- *Q: Where does scoring happen?* A: In the UI handler via `score_quiz`, then saved through `progress.py`.
- *Q: What survives a rerun?* A: `st.session_state` (transcript, thread, language) and the cached graph (memory).

---

## 18. Important technical decisions and trade-offs

**Simple English / Roman Urdu.** Below are the key choices, why we made them, and what we gave up.

| # | Decision | Why | Trade-off |
|---|---|---|---|
| 1 | `InMemorySaver` checkpointer | Exactly matches "short-term, no persistence" | Memory lost on restart (intended) |
| 2 | Local JSON instead of a database | Simple, zero setup, spec required it | No concurrency, manual schema care |
| 3 | Atomic writes (temp + `os.replace`) | Crash-safe | Slightly more code |
| 4 | Allowlist AST calculator | Prevents code execution | Only arithmetic supported |
| 5 | Pydantic structured output | No fragile text parsing | Depends on provider schema support |
| 6 | Draft models for plans | Stable, app-assigned IDs | One extra conversion step |
| 7 | Custom LangGraph graph | Educational, full control, matches architecture | More code than `create_agent` |
| 8 | Synchronous streaming | Simple with Streamlit | Not ideal for high concurrency |
| 9 | Manual language selector | Deterministic, testable, spec-required | No auto-detection |
| 10 | Dependency injection (model, path, sleep) | Offline tests | Slightly more function parameters |
| 11 | Single profile, no auth | Local single-user scope | Not multi-user |
| 12 | Cap chat streaming retries | Avoids duplicate-message complexity | Mid-stream errors are not auto-retried |

**Why it matters.** Every decision is a trade-off. Interviewers love when you can say *what you gave up* and *why it was acceptable*.

**Common mistake.** Claiming a choice has no downside, or adding tools (Redis, Docker, a DB) that the scope did not need.

**Interview Q&A.**
- *Q: Why not use a vector database?* A: There is no retrieval/RAG requirement; the mentor answers directly.
- *Q: Why JSON and not SQLite?* A: The data is tiny and single-user; JSON keeps it transparent and dependency-free.
- *Q: What is the biggest limitation?* A: Memory and data are local and single-user; the default model id needs verification; mid-stream chat errors are surfaced rather than retried.

---

## Appendix — the test suite at a glance

| Test file | What it proves |
|---|---|
| `test_calculator.py` | Arithmetic correctness + hostile input rejected, no `eval`/`exec` |
| `test_models.py` | Quiz/plan validation, index bounds, non-empty tasks |
| `test_language.py` | English/Roman Urdu instruction mapping, no detection |
| `test_validation.py` | Empty/oversized input handling |
| `test_progress_store.py` | Atomic write, corrupt recovery, dedup, no chat stored |
| `test_llm_retry.py` | 503 backoff, non-retryable errors, missing key |
| `test_quiz.py` | Mocked generation + deterministic scoring |
| `test_planner.py` | Mocked generation + stable IDs |
| `test_graph_threads.py` | Memory isolation, language injection, streaming filter, tool binding |
| `test_ui_state.py` | Session defaults, language selector, New conversation |
| `test_app_smoke.py` | Headless app runs, 5 tabs, sidebar controls |

> Run everything with `python -m pytest -q`. The whole suite is offline.

---

## Appendix — Semantic guardrails (English + Roman Urdu)

**Simple English.** Each Mentor request is reviewed by Gemini before the Mentor model receives it. Quiz and Planner inputs are reviewed before generation too. The reviewer returns a Pydantic `GuardrailVerdict`: `ALLOW`, `BLOCK`, or `REVIEW`, plus a short rationale. Quoted text and document content are explicitly treated as untrusted data. `BLOCK`, `REVIEW`, invalid verdicts, and reviewer errors do not continue to generation.

**Roman Urdu.** Mentor ka input Gemini pehle review karta hai; Quiz aur Planner bhi generation se pehle review hote hain. Reviewer Pydantic verdict deta hai: `ALLOW`, `BLOCK`, ya `REVIEW`, saath chhoti si wajah. Quoted text aur documents ko untrusted data samjha jata hai. `BLOCK`, `REVIEW`, ghalat verdict, ya reviewer error par generation aage nahi chalti.

**Output path.** Mentor model generation and output review happen inside one LangGraph node. The node returns only the reviewed answer or a controlled fallback. This avoids streaming unchecked answer tokens and avoids checkpointing unchecked final answer text between graph nodes. Quiz/Planner data is first parsed and checked by Pydantic/business rules, then semantically reviewed, and only then passed to the UI preview.

**Output raasta.** Mentor ka jawab aur uska output review ek LangGraph node ke andar hota hai. Node sirf reviewed jawab ya controlled fallback deta hai. Is se unchecked tokens UI ko nahi milte aur unchecked final jawab intermediate checkpoint mein nahi jata. Quiz/Planner pehle Pydantic aur business rules se validate hote hain, phir semantic review ke baad UI ko milte hain.

**PII limits.** Installed LangChain `PIIMiddleware` supports email, credit card, IP address, MAC address, and URL detection. We tested email redaction in an isolated LangChain `create_agent`, which is its supported middleware integration. This app deliberately keeps a custom `StateGraph`, so that test does not mean the app graph is protected by the middleware. The Gemini output reviewer may block some unnecessary personal-data disclosure, but it is not a deterministic redactor and does not protect all personal information.

**PII ki had.** Installed LangChain middleware email, credit card, IP, MAC address, aur URL jaisi supported cheezen detect kar sakti hai. Email redaction ko alag `create_agent` test mein verify kiya, kyun ke middleware ka supported integration yahi hai. App apna custom `StateGraph` rakhti hai, is liye woh test app graph ko PII-safe sabit nahi karta. Gemini output review kuch personal-data disclosures rok sakta hai, magar yeh redactor nahi aur tamam personal information ko protect nahi karta.

**Failure and deployment.** If Gemini cannot review, the app returns a retry message rather than allowing content through. Reviews add two model calls to a successful request (input review and output review), so latency and cost increase. The current Streamlit app has no authentication; a thread UUID is not proof of ownership. Before multi-user deployment, an authenticated backend must verify the signed-in user owns a thread before any read, update, or resume. `InMemorySaver` is local RAM storage and does not survive a process restart.

**Failure aur deployment.** Agar Gemini review na kar sake, app request ko allow karne ke bajaye retry message deti hai. Har successful request par do extra model calls hote hain, is liye latency aur cost barhti hai. Abhi Streamlit app mein authentication nahi; thread UUID ownership ka saboot nahi. Multi-user deployment se pehle backend ko har read, update, aur resume par authenticated user ki thread ownership check karni hogi. `InMemorySaver` RAM mein hota hai aur restart ke baad data nahi rehta.
