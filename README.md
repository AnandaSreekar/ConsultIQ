# ConsultIQ — AI Tech Consultant

ConsultIQ is a local-first, evidence-traceable AI consulting workspace. It combines a Knowledge Brain, an Inbox Agent, and Meeting to Scope workflows behind one light-themed dashboard. Task 2 and Task 3 consume Task 1 only through HTTP APIs.

## Quick start

Prerequisites: Python 3.10+, Node.js 20+, npm, and optionally Docker. Copy `.env.example` to `.env` and add `ANTHROPIC_API_KEY` only if Claude calls are desired. The local mock provider keeps development and tests deterministic.

```powershell
.\scripts\start.ps1
```

Docker Compose is the reproducible startup path:

```powershell
docker compose up --build
```

Or run services separately: `python -m uvicorn task1-knowledge-brain.app.main:app --port 8001` is not valid because of the hyphenated folder; use the provided script or run from each service directory. API docs are at `http://localhost:8001/docs`, `http://localhost:8002`, and `http://localhost:8003/docs`; the frontend is at `http://localhost:5173`.

## Tests

```powershell
python -m pytest task1-knowledge-brain/tests task3-meeting-to-scope/tests
cd task2-inbox-agent; npm install; npm test
cd ..\frontend; npm install; npm run build
cd ..; python evaluations/runners/smoke_eval.py
python evaluations/runners/full_eval.py
```

This repository reports real execution results in `PROGRESS.md` and keeps external crawl/model evaluation status explicit.

The Inbox service uses a persistent ignored state file for draft identity, feedback, approval streaks, and simulated sends. Knowledge ingestion stores article content and ingestion reports in SQLite; runtime databases and private logs are intentionally excluded from version control. Claude is optional: without `ANTHROPIC_API_KEY`, responses are explicitly marked local-grounded/deterministic.
