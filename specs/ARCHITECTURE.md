# ARCHITECTURE: Student Mentor AI

**Status:** Draft — awaiting human approval
**Date:** 2026-12-15
**Derived strictly from:** `specs/SPEC.md` and `specs/PLAN.md`
**Scope:** Architecture only. No application code.

**Legend**
- `[ESTABLISHED]` — confirmed in SPEC/PLAN.
- `[ASSUMPTION]` — a safe default chosen here; correct if wrong.
- `[OPEN]` — unresolved technical decision.

---

## 1. High-Level System Architecture

`[ESTABLISHED]` A local, single-user Streamlit app. There is **no database**; the only persistence is a local JSON file. The browser talks only to Streamlit running on the student's machine, which in turn talks to Google Gemini over HTTPS.

```mermaid
flowchart LR
    Student(["Student\n(browser)"]) -->|HTTP localhost| Streamlit

    subgraph Local["Local machine (no server deployment)"]
        Streamlit["Streamlit UI\n(app.py + src/ui/*)"]
        Core["Core logic\n(graph, tools, models,\nprogress, language)"]
        JSON[("data/progress.json\nlocal file")]
        Streamlit --> Core
        Core <--> JSON
    end

    Core -->|LangChain / langchain-google-genai\nHTTPS| Gemini["Google Gemini API"]

    Env[".env\nGOOGLE_API_KEY"] -.->|python-dotenv| Core

    classDef ext fill:#ffe9e9,stroke:#c00,color:#600;
    class Gemini ext;
```

**Key properties**
- `[ESTABLISHED]` Single student; no auth, no multi-profile.
- `[ESTABLISHED]` Only English and Roman Urdu, chosen manually.
- `[ESTABLISHED]` Conversation memory is in-process only and lost on restart.
- `[ESTABLISHED]` Progress (quiz scores + completed plan tasks) persists in JSON.

---

## 2. Application Components and Responsibilities

`[ASSUMPTION]` Module names follow the paths already committed to in `PLAN.md`. Each module is small and has one job. Only UI modules import Streamlit; core modules are framework-agnostic and independently testable.

| Component | File | Responsibility | Imports Streamlit? | Network? |
|---|---|---|---|---|
| App entry | `app.py` | Page config, layout, wiring panels together, initialize session state. | Yes | No |
| Config | `src/config.py` | Single source for model ID `[OPEN]`, data path, retry settings, supported languages, default language. | No | No |
| LLM client | `src/llm.py` | Create the Gemini chat model; exponential-backoff retry on `503`/`UNAVAILABLE`. | No | Yes |
| Language helper | `src/language.py` | Map selected language → system-instruction text. **No detection.** | No | No |
| Agent graph | `src/graph.py` | LangGraph `StateGraph`: semantic input review, Mentor generation + output review, bound tools, checkpointer, thread/config handling. | No | Via llm |
| Models | `src/models.py` | Pydantic schemas for semantic verdicts, Quiz, QuizQuestion, StudyPlan, and StudyTask. | No | No |
| Progress store | `src/progress.py` | Atomic JSON read/write; holds quiz scores + completed tasks only. | No | No |
| Calculator tool | `src/tools/calculator.py` | Safe AST evaluator + LangChain tool wrapper. | No | No |
| Quiz logic | `src/tools/quiz.py` | Semantic input review, structured generation, Pydantic/business validation, output review, deterministic scoring. | No | Via llm |
| Planner logic | `src/tools/planner.py` | Semantic input review, structured generation, Pydantic/business validation, output review. | No | Via llm |
| Sidebar UI | `src/ui/sidebar.py` | Language selector, **New conversation** button. | Yes | Indirect |
| Chat UI | `src/ui/chat.py` | Mentor chat and reviewed complete-answer display. | Yes | Indirect |
| Calculator UI | `src/ui/calculator_panel.py` | Standalone calculator panel. | Yes | No |
| Quiz UI | `src/ui/quiz_panel.py` | Generate/answer/score a quiz. | Yes | Indirect |
| Planner UI | `src/ui/planner_panel.py` | Request plan, mark tasks done. | Yes | Indirect |
| Progress UI | `src/ui/progress_panel.py` | Show quiz scores + completed tasks. | Yes | No |

