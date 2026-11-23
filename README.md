# ⚡ HackMate AI

**An AI teammate for hackathons.** Paste a problem statement and a team of AI agents turns it into:

- a project blueprint
- a tech stack
- a role for each member
- a day-by-day task plan

Every member also gets a personal AI tutor for their role. The team gets a real-time group chat with an AI assistant and a progress dashboard.

It runs entirely on your machine, **with no Docker**:

- **Backend:** FastAPI, with SQLite by default (PostgreSQL is optional)
- **Frontend:** React, Vite and Tailwind

---

## Table of contents

1. [What has been built](#1-what-has-been-built)
2. [How it works (architecture)](#2-how-it-works-architecture)
3. [Tech stack](#3-tech-stack)
4. [Prerequisites](#4-prerequisites)
5. [Setup: step by step](#5-setup-step-by-step)
6. [Running the app](#6-running-the-app)
7. [Enabling the AI model (LLM)](#7-enabling-the-ai-model-llm)
8. [Using HackMate: walkthrough](#8-using-hackmate-walkthrough)
9. [Command cheat sheet](#9-command-cheat-sheet)
10. [Configuration reference (.env)](#10-configuration-reference-env)
11. [API reference](#11-api-reference)
12. [Project structure](#12-project-structure)
13. [Testing](#13-testing)
14. [Deployment (without containers)](#14-deployment-without-containers)
15. [Troubleshooting](#15-troubleshooting)
16. [Known limitations and next steps](#16-known-limitations-and-next-steps)

---

## 1. What has been built

Every core feature in the original spec is implemented and working end to end.

| # | Feature from the spec | Status | What it does |
|---|---|---|---|
| A | **Problem Statement Analyzer** | ✅ Done | Extracts the domain, a summary, objectives, target users, functional and non-functional requirements, MVP features (must / should / could), stretch features and risks. |
| B | **Tech Stack Recommendation** | ✅ Done | Recommends frontend, backend, database, AI/ML and cloud/DevOps technologies. Also produces architecture components, a step-by-step data flow and key API endpoints. |
| C | **Team Role Allocation** | ✅ Done | Assigns Frontend, Backend, AI/ML and Cloud & DevOps roles from each member's skills, experience and interests. Small teams get combined roles and big teams split them. Each member gets responsibilities, a rationale and a learning focus. |
| D | **Daily Task Planner** | ✅ Done | Creates tasks per member per day with priority, milestone and dependencies. The task board has one column per day. Tasks support status changes (to do, in progress, done, blocked), blocker notes, reassignment, moving between days and manual adding. |
| E | **Personalized AI Tutors** | ✅ Done | Four tutor personas (Frontend, Backend, AI/ML, Cloud). Each knows your role, your open tasks and the project stack. Quick actions give you a learning roadmap, a step-by-step guide to your next task, practice exercises and debugging help. Answers cite their sources through RAG. |
| F | **Group Chat + AI Assistant** | ✅ Done | Real-time WebSocket chat that shows who is online and who is typing. Mention `@ai` to ask the assistant, which knows the plan, roles and blockers. A "Summarise discussion" button lists decisions, action items and open questions. |
| G | **Progress Monitoring** | ✅ Done | Shows team and individual completion against what is expected by today, overdue and blocked tasks, and a tasks-per-day chart. An AI health review lists highlights, blockers and recommendations. "Apply reschedule" moves overdue tasks forward while balancing each person's workload. |
| — | **Multi-agent orchestration** | ✅ Done | The four planning agents form a **LangGraph** `StateGraph` that shares one project state. All seven agents return validated **structured outputs** (Pydantic). |
| — | **RAG knowledge base** | ✅ Done | Upload PDF, TXT or MD files. The pipeline extracts text with PyMuPDF, splits it into chunks, embeds them (Sentence Transformers or a built-in fallback), indexes them in **FAISS** and retrieves them with citations. Built-in guides for each track are pre-loaded. |
| — | **Auth & workspaces** | ✅ Done | Sign-up and login with JWT, PBKDF2 password hashing, invite codes for joining a workspace, owner and member permissions, and leaving or removing members. |
| — | **Offline mode** | ✅ Done | Without an LLM key, every agent falls back to built-in rules, so the whole app still works for demos and development. |
| — | **Automated test** | ✅ Done | A backend smoke test that covers the full flow (see [Testing](#13-testing)). |
| — | Docker | ❌ Removed on request | The app runs directly with Python and Node. |

---

## 2. How it works (architecture)

```
┌──────────────────────────┐        HTTP /api/*  +  WebSocket /api/.../chat/ws
│  React + Vite frontend   │ ──────────────────────────────────────────────┐
│  (localhost:5173)        │   (Vite dev server proxies /api → :8000)      │
└──────────────────────────┘                                               ▼
                                                     ┌───────────────────────────────────┐
                                                     │        FastAPI backend (:8000)     │
                                                     │  auth · workspaces · tasks · chat  │
                                                     │  tutor · documents · progress      │
                                                     └──────┬───────────────┬────────────┘
                                                            │               │
                         ┌──────────────────────────────────┘               │
                         ▼                                                  ▼
     ┌─────────────────────────────────────────┐        ┌───────────────────────────────┐
     │  LangGraph planning pipeline            │        │  SQLite / PostgreSQL          │
     │  1 Problem Analyzer                     │        │  (SQLAlchemy)                 │
     │  2 Technical Architect                  │        └───────────────────────────────┘
     │  3 Team Allocation                      │
     │  4 Task Planning                        │        ┌───────────────────────────────┐
     ├─────────────────────────────────────────┤        │  RAG store                    │
     │  5 Tutor  6 Collaboration  7 Progress   │ ◀────▶ │  PyMuPDF → chunks → embeddings│
     └──────────────────┬──────────────────────┘        │  → FAISS index (per workspace)│
                        │                               └───────────────────────────────┘
                        ▼
     ┌─────────────────────────────────────────┐
     │  LLM (any OpenAI-compatible API)        │
     │  Groq / Together / Ollama → Llama 3     │
     │  No key? → offline heuristic fallback   │
     └─────────────────────────────────────────┘
```

**Generating a plan:**

1. The owner clicks **Generate project plan**.
2. The backend runs the LangGraph pipeline. Each agent reads the shared state and adds its own output: analysis, then architecture, then allocation, then plan.
3. The results are validated and repaired. For example, every member must end up with a role and tasks, and day numbers are kept within the hackathon length.
4. The blueprint, roles and tasks are saved.

**Asking the tutor:**

1. Your question is embedded and searched against your workspace's documents plus the built-in guides, filtered to your track.
2. The best chunks, your role, your open tasks and the stack go into the prompt.
3. The tutor answers in Markdown and cites its sources.

---

## 3. Tech stack

| Layer | Technologies |
|---|---|
| Frontend | React 18, Vite 6, Tailwind CSS 4, Axios, React Router 6, react-markdown |
| Backend | Python 3.10+, FastAPI, Uvicorn, REST APIs, WebSockets |
| Generative AI | Llama 3 through any OpenAI-compatible API, LangChain, LangGraph, structured outputs (Pydantic), prompt engineering, multi-agent architecture |
| RAG | PyMuPDF, chunking, Sentence Transformers (optional) or a hashing embedder, FAISS, semantic search |
| Data and auth | SQLAlchemy 2, SQLite (default) or PostgreSQL, JWT (PyJWT), PBKDF2 password hashing |
| Testing | pytest, FastAPI TestClient |

---

## 4. Prerequisites

| Tool | Version | Check with |
|---|---|---|
| Python | **3.10 or newer** | `python --version` |
| Node.js | **18 or newer** (22 recommended) | `node --version` |
| npm | comes with Node | `npm --version` |
| Git | optional | `git --version` |

Optional:
- An **LLM API key**. Groq is free to start. You can also use **Ollama** to run Llama 3 locally (see [section 7](#7-enabling-the-ai-model-llm)).
- **PostgreSQL**, only if you don't want SQLite.

---

## 5. Setup: step by step

You only need to do this once.

### 5.1 Backend

**Windows (PowerShell)**

```powershell
cd D:\chandanst\backend

# 1. Create a virtual environment
python -m venv .venv

# 2. Activate it
.venv\Scripts\Activate.ps1
#    If PowerShell blocks the script, run this once and then activate again:
#    Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your config file
copy .env.example .env
```

**macOS / Linux**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

> The database and FAISS indexes are created automatically in `backend/data/` the first time the backend starts. There are no migrations to run.

### 5.2 Frontend

```bash
cd D:\chandanst\frontend      # or: cd frontend
npm install
```

### 5.3 Optional extras

```bash
# Run inside the activated backend venv
pip install -r requirements-optional.txt
```

This installs two things:
- **sentence-transformers**: real semantic embeddings for RAG. It downloads PyTorch, about 2 GB. Existing indexes are re-embedded automatically on the next start.
- **psycopg2-binary**: the PostgreSQL driver. You need it only if you set `DATABASE_URL` to Postgres.

---

## 6. Running the app

You need **two terminals**, one for the backend and one for the frontend.

**Terminal 1: backend**

```powershell
cd D:\chandanst\backend
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

Wait for `Application startup complete.`

**Terminal 2: frontend**

```powershell
cd D:\chandanst\frontend
npm run dev
```

Wait for `Local: http://localhost:5173/`

**Then open:**

| URL | What it is |
|---|---|
| http://localhost:5173 | **The app** |
| http://localhost:8000/docs | Interactive API docs (Swagger) |
| http://localhost:8000/api/health | Health check. Shows whether the LLM is enabled. |

The Vite dev server forwards everything under `/api`, including the chat WebSocket, to port 8000. You don't need any CORS setup in development.

To stop a server, press `Ctrl + C` in its terminal.

---

## 7. Enabling the AI model (LLM)

By default, `LLM_API_KEY` is empty and the app runs in **offline mode**. The sidebar shows an "Offline AI" badge, and the agents use simple built-in rules. To get real AI output, edit `backend/.env`, then **restart the backend**.

**Option A: Groq (hosted Llama 3, fast, free tier)**

1. Create a key at https://console.groq.com/keys
2. Set these values in `backend/.env`:
   ```ini
   LLM_API_KEY=gsk_your_key_here
   LLM_BASE_URL=https://api.groq.com/openai/v1
   LLM_MODEL=llama-3.3-70b-versatile
   ```

**Option B: Ollama (fully local, no key, no internet)**

1. Install Ollama from https://ollama.com, then run `ollama pull llama3.1`
2. Set these values in `backend/.env`:
   ```ini
   LLM_API_KEY=ollama
   LLM_BASE_URL=http://localhost:11434/v1
   LLM_MODEL=llama3.1
   ```

**Option C: Together AI or any other OpenAI-compatible provider**

```ini
LLM_API_KEY=your_key
LLM_BASE_URL=https://api.together.xyz/v1
LLM_MODEL=meta-llama/Llama-3.3-70B-Instruct-Turbo
```

To confirm it worked, open http://localhost:8000/api/health. It should show `"llm_enabled": true`. If one LLM call fails (rate limit, timeout, bad output), that agent falls back to offline mode automatically and the Overview page shows a badge.

> With a hosted model, generating a plan takes about **20–90 seconds**: four agents run one after another.

---

## 8. Using HackMate: walkthrough

1. **Sign up** at http://localhost:5173.
2. **Create a workspace.** Give it a name, an optional problem statement and the hackathon length in days.
3. **Invite your team.** Share the **invite code** shown on the Overview and Team pages. Teammates sign up, enter the code under **Join a team** and land in the workspace.
4. **Everyone fills in their skills profile** on the Overview page: skills, experience level and interests.
5. **The owner clicks "Generate project plan".** You can watch the four agents run. The page then shows the blueprint: analysis, MVP features, requirements, stack, components, data flow, API endpoints and milestones.
6. **Team & roles:** each member's role, why it was chosen, their responsibilities and their learning focus.
7. **Tasks:** a board with one column per day. Today is highlighted and overdue tasks have a red border. Tick a task to finish it. Click a task to change its status, mark it blocked with a note, change its day or reassign it.
8. **AI tutor:** chat with your role's tutor. Try the quick actions: Learning roadmap, Start my next task, Practice exercises, Debug help.
9. **Team chat:** talk in real time. Type `@ai ...` to ask the assistant. Click **Summarise discussion** to post a summary of decisions and action items.
10. **Knowledge base:** upload docs (PDF, MD or TXT) and tag them with a track. Tutors and the chat assistant will use and cite them.
11. **Progress:** click **Run AI progress review** for a health check and recommendations. The owner can click **Apply reschedule** to move overdue tasks forward.

> **"Regenerate plan" replaces all roles and tasks.** Use it only when the problem statement or the team changes.

---

## 9. Command cheat sheet

| Task | Command (run from the folder shown) |
|---|---|
| Activate the venv (Windows) | `backend> .venv\Scripts\Activate.ps1` |
| Activate the venv (macOS/Linux) | `backend$ source .venv/bin/activate` |
| Install backend deps | `backend> pip install -r requirements.txt` |
| Install optional extras | `backend> pip install -r requirements-optional.txt` |
| Run the backend (dev, auto-reload) | `backend> uvicorn app.main:app --reload --port 8000` |
| Run the backend (reachable on your network) | `backend> uvicorn app.main:app --host 0.0.0.0 --port 8000` |
| Run backend tests | `backend> pip install pytest httpx` then `python -m pytest -q` |
| Install frontend deps | `frontend> npm install` |
| Run the frontend (dev) | `frontend> npm run dev` |
| Build the frontend for production | `frontend> npm run build` (output goes to `frontend/dist/`) |
| Preview the production build | `frontend> npm run preview` |
| Reset all data (fresh start) | Stop the backend, delete the `backend/data/` folder, start again |

---

## 10. Configuration reference (.env)

**Backend: `backend/.env`** (copy it from `.env.example`)

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | SQLite at `backend/data/hackmate.db` | For Postgres, use e.g. `postgresql+psycopg2://user:pass@localhost:5432/hackmate` (needs `psycopg2-binary`) |
| `JWT_SECRET` | `dev-secret-change-me` | **Change this** to a long random string for any real use |
| `JWT_EXPIRE_MINUTES` | `4320` (3 days) | How long a login lasts |
| `LLM_API_KEY` | *(empty)* | Leave empty for offline mode |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | Any OpenAI-compatible endpoint |
| `LLM_MODEL` | `llama-3.3-70b-versatile` | Model name at that provider |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Used only if sentence-transformers is installed |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated list of allowed frontend origins |
| `DATA_DIR` | `backend/data` | Where the SQLite DB and FAISS indexes are stored |

**Frontend: `frontend/.env`** (optional)

| Variable | Default | Description |
|---|---|---|
| `VITE_API_URL` | *(empty, uses the dev proxy)* | Set this only when the frontend is hosted separately from the API, e.g. `https://hackmate-api.onrender.com` |

---

## 11. API reference

Every endpoint except register, login and health needs the header `Authorization: Bearer <token>`. The full interactive docs are at **http://localhost:8000/docs**.

**Auth**

| Method | Path | Description |
|---|---|---|
| POST | `/api/auth/register` | `{name, email, password}` returns `{token, user}` |
| POST | `/api/auth/login` | `{email, password}` returns `{token, user}` |
| GET | `/api/auth/me` | The current user |

**Workspaces**

| Method | Path | Description |
|---|---|---|
| GET | `/api/workspaces` | My workspaces |
| POST | `/api/workspaces` | Create a workspace `{name, problem_statement, hackathon_days, start_date?}` |
| POST | `/api/workspaces/join` | Join with `{invite_code}` |
| GET | `/api/workspaces/{id}` | Details: members, roles, blueprint, current day |
| PATCH | `/api/workspaces/{id}` | Update the name, problem statement, days or start date *(owner)* |
| DELETE | `/api/workspaces/{id}` | Delete the workspace *(owner)* |
| PUT | `/api/workspaces/{id}/profile` | Set my `{skills[], experience, interests}` |
| DELETE | `/api/workspaces/{id}/members/{user_id}` | Leave, or remove a member *(owner)* |
| POST | `/api/workspaces/{id}/generate` | **Run the 4-agent planning pipeline** *(owner)* |

**Tasks & progress**

| Method | Path | Description |
|---|---|---|
| GET | `/api/workspaces/{id}/tasks?mine=true` | List tasks (all, or only mine) |
| POST | `/api/workspaces/{id}/tasks` | Create a task |
| PATCH | `/api/tasks/{task_id}` | Update status, day, assignee, priority or blocker note |
| DELETE | `/api/tasks/{task_id}` | Delete a task |
| GET | `/api/workspaces/{id}/progress` | Stats plus the last AI report |
| POST | `/api/workspaces/{id}/progress/analyze` | Run the Progress Monitoring agent |
| POST | `/api/workspaces/{id}/progress/reschedule` | Move overdue tasks forward *(owner)* |

**Tutor & knowledge base**

| Method | Path | Description |
|---|---|---|
| GET | `/api/workspaces/{id}/tutor/messages` | My tutor conversation |
| POST | `/api/workspaces/{id}/tutor/messages` | Ask the tutor `{content}`. Returns the question and the answer with sources. |
| DELETE | `/api/workspaces/{id}/tutor/messages` | Clear my conversation |
| GET | `/api/workspaces/{id}/documents` | List uploaded docs |
| POST | `/api/workspaces/{id}/documents` | Upload a file (multipart: `file`, `track` = frontend / backend / ai / cloud / general) |

**Chat**

| Method | Path | Description |
|---|---|---|
| GET | `/api/workspaces/{id}/chat/messages` | The last 200 messages |
| POST | `/api/workspaces/{id}/chat/summarize` | Post an AI summary of the discussion |
| WS | `/api/workspaces/{id}/chat/ws?token=<jwt>` | Real-time chat (see the message formats below) |

WebSocket messages:
- **Client sends:** `{"content": "..."}` or `{"type": "typing"}`
- **Server sends:** `message`, `presence`, `typing` or `ai_typing` events

**Health**

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | `{status, llm_enabled, llm_model}` |

---

## 12. Project structure

```
chandanst/
├── README.md
├── .gitignore
├── backend/
│   ├── requirements.txt            core Python deps
│   ├── requirements-optional.txt   sentence-transformers, psycopg2
│   ├── .env.example                config template (copy to .env)
│   ├── data/                       auto-created: SQLite DB + FAISS indexes
│   ├── tests/
│   │   └── test_smoke.py           end-to-end API test (offline mode)
│   └── app/
│       ├── main.py                 FastAPI app, CORS, router registration
│       ├── config.py               settings loaded from .env
│       ├── database.py             SQLAlchemy engine/session
│       ├── models.py               User, Workspace, Membership, Task, ChatMessage,
│       │                           TutorMessage, Document
│       ├── schemas.py              API request/response models
│       ├── security.py             password hashing, JWT, membership/owner checks
│       ├── llm.py                  OpenAI-compatible LLM client + structured output
│       ├── agents/
│       │   ├── schemas.py          Pydantic outputs for all agents
│       │   ├── planning.py         LangGraph: Analyzer → Architect → Allocator → Planner
│       │   ├── tutor.py            Personalized Tutor agent (RAG)
│       │   ├── collaboration.py    Group chat assistant + discussion summaries
│       │   ├── progress.py         Progress stats, AI review, rescheduling
│       │   └── heuristics.py       Offline fallbacks for every agent
│       ├── rag/
│       │   └── store.py            extract → chunk → embed → FAISS → retrieve
│       ├── routers/
│       │   ├── auth.py
│       │   ├── workspaces.py       incl. /generate (runs the pipeline)
│       │   ├── tasks.py            tasks + progress endpoints
│       │   ├── tutor.py            tutor + document upload
│       │   └── chat.py             WebSocket chat + @ai + summaries
│       └── knowledge/              built-in tutor material
│           ├── frontend.md  backend.md  ai.md  cloud.md
└── frontend/
    ├── package.json
    ├── vite.config.js              Tailwind plugin + /api proxy to :8000
    ├── index.html
    └── src/
        ├── main.jsx                routes + auth guard
        ├── index.css               Tailwind + theme + markdown styles
        ├── lib/
        │   ├── api.js              axios instance, JWT header, WebSocket URL helper
        │   └── auth.jsx            auth context (login/register/logout)
        ├── pages/
        │   ├── AuthPage.jsx        login / sign up
        │   ├── Dashboard.jsx       workspace list, create, join
        │   └── WorkspacePage.jsx   sidebar layout + tab routes
        └── components/
            ├── ui.jsx              Button, Card, Badge, Input, Markdown, …
            ├── OverviewTab.jsx     problem statement, profile, generate, blueprint
            ├── TeamTab.jsx         roles, responsibilities, learning focus
            ├── TasksTab.jsx        board with one column per day
            ├── TutorTab.jsx        personal AI tutor chat
            ├── ChatTab.jsx         real-time team chat + @ai
            ├── ProgressTab.jsx     analytics + AI review + reschedule
            └── KnowledgeTab.jsx    document upload for RAG
```

---

## 13. Testing

```powershell
cd D:\chandanst\backend
.venv\Scripts\Activate.ps1
pip install pytest httpx
python -m pytest -q
```

The smoke test uses a temporary database and offline mode, so it needs no API key. It covers:

- sign-up for three users, creating a workspace and joining with the invite code
- skills profiles
- the owner-only check on plan generation
- the 4-agent pipeline, checking that roles match skills
- task status updates
- the AI progress review
- document upload with RAG indexing
- a tutor answer that cites the uploaded document
- the WebSocket chat
- the discussion summary
- rejection of an invalid token

The frontend build also works as a compile check: `cd frontend && npm run build`.

---

## 14. Deployment (without containers)

Example using **Render**. AWS Elastic Beanstalk or App Runner work the same way.

**Backend: Web Service**

- Root directory: `backend`
- Build: `pip install -r requirements.txt psycopg2-binary`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Environment:
  - `DATABASE_URL` (Render Postgres)
  - `JWT_SECRET`
  - `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`
  - `CORS_ORIGINS=https://<your-frontend-url>`
- Attach a persistent disk and set `DATA_DIR` to it so the FAISS indexes survive restarts.

**Frontend: Static Site**

- Root directory: `frontend`
- Build: `npm install && npm run build`
- Publish directory: `dist`
- Environment: `VITE_API_URL=https://<your-backend-url>` (it is baked in at build time)
- Add a rewrite rule: `/*` → `/index.html` (needed for client-side routing)

The chat uses `wss://` automatically when the API URL is `https://`.

---

## 15. Troubleshooting

| Problem | Fix |
|---|---|
| `Activate.ps1 cannot be loaded because running scripts is disabled` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again. Or use `.venv\Scripts\activate.bat` in cmd. |
| `uvicorn: command not found` | The venv isn't activated. Activate it, or run `.venv\Scripts\python -m uvicorn app.main:app --reload`. |
| Port 8000 or 5173 is already in use | Stop the other process, or use another port: `uvicorn ... --port 8001`. If you change the backend port, also update `target` in `frontend/vite.config.js`. |
| The frontend loads, but every API call fails or you get "Network Error" | The backend isn't running. Start it and check http://localhost:8000/api/health. |
| `http://127.0.0.1:5173` doesn't load on Windows | Use **http://localhost:5173**. Vite listens on `localhost`, which can resolve to IPv6. |
| Chat shows "reconnecting" | The backend is down or was restarted. The chat reconnects automatically every 2 seconds. |
| Sidebar shows the "Offline AI" badge | `LLM_API_KEY` is empty, or you didn't restart the backend after editing `.env`. |
| Plans look generic or rule-based even with a key | Check the backend terminal for LLM errors such as 401 (bad key), 429 (rate limit) or a wrong model name. Failed agents fall back to offline mode, and the Overview page shows "Some agents ran in offline mode". |
| `pip install faiss-cpu` fails | Use Python 3.10–3.12, 64-bit. The app also works without FAISS: it falls back to NumPy search. |
| Upload says "No text could be extracted" | The PDF is a scanned image. Upload a text-based PDF, or paste the content into a `.md` or `.txt` file. |
| Got logged out unexpectedly | Your token expired, or `JWT_SECRET` changed. Log in again. |
| Want a completely fresh start | Stop the backend, delete `backend/data/`, start again. |
| Background dev servers get killed | Your system ran low on memory. Close other heavy apps and run the servers in your own terminals. |

---

## 16. Known limitations and next steps

These are honest gaps. None of them blocks using the app.

- **No streaming.** Tutor and chat answers appear in full once they are ready, not word by word.
- **Plan generation is one long request.** It takes 20–90 seconds with an LLM. The progress indicator in the UI is a visual estimate, not live status from the server.
- **The chat runs in one process.** WebSocket rooms are kept in memory, so use one Uvicorn worker. Scaling out would need Redis pub/sub.
- **No database migrations.** Tables are created automatically. If you change the models later, delete `backend/data/` or add Alembic.
- **Uploaded documents can't be deleted yet.** There is also no email invites (use invite codes) and no password reset.
- **"Current day" uses the server's date** and the workspace start date. Set the start date correctly on the Overview page.
- **Offline-mode output is basic.** It is meant for demos and development. Use an LLM for real planning quality.
- **Testing is minimal.** There are no frontend unit tests and no CI workflow yet.

Possible next steps:

- streaming responses (SSE)
- live per-agent progress updates while generating
- deleting and re-indexing documents
- GitHub integration to track commits per task
- Alembic migrations
- a GitHub Actions CI pipeline
