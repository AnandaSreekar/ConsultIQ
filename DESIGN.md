# ConsultIQ design

## Problem

Small software businesses lose time searching product documentation, answering repetitive customer questions, and turning ambiguous meetings into estimates. ConsultIQ keeps evidence, human review, and delivery decisions in one workspace.

## Architecture

The React/Vite frontend calls three independently runnable services. Knowledge Brain owns article records, retrieval, citations, and expert escalation. Inbox Agent calls Knowledge Brain over HTTP and never accesses its database. Meeting to Scope also calls Knowledge Brain over HTTP and returns structured requirements, feasibility, estimates, and an approval-gated proposal.

The current local slice uses SQLite and deterministic lexical/hash retrieval so it is testable without API credits. The Claude provider boundary, persistent asynchronous resumable sitemap ingestion, screenshot hashing and optional Claude vision processing, usage accounting, human escalation, versioned scope records, and server-verified approval streak persistence are implemented. Genuine semantic embedding verification and Claude vision/text quality runs remain credential-dependent. The visible UI marks local service data and simulated delivery clearly.

## Safety and limitations

Inputs are schema-validated, sensitive email categories require review, unsupported knowledge recommends escalation, direct simulated sends require a server-issued draft and either a human approval or eligible autonomy state, and proposals cannot be delivered while in draft. External content and model output are treated as untrusted. The live asynchronous crawl completed with 500 discovered, 487 indexed, 13 failed, and 0 pending. Real Claude calls, genuine semantic embeddings, full vision processing, and two-model quality comparison require credentials/runtime support.