`[ASSUMPTION]` `src/tools/planner.py` is introduced here to mirror `quiz.py`; `PLAN.md` names the planner flow (F2) but not a file.

**Layer rule:** `ui → tools/graph/progress → llm/config/models`. Core never imports `ui`. This keeps core offline-testable.

---

## 3. Project Folder Structure

```text
student-helper-agent/
├── app.py                      # Streamlit entry point
├── requirements.txt            # pinned dependencies (Phase A1)
├── .env                        # GOOGLE_API_KEY (git-ignored, never read aloud)
├── .gitignore                  # .env, .venv, data/progress.json
├── specs/
│   ├── SPEC.md                 # approved spec
│   ├── PLAN.md                 # approved plan
│   └── ARCHITECTURE.md         # this document
├── data/
│   └── progress.json           # local progress (created at runtime)
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── llm.py
│   ├── language.py
│   ├── graph.py
│   ├── models.py
│   ├── progress.py
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── calculator.py
│   │   ├── quiz.py
│   │   └── planner.py
│   └── ui/
│       ├── __init__.py
│       ├── sidebar.py
│       ├── chat.py
│       ├── calculator_panel.py
│       ├── quiz_panel.py
│       ├── planner_panel.py
│       └── progress_panel.py
└── tests/
    ├── test_calculator.py
    ├── test_quiz_models.py
    ├── test_plan_models.py
    ├── test_scoring.py
    ├── test_progress_store.py
    ├── test_language.py
    ├── test_llm_retry.py
    └── test_graph_threads.py
```

`[ESTABLISHED]` Existing prototype files `main.py`, `main2.py`, and the empty `std-men-agt-.py` are **left untouched** and are **not** part of this architecture. They may be retired later with explicit approval.

`[ASSUMPTION]` `data/progress.json` should be git-ignored (it is student data). This requires a `.gitignore` edit **at implementation time**, not now.

---

## 4. Streamlit UI Design

`[ESTABLISHED]` Streamlit, single page.

```text
┌───────────────────────────────────────────────────────────┐
│  Sidebar                     │  Main area (tabs)           │
│  ─────────                   │  ───────────────            │
│  Language: ( English ▾ )     │  [Mentor] [Calculator]      │
│  [ New conversation ]        │  [Quiz] [Planner] [Progress]│
│                              │                             │
│  (About / status messages)   │  Active tab content         │
└───────────────────────────────────────────────────────────┘
```

- **Sidebar** (`src/ui/sidebar.py`)
  - Language selector: `st.selectbox` / `st.radio` with **English**, **Roman Urdu**; default from `config`.
  - **New conversation** button → generates a new `thread_id` (see §6).
  - Startup error surface: if the API key is missing, show a clear message and disable AI panels (AC-17, error table).
- **Tabs** (`app.py` wires each `src/ui/*_panel.py`):
  - **Mentor** — chat input, input review, reviewed complete answer, transcript.
  - **Calculator** — single text input → result/error.
  - **Quiz** — topic input → questions → answer form → score.
  - **Planner** — goal + time → plan → checkboxes.
  - **Progress** — table/JSON view of quiz scores + completed tasks.
- `[ASSUMPTION]` Use `st.tabs` for the five panels; state that must survive reruns lives in `st.session_state`.
- `[ASSUMPTION]` No custom CSS/JS; default Streamlit components only (keeps it beginner-friendly).

---

## 5. Gemini and LangChain Integration

`[ESTABLISHED]` Gemini via `langchain-google-genai`; LangChain for orchestration.

**Model creation** (`src/llm.py`) — pattern carried from `main.py`:

```python
from langchain.chat_models import init_chat_model
model = init_chat_model("google_genai:<MODEL_ID>", api_key=API_KEY, temperature=0.3)
```

- `[OPEN]` **`<MODEL_ID>` is unresolved.** `main.py` uses `gemini-3.5-flash`, `main2.py` uses `gemini-3.5-flash-lite`; neither is verified. Keep it in `config.py` so it changes in one place. **Blocks Phase B1.**
- `[ESTABLISHED]` API key loaded via `python-dotenv` from `.env`; never hard-coded.

