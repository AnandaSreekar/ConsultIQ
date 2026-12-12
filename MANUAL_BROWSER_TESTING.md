# Manual browser testing

Open `http://localhost:5173/` after `docker compose up -d`.

1. Confirm the dashboard loads without a console/network error.
2. Knowledge: submit the approval-setting question and verify a non-empty answer with clickable citations. Submit an unsupported question and verify an escalation/insufficient-evidence state.
3. Expert feedback: open escalation, submit an approved answer, and verify it appears in the knowledge/activity view.
4. Inbox: generate a draft, edit it, approve it, reject a separate draft, and verify the status changes. Try sending the same draft twice and verify idempotent feedback.
5. Inbox safeguards: submit the refund/password example and verify high-risk human review cannot be bypassed. Check the approval streak and verify it does not advance from a client-supplied delivery flag.
6. Meeting: submit the demo transcript, inspect requirements and estimate arithmetic, approve the project, export the document, then submit the follow-up and inspect the change report.
7. Activity/evaluations: verify loading, empty, error, provider/model, and evaluation panels render without claiming unavailable live metrics.
8. Refresh the page and confirm state remains available. Do not delete Docker volumes during this check.

Record pass/fail, URL, timestamp, and a short observation for each step. Browser automation was unavailable during the final handover, so these are student-executed checks rather than claimed automated browser results.
