# ConsultIQ evaluation status

The repository separates deterministic service tests from credentialed model evaluations. The 75-case corpus is in `evaluations/datasets/cases.json`, and `evaluations/runners/full_eval.py` exercises all three HTTP services.

| Area | Executed | Result |
|---|---:|---|
| Knowledge Brain API | 2 | 2 passed |
| Meeting to Scope API | 1 | 1 passed |
| Inbox Agent contract/dataset | 2 | 2 passed |
| Deterministic full corpus | 75 | 75 passed (25 per service) |
| Frontend production build | 1 | passed |

The full deterministic run covered normal, ambiguous, adversarial, boundary, and validation cases: 75/75 passed (25 per service). No Claude quality, latency, token, or cost result is reported because `.env` contains no key; two-model Claude comparison and held-out live scoring remain pending rather than being fabricated.
