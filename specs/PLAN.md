# PLAN: Student Mentor AI

**Status:** Revised — awaiting human approval
**Date:** 2026-12-15
**Source of truth:** `specs/SPEC.md`
**Scope:** Implementation plan only. No application code here.

How to read this file: phases are sequential unless noted; tasks are ordered by dependency. Each task lists **Acceptance**, **Verify**, and **Files**. This plan does **not** create `ARCHITECTURE.md` or `TASKS.md` yet.

> **Revision note (2026-12-15):** Removed multi-profile tasks and automatic
> language-detection tasks. Added a **manual language selector** and **two
> calculator interfaces** (standalone panel + LangChain agent tool).

---

## 0. Guiding Principles

- **Thin vertical slices.** Build the smallest end-to-end path (UI → mentor → streamed answer) first, then add tools one at a time.
- **Pure core, thin UI.** Calculator, quiz scoring, and progress I/O are plain functions with no Streamlit/Gemini dependency, so they are unit-testable **offline**.
- **One config surface.** Model name, data path, and provider settings live in one config module.
- **Beginner-friendly.** Prefer plain functions and small modules over clever abstractions.
- **No new technologies** beyond the SPEC stack.

## 1. Development Phases

### Phase A — Foundation
Set up the project skeleton, config, and dependency manifest so later phases have a stable base.

- **A1 — Dependency manifest.** Create `requirements.txt` pinning installed versions (streamlit, pytest, langchain, langchain-google-genai, langgraph, langgraph-checkpoint, pydantic, python-dotenv).
  - *Acceptance:* `pip install -r requirements.txt` in a clean venv succeeds.
  - *Verify:* Resolve check against the existing `.venv`.
  - *Files:* `requirements.txt`
- **A2 — Config module.** Central constants: model name, data path, retry settings, **supported languages and default language**.
  - *Acceptance:* No file hard-codes the model name or paths elsewhere.
  - *Verify:* Grep shows a single definition.
  - *Files:* `src/config.py` (path provisional; finalized in `ARCHITECTURE.md`)
- **A3 — Project skeleton.** Empty module files and `data/` directory per the proposed structure.
  - *Acceptance:* `python -c "import src"` imports without error (empty modules OK).
  - *Verify:* Import command exits 0.
  - *Files:* `src/` tree, `data/.gitkeep`, `tests/`
- **A4 — Test harness.** `pytest` configured; one trivial passing test to prove the harness runs.
  - *Acceptance:* `pytest` collects and passes the smoke test.
  - *Verify:* `pytest -q` exit 0.
  - *Files:* `pytest.ini` or `pyproject.toml`, `tests/test_smoke.py`

### Phase B — Mentor Core (FR-1, FR-5, FR-7)
The first **vertical slice**: a question goes in, a streamed answer comes out, and the conversation remembers it. Includes the **manual language selector** and the **mentor-side calculator tool binding** scaffolding.

- **B1 — LLM client with retry.** Wrap Gemini init + the 503 backoff pattern from `main.py`.
  - *Acceptance:* Transient `503`/`UNAVAILABLE` is retried; non-retryable errors surface once.
  - *Verify:* Unit test with a **stubbed model** that raises `503` twice then succeeds (no network).
  - *Files:* `src/llm.py`
- **B2 — Manual language selector (UI + plumbing).** Streamlit control offering **English / Roman Urdu**; the selected value is passed into every LLM call (mentor, quiz, planner). Default from config.
  - *Acceptance:* Changing the selector changes the reply language on the next message (AC-2, AC-3, AC-4).
  - *Verify:* Manual run in both languages; unit test that the selector value is threaded into the prompt builder.
  - *Files:* `src/ui/sidebar.py`, `src/language.py` (prompt/instruction helper only — **no detection**)
- **B3 — LangGraph mentor graph + checkpointer (memory).** A minimal graph with a Gemini node, the calculator tool bound, and a checkpointer keyed by **thread ID**. New conversation ⇒ new thread ID.
  - *Acceptance:* A follow-up that depends on the prior message is answered correctly within a conversation; a **new thread ID** does not see old messages; reopening the app starts memory-less (AC-5, AC-6).
  - *Verify:* Scripted check + focused test using a fake model; assert thread-ID isolation.
  - *Files:* `src/graph.py`
