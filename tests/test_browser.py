"""One real-browser run, including screenshot OCR. Author: Aviyansh Manchanda."""
import os
import socket
import threading
import time

import pytest

sync_api = pytest.importorskip("playwright.sync_api")
uvicorn = pytest.importorskip("uvicorn")


@pytest.fixture(scope="module")
def site():
    from app import app
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True


@pytest.fixture(scope="module")
def page():
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
        except Exception as exc:
            pytest.skip(f"No browser: {exc}")
        yield browser.new_page(viewport={"width": 1100, "height": 900})
        browser.close()


def test_site(site, page, tmp_path):
    problems = []
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on("console", lambda m: m.type == "error" and problems.append(m.text))
    shots = os.environ.get("SHOTS")
    snap = lambda name: shots and page.screenshot(path=f"{shots}/{name}.png", full_page=True)

    page.goto(site)
    page.wait_for_selector("#stats .stat")
    snap("home")

    page.goto(site + "/check.html")
    page.click("[data-ex=kyc]")
    page.click("#go")
    page.wait_for_selector("#result h2")
    assert "Likely scam" in page.inner_text("#result")
    snap("check")
    page.click("[data-lang=hi]")
    page.wait_for_selector("#result h2:has-text('धोखाधड़ी')")

    # Draw a message into an image, then read it back with the in-browser OCR.
    image = tmp_path / "sms.png"
    other = page.context.browser.new_page()
    other.set_content("<body style='font:28px Arial;padding:30px;width:700px'>Your electricity will be disconnected tonight. Call 9876543210 immediately.</body>")
    other.screenshot(path=str(image))
    other.close()
    page.fill("#text", "")
    page.set_input_files("#shot", str(image))
    for _ in range(360):  # polled from Python: the site's CSP rightly forbids eval
        if len(page.input_value("#text")) > 20:
            break
        time.sleep(0.25)
    assert "disconnected" in page.input_value("#text")

    page.fill("#question", "Can police arrest someone on a video call?")
    page.click("#ask button")
    page.wait_for_selector("#answer li")

    page.goto(site + "/paid.html")
    page.click("#form button[type=submit]")
    page.wait_for_selector("#result pre")
    snap("paid")

    page.goto(site + "/accuracy.html")
    page.wait_for_selector("#report table")
    snap("accuracy")
    page.set_viewport_size({"width": 390, "height": 800})
    for path in ("/", "/check.html", "/paid.html", "/accuracy.html"):
        page.goto(site + path)
        page.wait_for_load_state("networkidle")
        assert page.evaluate("document.documentElement.scrollWidth") <= 390, path
    page.goto(site)
    page.wait_for_selector("#stats .stat")
    snap("mobile")
    assert not problems, problems
