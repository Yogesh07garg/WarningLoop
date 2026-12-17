"""Run from root with python -m tests.screens final."""

import os
import sys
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
        uvicorn.Config(main.app, host="127.0.0.1", port=18092, log_level="error")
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
        p.on("pageerror", lambda err: print(err.name, err.message[:120], flush=True))
        p.goto("http://127.0.0.1:18092")
        p.get_by_text(role, exact=True).click()
        p.locator("fieldset").wait_for()
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        return p

    empty = page("volunteer", 360)
    empty.get_by_text("No current stops", exact=False).wait_for()
    empty.close()
    denied = browser.new_page()
    denied.goto("http://127.0.0.1:18092")
    denied.get_by_text("Volunteer 02", exact=True).click()
    denied.get_by_text("Access unavailable", exact=False).wait_for(timeout=6000)
    denied.close()
    print("Unassigned and role-denial states verified")
    c = page("coordinator", 1440)

    c.on("dialog", lambda d: d.accept())
    c.get_by_text("Delhi road drill").click()
    c.get_by_text("Central Delhi", exact=False).wait_for(timeout=30000)
    c.get_by_text("Build proposal").click()
    c.get_by_text("Approve exercise").click(timeout=30000)
    c.get_by_text("Approved exercise").wait_for()
    for role in ("coordinator", "household", "volunteer"):
        for width in (360, 1440):
            p = page(role, width)
            if role != "household":
                p.locator(".leaflet-container").first.evaluate(
                    "el=>el.scrollIntoView({block:'center'})"
                )
                p.locator(".delhi-streets").first.wait_for()
                p.wait_for_timeout(600)
            for control in ("button", "textbox", "combobox", "checkbox", "link"):
                assert p.get_by_role(control, name="", exact=True).count() == 0, (
                    role,
                    width,
                    control,
                )
            p.screenshot(path=f"evidence/private/{sys.argv[1]}-{role}-{width}.png")
            print(
                role,
                width,
                p.locator("button:visible").count(),
                p.evaluate("document.documentElement.scrollWidth"),
            )
            p.close()
    browser.close()
    server.should_exit = True
    thread.join(5)