- **B4 — Streaming to Streamlit.** Render the streamed response in the UI.
  - *Acceptance:* Answer text appears incrementally (AC-2/AC-3).
  - *Verify:* Manual run; observe progressive text.
  - *Files:* `app.py` (entry), `src/ui/chat.py`

### Phase C — Calculator (FR-2, two interfaces)
- **C1 — Safe AST evaluator (pure).** Parse an arithmetic expression with `ast`, allow only numeric/operator nodes, evaluate. Returns a structured result/error; never raises into the graph.
  - *Acceptance:* `(12+8)*3/4`, `2**10`, `17 % 5` correct; `12/0`, `abc+`, `import os`, `__import__('os')` rejected with clear messages (AC-7, AC-8).
  - *Verify:* `pytest tests/test_calculator.py` incl. hostile-input cases (offline).
  - *Files:* `src/tools/calculator.py`, `tests/test_calculator.py`
- **C2 — Standalone calculator panel (UI).** A Streamlit panel where the student types an expression and sees the result. *(Depends on C1.)*
  - *Acceptance:* Panel computes correct results and shows friendly errors.
  - *Verify:* Manual run.
  - *Files:* `src/ui/calculator_panel.py`
- **C3 — Calculator as LangChain agent tool.** Wrap C1 as a LangChain tool and bind it to the mentor graph so the AI can call it (AC-9). *(Depends on B3, C1.)*
  - *Acceptance:* An arithmetic question to the mentor routes through the tool and answers correctly.
  - *Verify:* Mocked-LLM integration test asserting the tool is invoked; manual run.
  - *Files:* `src/tools/calculator.py` (tool wrapper), `src/graph.py` (bind)

### Phase D — Quiz Generator & Scoring (FR-3)
- **D1 — Pydantic models.** `QuizQuestion` (prompt, options, correct index) and `Quiz` (list) with validation.
  - *Acceptance:* Invalid model output raises a clear validation error, not a crash.
  - *Verify:* `pytest tests/test_quiz_models.py` with good/bad payloads (offline).
  - *Files:* `src/models.py`, `tests/test_quiz_models.py`
- **D2 — Generation call.** LLM → structured `Quiz` via Pydantic, in the selected language. *(Depends on B1, B2, D1.)*
  - *Acceptance:* Returns a valid `Quiz` for a topic; malformed output is retried once then reported.
  - *Verify:* Mocked-Gemini integration test returning a canned structured payload.
  - *Files:* `src/tools/quiz.py`
- **D3 — Deterministic scoring (pure).** Quiz + student answers → score.
  - *Acceptance:* Correct/partial/zero cases score correctly (AC-10).
  - *Verify:* `pytest tests/test_scoring.py` (offline).
  - *Files:* `src/tools/quiz.py`, `tests/test_scoring.py`
- **D4 — Wire into UI + save.** Generate → answer → show score; persist to progress. *(Depends on D2, D3, E1.)*
  - *Acceptance:* Score shown and saved (AC-10, AC-11).
  - *Verify:* Manual run + read-back from JSON.
  - *Files:* `src/ui/quiz_panel.py`

### Phase E — Progress Tracking (FR-6, single profile)
- **E1 — Progress store.** Atomic JSON read/write for a **single student**; creates `data/progress.json` if absent. Stores **quiz scores** and **completed study-plan tasks** only.
  - *Acceptance:* Records survive restart; corrupt file fails soft; **no mentor question history** is written (AC-11, AC-13).
  - *Verify:* `pytest tests/test_progress_store.py` using a temp path (offline).
  - *Files:* `src/progress.py`, `tests/test_progress_store.py`
- **E2 — Progress view (UI).** Streamlit view listing quiz scores and completed plan tasks. *(Depends on E1.)*
  - *Acceptance:* Shows quiz scores + completed tasks; never shows mentor history (AC-13).
  - *Verify:* Manual run.
  - *Files:* `src/ui/progress_panel.py`

### Phase F — Study Planner (FR-4)
- **F1 — Pydantic plan model.** Structured day-by-day plan. *(Depends on D1 pattern.)*
  - *Verify:* `pytest tests/test_plan_models.py` (offline).
- **F2 — Generation + save.** LLM → `StudyPlan` in the selected language; completing tasks writes to progress. *(Depends on B1, B2, E1, F1.)*
  - *Acceptance:* Returns a non-empty structured plan; completed tasks persist (AC-12).
  - *Verify:* Mocked-Gemini integration test; manual run.
