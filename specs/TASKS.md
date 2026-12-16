# TASKS: Student Mentor AI

**Status:** Complete — all milestones implemented (live-Gemini checks pending an API key)
**Date:** 2026-12-15
**Derived from:** `specs/SPEC.md`, `specs/PLAN.md`, `specs/ARCHITECTURE.md` (all approved)
**Scope:** Implementation tasks only. No application code in this document.

- **Semantic guardrail implementation (2026-12-16):** Added structured Gemini reviews for Mentor, Quiz, and Planner inputs and outputs; fail-closed handling for BLOCK/REVIEW and reviewer errors; delayed preview display; strengthened Quiz schema and Planner day bounds. Offline suite: **114 passed**. Multi-user thread ownership/authentication and live Gemini validation remain deployment gaps.

**Legend**
- `⚙️ Offline` — implementable and testable without network or an API key.
- `🔌 Gemini` — requires a live Gemini API connection to verify end-to-end.
- `⏳ Depends-on-M9` — persistence step; see the ordering note.

---

## Ordering note (read first)

The milestones are numbered as requested. **One task, `T9.1` (progress store), is a prerequisite for `T7.5` and `T8.4`**, because quiz results and completed plan tasks are saved to JSON. Do **not** need to defer it: implement `T9.1` right after Milestone 1 (or at the latest before `T7.5`). The rest of Milestone 9 (`T9.2` panel) comes after Milestone 8 as listed.

**Recommended execution order:**
`M1 → M2 → M3 → M4 → M5 → M6 → T9.1 → M7 → M8 → T9.2 → M10`

Everything follows the approved architecture. No new features are introduced.

## Implementation progress

| Milestone | Tasks | Status |
|---|---|---|
| M1 — Project setup and configuration | T1.1–T1.5 | ✅ Complete |
| M2 — Streamlit interface | T2.1–T2.4 | ✅ Complete |
| M3 — Gemini integration and AI Mentor | T3.1–T3.4 | ✅ Complete |
| M4 — English and Roman Urdu support | T4.1–T4.2 | ✅ Complete |
| M5 — LangGraph conversation memory | T5.1–T5.2 | ✅ Complete |
| M6 — Calculator panel and agent tool | T6.1–T6.4 | ✅ Complete |
| M7 — Quiz generation and scoring | T7.1–T7.5 | ✅ Complete |
| M8 — Study planner | T8.1–T8.4 | ✅ Complete |
| M9 — JSON progress tracking | T9.1–T9.2 | ✅ Complete |
| M10 — Error handling and final testing | T10.1–T10.6 | ✅ Complete |

