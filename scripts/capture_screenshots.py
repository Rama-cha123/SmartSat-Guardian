"""Capture screenshots of all SmartSat Guardian — Project Aurora views.

Runs against a disposable SQLite database on port 8721 and saves PNG files
under docs/screenshots/.
"""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright, expect

OUT = Path("docs/screenshots")
CHROME_CANDIDATES = [
    os.getenv("CHROMIUM"),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]

PAGES = [
    ("01-mission-overview.png", "Mission Overview"),
    ("02-satellite-fleet.png", "Satellite Fleet"),
    ("03-live-telemetry.png", "Live Telemetry"),
    ("04-subsystem-diagnostics.png", "Subsystem Diagnostics"),
    ("05-anomaly-detection.png", "Anomaly Detection"),
    ("06-predictive-analytics.png", "Predictive Analytics"),
    ("07-root-cause-analysis.png", "Root Cause Analysis"),
    ("08-explainable-ai.png", "Explainable AI"),
    ("09-alerts-incidents.png", "Alerts and Incidents"),
    ("10-simulation-laboratory.png", "Simulation Laboratory"),
    ("11-dataset-management.png", "Dataset Management"),
    ("12-model-performance.png", "Model Performance"),
    ("13-reports.png", "Reports"),
    ("14-settings.png", "Settings"),
]


def find_browser():
    for candidate in CHROME_CANDIDATES:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    url = "http://127.0.0.1:8721"
    exe = find_browser()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        env = dict(
            os.environ,
            DATABASE_URL="sqlite:///" + str(Path(folder) / "shot.db"),
            DEMO="1",
            RAW_DIR=folder,
        )
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            check=True,
            env=env,
        )
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "backend.app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8721",
                "--log-level",
                "warning",
                "--timeout-graceful-shutdown",
                "2",
            ],
            env=env,
        )
        try:
            ready = False
            for _ in range(90):
                try:
                    if httpx.get(url + "/api/v1/health", trust_env=False).is_success:
                        ready = True
                        break
                except httpx.HTTPError:
                    time.sleep(0.4)
            if not ready:
                raise RuntimeError("Server did not become healthy on port 8721")

            with sync_playwright() as pw:
                launch_args = {"args": ["--no-sandbox"]}
                if exe:
                    launch_args["executable_path"] = exe
                browser = pw.chromium.launch(**launch_args)
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.set_default_timeout(12000)
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on(
                    "console",
                    lambda msg: (
                        errors.append(msg.text)
                        if msg.type == "error" and "404 (Not Found)" not in msg.text
                        else None
                    ),
                )
                page.on(
                    "response",
                    lambda res: (
                        print(f"HTTP {res.status}: {res.url}")
                        if res.status >= 400
                        else None
                    ),
                )

                def click_nav(label):
                    page.get_by_role("button", name=label, exact=True).first.click()
                    page.wait_for_timeout(600)

                page.goto(url)
                page.locator("canvas").first.wait_for()
                page.wait_for_timeout(800)

                # Capture Mission Overview first in normal simulated state? Actually
                # inject a real Processing overload fault first so all diagnostic,
                # anomaly, XAI, RCA and alert views show rich populated evidence.
                click_nav("Simulation Laboratory")
                page.get_by_role("combobox", name="Scenario").select_option(
                    label="Processing overload"
                )
                page.get_by_role("button", name="Start", exact=True).first.click()
                expect(page.locator("article")).to_contain_text(
                    "Leading sensors", timeout=15000
                )
                page.wait_for_timeout(2500)
                page.get_by_role("button", name="Pause", exact=True).first.click()
                page.wait_for_timeout(700)

                # Dedicated fault-detection workflow view showing live active evidence
                page.screenshot(path=str(OUT / "16-fault-detection-workflow.png"))

                # Acknowledge the newest Computing incident so Alerts view shows real lifecycle
                click_nav("Alerts and Incidents")
                page.get_by_role("searchbox").fill("Computing")
                page.wait_for_timeout(300)
                if page.locator("summary").count() > 0:
                    page.locator("summary").first.click()
                    page.get_by_label("Investigation note").first.fill(
                        "Verified CPU load spike and latency rise under simulated overload."
                    )
                    page.get_by_role("button", name="Acknowledge", exact=True).first.click()
                    page.wait_for_timeout(400)
                page.get_by_role("searchbox").fill("")
                page.wait_for_timeout(400)

                # Capture all 14 desktop views at 1440x900
                for filename, label in PAGES:
                    click_nav(label)
                    if label in ("Mission Overview", "Live Telemetry", "Anomaly Detection", "Predictive Analytics", "Explainable AI", "Model Performance"):
                        page.wait_for_timeout(500)
                    # Wait for any lazy chart canvas to render
                    try:
                        if page.locator("canvas").count() > 0:
                            page.locator("canvas").first.wait_for(timeout=4000)
                    except Exception:
                        pass
                    page.screenshot(path=str(OUT / filename))
                    print(f"Captured {filename} ({label})")

                # Capture mobile viewport (390x844) of Mission Overview
                page.set_viewport_size({"width": 390, "height": 844})
                page.goto(url)
                page.locator("canvas").first.wait_for()
                page.wait_for_timeout(700)
                page.screenshot(path=str(OUT / "15-mobile-dashboard.png"))
                print("Captured 15-mobile-dashboard.png (mobile 390x844)")

                browser.close()

            if errors:
                print("Browser errors detected:", errors, file=sys.stderr)
                sys.exit(1)
            print(f"Done: 16 screenshots saved to {OUT}")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
