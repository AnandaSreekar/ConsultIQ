# ConsultIQ evaluation framework

`datasets/` contains synthetic cases and `runners/` contains deterministic HTTP evaluation utilities. Live Claude evaluation is opt-in and must use a configured API key, a bounded case count, and recorded model/latency/token/cost metadata. The current repository has completed deterministic smoke checks but has not claimed live model scores.

Planned coverage is 25 cases per service for 75 total cases, with separate held-out cases, citation validity, grounding, safety, scope arithmetic, approval enforcement, and change detection checks.