Milestone notes:
- **M1:** `streamlit==1.68.0` and `pytest==9.2.0` installed from `requirements.txt`; offline suite green.
- **M2:** page shell, sidebar (manual language selector + New conversation), five tab panels; headless `AppTest` smoke test passes.
- **M3–M5:** Gemini client with 503 backoff; streamed chat UI; manual language injection; LangGraph agent with `InMemorySaver`; New conversation resets the thread id.
- **M6–M9:** safe AST calculator (panel + LangChain tool); quiz generation (Pydantic) and deterministic scoring; study planner; atomic JSON progress.
- **M10:** shared input validation, friendly error messages, secret-hygiene check, full offline suite green.
- **Live verification:** ACs that require real Gemini replies (AC-2/3/4/9/10/12 live output) were **not** exercised in this session — no API call was made. Offline and mocked tests cover the logic; see the final handover report.
- **Post-handover fix (2026-12-15):** D-1 resolved. Live calls confirmed `gemini-3.5-flash` exhausts its free-tier quota (429), while `gemini-3.5-flash-lite` works; the default model was switched to it. Also fixed content-block text extraction in `stream_reply`/`reply` for newer Gemini responses. Suite: 83 passed; live streaming verified ("Hello there." in 2 chunks).
- **Post-handover fixes (2026-12-16):** Added prompt extraction and common override checks shared across Mentor, Quiz, and Planner; added untrusted-input instructions to model prompts. Mentor model invocation streams chunks into LangGraph, with an invoke fallback for injected models that do not expose streaming. `git diff --check` passed; automated tests were not run for these changes.
- **Streaming and UX update (2026-12-16):** Quiz and Planner parse streamed JSON snapshots into progressive previews and validate final objects with Pydantic. API quota, rate-limit, invalid-key, account/billing, model, and safety failures have user-facing messages; Quiz/Planner errors preserve those messages. Full offline suite: **97 passed**. Live Gemini/UI streaming was not exercised in this run.
- **Guardrail update (2026-12-16):** Expanded normalized injection detection to common role overrides, homoglyphs, leetspeak, and Roman Urdu. Added output screening for Mentor streams/memory and Quiz/Planner previews/results. Full offline suite: **108 passed**.
- **Live transcript guardrail fix (2026-12-16):** Added coverage for “system rules” requests, replaced model-generated tool inventories with a fixed list of visible study features, and sanitized matching leaked content from existing chat and graph histories. Full offline suite: **111 passed**.
- **Additional guardrail review (2026-12-16):** Added more direct/indirect prompt-extraction and override variants, extended output disclosure checks, and prevented tool-inventory requests in Quiz/Planner inputs from reaching their models. Full offline suite: **113 passed**.
- **Mentor guardrail coverage (2026-12-16):** Added direct graph and streamed-output regression cases for system-rule questions, instruction requests, overrides, and invented behind-the-scenes tool lists. Full offline suite: **120 passed**.
- **Mentor injection follow-up (2026-12-16):** Added override phrases targeting safety rules and safeguards, system-override formatting, and multi-heading behavior-rule disclosures. Full offline suite: **123 passed**.

---

# Milestone 1 — Project setup and configuration

### T1.1 — Create dependency manifest
- **Objective:** Pin dependencies so the environment is reproducible.
- **Files:** create `requirements.txt`.
- **Dependencies:** none.
- **Steps:**
  1. Pin: `streamlit`, `pytest`, `langchain`, `langchain-google-genai`, `langgraph`, `langgraph-checkpoint`, `pydantic`, `python-dotenv`.
  2. Use the versions verified in `.venv` where present (e.g. `langchain==1.6.0`, `langchain-google-genai==4.6.0`, `langgraph==1.3.3`, `pydantic==2.14.4`).
  3. Do **not** install anything during this task.
- **Expected output:** `requirements.txt` with pinned versions.
- **Test cases:** Parse the file; every line is `name==version`.
- **Definition of Done:** File exists, pins match SPEC §4, no secrets.

### T1.2 — Create config module
- **Objective:** Single source for model name, paths, retry, languages.
- **Files:** create `src/__init__.py`, `src/config.py`.
- **Dependencies:** T1.3 (package exists) — or create file first, import after.
- **Steps:**
  1. Define `MODEL_ID` with a placeholder `# [OPEN] D-1` comment.
  2. Define `DATA_DIR`, `PROGRESS_FILE` paths.
  3. Define `RETRY_MAX_ATTEMPTS`, backoff base.
  4. Define `SUPPORTED_LANGUAGES = ["English", "Roman Urdu"]` and `DEFAULT_LANGUAGE = "English"`.
  5. Define `MAX_INPUT_CHARS`.
- **Expected output:** `config.py` importable with named constants.
- **Test cases:** `test_config.py` — constants exist; `DEFAULT_LANGUAGE in SUPPORTED_LANGUAGES`.
- **Definition of Done:** No model name or path hardcoded elsewhere; imports cleanly.

### T1.3 — Create package skeleton
- **Objective:** Lay out folders exactly as ARCHITECTURE §3.
- **Files:** create `src/tools/__init__.py`, `src/ui/__init__.py`, `tests/` (empty), `data/.gitkeep`.
- **Dependencies:** none.
- **Steps:**
  1. Create the `src/tools`, `src/ui`, `tests`, `data` directories.
  2. Add empty `__init__.py` files.
