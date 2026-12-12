# ConsultIQ submission checklist

## Startup

1. Copy `.env.example` to `.env` if needed.
2. Set `AI_PROVIDER=groq`, `GROQ_API_KEY`, and a currently available `GROQ_MODEL`.
3. Run `docker compose up -d`.
4. Verify `http://localhost:8001/health`, `http://localhost:8002/health`, `http://localhost:8003/health`, and `http://localhost:5173/`.

The Knowledge data, FastEmbed cache, Inbox state, and Meeting projects use named Docker volumes. Do not use `docker compose down -v`.

## Demonstration sequence

1. Ask a Knowledge question and show cited evidence.
2. Escalate an unsupported question and submit an approved expert answer.
3. Create an Inbox draft, edit or reject it, then demonstrate approval and duplicate-send protection.
4. Show the category-specific approval streak and human-review restriction for high-risk mail.
5. Submit a transcript, show feasibility, Scope of Work, estimate arithmetic, and proposal approval.
6. Approve the project, export the document, then submit a follow-up transcript and show added/removed/modified requirements against the approved baseline.
7. Show ingestion progress, provider/model status, activity logs, and evaluation results.

## Student-dependent evidence

- Record and submit an authentic meeting recording/transcript supplied by the student; do not use fabricated role-play evidence.
- Provide one genuine example where the student rejected or corrected an AI suggestion, including the original suggestion and the student’s correction.
- Confirm the assignment’s AI-provider policy. Claude support remains in the code, but Groq is the verified zero-cost alternative and no Claude compliance claim should be made without a valid Claude run.

## Evaluation resume

After the Groq free-tier quota resets, run the existing bounded evaluator from the repository root and save each result immediately. The previous 75/75 score is deterministic; it must remain separate from live model scores. Do not count fallback or mock responses as live evaluations.

## Publication and history

- Confirm `.env`, databases, caches, `node_modules`, and virtual environments are ignored.
- Review `git status` and `git ls-files` for project-only contents.
- Publish only the isolated ConsultIQ repository, not the parent Desktop repository.
- Do not push until the student authorizes the remote and confirms the final submission branch.
- Export the AI coding history/chat transcript required by the course platform separately; do not commit private session attachments or credentials.
