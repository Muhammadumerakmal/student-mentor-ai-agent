# CONCEPTS.md — Student Mentor AI (Lead / Interview Cheat Sheet)

A single reference for explaining the whole project: the concepts it uses, where each lives, why it was chosen, and answers to the questions leads/interviewers usually ask. Companion to `docs/LEARNING_GUIDE.md` (which teaches each concept in depth).

---

## 1. Elevator pitch (30 seconds)

"Student Mentor AI is a local Streamlit study app. A student asks a question in English or Roman Urdu and gets a **streamed** tutor answer from **Gemini** orchestrated with **LangChain**. A **LangGraph** agent gives short-term conversation memory and can call a **safe AST calculator tool**. The app also generates **Pydantic-validated quizzes** (scored deterministically in Python), builds **study plans**, and saves **quiz scores + completed tasks** to a local **JSON** file. It is offline-tested (86 tests), single-user, and not deployed."

---

## 2. Tech stack and why each choice

| Technology | Role in project | Why chosen |
|---|---|---|
| Python | Whole app | Simple, readable, best AI ecosystem. |
| Streamlit | UI | Fastest way to build a data/AI app in pure Python. |
| LangChain | Model + tool orchestration | Common model interface, structured output, tool binding. |
| `langchain-google-genai` | Gemini integration | Official Google integration for LangChain. |
| LangGraph | Agent graph + memory | Explicit state + checkpointer; easy to reason about. |
| Pydantic | Structured output + validation | Trust AI output only after validation. |
| `InMemorySaver` checkpointer | Short-term memory | Matches "no persistence across restart" exactly. |
| JSON file | Progress storage | No database allowed/needed; transparent and simple. |
| pytest | Tests | Offline, fast, dependency-injectable. |

---

## 3. Architecture in one picture

```text
app.py  (Streamlit shell: sidebar + 5 tabs)
  └─ src/ui/*            UI only (the only place Streamlit is imported)
       ├─ chat ─────────► src/graph.py ──► src/llm.py ──► src/config.py
       │                     │  └──────────► src/tools/calculator.py
       │                     └─────────────► src/language.py
       ├─ calculator_panel ► src/tools/calculator.py
       ├─ quiz_panel ──────► src/tools/quiz.py ──► src/models.py, src/progress.py
       ├─ planner_panel ───► src/tools/planner.py ─► src/models.py, src/progress.py
       └─ progress_panel ──► src/progress.py
```

**Layer rule:** UI → core → config/models. Core never imports Streamlit, so it is unit-testable with plain pytest.

---

## 4. Core concept map (what, where, why)

| Concept | Where | One-line explanation |
|---|---|---|
| LLM chat model | `src/llm.py` | `init_chat_model("google_genai:…")` creates the Gemini model. |
| Messages | `src/graph.py` | `system` = instructions, `human` = user, `ai` = model reply. |
| Prompt | `src/tools/quiz.py`, `planner.py` | System + human messages instruct the model; language is injected here. |
| Structured output | `src/tools/*.py` | `model.with_structured_output(PydanticModel)` returns validated objects. |
| Pydantic validation | `src/models.py` | `Field(...)` + `model_validator` reject bad data. |
| Tool | `src/tools/calculator.py` | `@tool` turns a function into something the LLM can call. |
| Tool calling | `src/graph.py` | `model.bind_tools([calculator_tool])` + `ToolNode`. |
| Agent loop | `src/graph.py` | agent → tool? → tools → agent → answer, bounded by `recursion_limit=12`. |
| LangGraph | `src/graph.py` | `StateGraph` with an `agent` node and a `tools` node. |
| Short-term memory | `src/graph.py` | `InMemorySaver` checkpointer keyed by `thread_id`. |
| `thread_id` | `src/ui/sidebar.py`, `graph.py` | Same id = same conversation; new id = fresh memory. |
| Streaming | `src/graph.py`, `ui/chat.py` | `graph.stream(..., stream_mode="messages")` → `st.write_stream`. |
| Content blocks | `src/graph.py` | Newer Gemini returns `[{type:text,text:...}]`; we extract plain text. |
| Retry/backoff | `src/llm.py` | Transient 503/429/timeout retried exponentially. |
| Timeout | `src/config.py`, `llm.py` | 60 s request timeout so the UI cannot hang. |
| Safe calculator | `src/tools/calculator.py` | AST allowlist; never `eval`/`exec`. |
| Deterministic scoring | `src/tools/quiz.py` | Compare answers to the key; no LLM. |
| Stable IDs | `src/tools/planner.py` | `StudyPlanDraft` from the LLM; app assigns `plan_id`/`task_id`. |
| Atomic JSON write | `src/progress.py` | Temp file + `os.replace`; corrupt file backed up + reset. |
| Session state | `src/ui/sidebar.py`, `chat.py` | `st.session_state` keeps transcript/thread/language across reruns. |
| Resource cache | `src/ui/chat.py` | `@st.cache_resource` keeps one graph + checkpointer per process. |
| Generators | `src/graph.py` | `yield` tokens lazily for streaming. |
| Decorators | `@tool`, `@st.cache_resource`, `@model_validator` | Add behaviour without rewriting the function. |
| Custom exceptions | `src/llm.py`, `tools/*` | Typed, catchable errors (`MissingAPIKeyError`, `CalculatorError`, …). |
| Dependency injection | `model`, `path`, `sleep_func` params | Makes tests offline and fast. |
| Input validation | `src/validation.py` | Trim, reject empty, enforce `MAX_INPUT_CHARS` (2000). |
| Error messaging | `src/llm.py` | `friendly_error_message` hides internals, no key leakage. |
| Plain-language UI | `src/ui/*`, `src/llm.py` | Students see no jargon: no model names, keys, `.env`, or raw IDs. |
| Model fallback | `src/llm.py`, `src/graph.py` | On a transient error, try the next model in `MODEL_FALLBACKS`. |

