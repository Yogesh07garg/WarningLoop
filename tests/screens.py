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
    sam = "--sam" in sys.argv
    launch = not sam or "--launch" in sys.argv
    app, port = main.app, 18092
    if sam and launch:
        from tests.sam_web import app, port
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    url = f"http://127.0.0.1:{port if launch else 8092}"
    if launch:
        thread.start()
    for _ in range(100):
        if not launch or server.started:
            break
        time.sleep(0.05)
    assert not launch or server.started
    if sam:
        import httpx

        with httpx.Client(trust_env=False, timeout=5) as client:
            for _ in range(30):
                try:
                    if client.get(url).is_success:
                        break
                except httpx.ConnectError:
                    pass  # Uvicorn may still be binding its loopback socket.
                time.sleep(1)
            else:
                raise RuntimeError(f"SAM browser host unavailable at {url}")
    browser = pw.chromium.launch(channel="msedge")

    errors = []

    def page(role, width):
        p = browser.new_page(viewport={"width": width, "height": 820})
        p.set_default_timeout(22000)
        p.on("pageerror", lambda err: errors.append(err.stack))
        p.goto(url)
        p.get_by_text(role, exact=True).click()
        p.locator("fieldset").wait_for()
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        return p

    empty = page("volunteer", 360)
    empty.get_by_text("No current stops", exact=False).wait_for()
    empty.close()
    denied = browser.new_page()
    denied.goto(url)
    denied.get_by_text("Volunteer 02", exact=True).click()
    denied.get_by_text("Access unavailable", exact=False).wait_for(timeout=6000)
    denied.close()
    print("Unassigned and role-denial states verified")
    c = page("coordinator", 1440)

    confirmations = []

    def accept(dialog):
        confirmations.append(dialog.message)
        dialog.accept()

    c.on("dialog", accept)
    c.get_by_text("Delhi road drill").click()
    c.get_by_text("Central Delhi", exact=False).wait_for(timeout=30000)
    h = page("household", 360)
    h.wait_for_function("navigator.serviceWorker.controller !== null")
    h.context.set_offline(True)
    h.get_by_text("Request help").click()
    h.get_by_text("Pending · help", exact=False).first.wait_for()
    h.reload()
    h.get_by_text("Pending · help", exact=False).first.wait_for()
    h.context.set_offline(False)
    h.get_by_text("Open requests · Blankets", exact=True).wait_for()
    h.get_by_role("button", name="Confirm receipt").click()
    h.get_by_text("Receipt confirmed").wait_for()
    c.get_by_text("H-001 · Received", exact=False).wait_for()
    c.get_by_text("Blankets · Record fulfillment").wait_for()
    c.get_by_text("Build proposal").click()
    c.get_by_text("Approve exercise").click(timeout=30000)
    c.get_by_text("Approved exercise").wait_for()
    for role in ("coordinator", "household", "volunteer"):
        for width in (360, 390, 1280, 1366, 1440):
            if sam and width not in (360, 1440):
                continue
            p = page(role, width)
            if role == "household":
                p.get_by_text("Receipt confirmed").wait_for()
                p.locator(".open-help").evaluate("el=>el.scrollIntoView({block:'end'})")
            else:
                p.locator(".leaflet-container").first.evaluate(
                    "el=>el.scrollIntoView({block:'center'})"
                )
                p.locator(".delhi-streets").first.wait_for()
                p.wait_for_timeout(600)
                assert p.locator(".map-controls").first.evaluate("""el => {
                    const boxes = [...el.querySelectorAll('button, select')]
                        .map(node => node.getBoundingClientRect());
                    return boxes.length && boxes.every((a,i) =>
                        a.height >= 44 && boxes.slice(i+1).every(b =>
                            b.left >= a.right + 7 || b.top >= a.bottom + 7));
                }""")
            for control in ("button", "textbox", "combobox", "checkbox", "link"):
                assert p.get_by_role(control, name="", exact=True).count() == 0, (
                    role,
                    width,
                    control,
                )
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
            if role == "coordinator" and width == 1440:
                p.evaluate("window.scrollTo({top:0,behavior:'instant'})")
                p.screenshot(path=f"evidence/private/{sys.argv[1]}-overview.png")
                p.locator(".leaflet-container").first.evaluate(
                    "el=>el.scrollIntoView({block:'center',behavior:'instant'})"
                )
            p.screenshot(path=f"evidence/private/{sys.argv[1]}-{role}-{width}.png")
            print(
                role,
                width,
                p.locator("button:visible").count(),
                p.evaluate("document.documentElement.scrollWidth"),
            )
            p.close()
    before = c.locator(".leg").all_inner_texts()
    assert len(before) >= 2
    c.get_by_label("Starts in minutes").fill("0")
    c.get_by_text("Schedule closure").click()
    c.get_by_text("restricted at drill minutes", exact=False).wait_for()
    assert "affected: V" in confirmations[-1], confirmations[-1]
    print(confirmations[-1])
    c.get_by_text("Approved exercise").wait_for(state="hidden")
    c.get_by_text("Build proposal").click()
    c.get_by_text("Approve exercise").wait_for(timeout=30000)
    after = c.locator(".leg").all_inner_texts()
    assert after and before != after
    print("Replanned", len(before), len(after), before[:2], after[:2])
    c.get_by_text("Enable volunteer 02").click()
    c.locator(".leg").filter(has_text="V2 /").first.wait_for(timeout=30000)
    c.get_by_text("Approve exercise").click()
    c.get_by_text("Approved exercise").wait_for()
    first = page("volunteer", 360)
    first.get_by_text("Mark unavailable").click()
    c.get_by_text("Volunteer 01 · Unavailable", exact=False).wait_for()
    c.get_by_text("Approve exercise").click(timeout=30000)
    c.get_by_text("Approved exercise").wait_for()
    assert not c.locator(".leg").filter(has_text="V1 /").count()
    second = page("Volunteer 02", 360)
    second.locator(".leg").filter(has_text="H-001").first.wait_for()
    print("Blankets reassigned to V2 after V1 withdrawal")
    browser.close()
    server.should_exit = True
    if launch:
        thread.join(5)
    assert not errors, errors
