# ConsultIQ progress

Updated: 2026-12-12

## Status

Phase 0 through Dockerized integration and the current implementation slice are implemented.

## Completed

- Confirmed Python 3.10, Node.js v24.21.0, npm 11.19.0, Git 2.52.0, and Docker 29.7.2 are available.
- Created persistent implementation instructions in `AGENTS.md`.
- Created this progress tracker.
- Added a runnable monorepo scaffold with local startup and Docker Compose configuration.
- Implemented the Knowledge Brain FastAPI API with SQLite persistence, seeded evidence, grounded query responses, escalation resolution, article indexing, metrics, and ingestion status endpoints.
- Implemented the Inbox Agent TypeScript HTTP service with Zod validation, Task 1 HTTP retrieval, risk-aware drafts, simulated outbox labeling, and feedback endpoint.
- Implemented the Meeting to Scope FastAPI service with transcript extraction, Task 1 HTTP feasibility calls, structured scope/estimate/proposal output, and approval gating.
- Implemented a responsive light React dashboard with service health, knowledge query, and operational cards.
- TypeScript build and Vitest passed; frontend production build passed; Knowledge Brain tests passed; Meeting to Scope tests passed.
- Verified Docker Desktop daemon connectivity with Docker 29.7.2 and Docker Compose v5.4.0.
- Confirmed unrelated running containers use ports 8080 and 5432; ConsultIQ ports 5173, 8001, 8002, and 8003 were free before startup.
- Added local ignored `.env`, frontend Dockerfile, health-gated Compose dependencies, and built all four images successfully.
- Started the four ConsultIQ services and verified all health endpoints, Knowledge query, Inbox draft, Meeting analysis, and frontend HTTP 200.
- Added Anthropic Messages API integration with model/usage persistence and explicit `local-grounded` behavior when the key is absent.
- Added bounded sitemap crawling with nested sitemap support, article extraction, persisted ingestion reports, screenshot hashing, and optional Claude vision processing.
- Added the required 50 synthetic email dataset and persistent Inbox feedback/streak logic with the twenty-consecutive-approval threshold.
- Added persistent Meeting projects, scope versions, approval gating, and follow-up change reports.
- Added a deterministic HTTP smoke evaluator; 3/3 cases passed with measured latencies of 25.28 ms, 23.49 ms, and 56.9 ms.
- Expanded the frontend into workflow views for Knowledge Brain, Inbox Agent, Meeting to Scope, approvals, evaluations, activity, and settings, all using backend HTTP data.
- Fixed Inbox duplicate-feedback isolation by scoping duplicate detection to the feedback category; the live boundary check now confirms 19 approvals are not eligible, the 20th is eligible, duplicates do not advance the streak, edits reset it, and idempotent sends return `already_sent`.
- Added a regression test confirming the synthetic email dataset contains all 50 cases; Inbox build and Vitest now pass 2/2.
- Re-ran focused verification: Knowledge 2/2, Inbox 2/2, Meeting 1/1, and frontend production build passed.
- Re-ran the deterministic HTTP evaluator: 3/3 passed; current observed latencies were Knowledge 64.89 ms, Inbox 99.3 ms, and Meeting 337.39 ms.
- Ran the configured sitemap ingestion against the live support sitemap with a 10-page bound: 10 discovered, 10 processed, 0 failed. The implementation now uses a stdlib-backed parser compatible with the minimal Docker image.
- Extended Meeting to Scope extraction to 100 transcript segments with ambiguity flags, overlapping-negation contradiction findings, and open-question propagation; Meeting tests remain green and the rebuilt service is healthy.
- Added server-issued draft persistence, draft-ID keyed feedback, delivery-qualified approval streaks, duplicate neutrality, risk matching, and direct-send bypass rejection to Inbox; live verification passed the 19/20 boundary and restart-safe state path.
- Added a 75-case evaluation corpus and reusable HTTP runner covering 25 cases per service across normal, ambiguous, adversarial, boundary, and validation categories; deterministic result: 75/75 passed.
- Browser-verified Knowledge query with citation, Inbox grounded draft and approval feedback, and Meeting transcript analysis with the multi-agent timeline. Fixed CORS and rebuilt the frontend image after detecting the issue in browser console.
- Updated README, DESIGN, EVALS, and AI_LOG with actual implementation and verification status.
- Fixed browser CORS failures across all APIs and verified the browser workflows for Knowledge citations, Inbox draft approval, and Meeting analysis.
- Added named Docker volumes and configurable database/state paths for Knowledge, Inbox, and Meeting; an actual Inbox streak persisted across container restart (`before_restart=1`, `after_restart=1`).
- Re-populated the durable Knowledge volume with the bounded pilot: ingestion status is completed with discovered=10, processed=10, failed=0, pending=0; current indexed_articles=12 including the two seed articles, processed_screenshots=0, and api_cost_usd=0.
- Replaced synchronous ingestion with a persistent asynchronous job/checkpoint worker: immediate job response was 177 ms; the live 500-page job discovered 500, downloaded 487, indexed 487, failed 13 after retries, and finished with 0 pending. Job status, cancellation, resume, content hashes, deduplication, nested sitemap traversal, bounded concurrency, and incremental skipping are persisted in the Knowledge volume.
- Tightened Inbox autonomy: client-supplied delivery flags no longer advance approval streaks; only a server-verified simulated `/send` event can qualify an unchanged, normal-risk approved draft. Duplicate feedback/send requests remain idempotent.
- Follow-up scope comparison now uses the latest approved version as its baseline rather than the latest draft.
- Rebuilt modified Knowledge, Inbox, and frontend images; all four containers remain healthy/running. Focused tests remain green: Knowledge 2/2, Inbox 2/2, Meeting 1/1, frontend production build passed.

## Decisions

- Use a lightweight monorepo with FastAPI services, a strict TypeScript service, and a Vite React frontend.
- Keep model access behind provider abstractions so tests can use an explicitly labeled mock provider without presenting mock output as real Claude output.
- Use SQLite and local deterministic retrieval components for development-first reliability.

## Blockers

- `.env` was checked without exposing the value: `ANTHROPIC_API_KEY` is absent/empty, so no real Claude request, model comparison, vision batch, or Claude cost measurement was possible.
- The completed 500-page job had 13 failed URLs; those URL-level failures are persisted for retry/resume. Screenshot discovery is stored with articles, but no screenshot vision calls have been completed because the Anthropic key is absent.
- Retrieval currently has a deterministic local fallback and persisted hash vectors; genuine sentence-transformer embedding verification remains pending an embedding provider/runtime decision.
- The optional TypeScript runtime-validation MCP tool was not available after tool search, so equivalent build/test/server/browser smoke checks were run directly.

## Next

- Configure a valid Anthropic key and verify available model identifiers with a bounded, low-cost request.
- Run the full sitemap and screenshot batch, then record actual Claude quality, latency, token, and cost measurements.
- Configure a valid Anthropic key and approved model/budget, then run bounded Claude text/vision workflows and two-model comparison measurements.
- Install/enable a genuine local embedding runtime, then re-index cached content and verify paraphrase retrieval.