---

## 5. End-to-end flows

### Mentor (streaming + memory + tool)
1. `st.chat_input` → `validate_user_input` (`src/validation.py`).
2. Append user message to `st.session_state["messages"]`.
3. `_get_mentor_graph()` returns the cached graph (`src/ui/chat.py`).
4. `stream_reply(graph, text, thread_id, language)` (`src/graph.py`).
5. `make_config` passes `thread_id` + `recursion_limit`.
6. `agent_node` sends `[system instruction, ...history]` to Gemini.
7. If Gemini requests the calculator → `ToolNode` runs `calculator_tool` → back to agent.
8. Tokens stream to `st.write_stream`; content blocks are flattened to text.
9. `InMemorySaver` saves state for this `thread_id`.

### Quiz
`topic → generate_quiz (structured Quiz, retry once) → radios → score_quiz (pure) → progress.save_quiz_result (atomic) → Progress tab`.

### Planner
`goal + days → generate_plan (StudyPlanDraft) → _to_study_plan (stable IDs) → checkboxes → progress.mark_task_complete(..., title=task.title) (dedup + atomic)`. The saved title is what the Progress tab shows.

### New conversation
`sidebar button → messages = [] and thread_id = uuid4()` → next answer starts with empty memory (AC-6).

---

## 6. Data model

**Pydantic (in memory):**
- `QuizQuestion(question, options[], correct_index)` — validator ensures index is in range.
- `Quiz(topic, questions[])`.
- `StudyTask(task_id, title, day)`, `StudyPlan(plan_id, goal, tasks[])`.
- `PlannedTaskDraft(title, day)`, `StudyPlanDraft(goal, tasks[])` — what the LLM returns.

**Progress JSON (`data/progress.json`):**
```json
{
  "version": 1,
  "quiz_results": [{"topic": "...", "score": 4, "total": 5, "timestamp": "…Z"}],
  "completed_tasks": [{"plan_id": "...", "task_id": "...", "title": "Read chapter 1", "completed_at": "…Z"}]
}
```
Never stores mentor chat history (AC-13).

---

## 7. Error handling matrix

| Failure | Handling | File |
|---|---|---|
| Missing API key | Friendly startup/status message | `llm.py`, `ui/sidebar.py` |
| 503 / busy | Exponential backoff (5 attempts) | `llm.py` |
| 429 / quota | Retry, then "quota used up — switch model" message | `llm.py` |
| Timeout | 60 s request timeout; friendly message | `config.py`, `llm.py` |
| Agent tool loop | `recursion_limit=12`; "took too many steps" message | `graph.py`, `llm.py` |
| Empty/oversized input | Blocked before any LLM call | `validation.py` |
| Unsafe calculator input | Structured error, never raises into graph | `tools/calculator.py` |
| Invalid structured output | Retry once, then typed error | `tools/quiz.py`, `planner.py` |
| Corrupt JSON | Backup `.corrupt`, start empty | `progress.py` |
| Partial write | Atomic temp + `os.replace` | `progress.py` |

---

## 8. Security checklist