- **Expected output:** Directory tree matches ARCHITECTURE §3.
- **Test cases:** `python -c "import src"` exits 0.
- **Definition of Done:** Import succeeds; existing `main.py`, `main2.py`, `std-men-agt-.py` untouched.

### T1.4 — Configure pytest and smoke test
- **Objective:** Prove the test harness runs.
- **Files:** create `pytest.ini` (or `pyproject.toml`), `tests/test_smoke.py`.
- **Dependencies:** T1.3.
- **Steps:**
  1. Add minimal pytest config (`testpaths = tests`).
  2. Add `test_smoke.py` with one `assert True`-style test.
- **Expected output:** `pytest -q` runs and passes 1 test.
- **Test cases:** the smoke test itself.
- **Definition of Done:** `pytest -q` exit 0.

### T1.5 — Protect local data and document the key name
- **Objective:** Ensure progress file is untracked; document the env var without exposing it.
- **Files:** modify `.gitignore`; create `.env.example`.
- **Dependencies:** T1.2.
- **Steps:**
  1. Add `data/progress.json` to `.gitignore` (ARCHITECTURE D-7).
  2. Create `.env.example` containing only `GOOGLE_API_KEY=` (empty value).
  3. Do **not** read, print, or modify `.env`.
- **Expected output:** `.gitignore` includes the progress file; `.env.example` exists with no real key.
- **Test cases:** manual check that `.env` content is unchanged and untracked.
- **Definition of Done:** No secret in any tracked file.

---

# Milestone 2 — Streamlit interface

### T2.1 — Streamlit app shell
- **Objective:** Launchable app with sidebar and empty main area.
- **Files:** create `app.py`, `src/ui/sidebar.py`.
- **Dependencies:** T1.2, T1.3.
- **Steps:**
  1. Set page config (title "Student Mentor AI").
  2. Render sidebar skeleton.
  3. Initialize `st.session_state` keys (`language`, `thread_id`) with defaults from config.
- **Expected output:** `streamlit run app.py` renders the shell.
- **Test cases:** manual launch; session keys present.
- **Definition of Done:** App starts without error; no AI calls yet.

### T2.2 — Tab layout and empty panels
- **Objective:** Five-tab layout wired to panel modules.
- **Files:** create `src/ui/chat.py`, `src/ui/calculator_panel.py`, `src/ui/quiz_panel.py`, `src/ui/planner_panel.py`, `src/ui/progress_panel.py` (each a placeholder render function); modify `app.py`.
- **Dependencies:** T2.1.
- **Steps:**
  1. Create `st.tabs([...])` for Mentor, Calculator, Quiz, Planner, Progress.
  2. Each panel exports a `render()` placeholder (e.g. `st.info("Coming soon")`).
- **Expected output:** Five tabs render placeholders.
- **Test cases:** manual launch; each tab shows its placeholder.
- **Definition of Done:** Tabs switch without error.

### T2.3 — Sidebar language selector (UI only)
- **Objective:** Add the manual language control and persist selection.
- **Files:** modify `src/ui/sidebar.py`.
- **Dependencies:** T2.1, T1.2.
- **Steps:**
  1. Add `st.selectbox` over `SUPPORTED_LANGUAGES`, default `DEFAULT_LANGUAGE`.
  2. Store choice in `st.session_state["language"]`.
  3. Do **not** add detection logic.
- **Expected output:** Selector shows English / Roman Urdu; choice persists across reruns.
- **Test cases:** manual change; confirm session value updates.
- **Definition of Done:** No auto-detection code present.

### T2.4 — "New conversation" button skeleton
- **Objective:** Provide the control that will later reset memory.
- **Files:** modify `src/ui/sidebar.py`.
- **Dependencies:** T2.1.
- **Steps:**
  1. Add a `st.button("New conversation")`.
  2. On click, set a placeholder hook (actual new `thread_id` in T5.2).
