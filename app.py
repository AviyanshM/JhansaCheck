"""JhansaCheck web API. Author: Aviyansh Manchanda.

Submitted text is analysed in memory and never stored or logged. It leaves the server
only if the user ticks the AI box and an LLM provider is configured.
"""
import json
import mimetypes
import os
import time
from collections import deque
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from jhansacheck import llm, paid
from jhansacheck.analyze import analyse
from jhansacheck.explain import TYPE_QUERY, explain
from jhansacheck.i18n import localise
from jhansacheck.model import Classifier
from jhansacheck.retrieval import Retriever
from jhansacheck.similar import Examples

# Windows can map .js to text/plain through the registry, so set types explicitly.
for ext, kind in ((".js", "text/javascript"), (".css", "text/css"), (".json", "application/json"), (".svg", "image/svg+xml"),
                  (".wasm", "application/wasm"), (".gz", "application/gzip")):
    mimetypes.add_type(kind, ext)

MAX_CHARS = 4000
MAX_BODY = 32_000
LIMIT, WINDOW = 30, 60
PUBLIC = Path(__file__).resolve().parent / "public"
HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self' blob:; connect-src 'self' data: blob:; "
        "img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"),
}

app = FastAPI(title="JhansaCheck", docs_url=None, redoc_url=None, openapi_url=None)
classifier = Classifier()  # fails at start-up with a clear message if the model is missing
retriever = Retriever()
examples = Examples()
hits = {}


def client_ip(request):
    if os.environ.get("VERCEL"):  # the proxy sets this header; locally it could be forged
        return request.headers.get("x-real-ip", "unknown")
    return request.client.host if request.client else "unknown"


def limited(ip, now=None):
    now = time.monotonic() if now is None else now
    if len(hits) > 5000:
        hits.clear()
    q = hits.setdefault(ip, deque())
    while q and now - q[0] > WINDOW:
        q.popleft()
    if len(q) >= LIMIT:
        return True
    q.append(now)
    return False


def error(status, message):
    return JSONResponse({"error": message}, status_code=status)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.update(HEADERS)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/health")
def health():
    return {"ok": True, "llm": llm.provider()}


async def read_body(request):
    """Return (data, None) or (None, error response). Applies the rate and size limits."""
    if limited(client_ip(request)):
        return None, error(429, "Too many checks. Wait a minute and try again.")
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY:
            return None, error(413, "That is too long to check.")
    try:
        data = json.loads(body)
        assert isinstance(data, dict)
        json.dumps(data, ensure_ascii=False).encode("utf-8")
    except (ValueError, TypeError, AssertionError, RecursionError):
        return None, error(400, "Send a JSON object.")
    return data, None


def clean_text(data, key):
    text = data.get(key)
    if not isinstance(text, str):
        return None, error(400, f'Send JSON like {{"{key}": "..."}}.')
    text = text.strip()
    if not text:
        return None, error(400, "Paste a message first.")
    if len(text) > MAX_CHARS:
        return None, error(413, f"Keep it under {MAX_CHARS} characters.")
    return text, None


def options(data):
    return "hi" if data.get("lang") == "hi" else "en", data.get("use_ai") is True


@app.post("/api/check")
async def check(request: Request):
    data, problem = await read_body(request)
    if problem:
        return problem
    text, problem = clean_text(data, "text")
    if problem:
        return problem
    lang, use_ai = options(data)
    result = analyse(classifier, text)
    flagged = result["verdict"] != "no warning signs found"
    kind = result["scam_type"]
    result["explanation"] = None
    result["similar"] = []
    if flagged:
        query = f"{TYPE_QUERY.get(kind, '')} {text}"
        result["explanation"] = await run_in_threadpool(explain, retriever, query, lang, use_ai, text)
        result["similar"] = examples.search(text)
    return localise(result, lang)


@app.post("/api/ask")
async def ask(request: Request):
    data, problem = await read_body(request)
    if problem:
        return problem
    question, problem = clean_text(data, "question")
    if problem:
        return problem
    lang, use_ai = options(data)
    return await run_in_threadpool(explain, retriever, question, lang, use_ai)


@app.post("/api/paid")
async def after_payment(request: Request):
    data, problem = await read_body(request)
    if problem:
        return problem
    method, amount = data.get("method"), str(data.get("amount") or "").strip()
    try:
        when = date.fromisoformat(data.get("date"))
    except (TypeError, ValueError):
        return error(400, "Pick the date of the payment.")
    if method not in paid.METHODS:
        return error(400, "Pick how you paid.")
    if amount and not (amount.isdigit() and len(amount) <= 9):
        return error(400, "Enter the amount as a whole number.")
    return paid.guide(retriever, method, when, amount, options(data)[0])


if PUBLIC.is_dir():
    @app.get("/")
    def home():
        return FileResponse(PUBLIC / "index.html")

    app.mount("/", StaticFiles(directory=PUBLIC), name="public")