**Structured output** — for quiz and planner (`src/tools/quiz.py`, `src/tools/planner.py`):

```python
structured = model.with_structured_output(Quiz)   # Pydantic model
result = structured.invoke(prompt)                # validated Quiz instance
```

`[OPEN]` Which structured-output method Gemini should use (`json_schema` vs `function_calling`). Verify at implementation time; default to the provider-recommended method. Handle validation failure by retrying once, then a friendly message (`include_raw=True` helps diagnose).

**Tool binding** — for the calculator (`src/graph.py`):

```python
model_with_tools = model.bind_tools([calculator_tool])
```

`[ESTABLISHED]` Tool-based routing lets the mentor call the calculator (AC-9).

**Streaming** — `src/graph.py` / `src/ui/chat.py` forward the mentor model token stream to Streamlit's streaming write. Quiz and Planner pipe model token streams through LangChain's partial `JsonOutputParser` via `llm.stream_with_fallback`; the UI previews completed question/options and tasks as JSON fields arrive, while keeping the quiz answer key hidden. Pydantic validates the complete result before it is used.

---

## 6. LangGraph Agent and Short-Term Memory

`[ESTABLISHED]` LangGraph checkpointer provides **short-term memory scoped to the current conversation**; a new conversation uses a new thread ID; nothing survives an app restart.

```mermaid
flowchart TD
    Start([User sends message]) --> Cfg["config =\n{'configurable': {'thread_id': current_thread}}"]
    Cfg --> Graph["Compiled LangGraph\ngraph.invoke / stream"]
    Graph --> Agent["Mentor node\n(Gemini + bound tools)"]
    Agent -->|tool call?| Tools["Calculator tool"]
    Tools --> Agent
    Agent -->|reviewed answer only| Out([Reply])
    Graph -.reads/writes state.-> CP[("Checkpointer\nInMemorySaver\nkeyed by thread_id")]
```

**Design**
- `[ESTABLISHED]` Use an **in-process checkpointer** (`langgraph.checkpoint.memory.InMemorySaver`, aliased `MemorySaver`). It is explicitly intended for testing/debugging and keeps state in memory only — which matches "no persistence across restarts" exactly.
- `[ESTABLISHED]` The graph is compiled once with the checkpointer and reused across Streamlit reruns (`st.cache_resource`), so the checkpointer survives reruns but dies with the process.
- **Thread ID lifecycle:**
  - On launch/new session → create a fresh `thread_id` (e.g. `uuid4()`), store in `st.session_state`.
  - Every graph call passes `{"configurable": {"thread_id": ...}}`.
  - **New conversation** button → new `uuid4()`; optionally call `checkpointer.delete_thread(old_id)` to free memory.
  - App restart → new process → new `InMemorySaver` → no old state (AC-6).
- `[ESTABLISHED]` Follow-ups reuse the same `thread_id` to accumulate chat history (AC-5).
- `[ASSUMPTION]` State schema is a simple message list (`MessagesState`-style) plus the selected language hint; no extra channels.

---

## 7. Calculator Tool Integration

`[ESTABLISHED]` One safe evaluator, **two interfaces**.

```mermaid
flowchart LR
    subgraph Interfaces["Two entry points"]
        Panel["Calculator panel\n(UI input)"]
        Agent["Mentor agent\n(tool call)"]
    end
    Panel --> Eval["safe_evaluate(expr)\nAST-based, arithmetic only"]
    Agent --> Eval
    Eval -->|ExpressionResult| Back([Result or structured error])
```

- **Safe AST evaluator** (`src/tools/calculator.py`):
  - Parse with `ast.parse(expr, mode="eval")`.
  - Walk the tree allowing **only**: numeric literals, `+ - * / // % **`, unary `+/-`, parentheses.
  - Reject everything else (names, calls, attributes, imports, comprehensions) with a clear error.
  - Guard division/modulo by zero and absurd exponents.
  - **Never** call `eval()` on user text.
