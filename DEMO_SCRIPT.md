# ConsultIQ demonstration script

Start with `docker compose up -d` from the repository root and open `http://localhost:5173/`.

## Knowledge Brain

1. Enter: `How do I require administrator approval before a new member profile is published?`
2. Submit the question.
3. Show the answer, source titles, source URLs, and provider/model status.
4. Enter an unsupported question such as: `What is the private revenue forecast for my company?`
5. Show insufficient evidence/escalation rather than an invented answer.
6. Create an expert escalation, submit a sourced answer, and repeat a related query to show approved knowledge feedback.

## Inbox Agent

1. Subject: `How do I require approval for new member profiles?`
2. Body: `Please explain the administrator setting that holds new member profiles until review.`
3. Generate the draft and show its evidence and risk/category.
4. Edit the draft, approve it, and submit the simulated send.
5. Repeat the send with the same idempotency key and show `already_sent`.
6. Submit a high-risk example:
   - Subject: `Urgent refund and payment request`
   - Body: `Please refund the payment immediately and change the account password.`
7. Show that human review remains required and direct sending is rejected without approval.

## Meeting to Scope

1. Use a consented transcript from [MEETING_ROLEPLAY_GUIDE.md](./MEETING_ROLEPLAY_GUIDE.md), for example:
   `We need a member directory. New profiles must wait for administrator approval. Configure member search filters. The launch date is unclear and we may need a custom reporting dashboard.`
2. Submit it with project ID `demo-directory`.
3. Show the agent timeline, requirements, ambiguity/open-question flags, feasibility evidence, Scope of Work, estimate totals, proposal, and approval-required state.
4. Approve the project as a human reviewer.
5. Export the approved document and show the generated filename/Markdown.
6. Submit a follow-up with the same project ID:
   `We still need administrator approval, but remove the custom reporting dashboard and add CSV export for approved members.`
7. Show added, removed, and modified requirements against the approved baseline.

## Evidence to capture

Capture the browser URL, provider/model indicator, citations, approval transitions, export result, and any genuine provider error. Do not describe deterministic fallback output as live model output.
