from __future__ import annotations

import hashlib
import base64
import json
import os
import sqlite3
import asyncio
import time
import uuid
import xml.etree.ElementTree as ET
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from bs4 import BeautifulSoup
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

try:
    from fastembed import TextEmbedding
except ImportError:
    TextEmbedding = None

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.getenv("KNOWLEDGE_DB_PATH", str(ROOT / "knowledge.db")))
DB.parent.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="ConsultIQ Knowledge Brain", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=[item.strip() for item in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",")], allow_methods=["*"], allow_headers=["*"])

_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def public_rate_limit(request: Request, call_next):
    """Bound public request volume so a free deployment cannot drain API quota."""
    if request.url.path == "/health":
        return await call_next(request)
    limit = max(1, int(os.getenv("RATE_LIMIT_PER_MINUTE", "30")))
    key = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = _rate_buckets[key]
    while bucket and now - bucket[0] >= 60:
        bucket.popleft()
    if len(bucket) >= limit:
        return JSONResponse(status_code=429, content={"detail": "rate limit exceeded; retry later"})
    bucket.append(now)
    return await call_next(request)


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=10)
    conversation: list[dict[str, str]] = Field(default_factory=list)


class ArticleIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1)
    source_url: str = "local://seed"
    category: str = "General"
    folder: str = "General"
    screenshot_urls: list[str] = Field(default_factory=list)


class IngestionRequest(BaseModel):
    sitemap_url: str | None = None
    max_pages: int = Field(default=100000, ge=1, le=100000)
    concurrency: int = Field(default=3, ge=1, le=10)
    resume: bool = True
    incremental: bool = True


_semantic_model: Any = None
_query_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_QUERY_CACHE_TTL = max(1, int(os.getenv("QUERY_CACHE_TTL_SECONDS", "300")))

def hash_embedding(text: str, dimensions: int = 32) -> list[float]:
    vector = [0.0] * dimensions
    for token in text.lower().split():
        digest = hashlib.sha256(token.encode()).digest()
        vector[int.from_bytes(digest[:2], "big") % dimensions] += 1.0
    norm = sum(value * value for value in vector) ** 0.5 or 1.0
    return [round(value / norm, 6) for value in vector]


