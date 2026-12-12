# ConsultIQ design

## Problem

Small software businesses lose time searching product documentation, answering repetitive customer questions, and turning ambiguous meetings into estimates. ConsultIQ keeps evidence, human review, and delivery decisions in one workspace.

## Architecture

The React/Vite frontend calls three independently runnable services. Knowledge Brain owns article records, retrieval, citations, and expert escalation. Inbox Agent calls Knowledge Brain over HTTP and never accesses its database. Meeting to Scope also calls Knowledge Brain over HTTP and returns structured requirements, feasibility, estimates, and an approval-gated proposal.

The current slice uses SQLite, hybrid lexical/FastEmbed CPU/ONNX retrieval, and a labeled hash fallback so it remains testable without API credits. The Groq provider boundary, optional Claude provider, persistent asynchronous resumable sitemap ingestion, screenshot hashing, usage accounting, human escalation, versioned scope records, and server-verified approval streak persistence are implemented. The visible UI marks provider/model, local fallback data, and simulated delivery clearly.

## Safety and limitations

Inputs are schema-validated, sensitive email categories require review, unsupported knowledge recommends escalation, direct simulated sends require a server-issued draft and either a human approval or eligible autonomy state, and proposals cannot be delivered while in draft. External content and model output are treated as untrusted. The live asynchronous crawl completed with 1,718 discovered, 1,395 indexed, 323 recorded failures, and 0 pending. Groq text connectivity and CPU semantic retrieval are verified; vision processing and two-model task-quality evaluation remain unclaimed until a bounded run is completed.
