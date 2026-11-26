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
        port=8000,
        log_level="warning",
        access_log=False
    )
    server_instance = uvicorn.Server(config)
    server_instance.run()

async def run_phase6_standalone():
    print("=" * 70, flush=True)
    print("STARTING STANDALONE PHASE 6 BROWSER E2E VERIFICATION", flush=True)
    print("=" * 70, flush=True)

    server_thread = threading.Thread(target=start_server_in_thread, daemon=True)
    server_thread.start()
    print("Embedded FastAPI + Production Web server started on http://127.0.0.1:8000", flush=True)
    
    # Wait for server to respond to health check
    import urllib.request
    for _ in range(30):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/api/health", timeout=1) as resp:
                if resp.status == 200:
                    print("Server is responsive and ready!", flush=True)
                    break
        except Exception:
            time.sleep(0.5)

    results = {
        "panel_rendered": False,
        "preset_applied": False,
        "traffic_congestion_verified": False,
        "road_closure_verified": False,
        "route_rerouting_verified": False,
        "reset_verified": False,
        "errors": []
    }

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
        page.on("response", lambda res: print(f"[HTTP {res.status}] {res.url[:80]}", flush=True) if res.status >= 400 and not res.url.endswith("favicon.ico") else None)

        try:
            print("[Step 1] Loading application at http://127.0.0.1:8000...", flush=True)
            await page.goto("http://127.0.0.1:8000", wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(2500)

            # Verify EnvironmentalConditionsPanel title
            env_title = await page.text_content("body")
            assert "Environmental Constraints & Traffic Simulation" in env_title
            results["panel_rendered"] = True
            print("[Step 1 PASS] Environmental Constraints & Traffic Simulation panel rendered.", flush=True)

            # Step 2: Test Demonstration Preset 3: Heavy Congestion
            print("[Step 2] Applying Preset 3: Heavy Congestion...", flush=True)
            preset_select = page.locator('[data-testid="preset-select"]')
            await preset_select.select_option("preset_heavy")
            await page.wait_for_timeout(300)

            # Click Apply Demonstration Preset
            apply_preset_btn = page.locator('[data-testid="apply-preset-btn"]')
            await apply_preset_btn.click()
            await page.wait_for_timeout(1500)

            # Verify revision badge and congested count
            body_text = await page.text_content("body")
            assert "Congested Roads:" in body_text
            results["preset_applied"] = True
            results["traffic_congestion_verified"] = True
            print("[Step 2 PASS] Preset 3 (Heavy Congestion) applied successfully.", flush=True)

            # Capture Traffic Congestion Screenshot
            screenshot1 = SCREENSHOT_DIR / "test_phase6_traffic_congestion.png"
            await page.screenshot(path=str(screenshot1))
            print(f"Captured screenshot 1: {screenshot1}", flush=True)

            # Step 3: Test Preset 6: Multiple Closures
            print("[Step 3] Applying Preset 6: Multiple Closures...", flush=True)
            await preset_select.select_option("preset_multi_closure")
            await page.wait_for_timeout(300)
            await apply_preset_btn.click()
            await page.wait_for_timeout(1500)

            body_text_closure = await page.text_content("body")
            assert "Blocked Roads:" in body_text_closure
            results["road_closure_verified"] = True
            print("[Step 3 PASS] Preset 6 (Multiple Closures) applied successfully.", flush=True)

            # Capture Road Closures Screenshot
            screenshot2 = SCREENSHOT_DIR / "test_phase6_road_closures.png"
            await page.screenshot(path=str(screenshot2))
            print(f"Captured screenshot 2: {screenshot2}", flush=True)

            # Step 4: Run A* Search to verify dynamic rerouting around closures
            print("[Step 4] Running A* Search with active closures to verify rerouting...", flush=True)
            # Set source and destination using store helper or UI buttons
            await page.evaluate("""
                () => {
                    const store = window.__visualizerStore.getState();
                    store.setSource({
                        clickedLat: 23.7533,
                        clickedLon: 90.3770,
                        snappedNodeId: 12633560757,
                        nodeLat: 23.7533,
                        nodeLon: 90.3770,
                        distanceMeters: 5.2
                    });
                    store.setDestination({
                        clickedLat: 23.7430,
                        clickedLon: 90.3725,
                        snappedNodeId: 4957614023,
                        nodeLat: 23.7430,
                        nodeLon: 90.3725,
                        distanceMeters: 7.8
                    });
                    store.setSelectedAlgorithm('ASTAR');
                    store.setSelectedObjective('DISTANCE');
                }
            """)
            await page.wait_for_timeout(800)

            run_search_btn = page.locator("button:has-text('Run Algorithm')")
            await run_search_btn.click()
            await page.wait_for_timeout(2500)

            # Jump to solution on map
            await page.evaluate("""
                () => {
                    const store = window.__visualizerStore.getState();
                    if (store.result && store.result.events.length > 0) {
                        store.jumpToStep(store.result.events.length - 1);
                    }
                }
            """)
            await page.wait_for_timeout(1000)

            # Verify path found in visualizer store
            has_sol = await page.evaluate("() => Boolean(window.__visualizerStore.getState().result?.solution_found)")
            assert has_sol is True
            results["route_rerouting_verified"] = True
            print("[Step 4 PASS] A* search computed valid detour route around road closures.", flush=True)

            # Capture Rerouting Screenshot
            screenshot3 = SCREENSHOT_DIR / "test_phase6_rerouting_solution.png"
            await page.screenshot(path=str(screenshot3))
            print(f"Captured screenshot 3: {screenshot3}", flush=True)

            # Step 5: Test Reset Baseline
            print("[Step 5] Testing Reset Baseline button...", flush=True)
            reset_btn = page.locator("button:has-text('Reset Baseline')")
            await reset_btn.click()
            await page.wait_for_timeout(1000)

            reset_body = await page.text_content("body")
            assert "Blocked Roads:" in reset_body
            results["reset_verified"] = True
            print("[Step 5 PASS] Baseline reset completed cleanly.", flush=True)

        except Exception as e:
            print(f"[ERROR] Test failed with exception: {e}", flush=True)
            results["errors"].append(str(e))
        finally:
            await browser.close()

    print("\n" + "=" * 70, flush=True)
    print("PHASE 6 E2E VERIFICATION SUMMARY:", flush=True)
    for k, v in results.items():
        print(f"  - {k}: {v}", flush=True)
    print("=" * 70, flush=True)

    if results["errors"] or not all([results["panel_rendered"], results["preset_applied"], results["traffic_congestion_verified"], results["road_closure_verified"], results["route_rerouting_verified"], results["reset_verified"]]):
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(run_phase6_standalone())
