"""Run against a disposable database after building the client."""

import os, subprocess, sys, tempfile, time
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright, expect

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    url = "http://127.0.0.1:8719"
    env = dict(
        os.environ,
        DATABASE_URL="sqlite:///" + str(Path(folder) / "test.db"),
        DEMO="1",
        RAW_DIR=folder,
    )
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"], check=True, env=env
    )
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.app.main:app",
            "--port",
            "8719",
            "--log-level",
            "warning",
            "--timeout-graceful-shutdown",
            "2",
        ],
        env=env,
    )
    try:
        for _ in range(90):
            try:
                if httpx.get(url + "/api/v1/health", trust_env=False).is_success:
                    break
            except httpx.HTTPError:
                time.sleep(0.4)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.getenv("CHROMIUM"), args=["--no-sandbox"]
            )
            page = browser.new_page(viewport={"width": 1400, "height": 960})
            page.set_default_timeout(7000)
            errors = []
            page.on("pageerror", lambda e: errors.append(e))
            page.on(
                "console",
                lambda msg: print(msg.text[:160]) if msg.type == "error" else None,
            )
            page.goto(url)

            def click(name):
                page.get_by_role("button", name=name, exact=True).first.click()

            page.locator("canvas").first.wait_for()
            page.wait_for_timeout(500)
            if os.getenv("REVIEW"):
                page.screenshot(path="/tmp/full.png")
            page.get_by_label("Satellite", exact=True).select_option("AU-02")
            expect(page.locator("article")).to_contain_text("Lyra")
            page.get_by_label("Satellite", exact=True).select_option("AU-01")
            click("Simulation Laboratory")
            page.get_by_role("combobox", name="Scenario").select_option(
                label="Processing overload"
            )
            click("Start")
            expect(page.locator("article")).to_contain_text(
                "Leading sensors", timeout=10000
            )
            click("Pause")
            click("Anomaly Detection")
            expect(page.locator("article")).to_contain_text("Flagged")
            click("Explainable AI")
            expect(page.locator("article")).to_contain_text("LSTM reconstruction")
            click("Alerts and Incidents")
            page.get_by_role("searchbox").fill("Computing")
            page.locator("summary").first.click()
            page.get_by_label("Investigation note").first.fill("Checked processor load")
            click("Acknowledge")
            expect(page.locator("summary").first).to_contain_text("Acknowledged")
            click("Reports")
            with page.expect_download() as dl:
                click("Export PDF")
            assert dl.value.path().read_bytes().startswith(b"%PDF")
            click("Settings")
            page.get_by_role("combobox", name="theme").select_option("Light")
            expect(page.locator(".Light")).to_be_visible()
            click("Dataset Management")
            page.locator("input[type=file]").set_input_files(
                "datasets/sample/thermal.csv"
            )
            click("Validate file")
            expect(page.locator("article")).to_contain_text("80 samples")
            click("Commit import")
            expect(page.locator("header")).to_contain_text("Uploaded", timeout=20000)
            for w in [1400, 390]:
                page.set_viewport_size(dict(width=w, height=900))
                for i in range(14):
                    if w == 390:
                        click("Open navigation")
                    page.locator("aside button").nth(i).click()
                    page.wait_for_timeout(160)
                    if os.getenv("REVIEW") and w == 390 and i == 0:
                        page.screenshot(path="/tmp/mobile.png")
                    assert page.locator("h1").is_visible(), (i, errors)
                    assert page.evaluate(
                        "document.documentElement.scrollWidth<=window.innerWidth"
                    ), (i, w, page.evaluate("document.documentElement.scrollWidth"))
            assert not errors, errors
            print(
                "PASS: injection → detection → attribution → incident → PDF; theme, import and 28 page-width checks"
            )
            browser.close()
    finally:
        proc.terminate()
        proc.wait()
