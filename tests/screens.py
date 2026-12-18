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
        started = time.perf_counter()
        p.goto(url)
        p.get_by_text(role, exact=True).click()
        p.locator("fieldset").wait_for()
        print("entry", role, width, round(time.perf_counter() - started, 3), flush=True)
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        return p

    def capture(p, name):
        p.wait_for_timeout(280)
        p.screenshot(path=f"evidence/private/{sys.argv[1]}-{name}.png")

    if not sam:
        start = browser.new_page(viewport={"width": 1440, "height": 900})
        start.goto(url + "?noGuide")
        start.get_by_text("Choose your role").wait_for()
        capture(start, "welcome")
        held = []
        start.route("**/inbox", lambda route: held.append(route))
        start.get_by_text("household", exact=True).click()
        start.get_by_text("Opening drill…").wait_for()
        capture(start, "loading")
        held[0].continue_()
        start.locator("fieldset").wait_for()
        assert start.locator(".guide").count() == 0
        capture(start, "warning")
        start.get_by_role("button", name="Warm clothing", exact=True).click()
        assert (
            start.get_by_role("button", name="Warm clothing", exact=True).get_attribute(
                "aria-pressed"
            )
            == "true"
        )
        start.close()

    empty = page("volunteer", 360)
    empty.get_by_text("No current stops", exact=False).wait_for()
    empty.close()
    denied = browser.new_page()
    denied.goto(url)
    denied.get_by_text("Volunteer 02", exact=True).click()
    denied.get_by_text("Access unavailable", exact=False).wait_for(timeout=6000)
    capture(denied, "error")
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
    h.get_by_text("Changes waiting to sync · help", exact=False).first.wait_for()
    h.evaluate("scrollTo(0,0)")
    capture(h, "offline")
    if not sam:
        h.get_by_role("button", name="Guided assistant").click()
        h.get_by_role("button", name="Can I work offline").click()
        h.get_by_text("Cached or pending", exact=False).wait_for()
        h.get_by_text("Saved changes wait", exact=False).wait_for()
        h.keyboard.press("Escape")
    h.reload()
    h.get_by_text("Changes waiting to sync · help", exact=False).first.wait_for()
    started = time.perf_counter()
    h.context.set_offline(False)
    h.get_by_text("Open requests · Blankets", exact=True).wait_for()
    print("sync", round(time.perf_counter() - started, 3), flush=True)
    assert h.locator(".response dd").all_text_contents() == [
        "Unconfirmed",
        "Blankets",
        "Not shown here",
        "No report",
    ]
    h.get_by_role("button", name="Confirm receipt").click()
    h.get_by_text("Receipt confirmed").wait_for()
    c.get_by_text("Household 001 · Received", exact=False).wait_for()
    c.get_by_text("Blankets · Confirm help was provided").wait_for()
    c.get_by_text("Plan volunteer visits").click()
    c.get_by_text("Review and approve assignments").click(timeout=30000)
    c.get_by_text("Approved exercise").wait_for()
    for role in ("coordinator", "household", "volunteer"):
        for width in (360, 390, 1280, 1366, 1440):
            if sam and width not in (360, 1440):
                continue
            p = page(role, width)
            if role == "coordinator" and width >= 1280:
                p.locator(".delhi-streets").first.wait_for()
                top = p.locator(".road-map").first.bounding_box()["y"]
                priority = p.locator(".priority").first
                assert "Blankets" in priority.inner_text()
                print("map and priority top", width, top, priority.bounding_box()["y"])
                assert top < 620 and priority.bounding_box()["y"] < 700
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
            if not sam and width in (360, 1440):
                p.evaluate("scrollTo(0,0)")
                capture(p, f"top-{role}-{width}")
                writes = []

                def record_write(request, seen=writes):
                    if request.method not in ("GET", "HEAD", "OPTIONS"):
                        seen.append(request.method)

                p.on("request", record_write)
                p.get_by_role("button", name="Guided assistant").click()
                dialog = p.get_by_role("dialog")
                prompt, answer = {
                    "household": ("request blankets", "Choose Blankets"),
                    "coordinator": (
                        "needs help first",
                        "First by score",
                    ),
                    "volunteer": ("next approved visit", "modeled arrival"),
                }[role]
                dialog.get_by_role("button", name=prompt).click()
                dialog.get_by_text(answer, exact=False).wait_for()
                assert dialog.locator("[aria-live]").evaluate(
                    "e=>e===document.activeElement"
                )
                capture(p, f"guide-{role}-{width}")
                box = dialog.get_by_role("textbox")
                query, expected = {
                    "household": ("Can I work without internet?", "Saved changes"),
                    "coordinator": ("How many stops are planned?", "stops ·"),
                    "volunteer": ("Why was I rerouted?", "Road restrictions"),
                }[role]
                box.fill(query)
                box.press("Enter")
                dialog.get_by_text(expected, exact=False).wait_for()
                for q in ["weather tomorrow", "abracadabra", "dispatch volunteers"] + (
                    ["explain volunteer plan"] if role != "coordinator" else []
                ):
                    box.fill(q)
                    box.press("Enter")
                    dialog.get_by_text("I can’t verify", exact=False).wait_for()
                dialog.get_by_role("button", name=prompt).click()
                dialog.get_by_role("button", name="Go to").click()
                assert not dialog.is_visible()
                p.remove_listener("request", record_write)
                assert not writes, writes
                if role == "coordinator":
                    p.get_by_role("button", name="Show on map").first.click()
                    assert p.locator(".picked").count() == 1
                    assert p.get_by_label("Locate household").input_value()
                    assert p.locator(".picked .response dd").all_text_contents() == [
                        "Confirmed",
                        "Blankets",
                        "Approved",
                        "No report",
                    ]
                    if width == 360:
                        p.locator(".picked .response").scroll_into_view_if_needed()
                        capture(p, "selected")
                    p.locator(".picked .why").click()
                    p.locator(".picked strong").filter(has_text="Priority ").wait_for()
                    p.locator(".quick").get_by_text("Unconfirmed", exact=False).click()
                    assert (
                        p.get_by_label("Filter households").input_value()
                        == "Unconfirmed"
                    )
                    assert (
                        p.locator("[data-household]").count()
                        == p.locator(".household-marker").count()
                    )
            p.close()
    before = c.locator(".leg").all_inner_texts()
    assert len(before) >= 2
    road_map = c.locator(".leaflet-container").first
    road_map.evaluate("el=>el.scrollIntoView({block:'center',behavior:'instant'})")
    capture(c, "approved-route")
    c.get_by_label("Starts in minutes").fill("0")
    started = time.perf_counter()
    c.get_by_text("Schedule closure").click()
    c.get_by_text("restricted at drill minutes", exact=False).wait_for()
    assert "affected: V" in confirmations[-1], confirmations[-1]
    print(confirmations[-1])
    c.get_by_text("Approved exercise").wait_for(state="hidden")
    # A closure already schedules a new plan. Do not submit a second job.
    c.get_by_text("Review and approve assignments").wait_for(timeout=30000)
    c.wait_for_function(
        "old => document.querySelector('.leg')?.innerText !== old && !!document.querySelector('.leg')",
        arg=before[0],
    )
    after = c.locator(".leg").all_inner_texts()
    print("closure to review", round(time.perf_counter() - started, 3), flush=True)
    road_map.evaluate("el=>el.scrollIntoView({block:'center',behavior:'instant'})")
    capture(c, "changed-route")
    assert after and before != after
    print("Replanned", len(before), len(after), before[:2], after[:2])
    c.get_by_text("Enable volunteer 02").click()
    c.locator(".leg").filter(has_text="V2 /").first.wait_for(timeout=30000)
    c.get_by_text("Review and approve assignments").click()
    c.get_by_text("Approved exercise").wait_for()
    first = page("volunteer", 360)
    first.get_by_text("Mark unavailable").click()
    c.get_by_text("Volunteer 01 · Unavailable", exact=False).wait_for()
    c.get_by_text("Review and approve assignments").click(timeout=30000)
    c.get_by_text("Approved exercise").wait_for()
    assert not c.locator(".leg").filter(has_text="V1 /").count()
    second = page("Volunteer 02", 360)
    second.locator(".leg").filter(has_text="Household 001").first.wait_for()
    second.locator(".next").evaluate("el=>el.scrollIntoView({block:'center'})")
    capture(second, "handoff")
    print("Blankets reassigned to V2 after V1 withdrawal")
    if not sam:
        c.get_by_text("Blankets · Confirm help was provided").first.click()
        h.locator(".response").get_by_text("Reported · Blankets", exact=True).wait_for()
        assert h.locator(".response dd").all_text_contents() == [
            "Confirmed",
            "None open",
            "Not shown here",
            "Reported · Blankets",
        ]
        h.locator(".response").scroll_into_view_if_needed()
        capture(h, "fulfilled")
    browser.close()
    server.should_exit = True
    if launch:
        thread.join(5)
    assert not errors, errors