- API key read only from `.env` via `python-dotenv`; `.env` is git-ignored; key never printed/logged.
- Calculator uses an AST **allowlist** — no `eval`, `exec`, names, calls, or imports.
- Input length/emptiness validated before any call.
- Progress writes are confined to a fixed path.
- Prompt injection is a documented low-risk limitation for a single-user tutor; tools are limited to the calculator.

---

## 9. Testing strategy

- **87 tests**, all offline; no Gemini key needed.
- Pure logic (calculator, scoring, models, validation, progress) tested directly.
- LLM paths tested with **fakes** (`FakeModel`, `FakeStructured`, `FlakyRunnable`) + injected `sleep_func` and `tmp_path`.
- Graph memory/language/streaming tested with a fake model and `InMemorySaver`.
- UI tested with a fake `streamlit` module and Streamlit's headless **`AppTest`**.
- Run: `python -m pytest -q` (or `run_tests.bat`).

---

## 10. Design decisions and trade-offs (say these out loud)

| Decision | Why | Trade-off |
|---|---|---|
| `InMemorySaver` checkpointer | Exactly "short-term, lost on restart" | No persistence (intended) |
| Local JSON over DB | Simple, transparent, no dependency | No concurrency/locking |
| Atomic writes | Crash-safe | A little extra code |
| AST allowlist | Prevents code execution | Only arithmetic |
| Pydantic structured output | No fragile text parsing | Depends on provider schema support |
| Draft model for plans | Stable app-owned IDs | One conversion step |
| Custom LangGraph graph | Educational, matches architecture | More code than a prebuilt agent |
| Sync streaming generator | Simple with Streamlit | Not built for high concurrency |
| Manual language selector | Deterministic, testable | No auto-detection |
| Dependency injection | Offline tests, no cost | Slightly more parameters |
| Single profile, no auth | Local single-user scope | Not multi-user |
| Model default `gemini-3.5-flash-lite` | `3.5-flash` free quota is tiny (429) | Smaller model, temperature ignored |
| Plain-language UI copy | Students are not developers | Slightly less debugging info on screen |
| Automatic model fallback | A busy/out-of-quota model shouldn't break the app | Extra hidden calls; uses whichever model is up |
| Store completed-task title | Progress shows readable names, not IDs | Tiny extra data per row |

---

## 11. Anticipated lead/interview questions → answers

**Q: What problem does this solve and who is it for?**
A: A single student studying locally. It combines a tutor, calculator, quiz, planner, and progress in one place, in English or Roman Urdu, without scattered tools.

**Q: Why LangChain?**
A: One interface for the model, mature support for **structured output** and **tool calling**, and easy integration with Gemini.

**Q: Why LangGraph instead of a simple prompt loop?**
A: Memory and tool routing need state. LangGraph gives an explicit graph, a checkpointer for conversation state, and a bounded tool loop.

**Q: How does conversation memory work?**
A: The graph is compiled with an `InMemorySaver` checkpointer. Each call passes `thread_id`; the checkpointer stores/loads messages for that thread. Same thread = continued memory, new thread = fresh.

**Q: Why doesn't memory survive a restart?**
A: `InMemorySaver` lives in process memory; a restart is a new process. That is the required behaviour (short-term memory only).

**Q: How do you stop the agent looping forever?**
A: `recursion_limit=12` in the run config; if exceeded, the UI shows a friendly "please rephrase" message.

**Q: How do you trust the AI's quiz data?**
A: It is requested via `with_structured_output(Quiz)` and validated by Pydantic (`correct_index` must exist, options non-empty). Invalid output is retried once, then reported.

**Q: How is scoring done?**
A: Pure Python — compare each chosen index to the answer key. No LLM, so it is deterministic and testable.

**Q: Why a safe AST calculator instead of `eval`?**
A: `eval` executes arbitrary Python. Parsing with `ast` and allowing only numbers/operators prevents code execution; we also guard divide-by-zero and huge exponents.

**Q: Why is the calculator also a tool?**
A: The mentor should not do arithmetic in its head; it calls the same deterministic function, so answers are exact and consistent with the panel.

**Q: How do you handle API errors and rate limits?**
A: `invoke_with_retry` retries transient errors (503/429/timeout) with exponential backoff; a 60 s timeout prevents hangs; missing key and quota get specific friendly messages.

**Q: How is the API key protected?**
A: Only read from `.env` (git-ignored), never printed or committed. Tests never use the key.

