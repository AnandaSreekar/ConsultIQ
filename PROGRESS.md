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
- Rebuilt modified Knowledge and frontend images after the final integration changes. The resumable full sitemap job completed with discovered=1718, downloaded/indexed=1395, failed=323, pending=0; the failed count is retained exactly as reported by the worker and includes retry failures. A real Knowledge query used Groq `openai/gpt-oss-20b`, returned citations, and reported `fastembed-cpu` retrieval. Groq connectivity also succeeded with `qwen/qwen3.8-27b`; measured minimal requests cost $0.
- The CPU semantic backend is `fastembed==0.4.2` using ONNX `BAAI/bge-small-en-v1.5`; its model cache is under the persistent Knowledge data volume. The controlled reindex request caused a worker/API disconnect under resource pressure and was not repeated; health recovered without data loss. Newly indexed content and live queries use the model-backed path, while existing rows not reindexed may still contain legacy vectors.
- Final focused verification before the Docker engine stall: Knowledge pytest 2/2, Inbox Vitest 2/2, Meeting pytest 1/1, and frontend production build passed. The updated full evaluator was audited to assert response semantics and citation/evidence fields, but its live run was interrupted by the Docker/API stall and is not reported as a passing evaluation.
- Docker recovered without destructive reset. Final endpoint checkpoint returned HTTP 200 for Knowledge, Inbox, Meeting, and frontend; Knowledge remained healthy with 1406 indexed articles. The synchronous `/embeddings/reindex` route now returns HTTP 409 and cannot overload the service.
- Post-recovery live workflow probes confirmed Meeting analysis returned the multi-agent timeline and Inbox produced a grounded draft with evidence. A subsequent Knowledge Groq request received HTTP 429 from the free tier; the API now reports this as a retryable `groq_error` rather than mislabeling it as Anthropic.

## Decisions

- Use a lightweight monorepo with FastAPI services, a strict TypeScript service, and a Vite React frontend.
- Keep model access behind provider abstractions so tests can use an explicitly labeled mock provider without presenting mock output as real Claude output.
- Use SQLite with persistent Docker volumes, FastEmbed CPU/ONNX semantic retrieval plus lexical scoring, and an explicitly labeled deterministic hash fallback for development resilience.
- Use Groq through the existing provider abstraction for zero-cost live text calls. Anthropic remains optional; no Anthropic call was made because its key is not configured. No vision-capable Groq model was present in the provider model list, so screenshot vision is not claimed.

## Blockers

- `.env` was checked without exposing the value: `GROQ_API_KEY` is configured and `AI_PROVIDER=groq`. A minimal live Groq request succeeded. Available text models observed were `openai/gpt-oss-20b` and `qwen/qwen3.8-27b`; no vision-capable model was returned. API expenditure is $0.
- The full accessible sitemap discovery returned 1718 URLs. The resumable job completed with 1395 indexed and 0 pending; 323 failures remain recorded for future targeted retry. Screenshot URLs are discovered and deduplicated in article records, but processed screenshots are 0 and no multimodal interpretation is claimed.
- Genuine local semantic retrieval is installed and verified in a live query as `fastembed-cpu`; a full persistent reindex remains incomplete because the controlled reindex endpoint overloaded the worker and was intentionally not retried.
- Docker Desktop/API became unresponsive during the final verification checkpoint after the controlled reindex attempt. No volumes or unrelated containers were removed. The application had recovered health immediately before the later Docker engine stall; a final post-restart health check is still required.
- Real two-model task evaluations were not completed. The previous 75/75 result is deterministic only; the updated runner now checks semantics rather than HTTP success and its post-change live run was interrupted. No mock output is counted as live evaluation.
- The final Groq verification was quota-limited after successful earlier calls. No additional retries were made after the 429, and no live quality score is claimed.
- The optional TypeScript runtime-validation MCP tool was not available after tool search, so equivalent build/test/server/browser smoke checks were run directly.

## Next

## Final UX/reliability pass (2026-12-13)

- Replaced the Human Approvals alert-only flow with inline escalation, Inbox feedback, and Meeting proposal records; added expert-answer, proposal approve/reject, loading, retry, empty-state, and non-blocking toast controls.
- Added structured insufficient-evidence messaging and escalation creation for unsupported Knowledge questions; provider/rate-limit failures remain distinct and retryable.
- Added bounded Knowledge query caching for non-private questions with invalidation after article/expert updates. Private conversation requests remain uncached.
- Improved Meeting classification using retrieved evidence (`Native functionality`, `Configuration required`, `Custom development`, and `Requires clarification`) and made estimate arithmetic follow classification.
- Fixed Meeting export to use the analyzed project ID, require successful analysis, validate HTTP errors/content, and return a proper 404 for missing projects.
- Added button loading/disabled states, visible status colors, keyboard focus states, responsive approval cards, and inline Activity Log feedback. Native alerts were removed from normal workflows.
- Focused verification: frontend production build passed; Knowledge tests 2/2 passed; Meeting tests 1/1 passed after correcting a test-compatible optional model argument. Combined pytest collection remains unsuitable because both test folders use `test_api.py`; they pass when run separately.
- Docker Desktop was unavailable during this local pass, so no local image rebuild was run. Public Render redeployment verification remains required after push.
- After deployment, the unsupported NASA satellite-control question exposed a generic-brand lexical false positive; adding brand/generic retrieval stopwords changed it to `insufficient_evidence` with the required human-review message. A genuine escalation was created and displayed in the public Human Approvals page with status, reason, source, and expert-response control.
- Public post-deploy timings: Knowledge health 826 ms, Inbox health 712 ms, Meeting health 815 ms, Frontend 1133 ms; unsupported query 8045 ms during cold/provider work; cached supported query 692 ms first and 749 ms second with `cache_hit=true`. Meeting analysis completed in 4027 ms and export returned a valid Markdown document.
- Public browser verification confirmed all three services show `ok`, indexed articles display 3, the Human Approvals queue displays the real NASA escalation, and no native browser alert remains in the production bundle.
- Added a reusable dependency-free Markdown renderer that creates React elements without HTML injection. It supports headings, bold text, ordered/unordered lists, links, tables, inline code, and fenced code blocks; only HTTP(S) links are clickable.
- Applied rendered responses to Knowledge answers, Inbox drafts, Meeting timelines/requirements/estimates/proposals, and Human Approval records. Inbox uses a read-only formatted preview by default and reveals its editable textarea only after `Edit & approve`.
- Final frontend production build passed; source audit found no `dangerouslySetInnerHTML` or native `alert()` usage.

- Restart/recover Docker Desktop if needed, verify all four health endpoints, and run the updated live evaluator in bounded Groq batches.
- Retry only the 323 recorded failed sitemap URLs with the persisted job/checkpoint mechanism; do not repeat successful downloads.
- Run the controlled semantic reindex in a worker/background batch after applying a resource limit, then verify persistence after container recreation.
- Supply a vision-capable zero-cost provider or an approved local vision model before claiming screenshot understanding; currently the measured processed count is 0.
