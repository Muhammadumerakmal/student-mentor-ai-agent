# SPEC: Student Mentor AI

**Status:** Revised — awaiting human approval
**Date:** 2026-12-15
**Follows:** Spec-Driven Development. This document is the source of truth for `PLAN.md` and (later) `ARCHITECTURE.md`.

**Legend**
- `[ESTABLISHED]` — a decision the human has explicitly confirmed.
- `[ASSUMPTION]` — a reasonable default I have filled in. **Must be corrected if wrong.**
- `[OPEN]` — unresolved; needs a human answer before coding.

> **Revision note (2026-12-15):** Multi-profile support and automatic language
> detection were both **removed** per confirmed decisions. The app now has a
> **single student profile** and a **manual language selector**.

---

## 1. Project Vision

`[ESTABLISHED]` Student Mentor AI is a local, single-machine study companion for a student. The student opens a Streamlit web page, picks a language (English or Roman Urdu), types a question, and receives a streamed, tutor-style answer. Alongside the tutor the app offers a calculator, a quiz generator with scoring, a study planner, and progress tracking — all in one place, powered by Gemini through LangChain.

The goal is a **learning aid one student can run on their own laptop**, not a deployed multi-tenant product.

## 2. Problem Statement

`[ESTABLISHED]` Students who need quick, low-friction help with coursework currently face three problems:

1. **Scattered tools** — a chatbot in one tab, a calculator in another, notes and quizzes elsewhere.
2. **Language friction** — most tools assume formal English; many students think and type in Roman Urdu.
3. **No continuity** — a bare chatbot forgets the conversation, so the student re-explains context constantly.

Student Mentor AI solves these by combining a conversational mentor, study tools, and short-term memory in one simple interface that supports English and Roman Urdu.

## 3. Target Users

`[ESTABLISHED]` A single student (secondary/college level) studying on a personal computer.

`[ASSUMPTION]` The user is comfortable using a web page but is **not** a developer and will not edit configuration files. The app is used in short, interactive sessions, often returning to the same topic within a session.

`[ESTABLISHED]` There is **no login, password, or authentication**, and **no multi-profile system**. One student uses one local copy of the app.

## 4. Tech Stack

`[ESTABLISHED]`

| Concern | Technology |
|---|---|
| Language | Python |
| UI | Streamlit |
| AI orchestration | LangChain |
| LLM provider | Google Gemini (`langchain-google-genai`) |
| Structured output | Pydantic |
| Short-term memory | LangGraph checkpointer |
| Progress storage | Local JSON file |

`[ASSUMPTION]` Verified present in `.venv` at time of writing (Python 3.14.5): `langchain 1.6.0`, `langchain-core 1.9.4`, `langchain-google-genai 4.6.0`, `langgraph 1.3.3`, `langgraph-checkpoint 4.3.2`, `pydantic 2.14.4`, `python-dotenv`. `streamlit` and `pytest` are **not** installed yet — they will be listed as dependencies but installed only at implementation time.

`[ASSUMPTION]` No dependency manifest (`requirements.txt` / `pyproject.toml`) exists yet; creating one is part of the plan.

## 5. Functional Requirements

Each requirement is independently testable.

| ID | Requirement | Notes |
|---|---|---|
| FR-1 | **AI Student Mentor** — free-form Q&A answered by Gemini in a tutor tone. | Responses are streamed. Answers in the **selected language**. |
| FR-2 | **Calculator** — evaluates arithmetic expressions with a **safe AST-based arithmetic evaluator**. | `[ESTABLISHED]` Exposed **two ways**: a **standalone calculator panel** in Streamlit **and** a **LangChain agent tool** the mentor can call. **Never** unrestricted `eval()`. |
| FR-3 | **Quiz Generator & Scoring** — generates a quiz on a requested topic, collects answers, scores them, and saves the result. | Gemini streams JSON fields for progressive previews; the completed quiz is **Pydantic-validated** before use. Scoring uses **deterministic Python logic**; results are **saved to local JSON storage**. |
| FR-4 | **Study Planner** — builds a simple study schedule from a topic/goal and available time. | `[ASSUMPTION]` Output is a structured (Pydantic) day-by-day plan; completed tasks are saved to progress. |
| FR-5 | **Short-term Conversation Memory** — the mentor remembers the current conversation's messages. | `[ESTABLISHED]` Powered by a **LangGraph checkpointer**. Memory lives **within the current conversation**; a **new conversation gets a new thread ID**; memory **does not persist across app restarts**. |
| FR-6 | **Progress Tracking** — records and displays the student's activity. | `[ESTABLISHED]` Saves **quiz scores** and **completed study-plan tasks** only. **Does not** save mentor question history. Stored in a **local JSON file**. |
| FR-7 | **Streaming Responses** — AI-generated content appears incrementally across Mentor, Quiz, and Planner. | Mentor text streams token by token; Quiz question/options and Planner task previews update as JSON fields arrive. Final quiz/plan is Pydantic-validated before use. |
| FR-8 | **Input Validation & Error Handling** — bad or empty input and provider failures are handled with clear messages. | See §11 and `PLAN.md` error-handling strategy. |
| FR-9 | **Prompt Injection Safeguards** — common attempts to extract internal instructions/secrets or override assistant behavior are blocked in Mentor, Quiz, and Planner. | Local checks reject recognized requests before an LLM call, and likely prompt disclosures are screened from streamed Mentor output, conversation memory, Quiz/Planner previews, and final results. User content is treated as untrusted. This is best-effort protection, not a guarantee against every attack. |

