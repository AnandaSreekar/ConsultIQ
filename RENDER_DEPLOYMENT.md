# Render deployment configuration

GitHub repository: `https://github.com/AnandaSreekar/ConsultIQ`

The blueprint is [render.yaml](./render.yaml). It defines four independent Docker web services in Oregon on the Free plan:

| Service | Root directory | Dockerfile | Health path | Required environment |
|---|---|---|---|---|
| `consultiq-knowledge` | `task1-knowledge-brain` | `Dockerfile` | `/health` | `PORT=10000`, `AI_PROVIDER=groq`, `GROQ_MODEL=openai/gpt-oss-20b`, secret `GROQ_API_KEY`, `FRONTEND_ORIGIN=https://consultiq-frontend.onrender.com`, `ALLOW_INGESTION=false`, `RATE_LIMIT_PER_MINUTE=30`, `KNOWLEDGE_DB_PATH=/tmp/knowledge.db`, `EMBEDDING_CACHE_PATH=/tmp/embedding-cache`, `MAX_OUTPUT_TOKENS=800` |
| `consultiq-inbox` | `task2-inbox-agent` | `Dockerfile` | `/health` | `PORT=10000`, `FRONTEND_ORIGIN=https://consultiq-frontend.onrender.com`, `KNOWLEDGE_API_URL=https://consultiq-knowledge.onrender.com`, `INBOX_STATE_FILE=/tmp/inbox-state.json` |
| `consultiq-meeting` | `task3-meeting-to-scope` | `Dockerfile` | `/health` | `PORT=10000`, `FRONTEND_ORIGIN=https://consultiq-frontend.onrender.com`, `KNOWLEDGE_API_URL=https://consultiq-knowledge.onrender.com`, `MEETING_DB_PATH=/tmp/projects.db` |
| `consultiq-frontend` | `frontend` | `Dockerfile` | `/` | `PORT=10000`, `VITE_KNOWLEDGE_URL=https://consultiq-knowledge.onrender.com`, `VITE_INBOX_URL=https://consultiq-inbox.onrender.com`, `VITE_MEETING_URL=https://consultiq-meeting.onrender.com` |

Set `GROQ_API_KEY` only in Render’s secret environment-variable field. Never put it in `render.yaml`, GitHub, frontend variables, or browser code.

## Deployment order

1. Create/deploy `consultiq-knowledge` and set its secret key.
2. Deploy `consultiq-inbox` and `consultiq-meeting` after the Knowledge URL responds to `/health`.
3. Deploy `consultiq-frontend` after the three API URLs exist.
4. Open the frontend URL and verify the browser workflows manually.

## Free-tier feasibility

Render Free web services provide 512 MB RAM and 0.1 CPU, spin down after inactivity, use ephemeral filesystems, and share 750 instance-hours per workspace each month. Four continuously active services would require about 2,880 hours in a 30-day month, so the complete topology cannot remain continuously awake at $0. Use it for intermittent demonstrations or deploy only the services needed for a particular demo. The FastEmbed model download, SQLite databases, ingestion data, Inbox state, and Meeting state are not durable on Free Render. The deployed Knowledge service therefore starts with its image/database seed and must not claim the local 1,395-article volume is deployed.

`ALLOW_INGESTION=false` prevents public visitors from starting expensive crawling jobs. Knowledge requests are also bounded to 30 per minute per client IP, and Groq output tokens are capped at 800. These are basic quota guards, not a replacement for authentication or production abuse protection. A production deployment requiring durable knowledge, always-on APIs, or persistent user state needs a paid disk/database or an external free database whose current terms are independently verified.

The frontend writes its three HTTPS backend URLs into `dist/runtime-config.js` when the container starts. This avoids relying on Vite build-time injection, which is not guaranteed by Render's Docker build environment. The public image includes a small, cited deployment seed for member approvals, member search, and email notifications; the full local crawl remains local because Render Free storage is ephemeral.

## Local validation

```powershell
docker compose config
docker compose build knowledge inbox meeting frontend
docker compose up -d
```

The local `.env` remains the only place for the development Groq secret and is ignored by Git.
