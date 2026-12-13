from __future__ import annotations
import os
import re
import json
import sqlite3
from pathlib import Path
from typing import Any
import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="ConsultIQ Meeting to Scope", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=[item.strip() for item in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",")], allow_methods=["*"], allow_headers=["*"])
KNOWLEDGE = os.getenv("KNOWLEDGE_API_URL", "http://localhost:8001")
DB = Path(os.getenv("MEETING_DB_PATH", str(Path(__file__).resolve().parents[1] / "projects.db")))
DB.parent.mkdir(parents=True, exist_ok=True)

class ScopeRequest(BaseModel):
    transcript: str = Field(min_length=20, max_length=50000)
    project_id: str = "new-project"

class ApprovalRequest(BaseModel):
    status: str
    reviewer: str = "local-reviewer"
    comments: str = ""

def db() -> sqlite3.Connection:
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, status TEXT, current_version INTEGER, created_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS scope_versions (project_id TEXT, version INTEGER, source_transcript TEXT, payload TEXT, approval_status TEXT, created_at TEXT, PRIMARY KEY(project_id,version))")
    return c

def requirements(text: str) -> list[dict[str, Any]]:
    sentences = [s.strip() for s in re.split(r"[.!?\n]+", text) if len(s.strip()) > 12]
    result = []
    for i, sentence in enumerate(sentences[:100], 1):
        low = sentence.lower()
        if any(word in low for word in ("existing", "built-in", "native", "standard")):
            kind = "Native functionality"
        elif any(word in low for word in ("setting", "configure", "enable", "filter")):
            kind = "Configuration required"
        else:
            kind = "Custom development"
        result.append({"id": f"REQ-{i:03d}", "text": sentence, "classification": kind, "source": sentence, "ambiguous": bool(re.search(r"\b(maybe|might|could|possibly|unclear|tbd)\b", low))})
    return result

def contradictions(reqs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    findings = []
    for index, left in enumerate(reqs):
        left_words = set(re.findall(r"[a-z]{5,}", left["text"].lower()))
        left_negative = bool(re.search(r"\b(no|not|without|never|exclude)\b", left["text"].lower()))
        for right in reqs[index + 1:]:
            right_words = set(re.findall(r"[a-z]{5,}", right["text"].lower()))
            right_negative = bool(re.search(r"\b(no|not|without|never|exclude)\b", right["text"].lower()))
            overlap = left_words & right_words
            if len(overlap) >= 2 and left_negative != right_negative:
                findings.append({"requirements": [left["id"], right["id"]], "reason": "overlapping requirement language has conflicting negation", "overlap": sorted(overlap)})
    return findings

async def feasibility(reqs: list[dict[str, Any]], model_override: str | None = None) -> list[dict[str, Any]]:
    output = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0)) as client:
        for req in reqs:
            headers = {"x-groq-model": model_override} if model_override else {}
            for attempt in range(2):
                try:
                    response = await client.post(f"{KNOWLEDGE}/query", headers=headers, json={"question": req["text"], "top_k": 3})
                    response.raise_for_status()
                    data = response.json()
                    evidence = data.get("evidence", [])
                    classification = req["classification"]
                    if evidence and any(word in req["text"].lower() for word in ("approve", "membership", "built-in", "existing")):
                        classification = "Configuration required" if any(word in req["text"].lower() for word in ("approve", "configure", "setting")) else "Native functionality"
                    req = {**req, "classification": classification, "evidence": evidence, "feasibility": "documented" if data.get("status") == "answered" else "requires clarification"}
                    break
                except (httpx.HTTPError, ValueError):
                    if attempt == 1:
                        req = {**req, "evidence": [], "feasibility": "knowledge service unavailable"}
            output.append(req)
    return output

@app.get('/health')
def health(): return {"status": "ok", "service": "meeting-to-scope", "knowledge_api": KNOWLEDGE}