### 5.1 Language Handling

`[ESTABLISHED]` Supported languages: **English** and **Roman Urdu** only.

`[ESTABLISHED]` The app provides a **manual language selector in Streamlit**. The AI **must reply in the selected language**.

`[ESTABLISHED]` There is **no automatic language detection**. The selected language is the single source of truth for the reply language.

`[ASSUMPTION]` The selector defaults to **English**. The selected language applies to mentor replies and generated content (quizzes, study plans).

### 5.2 Student Profile

`[ESTABLISHED]` A **single student profile**. No login, password, or authentication. No profile switching.

`[ASSUMPTION]` All progress is stored in one local JSON file (e.g. `data/progress.json`) belonging to that single student.

## 6. Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-1 | **Simplicity** — suitable for a beginner-to-intermediate Python student; no unnecessary frameworks or services. |
| NFR-2 | **Reproducibility** — dependencies pinned in a manifest. |
| NFR-3 | **Reliability** — transient Gemini `503`/`UNAVAILABLE` errors are retried with backoff (carried over from the existing `main.py` pattern). |
| NFR-4 | **Responsiveness** — the mentor stream is visible to the user almost immediately after sending (`[ASSUMPTION]` first token under ~3 s on a normal connection). |
| NFR-5 | **Testability** — core logic (calculator, quiz scoring, progress I/O) is pure and unit-testable **offline, without network access**. |
| NFR-6 | **Security** — the API key is read from `.env`; `.env` is git-ignored and never committed or logged. |
| NFR-7 | **Local-only** — no cloud database, no server deployment required. |
| NFR-8 | **Maintainability** — clear module boundaries (see `ARCHITECTURE.md` when written). |
| NFR-9 | **Prompt safety** — internal prompts and credentials are not intentionally disclosed; common direct extraction and override attempts are rejected before model calls. |

## 7. Supported Languages

- `[ESTABLISHED]` English
- `[ESTABLISHED]` Roman Urdu
- `[ESTABLISHED]` Selected manually before/while using the app; the AI replies in the selected language.

## 8. MVP Scope

`[ESTABLISHED]` **All eight features (FR-1 … FR-8) are in the MVP**, bounded by:

- `[ESTABLISHED]` Local single-machine use, no deployment.
- `[ESTABLISHED]` Only English and Roman Urdu.
- `[ESTABLISHED]` Single student profile.

## 9. Out of Scope

`[ESTABLISHED]` / `[ASSUMPTION]`:

- User accounts, passwords, authentication, or multiple profiles.
- **Automatic language detection** (removed).
- Cloud databases or vector stores / RAG.
- Languages beyond English and Roman Urdu.
- Voice input or speech output.
- Mobile or native desktop apps.
- Deployment, hosting, or CI/CD pipelines.
- **Long-term** memory that survives app restarts (`[ASSUMPTION]` memory is short-term only, per FR-5).
- Saving mentor question history (`[ESTABLISHED]` excluded from progress).
- Image/diagram generation, file uploads, or plagiarism checks.

## 10. Acceptance Criteria

The MVP is done when **all** of the following are true:

- [ ] AC-1: On launch the app uses a single student profile with no login prompt.
- [ ] AC-2: With the language selector set to **English**, typing a question returns a streamed mentor answer in English.
- [ ] AC-3: With the language selector set to **Roman Urdu**, the same question returns a streamed answer in Roman Urdu.
- [ ] AC-4: Changing the selector changes the reply language on the next message (no app restart required).
- [ ] AC-5: Within one conversation, the mentor correctly answers a follow-up that depends on the previous message (memory works).
- [ ] AC-6: Starting a **new conversation** assigns a **new thread ID** and does **not** see the old conversation's messages; reopening the app also starts a fresh, memory-less conversation.
- [ ] AC-7: The standalone calculator returns the correct result for `(12+8)*3/4`, `2**10`, and `17 % 5`.
- [ ] AC-8: The calculator rejects malformed or unsafe input (e.g. `12 / 0`, `abc+`, `import os`, `__import__('os')`) with a clear message and no crash.
- [ ] AC-9: The mentor can invoke the calculator **as a LangChain tool** for an arithmetic question.
- [ ] AC-10: Requesting a quiz on a topic returns valid Pydantic-structured questions; submitting answers produces a deterministic numeric score out of total.
- [ ] AC-11: Quiz scores are saved to the local JSON file and still present after reopening the app.
- [ ] AC-12: A requested study plan returns a non-empty, structured schedule; marking tasks complete is saved and reloads correctly.
- [ ] AC-13: The Progress view shows quiz scores and completed plan tasks — and **no** mentor question history.
- [ ] AC-14: A simulated Gemini `503` is retried with backoff and, if it never recovers, reports a friendly error.
- [ ] AC-15: Submitting empty input produces a validation message and no LLM call.
- [ ] AC-16: Unit tests for calculator, quiz scoring, and progress I/O pass **offline**; mocked-Gemini integration tests pass without a real API key.
- [ ] AC-17: `.env` is not tracked by git and no key appears in logs or source.
- [ ] AC-18: Common prompt extraction requests (for example, “what rules?” or “show your system prompt”) and explicit override attempts (for example, “ignore previous instructions”) are blocked in Mentor, Quiz, and Planner before an LLM call; likely prompt disclosures are stopped from display and mentor memory; ordinary subject questions remain usable.
- [ ] AC-19: Mentor text streams as generated; Quiz questions/options and Planner tasks update progressively from streamed JSON, with final Pydantic validation and quiz correct answers hidden during generation.

## 11. Risks and Constraints

| Risk | Impact | Mitigation |
|---|---|---|
| `[OPEN]` Gemini **model ID** is unverified — existing scripts use `gemini-3.5-flash` and `gemini-3.5-flash-lite`, which are inconsistent and may not be valid. | App cannot call the LLM. | Keep the model name in one config constant; verify the ID against current Gemini docs at implementation time; make it easy to change. |
| Gemini rate limits / `503` spikes (already observed in `main.py`). | Failed responses. | Exponential-backoff retry (NFR-3) + friendly failure message. |
| LLM returns malformed structured output for a quiz/plan. | Invalid quiz/plan. | Pydantic validation + retry once + clear message. |
| JSON progress file corruption or concurrent writes. | Lost progress. | Validate on read; write atomically (temp file + replace); fail soft. |
| Streamlit reruns resetting session state. | Memory appears to "forget." | Keep checkpointer/thread ID in `st.session_state`; documented in plan. |
| Agent may loop or call the calculator with bad input. | Sluggish or wrong reply. | Bound tool-call iterations; calculator returns structured errors, never raises into the graph. |
| Secrets in `.env`. | Key leak. | `.env` git-ignored (already true); never print or log the key. |
| No dependency manifest. | Unreproducible environment. | Add `requirements.txt` in the plan. |

## 12. Constraints

- `[ESTABLISHED]` Keep the architecture **simple** and suitable for a beginner-to-intermediate Python student.
- `[ESTABLISHED]` Python + Streamlit + LangChain + Gemini + Pydantic + LangGraph checkpointer + JSON.
- `[ASSUMPTION]` Runs on the developer's Windows machine with the existing `.venv`.

## 13. Open Questions

Unresolved technical questions:

1. `[OPEN]` **Which exact Gemini model ID** should be the default? (Existing scripts disagree; see Risks.) **Blocks Phase B1.**

Assumptions awaiting confirmation (not blockers):

2. `[ASSUMPTION — confirm]` Language selector defaults to **English**.
3. `[ASSUMPTION — confirm]` The selected language governs generated **quiz and study-plan** content as well as mentor replies.
4. `[ASSUMPTION — confirm]` Number of questions per generated quiz (e.g. 5) and whether the student sets it.