- **Standalone panel** (`src/ui/calculator_panel.py`) calls `safe_evaluate` directly — no LLM involved (AC-7, AC-8).
- **Agent tool** — wrap the same function with LangChain's `@tool`, bind it to the mentor model (§5). The tool returns a string/structured result and **never raises** into the graph; errors come back as text the model can relay (AC-9).
- `[ASSUMPTION]` Supported numeric type is `float`/`int`; results formatted by a small helper.

---

## 8. Quiz Generation and Scoring Flow

`[ESTABLISHED]` Gemini generates via Pydantic structured output; Python scores deterministically; results saved to JSON.

```mermaid
sequenceDiagram
    actor S as Student
    participant UI as Quiz panel
    participant Q as tools/quiz.py
    participant L as llm.py
    participant G as Gemini
    participant P as progress.py
    participant J as progress.json

    S->>UI: Enter topic
    UI->>Q: generate_quiz(topic, language)
    Q->>L: with_structured_output(Quiz).invoke(prompt)
    L->>G: Prompt (selected language)
    G-->>L: Structured Quiz payload
    L-->>Q: Validated Quiz (Pydantic)
    alt Validation fails
        Q->>L: Retry once
        L-->>Q: Quiz or error → friendly message
    end
    Q-->>UI: Quiz (questions + options)
    UI-->>S: Render questions
    S->>UI: Submit answers
    UI->>Q: score(quiz, answers)   %% pure, offline
    Q-->>UI: score / total
    UI->>P: save_quiz_result(score, total, topic)
    P->>J: Atomic write
    UI-->>S: Show score
```

- `[ESTABLISHED]` `Quiz` / `QuizQuestion` are Pydantic models in `src/models.py` (question text, options, correct index).
- `[ESTABLISHED]` Scoring is a **pure function**: compare submitted answer indices to the answer key; no LLM (AC-10).
- `[ESTABLISHED]` Result saved to JSON (AC-11). Mentor history is **not** saved.
- `[ASSUMPTION]` Default quiz length ≈ 5 questions; `[OPEN — SPEC §13]` whether the student can choose the count.
- `[ASSUMPTION]` The answer key stays server-side (in the `Quiz` object) until scoring; options are shown without revealing the correct one.

---

## 9. Study Planner Flow

`[ESTABLISHED]` Generate a structured plan; completed tasks are recorded in progress.

```mermaid
sequenceDiagram
    actor S as Student
    participant UI as Planner panel
    participant PL as tools/planner.py
    participant L as llm.py
    participant G as Gemini
    participant P as progress.py
    participant J as progress.json

    S->>UI: Goal + available time
    UI->>PL: generate_plan(goal, time, language)
    PL->>L: with_structured_output(StudyPlan).invoke(prompt)
    L->>G: Prompt (selected language)
    G-->>L: Structured StudyPlan
    L-->>PL: Validated StudyPlan (Pydantic)
    PL-->>UI: Plan (tasks by day)
    UI-->>S: Render plan with checkboxes
    S->>UI: Mark task complete
    UI->>P: mark_task_complete(task_id)
    P->>J: Atomic write
```

- `[ESTABLISHED]` `StudyPlan` / `StudyTask` are Pydantic models (`src/models.py`); task IDs must be stable so completion can be recorded.
- `[ESTABLISHED]` Completed tasks saved to JSON (AC-12); plan content itself may be regenerated and need not be persisted beyond completed-task records. `[ASSUMPTION]` Only completion state is persisted.
- `[ASSUMPTION]` Plan generated in the currently selected language.

---

## 10. English and Roman Urdu Language Selection

`[ESTABLISHED]` Manual selector; no detection.

```mermaid
flowchart LR
    Sel["Sidebar selector\nEnglish | Roman Urdu"] --> State["st.session_state['language']"]
    State --> Instr["language.py:\ninstruction_for(language)"]
    Instr --> Mentor["Mentor prompt"]
    Instr --> Quiz["Quiz generation prompt"]
    Instr --> Plan["Planner prompt"]
```