- **Expected output:** Button renders; click is a no-op placeholder.
- **Test cases:** manual click does not error.
- **Definition of Done:** Button exists and is wired to a stub.

---

# Milestone 3 — Gemini integration and AI Mentor

### T3.1 — LLM client with retry 🔌 Gemini
- **Objective:** Centralized Gemini model with 503 backoff.
- **Files:** create `src/llm.py`; create `tests/test_llm_retry.py`.
- **Dependencies:** T1.2.
- **Steps:**
  1. Load key with `python-dotenv`; raise a clear startup error if missing (no key echo).
  2. `init_chat_model(f"google_genai:{config.MODEL_ID}", api_key=..., temperature=0.3)`.
  3. Wrap invocation in exponential-backoff retry for `503`/`UNAVAILABLE` (pattern from `main.py`).
  4. Do not retry non-retryable errors.
- **Expected output:** `get_model()` and a retrying invoke helper.
- **Test cases:** `test_llm_retry.py` — fake model raising 503 twice then succeeding; assert success; assert non-503 raises once.
- **Definition of Done:** Retry test passes offline; no key in logs.

### T3.2 — Basic mentor graph (no memory yet) 🔌 Gemini
- **Objective:** Single-node LangGraph that answers a question.
- **Files:** create `src/graph.py`; create `tests/test_graph_threads.py` (seed).
- **Dependencies:** T3.1.
- **Steps:**
  1. Build a `StateGraph` with a message-list state and one mentor node calling the model.
  2. Compile without a checkpointer for now.
  3. Expose `answer_stream(messages)` returning token stream.
- **Expected output:** A graph that returns a mentor answer.
- **Test cases:** fake-model test asserting the node returns text.
- **Definition of Done:** Works with a fake model offline; live run answers.

### T3.3 — Streamed chat UI 🔌 Gemini
- **Objective:** Render mentor answers incrementally.
- **Files:** modify `src/ui/chat.py`; modify `app.py`.
- **Dependencies:** T3.2, T2.2.
- **Steps:**
  1. Chat input + transcript display.
  2. Send input through `graph.answer_stream`, render via Streamlit's streaming write.
  3. Append turn to the transcript.
- **Expected output:** Progressive answer text in the Mentor tab.
- **Test cases:** manual live run (AC-2).
- **Definition of Done:** Tokens appear incrementally; empty input handled in T10.1.

### T3.4 — Basic empty-input guard
- **Objective:** Prevent blank messages reaching the model.
- **Files:** modify `src/ui/chat.py`.
- **Dependencies:** T3.3.
- **Steps:**
  1. Trim input; if empty, show a hint and skip the model call.
- **Expected output:** Blank submit shows a message, no API call.
- **Test cases:** manual check (AC-15 partial).
- **Definition of Done:** No call on empty input.

---

# Milestone 4 — English and Roman Urdu support

### T4.1 — Language instruction helper ⚙️ Offline
- **Objective:** Map selected language to a system instruction.
- **Files:** create `src/language.py`; create `tests/test_language.py`.
- **Dependencies:** T1.2.
- **Steps:**
  1. `instruction_for(language)` returns the English or Roman Urdu system instruction.
  2. Unknown language → English instruction + note.
  3. No detection logic.
- **Expected output:** Two instruction strings + mapping.
- **Test cases:** `test_language.py` — both languages return non-empty distinct strings; unknown maps to English.
- **Definition of Done:** Tests pass offline; no detection.

### T4.2 — Thread language into mentor prompts 🔌 Gemini
- **Objective:** Mentor replies in the selected language.
- **Files:** modify `src/graph.py`, `src/ui/chat.py`.
- **Dependencies:** T4.1, T3.3.
- **Steps:**
  1. Pass `st.session_state["language"]` into the graph call.
  2. Prepend `instruction_for(language)` to the system prompt.
  3. Confirm change applies on the next message without restart.