def semantic_embedding(text: str) -> list[float]:
    """Return genuine CPU sentence embeddings when the optional model is available."""
    global _semantic_model
    if TextEmbedding is not None:
        if _semantic_model is None:
            _semantic_model = TextEmbedding(model_name=os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"), cache_dir=os.getenv("EMBEDDING_CACHE_PATH", "/data/embedding-cache"))
        return semantic_embeddings([text])[0]
    return hash_embedding(text)


def semantic_embeddings(texts: list[str]) -> list[list[float]]:
    global _semantic_model
    if TextEmbedding is None:
        return [hash_embedding(text) for text in texts]
    if _semantic_model is None:
        _semantic_model = TextEmbedding(model_name=os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"), cache_dir=os.getenv("EMBEDDING_CACHE_PATH", "/data/embedding-cache"))
    return [[round(float(value), 8) for value in vector] for vector in _semantic_model.embed(texts)]


def storage_embedding(text: str) -> list[float]:
    # Do not block service startup on a first-time model download. Existing rows
    # are upgraded lazily when semantic retrieval is explicitly requested.
    return semantic_embedding(text) if _semantic_model is not None else hash_embedding(text)


def cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


def conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS articles (id TEXT PRIMARY KEY, title TEXT, content TEXT, source_url TEXT, category TEXT, folder TEXT, screenshots TEXT, hash TEXT, active INTEGER DEFAULT 1, updated_at TEXT)")
    try:
        c.execute("ALTER TABLE articles ADD COLUMN embedding TEXT")
    except sqlite3.OperationalError:
        pass
    c.execute("CREATE TABLE IF NOT EXISTS escalations (id INTEGER PRIMARY KEY AUTOINCREMENT, question TEXT, reason TEXT, status TEXT DEFAULT 'open', answer TEXT, created_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS ingestion_state (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS usage (id INTEGER PRIMARY KEY AUTOINCREMENT, model TEXT, input_tokens INTEGER, output_tokens INTEGER, estimated_cost_usd REAL, created_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS screenshot_descriptions (content_hash TEXT PRIMARY KEY, url TEXT, description TEXT, status TEXT, created_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS ingestion_jobs (id TEXT PRIMARY KEY, status TEXT, sitemap_url TEXT, created_at TEXT, updated_at TEXT, discovered INTEGER DEFAULT 0, downloaded INTEGER DEFAULT 0, indexed INTEGER DEFAULT 0, skipped INTEGER DEFAULT 0, failed INTEGER DEFAULT 0, pending INTEGER DEFAULT 0, cancel_requested INTEGER DEFAULT 0, error TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS ingestion_urls (job_id TEXT, url TEXT, status TEXT, attempts INTEGER DEFAULT 0, content_hash TEXT, article_id TEXT, last_error TEXT, updated_at TEXT, PRIMARY KEY(job_id,url))")
    c.commit()
    return c


def seed() -> None:
    c = conn()
    for article in [
        ArticleIn(title="Managing member search", content="Use the admin dashboard's Members > Search settings to enable filters. Save changes and test the mobile layout.", source_url="https://support.brilliantdirectories.com/article/member-search", category="Features", folder="Members"),
        ArticleIn(title="Manually approve new member signups", content="For a membership plan, open Finance > Membership Plans, edit the plan, and in Signups & Upgrades set After Sign Up, Set Account Status As to On Hold, Requires Admin Approval. To approve a pending signup, open Members > Search Members, use Actions > Quick Edit, change Account Status to Active Account, and save. The member remains hidden while On Hold. Source summary from the Brilliant Directories support documentation.", source_url="https://support.brilliantdirectories.com/support/solutions/articles/12000010781", category="Members", folder="Approvals"),
        ArticleIn(title="Configuring email notifications", content="Open Settings > Email Notifications, select the event, and save. Verify the sender domain before enabling customer delivery.", source_url="https://support.brilliantdirectories.com/article/email-notifications", category="Settings", folder="Notifications"),
    ]:
        article_upsert(c, article)
    c.commit()
    c.close()


def article_upsert(c: sqlite3.Connection, a: ArticleIn) -> str:
    digest = hashlib.sha256(f"{a.title}\n{a.content}".encode()).hexdigest()
    article_id = digest[:16]
    c.execute("INSERT INTO articles(id,title,content,source_url,category,folder,screenshots,hash,updated_at,embedding) VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,content=excluded.content,source_url=excluded.source_url,category=excluded.category,folder=excluded.folder,screenshots=excluded.screenshots,hash=excluded.hash,updated_at=excluded.updated_at,active=1,embedding=excluded.embedding", (article_id, a.title, a.content, a.source_url, a.category, a.folder, "|".join(a.screenshot_urls), digest, datetime.now(timezone.utc).isoformat(), json.dumps(storage_embedding(f"{a.title} {a.content}"))))
    return article_id


def invalidate_query_cache() -> None:
    _query_cache.clear()


async def claude_generate(system: str, user: str, model_override: str | None = None) -> tuple[str, dict[str, Any]]:
    """Use the configured zero-cost provider, retaining Anthropic compatibility."""
    provider = os.getenv("AI_PROVIDER", "anthropic").strip().lower()
    if provider == "groq":
        key = os.getenv("GROQ_API_KEY", "").strip()
        if not key:
            raise RuntimeError("GROQ_API_KEY is not configured")
        model = model_override or os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
        body = {"model": model, "max_tokens": int(os.getenv("MAX_OUTPUT_TOKENS", "800")), "temperature": 0, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": f"Bearer {key}", "content-type": "application/json"}, json=body)
            response.raise_for_status(); data = response.json()
        usage = data.get("usage", {}); input_tokens, output_tokens = int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))
        c = conn(); c.execute("INSERT INTO usage(model,input_tokens,output_tokens,estimated_cost_usd,created_at) VALUES(?,?,?,?,?)", (model, input_tokens, output_tokens, 0, datetime.now(timezone.utc).isoformat())); c.commit(); c.close()
        return str(data.get("choices", [{}])[0].get("message", {}).get("content", "")), {"provider": "groq", "model": model, "input_tokens": input_tokens, "output_tokens": output_tokens, "estimated_cost_usd": 0}
    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not configured")
    model = os.getenv("ANTHROPIC_FAST_MODEL", "claude-3-5-haiku-latest")
    body = {"model": model, "max_tokens": int(os.getenv("MAX_OUTPUT_TOKENS", "1200")), "system": system, "messages": [{"role": "user", "content": user}]}
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post("https://api.anthropic.com/v1/messages", headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}, json=body)
        response.raise_for_status()
        data = response.json()
    usage = data.get("usage", {})
    input_tokens, output_tokens = int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))
    c = conn(); c.execute("INSERT INTO usage(model,input_tokens,output_tokens,estimated_cost_usd,created_at) VALUES(?,?,?,?,?)", (model, input_tokens, output_tokens, input_tokens * 0.000001 + output_tokens * 0.000005, datetime.now(timezone.utc).isoformat())); c.commit(); c.close()
    text = "".join(part.get("text", "") for part in data.get("content", []) if part.get("type") == "text")
    return text, {"provider": "anthropic", "model": model, "input_tokens": input_tokens, "output_tokens": output_tokens}


