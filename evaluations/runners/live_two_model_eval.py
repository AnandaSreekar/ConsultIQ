"""Resumable, sequential two-model Groq evaluation.

The runner uses the existing 75-case corpus and the service APIs. Each request
passes the selected model through ``X-Groq-Model``; the Knowledge service and
the dependent Inbox/Meeting services forward it to Groq. Results are written
after every case, so a rate-limit or process interruption can be resumed.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

from full_eval import CASES, URLS, meaningful


def call(url: str, payload: dict, model: str) -> tuple[int, dict]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "X-Groq-Model": model},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as response:
        try:
            return response.code, json.loads(response.read())
        except ValueError:
            return response.code, {"error": response.reason}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--limit", type=int, default=None, help="case count per model; omit for all 75")
    parser.add_argument("--output", default="evaluations/results/live-two-model.json")
    args = parser.parse_args()
    cases = CASES[: args.limit] if args.limit else CASES
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        state = json.loads(output_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        state = {"mode": "live-groq-two-model", "results": []}
    completed = {(item["model"], item["case_id"]) for item in state.get("results", [])}

    for model in args.models:
        for case in cases:
            key = (model, case["id"])
            if key in completed:
                continue
            started = time.perf_counter()
            result = {"model": model, "case_id": case["id"], "task": case["task"], "category": case["category"]}
            try:
                status, body = call(URLS[case["task"]], case["payload"], model)
                result.update({
                    "status_code": status,
                    "passed": meaningful(case, status, body),
                    "provider": body.get("provider", "unknown"),
                    "reported_model": body.get("model"),
                    "usage": body.get("usage"),
                    "error": body.get("error"),
                })
            except (urllib.error.URLError, TimeoutError, ValueError) as exc:
                result.update({"status_code": None, "passed": False, "provider": None, "error": str(exc)})
            result["latency_ms"] = round((time.perf_counter() - started) * 1000, 2)
            state["results"].append(result)
            state["results"].sort(key=lambda item: (item["model"], item["case_id"]))
            state["completed"] = len(state["results"])
            state["cost_usd"] = 0
            output_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
            print(json.dumps(result), flush=True)

    state["summary"] = {
        model: {
            "total": sum(item["model"] == model for item in state["results"]),
            "passed": sum(item["model"] == model and item["passed"] for item in state["results"]),
            "failed": sum(item["model"] == model and not item["passed"] for item in state["results"]),
        }
        for model in args.models
    }
    output_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    return 0 if all(item["failed"] == 0 for item in state["summary"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
