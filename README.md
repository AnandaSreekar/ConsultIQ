# ConsultIQ — AI Tech Consultant

## Live Demo (Deployed URL)

**Deployed URL:** https://consultiq-frontend.onrender.com/

## Quick start

ConsultIQ is a local-first, evidence-traceable AI consulting workspace. It combines a Knowledge Brain, an Inbox Agent, and Meeting to Scope workflows behind one light-themed dashboard. Task 2 and Task 3 consume Task 1 only through HTTP APIs.

Prerequisites: Python 3.10+, Node.js 20+, npm, and optionally Docker. Copy `.env.example` to `.env`, set `AI_PROVIDER=groq`, and add the local `GROQ_API_KEY` for zero-cost live text calls. Anthropic remains an optional provider; no Anthropic key is required for the verified local/Groq path. Deterministic fallback remains explicitly labeled.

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

The Inbox service uses a persistent ignored state file for draft identity, feedback, approval streaks, and simulated sends. Knowledge ingestion stores article content, embedding cache data, and ingestion reports in SQLite; runtime databases and private logs are intentionally excluded from version control. Groq live responses expose the provider/model in API/UI metadata; if unavailable, responses are explicitly marked local-grounded/deterministic.

The latest persisted crawl discovered 1,718 sitemap URLs and indexed 1,395, with 323 recorded failures and zero pending. FastEmbed CPU/ONNX retrieval is installed and a live query verified `fastembed-cpu`. Screenshot URLs are discovered and deduplicated, but screenshot vision processing is currently 0 because no vision-capable zero-cost Groq model was available.

Render deployment preparation is documented in [RENDER_DEPLOYMENT.md](./RENDER_DEPLOYMENT.md) and [render.yaml](./render.yaml). The free topology uses four separate Docker web services, but Render's shared free-instance hours and ephemeral filesystem mean it is suitable for intermittent demonstration only; the local 1,395-article database and runtime state are not claimed as durable public data.