@app.post('/analyze')
async def analyze(payload: ScopeRequest, groq_model: str | None = Header(default=None, alias="x-groq-model")):
    extracted = requirements(payload.transcript)
    checked = await feasibility(extracted, groq_model) if groq_model else await feasibility(extracted)
    contradiction_findings = contradictions(checked)
    ambiguities = [r["id"] for r in checked if r.get("ambiguous")]
    native = {"Native functionality", "Configuration required"}
    tasks = [{"task_id": f"TASK-{i:03d}", "description": r["text"], "requirement_id": r["id"], "low_hours": 2 if r["classification"] in native else 8, "likely_hours": 4 if r["classification"] in native else 16, "high_hours": 8 if r["classification"] in native else 28, "dependencies": []} for i, r in enumerate(checked, 1)]
    total = {"low": sum(t["low_hours"] for t in tasks), "likely": sum(t["likely_hours"] for t in tasks), "high": sum(t["high_hours"] for t in tasks)}
    result = {"project_id": payload.project_id, "status": "draft", "agent_timeline": ["Transcript Analyst", "Product Feasibility Agent", "Scope Architect", "Estimation Agent", "Proposal and Review Agent"], "requirements": checked, "ambiguities": ambiguities, "contradictions": contradiction_findings, "scope_of_work": {"objective": "Translate the meeting into a feasible delivery plan.", "confirmed_requirements": checked, "exclusions": ["Unapproved changes", "Unspecified third-party fees"], "acceptance_criteria": [f"Validate {r['id']} against a demonstrable test" for r in checked], "open_questions": [r["text"] for r in checked if r["feasibility"] != "documented" or r.get("ambiguous")]}, "estimate": {"tasks": tasks, "total_hours": total}, "proposal": {"title": "ConsultIQ delivery proposal", "summary": "A reviewable, evidence-backed implementation proposal.", "timeline": "To be confirmed after open questions are resolved.", "approval_required": True}, "approval": {"status": "draft", "delivery_allowed": False}}
    c = db(); existing = c.execute("SELECT current_version FROM projects WHERE id=?", (payload.project_id,)).fetchone(); version = (existing[0] + 1) if existing else 1
    c.execute("INSERT INTO projects(id,status,current_version,created_at) VALUES(?,?,?,datetime('now')) ON CONFLICT(id) DO UPDATE SET status=excluded.status,current_version=excluded.current_version", (payload.project_id, "draft", version)); c.execute("INSERT INTO scope_versions(project_id,version,source_transcript,payload,approval_status,created_at) VALUES(?,?,?,?,?,datetime('now'))", (payload.project_id, version, payload.transcript, json.dumps(result), "draft")); c.commit(); c.close()
    result["version"] = version
    return result

@app.get('/projects')
def projects():
    c = db(); result = [dict(r) for r in c.execute("SELECT * FROM projects ORDER BY created_at DESC")]; c.close(); return result

@app.get('/projects/{project_id}/versions')
def versions(project_id: str):
    c = db(); rows = [dict(r) for r in c.execute("SELECT project_id,version,approval_status,created_at FROM scope_versions WHERE project_id=? ORDER BY version", (project_id,))]; c.close(); return rows

@app.post('/projects/{project_id}/approve')
def approve(project_id: str, request: ApprovalRequest):
    if request.status not in {'draft', 'review', 'approved', 'rejected'}: return {"error": "invalid approval status"}
    c = db(); project = c.execute("SELECT current_version FROM projects WHERE id=?", (project_id,)).fetchone()
    if not project: return {"error": "project not found"}
    c.execute("UPDATE projects SET status=? WHERE id=?", (request.status, project_id)); c.execute("UPDATE scope_versions SET approval_status=? WHERE project_id=? AND version=?", (request.status, project_id, project[0])); c.commit(); c.close()
    return {"project_id": project_id, "status": request.status, "delivery_allowed": request.status == 'approved', "reviewer": request.reviewer}

@app.get('/projects/{project_id}/export')
def export_project(project_id: str):
    c = db(); row = c.execute("SELECT payload,version,approval_status FROM scope_versions WHERE project_id=? ORDER BY version DESC LIMIT 1", (project_id,)).fetchone(); c.close()
    if not row: raise HTTPException(status_code=404, detail="project not found; analyze a transcript first")
    payload = json.loads(row[0]); lines = [f"# {payload['proposal']['title']}", "", payload['proposal']['summary'], "", "## Scope of Work", payload['scope_of_work']['objective'], "", "## Requirements"]
    lines.extend(f"- {item['id']}: {item['text']} ({item['classification']})" for item in payload['requirements'])
    lines.extend(["", "## Estimate", f"Low: {payload['estimate']['total_hours']['low']} hours", f"Likely: {payload['estimate']['total_hours']['likely']} hours", f"High: {payload['estimate']['total_hours']['high']} hours", "", f"Approval status: {row[2]}"])
    return {"project_id": project_id, "version": row[1], "approval_status": row[2], "filename": f"{project_id}-scope.md", "markdown": "\n".join(lines)}

@app.post('/projects/{project_id}/follow-up')
async def follow_up(project_id: str, payload: ScopeRequest):
    c = db(); previous = c.execute("SELECT payload FROM scope_versions WHERE project_id=? AND approval_status='approved' ORDER BY version DESC LIMIT 1", (project_id,)).fetchone(); c.close()
    current = await analyze(payload.model_copy(update={"project_id": project_id}), None)
    if not previous: current["change_report"] = {"status": "no_baseline"}; return current
    old = json.loads(previous[0]); old_ids = {r["id"]: r["text"] for r in old.get("requirements", [])}; new_ids = {r["id"]: r["text"] for r in current.get("requirements", [])}
    current["change_report"] = {"added": [{"id": k, "text": v} for k, v in new_ids.items() if k not in old_ids], "removed": [{"id": k, "text": v} for k, v in old_ids.items() if k not in new_ids], "modified": [{"id": k, "before": old_ids[k], "after": v} for k, v in new_ids.items() if k in old_ids and old_ids[k] != v], "requires_requote": True}
    return current
