"""One small interface to a language model. Author: Aviyansh Manchanda.

LLM_PROVIDER=ollama (local) or groq (hosted, needs GROQ_API_KEY). Unset means no model is used.
"""
import json
import os
import urllib.request


def provider():
    name = os.environ.get("LLM_PROVIDER", "").lower()
    if name == "groq" and os.environ.get("GROQ_API_KEY"):
        return "groq"
    return "ollama" if name == "ollama" else None


def complete(system, user, timeout=15):
    """Return the model's text. Raises on any failure; callers fall back to quoting passages."""
    name = provider()
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    headers = {"Content-Type": "application/json", "User-Agent": "JhansaCheck"}
    if name == "groq":
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers["Authorization"] = "Bearer " + os.environ["GROQ_API_KEY"]
        body = {"model": os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b"), "messages": messages, "temperature": 0, "max_tokens": 1500}
    elif name == "ollama":
        url = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434") + "/api/chat"
        body = {"model": os.environ.get("OLLAMA_MODEL", "qwen2.5:3b"), "messages": messages, "stream": False, "options": {"temperature": 0}}
    else:
        raise RuntimeError("No language model configured")
    request = urllib.request.Request(url, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.load(response)
    return data["choices"][0]["message"]["content"] if name == "groq" else data["message"]["content"]