- **F3 — Wire into UI.** Request → display plan; mark tasks done → progress. *(Depends on F2, E1.)*
  - *Files:* `src/ui/planner_panel.py`

### Phase G — Hardening (FR-8)
- **G1 — Input validation.** Reject empty/oversized input before any LLM call (AC-15).
- **G2 — Error UX.** Friendly messages for provider failure, validation errors, and storage errors (AC-14).
- **G3 — Secret hygiene check.** Confirm `.env` untracked and no key in logs (AC-17).

### Phase H — Review & Definition of Done
Walk every acceptance criterion in `SPEC.md` §10 and record pass/fail.

## 2. Task Dependencies (summary)

```
A1 → A2 → A3 → A4
A2 → B1 → B3 → B4
A2 → B2 → B3            (language selector feeds the mentor prompt)
B1 → D2 → D4            D1 → D2 ; D3 → D4 ; E1 → D4
E1 → E2 ; E1 → F2 → F3
A3 → C1 → C2
C1 + B3 → C3            (bind calculator tool to the mentor graph)
B1 + B2 + E1 + F1 → F2 → F3
G1, G2, G3 after B/D/E/F slices exist
```

Critical path: **A → B1 → B3 → B4** (first usable app), then **C**, **D**, **E**, **F**, then **G**.

## 3. Implementation Order (order matters)

1. A1, A2, A3, A4 (foundation + tests running)
2. B1, B2, B3, B4 (client → language selector → memory graph → streaming) — **first demoable slice**
3. C1, C2, C3 (calculator evaluator → panel → agent tool)
4. E1, E2 (progress store + view — unblocks persistence)
5. D1, D2, D3, D4 (quiz)
6. F1, F2, F3 (planner)
7. G1, G2, G3 (hardening)
8. H (acceptance sweep)

**Parallelizable:** C1 (evaluator) is independent of everything except A3; D1 (models) can be authored alongside the B-phase. C3 must wait for B3.

## 4. Testing Strategy

- `[ESTABLISHED]` Framework: **pytest** (to be added to the manifest).
- **Offline unit tests (no network, no API key):** calculator (incl. hostile input), quiz scoring, Pydantic model validation (quiz + plan), progress store I/O. These are the backbone.
- **Mocked-Gemini integration tests:** LLM retry behavior; quiz generation→scoring path; planner generation; calculator agent-tool invocation — all using a **stubbed/fake model** so no real API key is needed.
- **Manual checks (network):** real Gemini streaming, language round-trip (AC-2/AC-3/AC-4), progress persistence across restart.
- **Coverage expectation:** `[ASSUMPTION]` every pure-core function has at least one test; no numeric coverage target for UI glue.
- Tests live in `tests/`; each pure module gets a matching `test_<module>.py`.

## 5. Definition of Done

A phase is Done when:
1. Its tasks' acceptance criteria are met and verified.
2. New pure logic has **offline** tests that pass.
3. `pytest -q` is green.
4. No secrets or hard-coded model names outside config.
5. Relevant SPEC acceptance criteria are checked off.

The **project** is Done when every SPEC §10 criterion (AC-1 … AC-17) passes and the SPEC open questions are resolved or explicitly deferred.

## 6. Error-Handling Strategy

| Failure | Handling |
|---|---|
| Gemini `503`/`UNAVAILABLE` | Exponential-backoff retry (carry over `main.py`); after max attempts, friendly "try again later" message. |
| Other provider errors | Log once (no key), show generic friendly error; do not crash the app. |
| Malformed calculator input | Return a structured error; never `eval()`; never raise into the graph. |
| Invalid/missing Pydantic fields from LLM | Catch validation error; retry once or ask the user to rephrase. |
| Agent loops on tool calls | Bound the number of tool-call iterations in the graph. |
| Empty/oversized user input | Block before any LLM call; show validation hint. |
| Corrupt `progress.json` | Fail soft: back up the bad file, start empty, warn the user. |
| Missing API key at startup | Clear startup message; app does not silently fail. |
| Storage write failure | Surface a message; do not lose the in-memory session. |

## 7. Risks Carried from SPEC

`[OPEN]` Gemini model ID is unverified (existing scripts disagree). Kept in one config constant and verified before Phase B1. See `SPEC.md` §11 and §13.

---

**Next step:** human reviews `SPEC.md` and `PLAN.md`. On approval, `ARCHITECTURE.md` is written next (`TASKS.md` after that).