- `[ESTABLISHED]` The selected language is stored in `st.session_state` and injected into **every** Gemini prompt as a system instruction (e.g. "Reply only in English" / "Reply only in Roman Urdu").
- `[ESTABLISHED]` Changing the selector affects the **next** message without restart (AC-4).
- `[ASSUMPTION]` Default = **English** (confirm per SPEC §13).
- `[ASSUMPTION]` Applies to mentor replies **and** quiz/plan content (confirm per SPEC §13).
- `[ASSUMPTION]` `language.py` holds two short instruction strings and a `SUPPORTED` list; trivially unit-testable, no ML.

---

## 11. JSON Progress Storage

`[ESTABLISHED]` Local JSON file; **no database**. Stores **quiz scores** and **completed study-plan tasks** only.

`[ASSUMPTION]` Proposed schema (single student), stored at `data/progress.json`:

```json
{
  "version": 1,
  "quiz_results": [
    {"topic": "Fractions", "score": 4, "total": 5, "timestamp": "2026-12-15T10:00:00Z"}
  ],
  "completed_tasks": [
    {"plan_id": "abc123", "task_id": "day-1-task-2", "completed_at": "2026-12-15T10:05:00Z"}
  ]
}
```

**Design rules**
- `[ESTABLISHED]` Read: if file missing → return empty structure; if corrupt → back up the bad file, start empty, warn (never crash).
- `[ESTABLISHED]` Write **atomically**: write to a temp file in `data/`, then `os.replace()` onto `progress.json` to avoid partial writes.
- `[ESTABLISHED]` `version` field allows simple future migration.
- `[ESTABLISHED]` **Never** store mentor question history (AC-13).
- `[ASSUMPTION]` Single-process app → no file locking needed; atomic replace is sufficient.
- `[ASSUMPTION]` All timestamps ISO-8601 UTC.

```mermaid
flowchart TD
    Call([save / mark_complete]) --> Load{progress.json\nexists & valid?}
    Load -- no --> Empty[Start empty structure]
    Load -- corrupt --> Backup[Backup bad file\nstart empty + warn]
    Load -- yes --> Parse[Parse JSON]
    Empty --> Mutate[Apply change\ndedup by id]
    Backup --> Mutate
    Parse --> Mutate
    Mutate --> Tmp[Write temp file]
    Tmp --> Replace[os.replace → progress.json]
    Replace --> Done([Return success])
```

---

## 12. Error Handling and Validation

`[ESTABLISHED]` Mirrors SPEC §11 and PLAN §6.

| Failure | Component | Handling |
|---|---|---|
| Missing API key at startup | `app.py` / `config.py` | Clear startup message; AI panels disabled; no silent failure. |
| Gemini `503`/`UNAVAILABLE` | `llm.py` | Exponential backoff (carried from `main.py`); friendly message after max retries. |
| Other provider errors | `llm.py` | Log once without the key; generic friendly error; app stays up. |
| Malformed/unsafe calculator input | `tools/calculator.py` | Structured error returned; never `eval()`; never raises into graph. |
| Invalid structured LLM output | `tools/quiz.py`, `tools/planner.py` | Pydantic validation catches it; retry once; then friendly message. |
| Agent tool-call loop | `graph.py` | Bound iterations/tool calls; return best partial answer. |
| Empty/oversized user input | `ui/*` + validation helper | Block before any LLM call; show a hint (AC-15). |
| Corrupt `progress.json` | `progress.py` | Backup + start empty + warn (fail soft). |
| Storage write failure | `progress.py` | Surface message; keep in-memory session intact. |

**Validation rules** `[ASSUMPTION]`: input must be non-empty after strip and under a configurable max length (e.g. 2,000 chars); calculator expressions under a small length cap.

---

## 13. Security and API Key Management

`[ESTABLISHED]` Local, minimal-risk app; still follows basic hygiene.

