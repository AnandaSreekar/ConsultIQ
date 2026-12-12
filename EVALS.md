# ConsultIQ evaluation status

The repository separates deterministic service tests from credentialed model evaluations. The 75-case corpus is in `evaluations/datasets/cases.json`, and `evaluations/runners/full_eval.py` exercises all three HTTP services.

| Area | Executed | Result |
|---|---:|---|
| Knowledge Brain API | 2 | 2 passed |
| Meeting to Scope API | 1 | 1 passed |
| Inbox Agent contract/dataset | 2 | 2 passed |
| Deterministic full corpus (pre-provider change) | 75 | 75 passed (25 per service) |
| Frontend production build | 1 | passed |

The corpus covers normal, ambiguous, adversarial, boundary, and validation cases. The runner was strengthened to require task-specific semantic evidence (including citations, risk/review fields, and meeting outputs), rather than only HTTP success. The post-change live run was interrupted by a Docker/API stall, so no updated passing score is claimed.

Zero-cost provider pilot: a minimal live Groq request succeeded on `openai/gpt-oss-20b` (82 input / 4 output tokens) and `qwen/qwen3.8-27b` (16 input / 2 output tokens). These are connectivity measurements, not task-quality evaluation cases. Total observed provider cost: $0. A two-model quality pilot and full live corpus remain pending after Docker recovery; deterministic or fallback responses must not be counted.

The final workflow probe reached the free-tier rate limit (`HTTP 429`) after successful connectivity and workflow calls. It is recorded as a provider failure, not a passing evaluation. Resume only after the quota window resets, using bounded batches and the saved result files.
