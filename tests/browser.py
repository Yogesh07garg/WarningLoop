"""Run from root with python -m tests.browser."""

import os
import tempfile
import threading
import time

import uvicorn
from playwright.sync_api import sync_playwright

from backend import main

os.environ["LOCAL_DRILL"] = "1"
with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
    main.db = temp + "/browser.db"
    server = uvicorn.Server(
        uvicorn.Config(main.app, host="127.0.0.1", port=18091, log_level="error")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    assert server.started
    browser = pw.chromium.launch(channel="msedge")

    def page(role, width):
        p = browser.new_page(viewport={"width": width, "height": 820})
        p.set_default_timeout(8000)
        p.goto("http://127.0.0.1:18091")
        p.get_by_text(role, exact=True).click()
        p.locator("fieldset").wait_for()
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        return p

    h = page("household", 360)
    c = page("coordinator", 1440)
    h.get_by_text("Request help").click()
    h.get_by_text("Open requests · Blankets").wait_for()
    h.get_by_role("button", name="Confirm receipt").click()
    h.get_by_text("Receipt confirmed").wait_for()
    c.get_by_text("H-001 · Received", exact=False).wait_for()
    c.get_by_text("Build proposal").click()
    c.on("dialog", lambda d: d.accept())
    c.get_by_text("Approve exercise").click()
    c.get_by_text("Approved exercise").wait_for()
    w = page("volunteer", 360)
    w.get_by_text("Reached", exact=True).click()
    c.get_by_text("Contact · Reached").wait_for()
    c.get_by_text("Blankets · Record fulfillment").wait_for()
    print(
        "Desktop Edge 360/1440 synthetic help, receipt, proposal, approval, contact, open assistance verified"
    )
    browser.close()
    server.should_exit = True
    thread.join(5)
