"""API tests. Author: Aviyansh Manchanda."""
import pytest
from fastapi.testclient import TestClient

import app as server

client = TestClient(server.app)


@pytest.fixture(autouse=True)
def reset_limit():
    server.hits.clear()


def test_check():
    r = client.post("/api/check", json={"text": "Share your OTP immediately or your card is blocked"})
    assert r.status_code == 200 and r.json()["verdict"] != "no warning signs found"
    assert r.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("body,status", [(b"{", 400), (b"{}", 400), (b'{"text": 5}', 400), (b'{"text": "  "}', 400),
                                         (b'{"text": "\\ud800"}', 400), (b"[" * 20000, 400), (b"x" * 40000, 413)])
def test_bad_input(body, status):
    assert client.post("/api/check", content=body).status_code == status


def test_too_long():
    assert client.post("/api/check", json={"text": "a" * 4001}).status_code == 413


def test_rate_limit():
    codes = [client.post("/api/check", json={"text": "hi"}).status_code for _ in range(server.LIMIT + 1)]
    assert codes[-1] == 429 and set(codes[:-1]) == {200}


@pytest.mark.parametrize("path,kind", [("/", "text/html"), ("/check.js", "text/javascript"), ("/check.html", "text/html"), ("/paid.html", "text/html"),
                                       ("/vendor/tesseract.min.js", "text/javascript"), ("/icon.svg", "image/svg+xml"), ("/style.css", "text/css"),
                                       ("/accuracy.html", "text/html"), ("/metrics.json", "application/json")])
def test_static_types(path, kind):
    r = client.get(path)
    assert r.status_code == 200 and r.headers["content-type"].startswith(kind)


def test_no_source_files_served():
    for path in ("/app.py", "/../app.py", "/%2e%2e/app.py"):
        assert client.get(path).status_code == 404


def test_hindi_reply_and_citations():
    r = client.post("/api/check", json={"text": "Share your OTP now or your account is blocked", "lang": "hi"}).json()
    assert r["verdict_label"] != r["verdict"]
    ids = {s["id"] for s in r["explanation"]["sources"]}
    assert ids and all(c["cite"] in ids for c in r["explanation"]["claims"])


def test_ask_refuses_off_topic():
    assert client.post("/api/ask", json={"question": "how do I cook rice"}).json()["refused"]


@pytest.mark.parametrize("day,first", [("2026-12-31", "rbi_third"), ("2027-01-01", "rbi26_third")])
def test_paid_uses_rules_for_the_date(day, first):
    r = client.post("/api/paid", json={"method": "upi", "date": day, "amount": "900"}).json()
    assert r["rules"][0]["cite"] == first and "900" in r["draft"]


@pytest.mark.parametrize("body", [{}, {"method": "upi", "date": "no"}, {"method": "x", "date": "2026-01-01"},
                                  {"method": "upi", "date": "2026-01-01", "amount": "abc"}])
def test_paid_bad_input(body):
    assert client.post("/api/paid", json=body).status_code == 400
