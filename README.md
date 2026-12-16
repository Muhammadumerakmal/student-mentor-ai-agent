# Student Mentor AI

A local, single-user study companion built with **Streamlit**, **LangChain**, **LangGraph**, **Gemini**, and **Pydantic**. It combines an AI mentor, a safe calculator, a quiz generator, a study planner, and progress tracking in one simple web app that supports **English** and **Roman Urdu**.

**Live app:** [Student Mentor AI](https://muhammadumerakmal-student-mentor-ai-agent-app-x5wkmw.streamlit.app/)

This project was built with Spec-Driven Development. The source of truth lives in:
- `specs/SPEC.md` — requirements and acceptance criteria
- `specs/PLAN.md` — development phases
- `specs/ARCHITECTURE.md` — system architecture
- `specs/TASKS.md` — implementation tasks and status

---

## Features

| Feature | Description |
|---|---|
| AI Student Mentor | Streamed, tutor-style answers from Gemini via LangChain. |
| Language selection | Manual selector for **English** or **Roman Urdu** (no auto-detection). |
| Streaming responses | Answer text appears token by token. |
| Calculator | Safe AST-based arithmetic evaluator, available as a **panel** and as a **LangChain tool** the mentor can call. |
| Quiz generator | Gemini creates quizzes as **Pydantic-validated** structured output. |
| Quiz scoring | Deterministic Python scoring (no AI). |
| Study planner | Gemini builds a structured day-by-day plan. |
| Progress tracking | Quiz scores and completed tasks saved to a local JSON file. |
| Short-term memory | LangGraph `InMemorySaver` checkpointer, scoped to the current conversation. |
| Error handling | Friendly messages for missing keys, rate limits, timeouts, and invalid input. |
| Automatic model fallback | If the chosen model is busy (503) or out of quota (429), the app silently tries the next model. |
| Offline tests | The whole test suite runs without a Gemini API key. |

**Not included (by design):** login/auth, multiple profiles, automatic language detection, cloud database, RAG/vector store, deployment.

---

## Technology stack

- **Python** 3.10+ (developed on 3.14.5)
- **Streamlit** — UI
- **LangChain** + **langchain-google-genai** — AI orchestration and Gemini
- **LangGraph** — agent graph and short-term memory
- **Pydantic** — structured output and validation
- **pytest** — tests
- **JSON** (local file) — progress storage

---

## Folder structure

```text
student-helper-agent/
├── app.py                      # Streamlit entry point
├── requirements.txt            # pinned dependencies
├── README.md
├── .env.example                # key template (no secret)
├── .gitignore
├── data/
│   └── progress.json           # created at runtime (git-ignored)
├── docs/
│   └── LEARNING_GUIDE.md       # beginner learning handover
├── specs/
│   ├── SPEC.md
│   ├── PLAN.md
│   ├── ARCHITECTURE.md
│   └── TASKS.md
├── src/
│   ├── config.py               # constants (model id, paths, languages)
│   ├── llm.py                  # Gemini model + retry + friendly errors
│   ├── language.py             # language -> system instruction
│   ├── validation.py           # shared input validation
│   ├── models.py               # Pydantic quiz/plan models
│   ├── progress.py             # atomic JSON progress store
│   ├── graph.py                # LangGraph agent + memory + streaming
│   ├── tools/
│   │   ├── calculator.py       # safe AST evaluator + LangChain tool
│   │   ├── quiz.py             # quiz generation + scoring
│   │   └── planner.py          # study plan generation
│   └── ui/
│       ├── sidebar.py
│       ├── chat.py
│       ├── calculator_panel.py
│       ├── quiz_panel.py
│       ├── planner_panel.py
│       └── progress_panel.py
└── tests/                      # offline pytest suite
```

> Note: `main.py`, `main2.py`, and `std-men-agt-.py` are early prototype scripts and are **not** part of the application.

---

## Installation

### 1. Create and activate a virtual environment

**Windows (PowerShell / cmd):**
```bat
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure `.env`

Copy the example file:
```bat
copy .env.example .env
```
On macOS/Linux: `cp .env.example .env`

Open `.env` and set your Gemini key:
```env
GOOGLE_API_KEY=your_google_api_key_here
```

Optional — override the Gemini model without editing code:
```env
GEMINI_MODEL_ID=gemini-3.5-flash-lite
```
The default is `gemini-3.5-flash-lite` (verified working). `gemini-3.5-flash` also works but has a small free-tier daily quota.

> The real `.env` is git-ignored. Never commit it or paste the key anywhere public.

### 4. Run the app

**Windows shortcut:** double-click `run_app.bat` (it creates the venv and installs
dependencies the first time).

Or manually:
```bash
streamlit run app.py
```
Then open the URL Streamlit prints (usually http://localhost:8501).

### 5. Run the tests

**Windows shortcut:** double-click `run_tests.bat`.

Or manually:
```bash
python -m pytest -q
```
The suite is fully offline and does not need a Gemini key.

---

## Using the app

- **Sidebar:** choose the language (English / Roman Urdu). Use **New conversation** to start a fresh chat (separate memory).
- **Mentor:** ask a question; Gemini reviews the request, generates an answer, then reviews the complete answer before it appears. Follow-up questions keep context within the same conversation.
- **Calculator:** type an arithmetic expression (`+ - * / // % **`, parentheses).
- **Quiz:** enter a topic, generate, answer, submit to get a score. Scores are saved.
- **Planner:** enter a goal and number of days; check off tasks as you finish them. Completion is saved.
- **Progress:** see quiz scores and completed tasks (never your chat history).

Progress is stored in `data/progress.json`. Delete that file to reset progress.

---

## Common errors and solutions

| Problem | Cause | Solution |
|---|---|---|
| “No Gemini API key found” | `.env` missing or empty | Create `.env` from `.env.example` and set `GOOGLE_API_KEY`. |
| “The AI service is busy right now” (occasional) | Every configured model is briefly busy/offline | Wait a moment and retry; the app auto-retries and switches models. |
| Same message, persistent | Free-tier daily quota used up (`429`, 20 requests/day) | Wait for the reset time shown in the API error, set `GEMINI_MODEL_ID` to a model with quota (e.g. `gemini-3.5-flash-lite`), or enable billing. |
| Model not found / 404 | Invalid `MODEL_ID` | Set `GEMINI_MODEL_ID` in `.env` to a valid model for your key. |
| `streamlit: command not found` | Venv not active | Activate `.venv`, then `pip install -r requirements.txt`. |
| `No module named pytest` | Venv not active / not installed | Activate `.venv` and install requirements. |
| Port already in use | Another Streamlit running | `streamlit run app.py --server.port 8502` |
| Progress looks reset | `data/progress.json` was removed | Recreate by taking a quiz or completing a task. |
| `progress.json.corrupt` appears | The old file was unreadable | The app backed it up and started fresh; delete the `.corrupt` file if not needed. |
| Emoji/console encoding warning on Windows | Terminal code page | Cosmetic only; set `PYTHONIOENCODING=utf-8` if needed. |
| First-run email prompt | Streamlit telemetry prompt | Run headless with `--server.headless true`. |

---

## Limitations

- The default model is `gemini-3.5-flash-lite` (D-1 resolved 2026-12-15, verified live). `gemini-3.5-flash` works too, but its free-tier quota (20 requests/day) is easy to exhaust and shows as "AI service is busy". Override with `GEMINI_MODEL_ID` if needed.
- `gemini-3.5-flash-lite` ignores the `temperature` setting (fixed sampling defaults); harmless.
- Mentor output is buffered until safety review finishes, so it is not token-by-token streamed. Input and output reviews add two Gemini calls per successful request.
- Semantic guardrails are probabilistic. A reviewer timeout or invalid verdict fails closed with a retry message.
- The app has no login or backend thread-ownership checks; it is single-user/local only. A thread UUID is not authentication.
- Memory is short-term only and disappears when the app restarts (by design).
- Single user, local machine only.
