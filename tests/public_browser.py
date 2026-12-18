"""Offline grid by default. --source adds a private read-only SACHET check."""

import os
import sys
import tempfile
import threading
import time

import uvicorn
from playwright.sync_api import sync_playwright

from backend import main


def run():
    os.environ["LOCAL_DRILL"] = "1"
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        main.db = folder + "/public.db"
        server = uvicorn.Server(
            uvicorn.Config(main.app, host="127.0.0.1", port=18093, log_level="error")
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            browser = pw.chromium.launch(
                channel="msedge" if sys.platform == "win32" else None
            )
            for role, width in [
                ("coordinator", 1440),
                ("household", 360),
                ("volunteer", 360),
            ]:
                page = browser.new_page(viewport={"width": width, "height": 820})
                page.set_default_timeout(12000)
                page.goto("http://127.0.0.1:18093/")
                page.get_by_role("button", name=role, exact=False).first.click()
                page.locator("fieldset").wait_for()
                if role == "coordinator":
                    page.on("dialog", lambda d: d.accept())
                    from unittest.mock import patch

                    from backend.drill import RoadPlacementError

                    with patch(
                        "backend.drill.snap_stop",
                        side_effect=RoadPlacementError("out of range"),
                    ):
                        page.get_by_text("Delhi road drill", exact=True).click()
                        page.get_by_text(
                            "Cannot place all households", exact=False
                        ).wait_for()
                    print("Road placement failure visible", flush=True)
                    if "--source" in sys.argv:
                        with page.expect_response(
                            "**/alerts/import", timeout=60000
                        ) as response:
                            page.get_by_text("Check SACHET", exact=True).click()
                        data = response.value.json()["data"]
                        print(
                            data["status"],
                            data["responses"],
                            data.get("checked"),
                            data.get("verified"),
                            flush=True,
                        )
                        assert not data["stale"] and data["verified"]
                        page.get_by_text(data["status"], exact=False).first.wait_for()
                        assert any(
                            x["digest"] == data["verified"] for x in data["history"]
                        )
                    page.get_by_label("Timed exercise").select_option("Heatwave")
                    page.get_by_role("button", name="Start timed exercise").click()
                    page.get_by_role("heading", name="Heatwave", exact=True).wait_for()
                    page.get_by_role("button", name="Plan volunteer visits").click()
                    page.get_by_role(
                        "button", name="Review and approve assignments"
                    ).click()
                    page.get_by_text("Approved exercise").wait_for()
                elif role == "household":
                    page.get_by_text(
                        "Synthetic drill. Heatwave", exact=False
                    ).wait_for()
                else:
                    page.get_by_text("Start visit").wait_for()
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                for control in ("button", "link", "combobox", "textbox", "spinbutton"):
                    assert not page.get_by_role(control, name="", exact=True).count(), (
                        role,
                        control,
                    )
                print(role, width, "passed", flush=True)
                page.close()
            browser.close()
        finally:
            server.should_exit = True
            thread.join(5)


if __name__ == "__main__":
    run()