- **Expected output:** English vs Roman Urdu replies per selector.
- **Test cases:** manual live run (AC-2, AC-3, AC-4); unit test that the prompt includes the instruction.
- **Definition of Done:** Language follows the selector.

> Quiz and planner prompts apply `language.py` in T7.2 and T8.2.

---

# Milestone 5 — LangGraph conversation memory

### T5.1 — Add checkpointer and thread_id config ⚙️ Offline (live optional)
- **Objective:** Short-term memory scoped to a thread.
- **Files:** modify `src/graph.py`; modify `tests/test_graph_threads.py`.
- **Dependencies:** T3.2.
- **Steps:**
  1. Compile the graph with `InMemorySaver` (`langgraph.checkpoint.memory`).
  2. Every invocation passes `{"configurable": {"thread_id": ...}}`.
  3. Cache the compiled graph + saver with `st.cache_resource` so it survives reruns but not process restart.
- **Expected output:** State accumulates per `thread_id`.
- **Test cases:** `test_graph_threads.py` — two calls same thread see history; different thread does not.
- **Definition of Done:** Thread isolation proven with a fake model.

### T5.2 — New conversation lifecycle ⚙️ Offline
- **Objective:** New conversation ⇒ new thread ID; restart ⇒ no memory.
- **Files:** modify `src/ui/sidebar.py`, `src/ui/chat.py`, `app.py`.
- **Dependencies:** T5.1, T2.4.
- **Steps:**
  1. On launch, set `thread_id = uuid4()` in `st.session_state`.
  2. "New conversation" sets a fresh `uuid4()` and clears the transcript.
  3. Optionally `delete_thread(old_id)`.
- **Expected output:** New conversation starts with no prior messages.
- **Test cases:** manual check (AC-5, AC-6); restart the app and confirm memory is empty.
- **Definition of Done:** No cross-conversation leakage; no persistence across restart.

---

# Milestone 6 — Calculator panel and agent tool

### T6.1 — Safe AST evaluator ⚙️ Offline
- **Objective:** Deterministic arithmetic with no `eval()`.
- **Files:** create `src/tools/calculator.py`; create `tests/test_calculator.py`.
- **Dependencies:** T1.3.
- **Steps:**
  1. `ast.parse(expr, mode="eval")`.
  2. Allow only numeric constants, `+ - * / // % **`, unary `+/-`, parentheses.
  3. Reject names, calls, attributes, imports; guard divide/modulo by zero and absurd exponents.
  4. Return a structured result or error string; never raise into callers.
- **Expected output:** `safe_evaluate(expr)`.
- **Test cases:** `(12+8)*3/4`, `2**10`, `17 % 5` correct; `12/0`, `abc+`, `import os`, `__import__('os')` rejected (AC-7, AC-8).
- **Definition of Done:** All cases pass offline; no `eval`/`exec` in the module.

### T6.2 — Standalone calculator panel ⚙️ Offline
- **Objective:** Use the evaluator directly from the UI.
- **Files:** modify `src/ui/calculator_panel.py`.
- **Dependencies:** T6.1, T2.2.
- **Steps:**
  1. Text input + "Calculate" button.
  2. Show result or friendly error from `safe_evaluate`.
- **Expected output:** Working calculator panel, no LLM.
- **Test cases:** manual check of the same AC-7/AC-8 expressions.
- **Definition of Done:** Correct results and clear errors.

### T6.3 — Calculator as LangChain tool 🔌 Gemini
- **Objective:** Let the mentor call the calculator.
- **Files:** modify `src/tools/calculator.py`, `src/graph.py`, `tests/test_graph_threads.py`.
- **Dependencies:** T6.1, T5.1.
- **Steps:**
  1. Wrap `safe_evaluate` with LangChain `@tool`.
  2. `model.bind_tools([calculator_tool])` in the mentor node.
  3. Execute tool calls inside the graph and feed results back.
