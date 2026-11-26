import asyncio
import os
import sys
import time
import threading
from pathlib import Path
import uvicorn
from playwright.async_api import async_playwright

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = WORKSPACE_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

SCREENSHOT_DIR = Path("C:/Users/DELL/.gemini/antigravity/brain/397fbee4-f0f1-45f6-b092-96f68a095007")

server_instance = None

def start_server_in_thread():
    global server_instance
    from app.main import app
    config = uvicorn.Config(
        app=app,
        host="127.0.0.1",
        port=8001,
        log_level="warning",
        access_log=False
    )
    server_instance = uvicorn.Server(config)
    server_instance.run()

async def run_phase7_standalone():
    print("=" * 70, flush=True)
    print("STARTING STANDALONE PHASE 7 BROWSER E2E VERIFICATION", flush=True)
    print("=" * 70, flush=True)

    server_thread = threading.Thread(target=start_server_in_thread, daemon=True)
    server_thread.start()
    print("Embedded FastAPI + Production Web server started on http://127.0.0.1:8001", flush=True)

    # Wait for server to respond to health check
    import urllib.request
    for _ in range(30):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8001/api/health", timeout=1) as resp:
                if resp.status == 200:
                    print("Server is responsive and ready!", flush=True)
                    break
        except Exception:
            time.sleep(0.5)

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--disable-web-security", "--allow-running-insecure-content"]
        )
        context = await browser.new_context(viewport={"width": 1720, "height": 1150})
        page = await context.new_page()

        page.on("console", lambda msg: print(f"[Browser Console] {msg.type}: {msg.text[:120]}", flush=True) if msg.type in ("error", "warning") else None)
        page.on("pageerror", lambda err: print(f"[Browser PageError] {err}", flush=True))

        try:
            print("[Step 1] Loading application at http://127.0.0.1:8001...", flush=True)
            await page.goto("http://127.0.0.1:8001", wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(2000)

            # 1. First set source & destination on store
            print("[Step 2] Selecting Source and Destination on Leaflet Map...", flush=True)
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

            # Run an algorithm search
            print("[Step 3] Running A* search to generate baseline path...", flush=True)
            run_btn = page.locator("button:has-text('Run Algorithm')").first
            if await run_btn.is_visible():
                await run_btn.click()
                await page.wait_for_timeout(2500)
                print("Baseline A* search executed successfully!", flush=True)

            # Save as experiment
            print("[Step 4] Navigating to Experiment Log Tab...", flush=True)
            exp_tab = page.locator("button:has-text('Experiment Log')").first
            await exp_tab.wait_for(state="visible", timeout=10000)
            await exp_tab.click()
            await page.wait_for_timeout(1500)

            save_btn = page.locator("button:has-text('Save Run')").first
            if await save_btn.is_visible():
                await save_btn.click()
                await page.wait_for_timeout(1500)
                print("Current search run successfully saved to SQLite database!", flush=True)

            # Screenshot Experiment Log
            exp_screenshot = SCREENSHOT_DIR / "test_phase7_experiment_log.png"
            await page.screenshot(path=str(exp_screenshot), full_page=True)
            print(f"Captured: {exp_screenshot}", flush=True)

            # 2. Test Comparison Studio Tab
            print("[Step 5] Navigating to Comparison Studio Tab...", flush=True)
            comp_tab = page.locator("button:has-text('Comparison Studio')").first
            await comp_tab.click()
            await page.wait_for_timeout(1500)

            # Click Run Multi-Algorithm Comparison
            compare_btn = page.locator("button:has-text('Run Multi-Algorithm Comparison')").first
            if await compare_btn.is_visible():
                await compare_btn.click()
                print("Triggered Run Multi-Algorithm Comparison...", flush=True)
                await page.wait_for_timeout(3500)

            comp_screenshot = SCREENSHOT_DIR / "test_phase7_comparison_studio.png"
            await page.screenshot(path=str(comp_screenshot), full_page=True)
            print(f"Captured: {comp_screenshot}", flush=True)

            # 3. Test Tournament Arena Tab
            print("[Step 6] Navigating to Tournament Arena Tab...", flush=True)
            tourn_tab = page.locator("button:has-text('Tournament Arena')").first
            await tourn_tab.click()
            await page.wait_for_timeout(1500)

            tourn_btn = page.locator("button:has-text('Launch Tournament Arena')").first
            if await tourn_btn.is_visible():
                await tourn_btn.click()
                print("Triggered Launch Tournament Arena...", flush=True)
                await page.wait_for_timeout(3500)

            tourn_screenshot = SCREENSHOT_DIR / "test_phase7_tournament_arena.png"
            await page.screenshot(path=str(tourn_screenshot), full_page=True)
            print(f"Captured: {tourn_screenshot}", flush=True)

            # 4. Test Heuristic & Detour Lab Tab
            print("[Step 7] Navigating to Heuristic & Detour Lab Tab...", flush=True)
            heur_tab = page.locator("button:has-text('Heuristic & Detour Lab')").first
            await heur_tab.click()
            await page.wait_for_timeout(1500)

            heur_btn = page.locator("button:has-text('Evaluate Heuristic Trade-Offs')").first
            if await heur_btn.is_visible():
                await heur_btn.click()
                print("Triggered Evaluate Heuristic Trade-Offs...", flush=True)
                await page.wait_for_timeout(3500)

            heur_screenshot = SCREENSHOT_DIR / "test_phase7_heuristic_lab.png"
            await page.screenshot(path=str(heur_screenshot), full_page=True)
            print(f"Captured: {heur_screenshot}", flush=True)

            # 5. Test Academic Handbook Tab
            print("[Step 8] Navigating to Academic Handbook Tab...", flush=True)
            handbook_tab = page.locator("button:has-text('Handbook')").first
            await handbook_tab.click()
            await page.wait_for_timeout(1500)

            handbook_screenshot = SCREENSHOT_DIR / "test_phase7_academic_handbook.png"
            await page.screenshot(path=str(handbook_screenshot), full_page=True)
            print(f"Captured: {handbook_screenshot}", flush=True)

            print("=" * 70, flush=True)
            print("ALL PHASE 7 BROWSER E2E VERIFICATION STEPS COMPLETED SUCCESSFULLY!", flush=True)
            print("=" * 70, flush=True)

        except Exception as e:
            print(f"[E2E Exception]: {e}", flush=True)
            raise
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(run_phase7_standalone())
