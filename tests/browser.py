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

    from collections import Counter

    requests = Counter()

    def page(role, width):
        p = browser.new_context(viewport={"width": width, "height": 820}).new_page()
        p.on(
            "request",
            lambda r: (
                requests.update(
                    [
                        (
                            role,
                            r.method,
                            r.url.split("?")[0].split("/")[-1]
                            if "/jobs/" not in r.url
                            else "job-status",
                        )
                    ]
                )
                if "/api/" in r.url
                else None
            ),
        )
        p.set_default_timeout(8000)
        p.goto("http://127.0.0.1:18091")
        p.get_by_text(role, exact=True).click()
        p.locator("fieldset").wait_for()
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        return p

    h = page("household", 360)
    c = page("coordinator", 1440)
    h.on("dialog", lambda dialog: dialog.accept())
    h.get_by_text("Opt in to drill copies").click()
    h.get_by_text("Withdraw and erase history").click()
    h.get_by_text("Opt in to drill copies").wait_for()
    print("Household subscription and withdrawal verified")
    # Exercise speech events independently of the OS voice installed on CI.
    h.evaluate("""() => {
        window.spoken=[];
        speechSynthesis.speak=u=>spoken.push(u);
        speechSynthesis.cancel=()=>{};
    }""")
    h.get_by_text("Listen", exact=True).click()
    h.get_by_text("Starting…", exact=True).wait_for()
    h.evaluate("spoken[0].onstart();spoken[0].onend();spoken[1].onstart()")
    h.get_by_text("Pause", exact=True).click()
    h.get_by_text("Resume", exact=True).click()
    assert h.evaluate("spoken[2].text===spoken[1].text && spoken[2].lang==='en-IN'")
    h.evaluate("spoken[1].onend()")
    h.get_by_text("Starting…", exact=True).wait_for()
    h.evaluate("spoken[2].onstart()")
    h.get_by_text("Stop", exact=True).click()
    h.get_by_label("Drill transcript language").select_option("hi")
    h.get_by_text("Listen", exact=True).click()
    assert h.evaluate("spoken[3].lang==='hi-IN'")
    h.evaluate("spoken[3].onerror()")
    h.get_by_text("Audio unavailable.", exact=False).wait_for()
    print("Emulated speech callbacks, sentence replay, stop and Hindi error verified")

    h.wait_for_function("navigator.serviceWorker.controller !== null")
    h.route("**/api/v1/inbox", lambda route: route.abort())
    h.get_by_text("Connection interrupted", exact=False).wait_for()
    assert h.evaluate("navigator.onLine")
    h.unroute("**/api/v1/inbox")
    h.get_by_text("Retry connection").click()
    h.get_by_text("All changes saved", exact=False).wait_for()
    h.context.set_offline(True)
    h.get_by_text("Request help").click()
    h.get_by_text("Changes waiting to sync · help", exact=False).wait_for()
    h.reload()
    h.get_by_text("Changes waiting to sync · help", exact=False).wait_for()
    h.evaluate("sessionStorage.setItem('drillUntil','1')")
    h.reload()
    h.get_by_text("Cold-wave outreach").wait_for()
    assert not h.locator("fieldset").count()
    context, url = h.context, h.url
    h.close()
    h = context.new_page()
    h.set_default_timeout(10000)
    h.on("dialog", lambda dialog: dialog.accept())
    h.goto(url)
    h.get_by_text("household", exact=True).click()
    h.get_by_role("alert").filter(has_text="Offline").wait_for()
    assert "Failed to fetch" not in h.locator("body").inner_text()
    context.set_offline(False)
    h.get_by_text("volunteer", exact=True).click()
    h.get_by_text("No current stops", exact=False).wait_for()
    assert "Changes waiting to sync · help" not in h.locator("body").inner_text()
    h.get_by_text("Exit role").click()
    assert h.evaluate("!sessionStorage.getItem('drillToken')")
    h.get_by_text("household", exact=True).click()
    h.get_by_text("Open requests · Blankets").wait_for()
    print(
        "Server loss, expiry, closed tab, role isolation, logout and recovery verified"
    )
    started = time.perf_counter()
    h.get_by_role("button", name="Confirm receipt").click()
    h.get_by_text("Receipt confirmed").wait_for()
    c.get_by_text("Household 001 · Received", exact=False).wait_for()
    elapsed = time.perf_counter() - started
    print(f"Authenticated click to coordinator receipt {elapsed:.3f}s", flush=True)
    assert elapsed < 5
    c.get_by_text("Plan volunteer visits").click()
    confirmations = []

    def accept_dialog(dialog):
        confirmations.append(dialog.message)
        dialog.accept()

    c.on("dialog", accept_dialog)
    c.get_by_text("Review and approve assignments").click()
    c.get_by_text("Approved exercise").wait_for()
    w = page("volunteer", 360)
    w.get_by_text("Reached", exact=True).click()
    c.get_by_label("Filter households").select_option("All")
    c.get_by_text("Contact · Reached").wait_for()
    c.get_by_label("Filter households").select_option("Outstanding")
    c.get_by_text("Blankets · Confirm help was provided").wait_for()
    print(
        "Desktop Edge 360/1440 synthetic help, receipt, proposal, approval, contact, open assistance verified"
    )
    h.evaluate("navigator.serviceWorker.ready.then(()=>true)")
    h.wait_for_function("navigator.serviceWorker.controller !== null")
    h.wait_for_timeout(2400)
    h.get_by_role("button", name="Heating assistance", exact=True).click()
    h.context.set_offline(True)
    h.get_by_text("Request help").click()
    h.get_by_text("Changes waiting to sync · help", exact=False).first.wait_for()
    h.get_by_role("button", name="Warm clothing", exact=True).click()
    h.get_by_text("Request help").click()
    h.get_by_text("Changes waiting to sync · help", exact=False).nth(1).wait_for()
    h.reload()
    h.get_by_text("Changes waiting to sync · help", exact=False).first.wait_for()
    h.context.set_offline(False)
    h.get_by_text("Open requests · Blankets, Heating assistance").wait_for()
    h.get_by_text("Open requests", exact=False).filter(
        has_text="Warm clothing"
    ).wait_for()
    print("Two dependent requests synced")
    print("Offline help persisted through reload and synchronized")
    h.get_by_role("button", name="Other", exact=True).click()
    h.context.set_offline(True)
    h.get_by_text("Request help").click()
    h.get_by_text("Changes waiting to sync · help", exact=False).first.wait_for()
    c.get_by_text("Warm clothing · Confirm help was provided").wait_for()
    c.get_by_role("button", name="Advance exercise time · 5 min").click()
    c.get_by_text("Drill updated · advance").wait_for()
    h.context.set_offline(False)
    h.get_by_text("Discard outdated request").wait_for()
    h.reload()
    h.get_by_text("Discard outdated request").click()
    h.get_by_text("Local operation discarded").wait_for()
    print(
        "Stale version retained after reconnect and reload. Explicit discard verified."
    )
    h.evaluate("""() => new Promise((resolve,reject)=>{
        const req=indexedDB.open("warningloop-drill")
        req.onsuccess=()=>{
          const tx=req.result.transaction("queue","readwrite")
          tx.objectStore("queue").add({role:"household",savedAt:1,action:"help",
            body:'{"category":"expired-fixture"}',id:"expired-fixture",version:1})
          tx.oncomplete=()=>{req.result.close();resolve()}
          tx.onerror=reject
        }
    })""")
    h.get_by_text("Expired or undated", exact=False).wait_for()
    assert "expired-fixture" not in h.locator("body").inner_text()
    h.get_by_text("Discard outdated request").click()
    h.get_by_text("Discard outdated request").wait_for(state="hidden")
    print("Expired queued request redacted and retained as a conflict")
    keys = []

    def lose_once(route):
        keys.append(route.request.headers["idempotency-key"])
        if len(keys) == 1:
            response = route.fetch()
            assert response.status == 200
            route.abort()
        else:
            route.continue_()

    h.route("**/drills/current/help", lose_once)
    h.get_by_role("button", name="Other", exact=True).click()
    h.get_by_text("Request help").click()
    h.get_by_text("Open requests", exact=False).filter(has_text="Other").wait_for()
    h.get_by_text("Changes waiting to sync", exact=False).wait_for(state="hidden")
    assert len(keys) == 2 and keys[0] == keys[1]
    print(
        "Response dropped after HTTP 200, same idempotency key retried once, queue cleared"
    )
    c.set_default_timeout(25000)
    c.get_by_text("Other · Confirm help was provided").wait_for()
    with c.expect_response("**/drills/current/delhi") as reset:
        c.get_by_text("Delhi road drill").click()
    assert reset.value.status == 200, reset.value.status
    c.get_by_text("Central Delhi", exact=False).wait_for()
    c.get_by_text("Plan volunteer visits").click()
    c.get_by_text("Review and approve assignments").wait_for()
    c.locator(".leaflet-container").wait_for()
    print("Delhi route and Leaflet preview loaded")
    c.get_by_text("Load benchmarks and audit").click()
    c.get_by_text("solver", exact=False).first.wait_for()
    assert c.locator("progress").count() == 5
    h.get_by_label("Drill transcript language").select_option("hi")
    h.locator("p[lang=hi]").wait_for()
    assert "भीषण शीत लहर" in h.locator("p[lang=hi]").inner_text()
    print("Benchmark panel and Hindi draft visible")
    c.get_by_text("Enable volunteer 02").click()
    c.locator(".leg").filter(has_text="V2 /").first.wait_for()
    c.get_by_text("Review and approve assignments").click()
    c.get_by_text("Approved exercise").wait_for()
    backup = page("Volunteer 02", 360)
    backup.get_by_role("heading", name="Next · Household").wait_for()
    c.locator(".route-worker-0").first.wait_for(state="attached")
    c.locator(".route-worker-1").first.wait_for(state="attached")
    picker = c.get_by_label("Locate household")
    tick = time.perf_counter()
    picker.focus()
    picker.press("ArrowDown")
    c.locator(".leaflet-tooltip").first.wait_for()
    assert picker.input_value()
    assert c.locator(".picked").get_attribute("data-household") == picker.input_value()
    print("map selection", time.perf_counter() - tick)
    picker.press("Home")
    assert not picker.input_value()
    print("Keyboard marker selection and both volunteer overlays verified")
    backup.context.grant_permissions(["geolocation"])
    backup.context.set_geolocation({"latitude": 0, "longitude": 0, "accuracy": 50})
    backup.get_by_text("Allow local GPS check").click()
    backup.get_by_text("Device only", exact=False).wait_for()
    backup.get_by_text("Share one approximate", exact=False).click()
    backup.get_by_text("One approximate fix shared", exact=False).wait_for()
    c.get_by_text("Review active approximate", exact=False).click()
    c.get_by_text("backup approximate cell", exact=False).wait_for()
    backup.get_by_text("Stop GPS").click()
    backup.get_by_text("Sharing stopped").wait_for()
    print("Emulated approximate fix consent, coordinator read and stop verified")
    backup.get_by_text("fix cleared", exact=False).wait_for()
    backup.route("**/position", lambda route: route.fulfill(status=503, body="{}"))
    backup.get_by_text("Allow local GPS check").click()
    backup.get_by_text("Device only", exact=False).wait_for()
    backup.get_by_text("Share one approximate", exact=False).click()
    backup.get_by_text("Share rejected", exact=False).wait_for()
    backup.get_by_text("Stop GPS").click()
    backup.get_by_text("Stop unconfirmed", exact=False).wait_for()
    backup.unroute("**/position")
    session = backup.context.new_cdp_session(backup)

    def permission(value):
        session.send(
            "Browser.setPermission",
            {
                "permission": {"name": "geolocation"},
                "setting": value,
                "origin": "http://127.0.0.1:18091",
                "browserContextId": session.send("Target.getTargetInfo")["targetInfo"][
                    "browserContextId"
                ],
            },
        )

    permission("denied")
    backup.get_by_text("Allow local GPS check").click()
    backup.get_by_text("Location denied or unavailable").wait_for()
    permission("granted")
    backup.get_by_text("Allow local GPS check").click()
    backup.get_by_text("Device only", exact=False).wait_for()
    permission("denied")
    backup.get_by_text("Location denied or unavailable").wait_for()
    print("Desktop permission denial and revocation cleared the emulated fix")
    backup.context.set_offline(True)
    backup.get_by_text("Cached route", exact=False).wait_for()
    assert not backup.get_by_text("Approved exercise").count()
    assert backup.get_by_text("Start visit").is_disabled()
    backup.context.set_offline(False)
    backup.get_by_text("Approved exercise").wait_for()
    print("Offline volunteer approval withdrawn until successful refresh")
    backup.get_by_text("Mark unavailable").click()
    c.get_by_text("Volunteer 02 / Unavailable").wait_for()
    c.get_by_text("Review and approve assignments").wait_for()
    assert c.locator(".leg").filter(has_text="V2 /").count() == 0
    print(
        "Second volunteer scoped Delhi route, emulated foreground GPS stop and reapproval after withdrawal verified"
    )
    backup.get_by_text("Mark available", exact=True).click()
    c.get_by_text("Volunteer 02 / Available").wait_for()
    c.get_by_text("Review and approve assignments").click()
    backup.get_by_text("Approved exercise").wait_for()
    backup.context.set_offline(True)
    backup.get_by_text("Cached route", exact=False).wait_for()
    c.get_by_role("button", name="Release offline volunteer 02").click()
    c.get_by_text("Volunteer 02 / Unavailable").wait_for()
    c.get_by_text("Review and approve assignments").wait_for()
    assert c.locator(".leg").filter(has_text="V2 /").count() == 0
    backup.context.set_offline(False)
    backup.get_by_text("Mark available", exact=True).wait_for()
    assert not backup.get_by_text("Start visit").count()
    print("Reviewed offline release, no stale assignment on reconnect")
    c.get_by_text("Review static flood layer").click()
    c.get_by_text("Private review", exact=False).wait_for()
    assert c.locator(".leaflet-overlay-pane path").count() >= 177
    c.get_by_text("Hide static flood layer").click()
    c.get_by_role("button", name="Schedule closure").press("Enter")
    c.get_by_text("restricted at drill minutes", exact=False).wait_for()
    assert "Current outbound legs affected" in confirmations[-1]
    c.get_by_role("button", name="Clear restriction", exact=False).click()
    c.get_by_role("button", name="Schedule closure").wait_for()
    print("Keyboard road schedule and cancellation")
    print("Local CEMS/JRC class polygons rendered and toggled off")
    large_start = time.perf_counter()
    c.evaluate("performance.clearResourceTimings()")
    c.get_by_text("Delhi / 1,000 households").click()
    c.get_by_text("Drill updated", exact=False).filter(has_text="large").wait_for()
    c.get_by_label("Filter households").select_option("All")
    c.locator(".household-cluster").first.wait_for()

    def mapped_count():
        return (
            sum(map(int, c.locator(".household-cluster").all_text_contents()))
            + c.locator(".household-marker").count()
        )

    assert mapped_count() == 1000
    print(
        "Reset fetch ms [start, headers, end] relative to first fetch",
        c.evaluate("""performance.getEntriesByType('resource')
            .filter(e=>e.initiatorType==='fetch')
            .map((e,i,a)=>[e.startTime,e.responseStart,e.responseEnd]
              .map(t=>Math.round(t-a[0].startTime)))"""),
    )
    print(
        "Grouped reset seconds", round(time.perf_counter() - large_start, 3), flush=True
    )
    c.get_by_role("button", name="Show individual markers").click()
    c.locator(".household-marker").nth(999).wait_for(state="attached")
    print(
        "Large reset to 1000 markers seconds",
        round(time.perf_counter() - large_start, 3),
    )
    assert c.locator("[data-household]").count() == 1000
    assert c.evaluate("document.documentElement.scrollWidth<=innerWidth")
    tick = time.perf_counter()
    c.get_by_label("Filter households").select_option("Outstanding")
    c.locator(".household-marker").nth(999).wait_for(state="detached")
    print("filter", time.perf_counter() - tick)
    assert (
        c.locator("[data-household]").count() == c.locator(".household-marker").count()
    )
    print(
        "1000 markers and list records, filtered parity and desktop overflow verified"
    )
    c.get_by_role("button", name="Group nearby households").click()
    c.locator(".household-cluster").first.wait_for()
    assert mapped_count() == c.locator("[data-household]").count()
    c.locator(".compact").first.click()
    c.locator(".picked .why").click()
    c.locator(".picked strong").filter(has_text="Priority ").wait_for()
    assert c.locator(".picked").get_attribute("data-household") == picker.input_value()
    c.route("**/alerts/import", lambda r: r.fulfill(status=503, body="{}"))
    with c.expect_response("**/alerts/import"):
        c.get_by_role("button", name="Check SACHET").click()
    c.get_by_text("Source unavailable · previous records may be stale").wait_for()
    c.route(
        "**/alerts/import",
        lambda r: r.fulfill(
            json={
                "version": 1,
                "data": {"status": "Test empty feed", "attempt": 1, "history": []},
            }
        ),
    )
    c.get_by_role("button", name="Check SACHET").click()
    c.get_by_text("No records returned", exact=False).wait_for()
    print("Source preview outage and empty retry verified locally")
    c.get_by_label("Timed exercise").select_option("Flood")
    c.get_by_role("button", name="Start timed exercise").click()
    c.get_by_role("heading", name="Flood", exact=True).wait_for()
    c.get_by_role("button", name="Advance exercise time · 5 min").click()
    c.get_by_text("5 min ·", exact=False).filter(
        has_text="simulated receipts"
    ).wait_for()
    h.reload()
    h.get_by_text("Synthetic drill. Flood", exact=False).wait_for()
    print("Synthetic flood clock and household transcript verified", flush=True)
    print(sorted(requests.items()))
    browser.close()
    server.should_exit = True
    thread.join(5)
