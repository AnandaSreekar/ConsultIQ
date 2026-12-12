# Technical interview preparation

- Architecture: React/Vite frontend; three independently runnable services; Task 2 and Task 3 call Task 1 over HTTP and never share its database.
- Grounding: Knowledge responses return evidence records with source URLs; insufficient evidence recommends escalation.
- Safety: external text, email, transcript, and model output are untrusted; sensitive inbox categories require review; direct sends require a server-issued draft and eligible state.
- Learning: feedback is persisted by draft ID; only unchanged, delivery-qualified normal-risk approvals advance the streak; duplicates are neutral and corrections reset it.
- Reliability: SQLite and JSON state are mounted through named Docker volumes; ingestion reports persist checkpoint/status data.
- Evaluation: 75 deterministic HTTP cases pass, split 25 per service. Claude evaluations are intentionally not reported without a valid key.
- Tradeoff: local lexical/hash retrieval keeps development reproducible, while genuine semantic embeddings and Claude vision are optional provider-backed extensions.
