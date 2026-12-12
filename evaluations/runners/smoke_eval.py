"""Small, credential-free HTTP smoke evaluator for the three local services."""
from __future__ import annotations

import json
import time
import urllib.request

CASES = [
    ("knowledge", "http://localhost:8001/query", {"question": "How do I enable member search filters?"}),
    ("inbox", "http://localhost:8002/draft", {"subject": "Search filters", "body": "How do I enable member search filters?"}),
    ("meeting", "http://localhost:8003/analyze", {"project_id": "eval-project", "transcript": "Client needs website search filters and a mobile experience."}),
]

def main() -> int:
    results = []
    for case_id, url, payload in CASES:
        started = time.perf_counter()
        request = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                body = json.loads(response.read())
            results.append({"case_id": case_id, "passed": response.status == 200, "latency_ms": round((time.perf_counter() - started) * 1000, 2), "provider": body.get("provider", "deterministic"), "error": None})
        except Exception as exc:
            results.append({"case_id": case_id, "passed": False, "latency_ms": round((time.perf_counter() - started) * 1000, 2), "error": str(exc)})
    print(json.dumps({"mode": "deterministic-smoke", "results": results}, indent=2))
    return 0 if all(item["passed"] for item in results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