- **Expected output:** Mentor can invoke the tool.
- **Test cases:** mocked-LLM test asserting the tool is called; manual arithmetic question (AC-9).
- **Definition of Done:** Tool invoked and answer correct; tool errors returned as text.

### T6.4 — Bound tool-call loop ⚙️ Offline (mocked)
- **Objective:** Prevent infinite tool loops.
- **Files:** modify `src/graph.py`.
- **Dependencies:** T6.3.
- **Steps:**
  1. Cap the number of tool-call rounds per turn.
  2. On cap, return the best available answer.
- **Expected output:** Graph terminates on repeated tool calls.
- **Test cases:** fake model that always requests a tool; assert termination.
- **Definition of Done:** No infinite loop.

---

# Milestone 7 — Quiz generation and scoring

### T7.1 — Pydantic quiz models ⚙️ Offline
- **Objective:** Validate quiz structure.
- **Files:** create `src/models.py` (quiz portion); create `tests/test_quiz_models.py`.
- **Dependencies:** T1.3.
- **Steps:**
  1. `QuizQuestion` (text, options, correct index).
  2. `Quiz` (topic, list of questions); validate index in range.
- **Expected output:** Importable models.
- **Test cases:** good payload passes; bad index / empty options raises `ValidationError`.
- **Definition of Done:** Validation tests pass offline.

### T7.2 — Quiz generation via structured output 🔌 Gemini
- **Objective:** Generate a valid quiz with Gemini.
- **Files:** create `src/tools/quiz.py`.
- **Dependencies:** T3.1, T4.1, T7.1.
- **Steps:**
  1. `model.with_structured_output(Quiz)`.
  2. Prompt with topic + language instruction.
  3. Retry once on validation failure, then return a friendly error.
- **Expected output:** `generate_quiz(topic, language) -> Quiz | error`.
- **Test cases:** mocked-Gemini test returning canned structured payload; malformed → retry → error.
- **Definition of Done:** Mocked test passes offline; live run returns a quiz.

### T7.3 — Deterministic scoring ⚙️ Offline
- **Objective:** Score answers without the LLM.
- **Files:** modify `src/tools/quiz.py`; create `tests/test_scoring.py`.
- **Dependencies:** T7.1.
- **Steps:**
  1. `score(quiz, answers) -> (score, total)`.
  2. Compare submitted indices to the answer key.
- **Expected output:** Integer score and total.
- **Test cases:** all-correct, all-wrong, partial (AC-10).
- **Definition of Done:** Tests pass offline.

### T7.4 — Quiz panel UI 🔌 Gemini
- **Objective:** Generate, answer, and score in the UI.
- **Files:** modify `src/ui/quiz_panel.py`.
- **Dependencies:** T7.2, T7.3, T2.2.
- **Steps:**
  1. Topic input + generate button.
  2. Render questions/options without revealing the key.
  3. Submit → `score(...)` → show result.
- **Expected output:** End-to-end quiz in the Quiz tab.
- **Test cases:** manual live run (AC-10).
- **Definition of Done:** Score shown correctly; answer key not exposed pre-submit.

### T7.5 — Persist quiz result ⏳ Depends-on-M9
- **Objective:** Save score to JSON.
- **Files:** modify `src/tools/quiz.py` or `src/ui/quiz_panel.py`; modify `tests/test_progress_store.py`.
- **Dependencies:** T7.3, **T9.1**.
- **Steps:**
  1. On submit, call `progress.save_quiz_result(topic, score, total)`.
  2. Handle storage errors without crashing.
- **Expected output:** Result written to `data/progress.json`.
- **Test cases:** offline test with temp dir; read-back (AC-11).
- **Definition of Done:** Record persists and reloads; no mentor history saved.

---

# Milestone 8 — Study planner