- **API key**: `GOOGLE_API_KEY` read via `python-dotenv` in `src/llm.py`; `.env` is git-ignored. Never printed, logged, or sent to the model. On absence → friendly startup error (no key echo).
- **Calculator**: safe AST evaluator only; no `eval`, no `exec`, no imports, no attribute access — prevents code execution (AC-8).
- **Input**: length/emptiness checks before LLM calls; no user input is used to build shell/paths.
- **Storage**: write confined to `data/progress.json` via temp-file replace; no path traversal (path is fixed in config).
- **Prompt safety** `[ESTABLISHED]`: `src/guardrails.py` uses Gemini through LangChain structured output and a Pydantic `GuardrailVerdict` (`ALLOW`, `BLOCK`, `REVIEW`). Mentor input is reviewed before generation; final answers are generated and reviewed in one graph node so unreviewed answers do not enter checkpointed messages or Streamlit output. Quiz/Planner inputs and complete schema-validated outputs are reviewed before display. `REVIEW` and reviewer failures fail closed with a controlled message. Model review is probabilistic and adds latency/cost.
- **PII middleware** `[LIMITATION]`: Installed `PIIMiddleware` supports email, credit card, IP, MAC address, URL, and custom detectors. Its documented integration is LangChain agent middleware; it is not attached to this custom `StateGraph`. An isolated `create_agent` test verifies email redaction, but this is not app-level protection. The model-based output review asks Gemini to block unnecessary personal-information disclosure; it is probabilistic and does not redact user input or cover all personal data. Do not claim comprehensive PII protection.
- **Thread ownership** `[GAP]`: This is a local single-user Streamlit app with no authentication or backend principal. A frontend/session thread UUID is not an ownership check. Do not deploy for multiple users until an authenticated backend derives the principal and authorizes every thread read/write/resume before invoking the graph.
- **Persistence** `[ESTABLISHED]`: `InMemorySaver` is for local development and loses state on process restart. Persistent deployment requires the supported LangGraph PostgreSQL checkpointer, secure database credentials, migrations/setup, retention, and the same backend ownership checks.
- **Human approval** `[FUTURE]`: Current model-accessible tools are absent by default; the calculator is a safe AST tool in the separate calculator feature, and progress changes are direct user actions. Add a LangGraph interrupt/HITL checkpoint before exposing future consequential writes or external actions.
- **Roman Urdu safety summary**: Input ko Gemini review karta hai, quoted/document text ko untrusted data samajhta hai, aur `ALLOW`, `BLOCK`, ya `REVIEW` Pydantic verdict deta hai. Mentor ka poora jawab review hone tak Streamlit aur graph message history se bahar rehta hai. PII review mukammal redaction ki guarantee nahi deta.
- **Secrets in output**: progress JSON and logs must never contain the API key (AC-17).

---

## 14. Data Flow Diagrams (Mermaid)

### 14.1 Mentor with memory and calculator tool

```mermaid
sequenceDiagram
    actor S as Student
    participant UI as Chat panel
    participant G as graph.py
    participant C as Checkpointer (InMemory)
    participant M as Gemini
    participant T as Calculator tool

    S->>UI: Message
    UI->>G: stream(message, thread_id, language)
    G->>C: load state for thread_id
    C-->>G: prior messages
    G->>M: prompt (+ history + language + tools)
    alt model calls calculator
        M-->>G: tool call
        G->>T: safe_evaluate(expr)
        T-->>G: result
        G->>M: tool result
    end
    M-->>G: streamed tokens
    G->>C: save updated state
    G-->>UI: streamed reply
    UI-->>S: Progressive text
```

### 14.2 Quiz end-to-end

```mermaid
flowchart LR
    Topic([Topic]) --> Gen["Gemini\nstructured Quiz"]
    Gen --> Val{"Pydantic\nvalid?"}
    Val -- no --> Retry["Retry once"]
    Retry --> Val
    Val -- yes --> Show[Render questions]
    Show --> Ans([Student answers])
    Ans --> Score["Deterministic\nscore(quiz, answers)"]
    Score --> Save[("progress.json\nquiz_results")]
    Save --> View["Progress panel"]
```

### 14.3 Component dependency graph