**Q: How do you test without a Gemini key?**
A: Dependency injection. LLM functions accept a `model`; tests pass fakes. Storage accepts a `path`; tests pass `tmp_path`. Retry accepts a `sleep_func`.

**Q: How does streaming work?**
A: `graph.stream(..., stream_mode="messages")` yields chunks; we keep only agent-node text, flatten content blocks, and feed the generator to `st.write_stream`.

**Q: How is the language enforced?**
A: A manual sidebar selector stores the choice; `language.instruction_for()` turns it into a system instruction injected into every mentor/quiz/planner prompt.

**Q: Why JSON and not a database?**
A: Single user, tiny data, and the spec forbade a DB. Atomic writes + a version field keep it safe; migration is possible later.

**Q: How is progress kept safe?**
A: Writes go to a temp file then `os.replace` (atomic). A corrupt file is backed up as `.corrupt` and replaced with an empty structure. Task completion is deduplicated.

**Q: Why does the planner use a draft model?**
A: The LLM should not invent IDs. It returns titles/days; the app creates stable `plan_id`/`task_id` so completion can be recorded reliably.

**Q: Why does the web UI avoid technical terms?**
A: Students are not developers. The screen uses plain language ("Math problem", "AI assistant: ready", "The AI has reached its daily limit"). Technical detail lives only in the README and code, not in front of the user.

**Q: What happens if the model is down or out of quota?**
A: The app automatically falls back: the chat node tries the next model in `MODEL_FALLBACKS`, and quiz/planner use `invoke_with_fallback`. Only if every model fails does the user see the friendly "busy" message.

**Q: What are the biggest limitations?**
A: Single-user local only; short-term memory; no auth; quiz length fixed at 5; chat streaming doesn't retry mid-stream; free-tier quota can be exhausted.

**Q: How would you scale this?**
A: Persistent checkpointer (SQLite/Postgres) for memory; a real DB for progress; auth; async + a FastAPI backend; per-user quotas. All outside current scope.

---

## 12. File-by-file cheat sheet

| File | Responsibility |
|---|---|
| `app.py` | Page config, sidebar, 5 tabs, panel wiring. |
| `src/config.py` | Model id, paths, retry, timeout, languages, input limit. |
| `src/llm.py` | Key handling, model creation, retry, friendly errors. |
| `src/language.py` | Language → system instruction (no detection). |
| `src/validation.py` | Empty/oversized input checks. |
| `src/models.py` | Pydantic quiz/plan/draft models + validators. |
| `src/progress.py` | Atomic JSON load/save, quiz results, task completion. |
| `src/graph.py` | LangGraph agent, tools, checkpointer, streaming, text extraction. |
| `src/tools/calculator.py` | Safe AST evaluator + `@tool`. |
| `src/tools/quiz.py` | Structured quiz generation + deterministic scoring. |
| `src/tools/planner.py` | Structured plan generation + stable IDs. |
| `src/ui/sidebar.py` | Session defaults, language selector, new conversation, AI status. |
| `src/ui/chat.py` | Cached graph, chat input, streamed answer. |
| `src/ui/*_panel.py` | Calculator, Quiz, Planner, Progress panels. |
| `tests/*` | 86 offline tests. |

---

## 13. 5-minute demo script

1. `run_app.bat` → open http://localhost:8501.
2. Sidebar: switch **English → Roman Urdu**; show the reply language changes.
3. Mentor: ask a question, watch it stream; ask a follow-up (memory).
4. Ask an arithmetic question → show it uses the calculator tool.
5. Calculator tab: `(12+8)*3/4` → 15; try `import os` → rejected safely.
6. Quiz tab: generate, answer, submit → score; open **Progress** → it's saved.
7. Planner tab: create a plan, tick a task → Progress updates.
8. **New conversation** → previously discussed context is gone.
9. `run_tests.bat` → **87 passed**.

---

## 14. Honest limitations (say them before they ask)

- Local, single user; no login, no multi-profile.
- Memory and JSON are local; memory dies on restart; JSON isn't multi-writer safe.
- Quiz length fixed at 5; no timer or adaptive difficulty.
- Chat streaming doesn't auto-retry mid-stream.
- Free-tier Gemini quota can be exhausted (`429`); switch `GEMINI_MODEL_ID` or wait.
- `gemini-3.5-flash-lite` ignores the temperature setting.
- The UI hides technical details on purpose; setup guidance lives in `README.md`, not on screen.

> Use `docs/LEARNING_GUIDE.md` for the deep, teach-yourself version of every concept above.