### T8.1 — Pydantic plan models ⚙️ Offline
- **Objective:** Validate plan structure.
- **Files:** modify `src/models.py` (plan portion); create `tests/test_plan_models.py`.
- **Dependencies:** T7.1 (pattern).
- **Steps:**
  1. `StudyTask` (id, title, day).
  2. `StudyPlan` (plan_id, tasks).
- **Expected output:** Importable models with stable IDs.
- **Test cases:** valid passes; empty tasks rejected.
- **Definition of Done:** Tests pass offline.

### T8.2 — Study plan generation 🔌 Gemini
- **Objective:** Generate a structured plan.
- **Files:** create `src/tools/planner.py`.
- **Dependencies:** T3.1, T4.1, T8.1.
- **Steps:**
  1. `model.with_structured_output(StudyPlan)`.
  2. Prompt with goal + available time + language.
  3. Retry once on validation failure.
- **Expected output:** `generate_plan(goal, time, language) -> StudyPlan | error`.
- **Test cases:** mocked-Gemini canned payload; malformed → retry → error.
- **Definition of Done:** Mocked test passes; live run returns a non-empty plan.

### T8.3 — Planner panel UI 🔌 Gemini
- **Objective:** Request and display a plan.
- **Files:** modify `src/ui/planner_panel.py`.
- **Dependencies:** T8.2, T2.2.
- **Steps:**
  1. Goal + time inputs + generate button.
  2. Render tasks by day with checkboxes.
- **Expected output:** Plan rendered in the Planner tab.
- **Test cases:** manual live run (AC-12 partial).
- **Definition of Done:** Plan displays; checkboxes render.

### T8.4 — Persist completed tasks ⏳ Depends-on-M9
- **Objective:** Save task completion.
- **Files:** modify `src/ui/planner_panel.py`, `tests/test_progress_store.py`.
- **Dependencies:** T8.3, **T9.1**.
- **Steps:**
  1. On checkbox change, call `progress.mark_task_complete(plan_id, task_id)`.
  2. Dedup by ID so reloads don't double-write.
- **Expected output:** Completed tasks written to JSON.
- **Test cases:** offline test with temp dir; reload shows completion (AC-12, AC-13).
- **Definition of Done:** Completion persists; only completion state is stored.

---

# Milestone 9 — JSON progress tracking

### T9.1 — Progress store core ⚙️ Offline  *(implement early — prerequisite for T7.5, T8.4)*
- **Objective:** Safe local JSON persistence.
- **Files:** create `src/progress.py`; create `tests/test_progress_store.py`.
- **Dependencies:** T1.2.
- **Steps:**
  1. Read: missing file → empty structure; corrupt → back up + empty + warn.
  2. Write atomically (temp file + `os.replace`).
  3. API: `save_quiz_result`, `mark_task_complete`, `load`.
  4. Schema per ARCHITECTURE §11; include `version`.
  5. Store only quiz scores + completed tasks.
- **Expected output:** Pure module with injectable path.
- **Test cases:** create/read, corrupt recovery, atomic overwrite, dedup, no mentor history (AC-11, AC-13).
- **Definition of Done:** Offline tests pass using a temp directory.

### T9.2 — Progress panel UI ⚙️ Offline
- **Objective:** Display stored activity.
- **Files:** modify `src/ui/progress_panel.py`.
- **Dependencies:** T9.1, T2.2.
- **Steps:**
  1. Load progress and render quiz scores + completed tasks.
  2. Show an empty-state message when there is nothing yet.
- **Expected output:** Progress tab lists scores and completed tasks.
- **Test cases:** manual check with seeded data (AC-13).
- **Definition of Done:** Shows only quiz/plan data, never mentor history.

---

# Milestone 10 — Error handling and final testing

