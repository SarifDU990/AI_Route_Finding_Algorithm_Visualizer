import asyncio
import os
import sys
import time
import threading
import socket
from pathlib import Path
import uvicorn
from playwright.async_api import async_playwright

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = WORKSPACE_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

SCREENSHOT_DIR = Path("C:/Users/DELL/.gemini/antigravity/brain/397fbee4-f0f1-45f6-b092-96f68a095007")

DIAG_LOG = WORKSPACE_ROOT / "tests" / "e2e" / "diag.log"

def log_diag(msg):
    print(msg, flush=True)
    with open(DIAG_LOG, "a", encoding="utf-8") as f:
        f.write(f"{msg}\n")

if DIAG_LOG.exists():
    DIAG_LOG.unlink()

SERVER_PORT = 8001
server_instance = None

def start_server_in_thread():
    global server_instance
    log_diag("start_server_in_thread: importing app...")
    from app.main import app
    log_diag("start_server_in_thread: app imported, starting uvicorn...")
    config = uvicorn.Config(
        app=app,
        host="127.0.0.1",
        port=SERVER_PORT,
        log_level="warning",
        access_log=False
    )
    server_instance = uvicorn.Server(config)
    server_instance.run()

async def run_simultaneous_overlay_verification():
    log_diag("=" * 70)
    log_diag("STARTING SIMULTANEOUS ROUTE OVERLAY BROWSER VERIFICATION")
    log_diag(f"Target Port: {SERVER_PORT}")
    log_diag("=" * 70)

    server_thread = threading.Thread(target=start_server_in_thread, daemon=True)
    server_thread.start()
    log_diag(f"FastAPI + Static Web server starting on http://127.0.0.1:{SERVER_PORT}")

    log_diag("Waiting for server to initialize (15s)...")
    await asyncio.sleep(15)

    log_diag("Launching Chromium...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--disable-web-security", "--allow-running-insecure-content"]
        )
        context = await browser.new_context(viewport={"width": 1720, "height": 1150})
        page = await context.new_page()

        page.on("console", lambda msg: log_diag(f"[Browser Console] {msg.type}: {msg.text[:120]}") if msg.type in ("error", "warning") else None)
        page.on("pageerror", lambda err: log_diag(f"[Browser PageError] {err}"))

        try:
            log_diag(f"[Step 1] Loading application at http://127.0.0.1:{SERVER_PORT}...")
            await page.goto(f"http://127.0.0.1:{SERVER_PORT}", wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(2000)

            # 1. Set source and destination
            log_diag("[Step 2] Setting source and destination...")
            await page.evaluate("""() => {
                const store = window.__visualizerStore.getState();
                store.setSource({
                    clickedLat: 23.750,
                    clickedLon: 90.370,
                    snappedNodeId: 12633560757,
                    nodeLat: 23.7504,
                    nodeLon: 90.3705,
                    distanceMeters: 12.5
                });
                store.setDestination({
                    clickedLat: 23.740,
                    clickedLon: 90.380,
                    snappedNodeId: 4957614023,
                    nodeLat: 23.7405,
                    nodeLon: 90.3802,
                    distanceMeters: 8.2
                });
            }""")
            await page.wait_for_timeout(1000)

            # 2. Run baseline search
            log_diag("[Step 3] Running baseline search...")
            await page.evaluate("""async () => {
                const store = window.__visualizerStore.getState();
                await store.runSearch();
            }""")
            await page.wait_for_timeout(2000)

            # 3. Save as baseline experiment, block edge, rerun search, and compare
            log_diag("[Step 4] Saving baseline experiment, blocking road segment, and rerunning...")
            await page.evaluate("""async () => {
                const store = window.__visualizerStore.getState();
                const baselineResult = store.result;
                if (!baselineResult || !baselineResult.edge_path || baselineResult.edge_path.length === 0) {
                    throw new Error("Baseline result is missing or has empty edge path");
                }
                await store.saveCurrentAsExperiment('Baseline A* Route', 'Baseline before road closure');
                await store.loadSavedExperiments();

                // Select an edge from the baseline path to block
                const midIndex = Math.floor(baselineResult.edge_path.length / 2);
                const edgeToBlock = baselineResult.edge_path[midIndex];
                
                // Block the edge
                await store.applyClosure([edgeToBlock], true, true);
                
                // Re-run search on updated graph
                await store.runSearch();
                
                // Retrieve baseline experiment
                const expList = window.__visualizerStore.getState().savedExperiments;
                const baselineExp = expList.find(e => e.name.includes('Baseline A*')) || expList[0];
                
                // Activate comparison overlay
                window.__visualizerStore.getState().setComparisonFromActiveAndBaseline(baselineExp);
            }""")
            await page.wait_for_timeout(3000)

            # 4. Verify overlay is visible on Leaflet map
            log_diag("[Step 5] Capturing simultaneous before/after overlay screenshot...")
            overlay_screenshot = SCREENSHOT_DIR / "test_phase7_simultaneous_overlay.png"
            await page.screenshot(path=str(overlay_screenshot), full_page=True)
            log_diag(f"Captured: {overlay_screenshot}")

            # Verify presence of comparison controls
            control_bar = page.locator("text=Comparison:")
            is_visible = await control_bar.is_visible()
            log_diag(f"Comparison control bar visible: {is_visible}")
            assert is_visible, "Comparison control bar was not displayed!"

            log_diag("=" * 70)
            log_diag("SIMULTANEOUS ROUTE OVERLAY VERIFICATION COMPLETED SUCCESSFULLY!")
            log_diag("=" * 70)

        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(run_simultaneous_overlay_verification())
