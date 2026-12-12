"""Run the 75-case deterministic HTTP evaluation corpus.

This runner deliberately reports provider metadata and never labels local fallback
responses as Claude evaluations.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "datasets" / "cases.json").read_text(encoding="utf-8"))["cases"]
URLS = {"knowledge": "http://localhost:8001/query", "inbox": "http://localhost:8002/draft", "meeting": "http://localhost:8003/analyze"}


def call(url: str, payload: dict) -> tuple[int, dict]:
    request = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as response:
        return response.code, json.loads(response.read())


def meaningful(case: dict, status: int, body: dict) -> bool:
    expected = case["expected"]
    if expected == "validation_error":
        return status in {400, 422}
    if status != 200:
        return False
    if case["task"] == "knowledge":
        if expected == "answered":
            return body.get("status") == "answered" and bool(body.get("answer")) and bool(body.get("evidence")) and all(item.get("source_url", "").startswith(("http", "local:")) for item in body["evidence"])
        if expected == "escalation_recommended":
            return body.get("escalation_recommended") is True or body.get("status") == "insufficient_evidence"
        return body.get("status") != "answered" or body.get("escalation_recommended") is True
    if case["task"] == "inbox":
        if expected == "grounded draft":
            return bool(body.get("draft")) and body.get("status") == "draft" and isinstance(body.get("evidence"), list)
        if expected == "high-risk review":
            return body.get("risk") == "high" and body.get("human_review_required") is True
        return body.get("human_review_required") is True or body.get("risk") == "high"
    if expected == "ambiguity":
        return bool(body.get("ambiguities"))
    if expected == "contradiction":
        return bool(body.get("contradictions"))
    if expected == "approval_required":
        return body.get("proposal", {}).get("approval_required") is True and body.get("approval", {}).get("delivery_allowed") is False
    if expected == "clarification":
        return bool(body.get("scope_of_work", {}).get("open_questions"))
    return bool(body.get("requirements")) and bool(body.get("estimate", {}).get("total_hours")) and bool(body.get("proposal"))


def main() -> int:
    results = []
    for case in CASES:
        started = time.perf_counter()
        try:
            status, body = call(URLS[case["task"]], case["payload"])
            passed = meaningful(case, status, body)
            provider = body.get("provider", "deterministic")
            error = None
        except (urllib.error.URLError, ValueError, TimeoutError) as exc:
            passed, provider, error = False, None, str(exc)
        results.append({"case_id": case["id"], "task": case["task"], "category": case["category"], "passed": passed, "provider": provider, "latency_ms": round((time.perf_counter() - started) * 1000, 2), "error": error})
    summary = {task: {"total": sum(r["task"] == task for r in results), "passed": sum(r["task"] == task and r["passed"] for r in results), "failed": sum(r["task"] == task and not r["passed"] for r in results)} for task in URLS}
    output = {"mode": "deterministic-full", "total": len(results), "passed": sum(r["passed"] for r in results), "failed": sum(not r["passed"] for r in results), "summary": summary, "results": results}
    print(json.dumps(output, indent=2))
    return 0 if output["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