async def describe_screenshot(url: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        response = await client.get(url); response.raise_for_status()
    digest = hashlib.sha256(response.content).hexdigest()
    c = conn(); cached = c.execute("SELECT description,status FROM screenshot_descriptions WHERE content_hash=?", (digest,)).fetchone(); c.close()
    if cached: return {"url": url, "content_hash": digest, "description": cached[0], "status": "cached"}
    media_type = response.headers.get("content-type", "image/png").split(";", 1)[0]
    description = "Screenshot downloaded; Claude vision processing is pending because no configured key is available."
    status = "pending"
    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if key:
        body = {"model": os.getenv("ANTHROPIC_VISION_MODEL", os.getenv("ANTHROPIC_FAST_MODEL", "claude-3-5-haiku-latest")), "max_tokens": 500, "messages": [{"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": media_type, "data": base64.b64encode(response.content).decode()}}, {"type": "text", "text": "Describe only visible interface labels, controls, navigation, settings, and error messages. Mark uncertain details as uncertain."}]}]}
        async with httpx.AsyncClient(timeout=45) as client:
            vision = await client.post("https://api.anthropic.com/v1/messages", headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}, json=body); vision.raise_for_status(); data = vision.json()
        description = "".join(part.get("text", "") for part in data.get("content", []) if part.get("type") == "text"); status = "processed"
    c = conn(); c.execute("INSERT INTO screenshot_descriptions(content_hash,url,description,status,created_at) VALUES(?,?,?,?,?)", (digest, url, description, status, datetime.now(timezone.utc).isoformat())); c.commit(); c.close()
    return {"url": url, "content_hash": digest, "description": description, "status": status}


def _xml_locations(text: str) -> list[str]:
    root = ET.fromstring(text)
    return [node.text.strip() for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "loc" and node.text and node.text.strip()]


def _job(job_id: str) -> dict[str, Any]:
    c = conn(); row = c.execute("SELECT * FROM ingestion_jobs WHERE id=?", (job_id,)).fetchone(); c.close()
    return dict(row) if row else {"id": job_id, "status": "unknown"}


def _update_job(job_id: str, **values: Any) -> None:
    if not values: return
    c = conn(); values["updated_at"] = datetime.now(timezone.utc).isoformat()
    assignments = ",".join(f"{key}=?" for key in values)
    c.execute(f"UPDATE ingestion_jobs SET {assignments} WHERE id=?", (*values.values(), job_id)); c.commit(); c.close()