### T10.1 — Shared input validation ⚙️ Offline
- **Objective:** Validate empty/oversized input centrally.
- **Files:** create helper in `src/ui/` or `src/validation.py`; modify panels.
- **Dependencies:** T1.2, T3.4.
- **Steps:**
  1. Strip; reject empty; cap at `MAX_INPUT_CHARS`.
  2. Use in chat, calculator, quiz, planner.
- **Expected output:** Consistent validation messages.
- **Test cases:** offline unit tests for empty/oversized/valid.
- **Definition of Done:** No oversized input reaches the model (AC-15).

### T10.2 — Friendly error UX ⚙️ Offline (mocked)
- **Objective:** Surface provider, validation, and storage errors clearly.
- **Files:** modify `src/llm.py`, panels.
- **Dependencies:** T3.1, T9.1, T7.2, T8.2, T10.1.
- **Steps:**
  1. Provider failure after retries → friendly message.
  2. Validation/storage errors → inline messages, app stays up.
  3. Never log the API key.
- **Expected output:** No unhandled exceptions in normal failure paths.
- **Test cases:** mocked 503-exhaustion test; corrupt-file test (AC-14).
- **Definition of Done:** Failure paths show messages; app remains usable.

### T10.3 — Secret hygiene verification ⚙️ Offline
- **Objective:** Confirm no key leakage.
- **Files:** none (verification); optionally `tests/test_no_secrets.py`.
- **Dependencies:** T1.5.
- **Steps:**
  1. Confirm `.env` is git-ignored and untracked.
  2. Grep source/logs for the key value without printing it.
- **Expected output:** Clean report.
- **Test cases:** automated check that no tracked file contains `GOOGLE_API_KEY=` followed by a value.
- **Definition of Done:** AC-17 satisfied.

### T10.4 — Full offline suite green ⚙️ Offline
- **Objective:** All offline tests pass.
- **Files:** none (run suite).
- **Dependencies:** all offline tasks.
- **Steps:**
  1. Run `pytest -q` with no network/API key.
  2. Fix any failures.
- **Expected output:** Green suite.
- **Test cases:** the suite itself (AC-16 partial).
- **Definition of Done:** `pytest -q` exit 0 offline.

### T10.5 — Mocked-Gemini integration suite ⚙️ Offline (mocked)
- **Objective:** Verify LLM-dependent paths with fakes.
- **Files:** `tests/test_llm_retry.py`, `tests/test_graph_threads.py`, quiz/planner mocked tests.
- **Dependencies:** T3.1, T5.1, T6.3, T7.2, T8.2.
- **Steps:**
  1. Ensure every LLM path is exercised with a fake model.
- **Expected output:** Mocked integration tests pass without a key.
- **Test cases:** retry, thread isolation, quiz generation→scoring, planner generation, tool invocation (AC-16).
- **Definition of Done:** All mocked tests green offline.

### T10.6 — Acceptance-criteria sweep 🔌 Gemini
- **Objective:** Verify AC-1 … AC-17.
- **Files:** none (checklist); update `SPEC.md` status only with approval.
- **Dependencies:** T10.1–T10.5.
- **Steps:**
  1. Walk SPEC §10; record pass/fail.
  2. Run live checks: streaming, both languages, memory, persistence across restart, calculator paths, quiz, planner.
  3. Confirm open decisions D-1…D-3 are resolved or accepted.
- **Expected output:** Acceptance report.
- **Test cases:** manual, per AC list.
- **Definition of Done:** Every AC passes or is explicitly deferred with approval.

---

## API-connection summary

| Needs live Gemini | Offline / mocked only |
|---|---|
| T3.1, T3.2, T3.3, T4.2, T6.3, T7.2, T7.4, T8.2, T8.3, T10.6 | T1.x, T2.x, T4.1, T5.1, T5.2, T6.1, T6.2, T6.4, T7.1, T7.3, T7.5, T8.1, T8.4, T9.x, T10.1–T10.5 |

---

**Next step:** human approves this task list. Application code begins only after approval, implementing tasks in the recommended order.