```mermaid
flowchart TD
    app["app.py"] --> sidebar["ui/sidebar"]
    app --> chat["ui/chat"]
    app --> calcUI["ui/calculator_panel"]
    app --> quizUI["ui/quiz_panel"]
    app --> planUI["ui/planner_panel"]
    app --> progUI["ui/progress_panel"]

    chat --> graph["graph.py"]
    chat --> language["language.py"]
    quizUI --> quiz["tools/quiz"]
    planUI --> planner["tools/planner"]
    calcUI --> calc["tools/calculator"]
    progUI --> progress["progress.py"]

    graph --> llm["llm.py"]
    graph --> calc
    graph --> language
    graph --> models["models.py"]
    quiz --> llm
    quiz --> models
    quiz --> progress
    planner --> llm
    planner --> models
    planner --> progress
    llm --> config["config.py"]
    progress --> config
    language --> config
```

`[ASSUMPTION]` Arrows point from dependent to dependency; `config`, `models`, and `language` have no heavy dependencies.

---

## 15. Testing Architecture

`[ESTABLISHED]` pytest; **offline unit tests** plus **mocked-Gemini integration tests**. Live Gemini calls are manual only.

```mermaid
flowchart LR
    subgraph Offline["Offline unit (no network/key)"]
        tc["test_calculator"]
        tm["test_quiz_models / test_plan_models"]
        ts["test_scoring"]
        tp["test_progress_store"]
        tl["test_language"]
    end
    subgraph Mocked["Mocked-Gemini integration"]
        tr["test_llm_retry\n(fake 503 model)"]
        tg["test_graph_threads\n(fake model + memory)"]
    end
    subgraph Manual["Manual (real key)"]
        mm["Streaming, language round-trip,\nrestart persistence"]
    end
```

| Test file | Targets | Type |
|---|---|---|
| `test_calculator.py` | `tools/calculator.py` (valid + hostile input) | Offline unit |
| `test_quiz_models.py` | `models.py` quiz validation | Offline unit |
| `test_plan_models.py` | `models.py` plan validation | Offline unit |
| `test_scoring.py` | `tools/quiz.py` scoring | Offline unit |
| `test_progress_store.py` | `progress.py` read/write/corrupt/atomic | Offline unit (temp dir) |
| `test_language.py` | `language.py` instruction mapping | Offline unit |
| `test_llm_retry.py` | `llm.py` backoff on fake 503 | Mocked integration |
| `test_graph_threads.py` | `graph.py` thread-ID isolation with fake model | Mocked integration |

**Design for testability**
- Core modules never import Streamlit; UI is a thin shell.
- LLM access is injected so tests pass a **fake model** returning canned responses.
- `progress.py` takes a file path (default from config) so tests use a temp directory.
- `[ASSUMPTION]` No numeric coverage target for UI glue; every pure-core function has ≥1 test.

---

## 16. Unresolved Technical Decisions

| ID | Decision | Blocks | Note |
|---|---|---|---|
| D-1 `[OPEN]` | **Gemini model ID** (existing scripts disagree) | Phase B1 | One config constant; verify against current Gemini docs. |
| D-2 `[OPEN]` | Structured-output method for Gemini (`json_schema` vs `function_calling`) | Quiz/Planner | Use provider-recommended; verify at implementation. |
| D-3 `[RESOLVED]` | Mentor responses are buffered until semantic output review finishes; token-by-token streaming is disabled for safety. | Implementation | Adds one output-review model call per successful request. |
| D-4 `[ASSUMPTION]` | Default language = English; applies to quiz/plan too | — | Confirm (SPEC §13). |
| D-5 `[ASSUMPTION]` | Quiz length ≈ 5; student cannot choose | Quiz | Confirm (SPEC §13). |
| D-6 `[ASSUMPTION]` | Only task-completion state persisted for planner | Planner | Plan body regenerated on demand. |
| D-7 `[ASSUMPTION]` | `data/progress.json` added to `.gitignore` | Implementation | Do at implementation, not now. |

## 17. What This Architecture Deliberately Does Not Include

`[ESTABLISHED]` No database, no auth, no multi-profile, no language auto-detection, no vector store/RAG, no deployment/CI, no extra frameworks. Anything not listed in SPEC/PLAN is out of scope.

---

**Next step:** human approves this architecture. `TASKS.md` is written after that; application code begins only after task approval.