async def _discover_sitemaps(client: httpx.AsyncClient, root_url: str) -> tuple[list[str], list[dict[str, str]]]:
    queue, visited, pages, failures = [root_url], set(), [], []
    while queue:
        sitemap = queue.pop(0)
        if sitemap in visited: continue
        visited.add(sitemap)
        try:
            response = await client.get(sitemap); response.raise_for_status()
            locations = _xml_locations(response.text)
            nested = [u for u in locations if u.lower().endswith(('.xml', '.xml.gz')) or 'sitemap' in u.lower()]
            queue.extend(u for u in nested if u not in visited)
            pages.extend(u for u in locations if u not in nested and u.startswith(('http://', 'https://')))
        except Exception as exc:
            failures.append({"url": sitemap, "error": str(exc)})
    return list(dict.fromkeys(pages)), failures


async def _crawl_job(job_id: str, request: IngestionRequest) -> None:
    sitemap_url = request.sitemap_url or os.getenv("KNOWLEDGE_SITEMAP_URL", "https://support.brilliantdirectories.com/support/sitemap.xml")
    report: dict[str, Any] = {"status": "running", "job_id": job_id, "sitemap_url": sitemap_url, "discovered": 0, "downloaded": 0, "indexed": 0, "skipped": 0, "processed": 0, "failed": 0, "pending": 0, "failures": []}
    _update_job(job_id, status="running")
    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers={"User-Agent": "ConsultIQ-KnowledgeBot/0.1"}) as client:
            urls, sitemap_failures = await _discover_sitemaps(client, sitemap_url)
            article_urls = urls[:request.max_pages]
            report["failures"].extend(sitemap_failures)
            report["discovered"] = len(article_urls)
            _update_job(job_id, discovered=len(article_urls), pending=len(article_urls), error=None)
            c = conn()
            for url in article_urls:
                c.execute("INSERT OR IGNORE INTO ingestion_urls(job_id,url,status,updated_at) VALUES(?,?,?,?)", (job_id, url, "pending", datetime.now(timezone.utc).isoformat()))
            c.commit(); c.close()

            semaphore = asyncio.Semaphore(request.concurrency)
            async def process(url: str) -> None:
                async with semaphore:
                    state = _job(job_id)
                    if state.get("cancel_requested"): return
                    for attempt in range(1, 4):
                        try:
                            page = await client.get(url, timeout=20); page.raise_for_status()
                            digest = hashlib.sha256(page.text.encode()).hexdigest()
                            c = conn(); old = c.execute("SELECT hash FROM articles WHERE source_url=? AND active=1", (url,)).fetchone()
                            c.execute("UPDATE ingestion_urls SET status=?,attempts=?,content_hash=?,updated_at=? WHERE job_id=? AND url=?", ("downloaded", attempt, digest, datetime.now(timezone.utc).isoformat(), job_id, url)); c.commit(); c.close()
                            report["downloaded"] += 1
                            if request.incremental and old and old[0] == digest:
                                report["skipped"] += 1
                            else:
                                soup = BeautifulSoup(page.text, "html.parser")
                                for tag in soup.select("script,style,nav,footer,header"): tag.decompose()
                                main = soup.select_one("main,article") or soup.body
                                content = " ".join(main.stripped_strings) if main else ""
                                title = (soup.title.get_text(" ", strip=True) if soup.title else url.rsplit("/", 1)[-1])[:300]
                                if not content: raise ValueError("page has no extractable content")
                                screenshots = [img.get("src") for img in soup.find_all("img") if img.get("src") and img.get("src").startswith("http")]
                                c = conn(); article_id = article_upsert(c, ArticleIn(title=title, content=content[:100000], source_url=url, screenshot_urls=list(dict.fromkeys(screenshots)))); c.execute("UPDATE ingestion_urls SET status='indexed',article_id=?,updated_at=? WHERE job_id=? AND url=?", (article_id, datetime.now(timezone.utc).isoformat(), job_id, url)); c.commit(); c.close(); report["indexed"] += 1
                            report["pending"] = max(0, report["discovered"] - report["indexed"] - report["skipped"] - report["failed"])
                            _update_job(job_id, downloaded=report["downloaded"], indexed=report["indexed"], skipped=report["skipped"], failed=report["failed"], pending=report["pending"])
                            return
                        except Exception as exc:
                            c = conn(); c.execute("UPDATE ingestion_urls SET status=?,attempts=?,last_error=?,updated_at=? WHERE job_id=? AND url=?", ("retrying" if attempt < 3 else "failed", attempt, str(exc), datetime.now(timezone.utc).isoformat(), job_id, url)); c.commit(); c.close()
                            if attempt == 3:
                                report["failed"] += 1; report["failures"].append({"url": url, "error": str(exc)}); report["pending"] = max(0, report["pending"] - 1); _update_job(job_id, failed=report["failed"], pending=report["pending"])
                            else: await asyncio.sleep(0.5 * (2 ** (attempt - 1)))
            await asyncio.gather(*(process(url) for url in article_urls))
            report["processed"] = report["indexed"]
            report["status"] = "cancelled" if _job(job_id).get("cancel_requested") else "completed"
    except Exception as exc:
        report["status"] = "failed"; report["error"] = str(exc)
    c = conn(); c.execute("INSERT INTO ingestion_state(key,value) VALUES('last_report',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (json.dumps(report),)); c.execute("UPDATE ingestion_jobs SET status=?,error=?,updated_at=? WHERE id=?", (report["status"], report.get("error"), datetime.now(timezone.utc).isoformat(), job_id)); c.commit(); c.close()


@app.on_event("startup")
def startup() -> None:
    seed()


@app.get("/health")
def health() -> dict[str, Any]:
    c = conn(); count = c.execute("SELECT COUNT(*) FROM articles WHERE active=1").fetchone()[0]; c.close()
    provider = os.getenv("AI_PROVIDER", "anthropic").lower()
    active_provider = provider if provider in {"groq", "anthropic"} else "local-grounded"
    return {"status": "ok", "service": "knowledge-brain", "indexed_articles": count, "provider": active_provider}


@app.post("/query")
async def query(req: QueryRequest, request: Request) -> dict[str, Any]:
    cache_key = json.dumps({"question": req.question.strip(), "top_k": req.top_k, "provider": os.getenv("AI_PROVIDER", "anthropic"), "model": request.headers.get("x-groq-model")}, sort_keys=True)
    cache_allowed = not req.conversation and request.headers.get("x-no-cache", "").lower() != "true"
    if cache_allowed:
        cached = _query_cache.get(cache_key)
        if cached and time.monotonic() - cached[0] < _QUERY_CACHE_TTL:
            return {**cached[1], "cache_hit": True}
        _query_cache.pop(cache_key, None)
    c = conn(); stopwords = {"what", "how", "the", "is", "are", "can", "does", "do", "for", "and", "with", "from", "this", "that", "brilliant", "directories", "provide", "built", "built-in", "integration"}; terms = [t.lower().strip("?!.,") for t in req.question.split() if len(t) > 2 and t.lower() not in stopwords]
    try:
        query_vector = semantic_embedding(req.question)
        embedding_provider = "fastembed-cpu" if _semantic_model is not None else "hash-fallback"
    except Exception:
        query_vector = hash_embedding(req.question); embedding_provider = "hash-fallback"
    rows = c.execute("SELECT * FROM articles WHERE active=1").fetchall(); c.close()
    scored = []
    for row in rows:
        haystack = f"{row['title']} {row['content']}".lower()
        lexical = sum(1 for term in terms if term in haystack)
        semantic = cosine(query_vector, json.loads(row["embedding"] or "[]"))
        score = round(lexical + semantic, 4)
        if lexical > 0 and score > 0: scored.append((score, row))
    scored.sort(key=lambda x: x[0], reverse=True)
    evidence = [{"article_id": r["id"], "title": r["title"], "excerpt": r["content"], "source_url": r["source_url"], "screenshot_urls": r["screenshots"].split("|") if r["screenshots"] else [], "score": s} for s, r in scored[:req.top_k]]
    if not evidence:
        result = {"status": "insufficient_evidence", "answer": "I couldn't find sufficient information in the available documentation. This question requires human review.", "evidence": [], "escalation_recommended": True}
        if cache_allowed: _query_cache[cache_key] = (time.monotonic(), result)
        return result
    grounded_context = "\n".join(f"[{item['title']}] {item['excerpt']} Source: {item['source_url']}" for item in evidence)
    try:
        answer, usage = await claude_generate("Answer only from the supplied evidence. Cite source URLs inline. If evidence is insufficient, say so.", f"Question: {req.question}\nEvidence:\n{grounded_context}", request.headers.get("x-groq-model"))
    except RuntimeError as exc:
        answer, usage = "Based on the indexed documentation: " + " ".join(item["excerpt"] for item in evidence[:2]), {"provider": "local-grounded", "reason": str(exc)}
    except httpx.HTTPError as exc:
        configured_provider = os.getenv("AI_PROVIDER", "anthropic").strip().lower()
        configured_model = os.getenv("GROQ_MODEL") if configured_provider == "groq" else os.getenv("ANTHROPIC_FAST_MODEL")
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        result = {"status": "provider_error", "answer": "The AI provider could not complete this request. Please retry; no model answer was generated.", "evidence": evidence, "provider": f"{configured_provider}_error", "model": configured_model, "error_code": "rate_limited" if status_code == 429 else "provider_unavailable", "retryable": status_code == 429 or status_code is None, "escalation_recommended": False}
        return result
    result = {"status": "answered", "answer": answer, "evidence": evidence, "provider": usage.get("provider", "local-grounded"), "model": usage.get("model"), "embedding_provider": embedding_provider, "usage": usage, "escalation_recommended": False, "cache_hit": False}
    if cache_allowed: _query_cache[cache_key] = (time.monotonic(), result)
    return result


@app.post("/articles")
def add_article(article: ArticleIn) -> dict[str, str]:
    c = conn(); article_id = article_upsert(c, article); c.commit(); c.close(); invalidate_query_cache(); return {"id": article_id, "status": "indexed"}


@app.post("/embeddings/reindex")
def reindex_embeddings() -> dict[str, Any]:
    # Full synchronous reindexing previously made the health endpoint unresponsive.
    # New and changed articles are embedded during ingestion; bulk repair must use a
    # bounded background worker rather than this request path.
    raise HTTPException(status_code=409, detail="bulk synchronous reindexing disabled; use resumable ingestion batches")


@app.get("/articles")
def articles() -> list[dict[str, Any]]:
    c = conn(); rows = [dict(r) for r in c.execute("SELECT id,title,source_url,category,folder,updated_at FROM articles WHERE active=1 ORDER BY updated_at DESC")]; c.close(); return rows


@app.post("/screenshots/process")
async def process_screenshot(payload: dict[str, str]) -> dict[str, Any]:
    url = payload.get("url", "").strip()
    if not url.startswith(("https://", "http://")): raise HTTPException(400, "a valid http(s) image URL is required")
    try: return await describe_screenshot(url)
    except (httpx.HTTPError, ValueError) as exc: raise HTTPException(502, f"screenshot processing failed: {exc}") from exc


@app.post("/escalations")
def create_escalation(payload: dict[str, str]) -> dict[str, Any]:
    question = payload.get("question", "").strip()
    if not question: raise HTTPException(400, "question is required")
    c = conn(); existing = c.execute("SELECT * FROM escalations WHERE question=? AND status='open'", (question,)).fetchone()
    if existing: result = dict(existing)
    else:
        cur = c.execute("INSERT INTO escalations(question,reason,created_at) VALUES(?,?,?)", (question, payload.get("reason", "insufficient evidence"), datetime.now(timezone.utc).isoformat())); c.commit(); result = {"id": cur.lastrowid, "question": question, "status": "open"}
    c.close(); return result


@app.get("/escalations")
def escalations() -> list[dict[str, Any]]:
    c = conn(); result = [dict(r) for r in c.execute("SELECT * FROM escalations ORDER BY created_at DESC")]; c.close(); return result


@app.post("/escalations/{escalation_id}/resolve")
def resolve(escalation_id: int, payload: dict[str, str]) -> dict[str, Any]:
    answer = payload.get("answer", "").strip()
    if not answer: raise HTTPException(400, "answer is required")
    c = conn(); row = c.execute("SELECT question FROM escalations WHERE id=?", (escalation_id,)).fetchone()
    if not row: raise HTTPException(404, "escalation not found")
    c.execute("UPDATE escalations SET answer=?,status='resolved' WHERE id=?", (answer, escalation_id)); c.commit(); c.close()
    add_article(ArticleIn(title=f"Expert answer: {row['question'][:80]}", content=answer, source_url=f"local://expert/{escalation_id}", category="Expert knowledge"))
    invalidate_query_cache()
    return {"id": escalation_id, "status": "resolved"}


@app.get("/metrics")
def metrics() -> dict[str, Any]:
    c = conn(); result = {"indexed_articles": c.execute("SELECT COUNT(*) FROM articles WHERE active=1").fetchone()[0], "pending_escalations": c.execute("SELECT COUNT(*) FROM escalations WHERE status='open'").fetchone()[0], "processed_screenshots": c.execute("SELECT COUNT(*) FROM screenshot_descriptions WHERE status='processed'").fetchone()[0], "api_cost_usd": c.execute("SELECT COALESCE(SUM(estimated_cost_usd),0) FROM usage").fetchone()[0], "provider": os.getenv("AI_PROVIDER", "anthropic") if os.getenv("AI_PROVIDER", "anthropic") != "anthropic" or os.getenv("ANTHROPIC_API_KEY") else "local-grounded", "model": os.getenv("GROQ_MODEL") if os.getenv("AI_PROVIDER", "").lower() == "groq" else os.getenv("ANTHROPIC_FAST_MODEL")}; c.close(); return result


jobs: dict[str, asyncio.Task] = {}

@app.post("/ingestion/run")
async def ingestion(request: IngestionRequest = IngestionRequest()) -> dict[str, Any]:
    if os.getenv("ALLOW_INGESTION", "true").lower() != "true":
        raise HTTPException(403, "ingestion is disabled on the public deployment")
    sitemap_url = request.sitemap_url or os.getenv("KNOWLEDGE_SITEMAP_URL", "https://support.brilliantdirectories.com/support/sitemap.xml")
    job_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat(); c = conn(); c.execute("INSERT INTO ingestion_jobs(id,status,sitemap_url,created_at,updated_at,pending) VALUES(?,?,?,?,?,0)", (job_id, "queued", sitemap_url, now, now)); c.commit(); c.close()
    jobs[job_id] = asyncio.create_task(_crawl_job(job_id, request))
    return {"job_id": job_id, "status": "queued", "sitemap_url": sitemap_url}


@app.get("/ingestion/status")
def ingestion_status(job_id: str | None = None) -> dict[str, Any]:
    c = conn(); row = c.execute("SELECT * FROM ingestion_jobs WHERE id=?" if job_id else "SELECT * FROM ingestion_jobs ORDER BY created_at DESC LIMIT 1", (job_id,) if job_id else ()).fetchone(); c.close()
    if row: return dict(row)
    return {"status": "idle", "last_run": None, "discovered": 0, "processed": 0, "failed": 0, "pending": 0}

@app.post("/ingestion/{job_id}/cancel")
def cancel_ingestion(job_id: str) -> dict[str, Any]:
    if _job(job_id).get("status") in {"unknown", "completed", "failed", "cancelled"}: raise HTTPException(404, "active ingestion job not found")
    _update_job(job_id, cancel_requested=1); return _job(job_id)

@app.post("/ingestion/{job_id}/resume")
async def resume_ingestion(job_id: str, request: IngestionRequest = IngestionRequest()) -> dict[str, Any]:
    old = _job(job_id)
    if old.get("status") not in {"cancelled", "failed"} and not (old.get("status") == "running" and old.get("cancel_requested")):
        raise HTTPException(409, "job is not resumable")
    return await ingestion(request.model_copy(update={"sitemap_url": old.get("sitemap_url")}))
