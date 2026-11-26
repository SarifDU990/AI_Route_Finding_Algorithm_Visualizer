# Instructor Demonstration Guide: AI Search Algorithm Visualizer

**Course**: CSE 4101 & 4111 — Artificial Intelligence & AI Lab  
**Application**: AI-Powered Intelligent Route Finding & Search Algorithm Comparative Visualization System  
**Target Audience**: Course Instructors, Lab Evaluators, and Students

---

## 1. Quick-Start Setup

To launch the complete application for an interactive evaluation session:

### Option A: Using the Automated Production Runner (FastAPI + Static Dist)
```powershell
# From project root:
.\backend\venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```
Open your browser to: **`http://127.0.0.1:8000`**

### Option B: Development Mode (Vite Hot-Reloading + FastAPI Backend)
```powershell
# Terminal 1: Backend API
cd backend
.\venv\Scripts\uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend Dev Server
cd frontend
npm run dev
```
Open your browser to: **`http://localhost:5173`**

---

## 2. Recommended Demonstration Landmarks

For optimal visual demonstration across Dhanmondi's network:

- **Source Waypoint**:
  - **Location**: Satmasjid Road (near Road 27 intersection)
  - **Approx GPS**: $23.7504^\circ\text{N}, 90.3705^\circ\text{E}$
  - **Snapped OSM Node**: `12633560757`
  - **Visual Cue**: Red/Orange pin marker on the western major arterial corridor.

- **Destination Waypoint**:
  - **Location**: Dhanmondi Lake Park (near Road 8A / Lake Bridge)
  - **Approx GPS**: $23.7405^\circ\text{N}, 90.3802^\circ\text{E}$
  - **Snapped OSM Node**: `4957614023`
  - **Visual Cue**: Emerald pin marker beside the central lake.

---

## 3. Step-by-Step Instructor Demonstration Script

### Act 1: The Road Graph Engine & Spatial Snapping
1. **Explain the Study Area**:
   - Point out that this is not synthetic grid data. It is the authentic OpenStreetMap MultiDiGraph of Dhanmondi containing **3,416 intersection nodes** and **6,961 directed edge segments**.
   - Show that one-way streets, parallel dual-carriageway carriageways, and dead-ends are strictly preserved.
2. **Demonstrate Spatial Snapping**:
   - Click anywhere slightly off-road or on a building footprint in Dhanmondi.
   - Point out how the **cKDTree spatial indexer (UTM Zone 46N)** projects the click onto the nearest topological intersection node within milliseconds and displays snapping distance telemetry.

---

### Act 2: Uninformed vs. Informed Search Comparison
1. **Run Breadth-First Search (BFS)**:
   - Select `BFS` and Cost Objective `Distance`.
   - Click **Run Algorithm**.
   - Use the playback slider to scrub through the expansion waves.
   - **Key Teaching Point**: Point out that BFS expands outward uniformly in all directions in radial concentric waves. Note that it finds a **23-hop path** of **2440.05 meters**.
2. **Run Uniform Cost Search (UCS)**:
   - Select `UCS` and Cost Objective `Distance`. Click **Run Algorithm**.
   - **Key Teaching Point**: Notice that UCS expands in ellipses biased toward lower road lengths, discovering an optimal **1566.66-meter path**. Explain why this 26-hop route is 873 meters shorter than BFS's 23-hop route (hop optimality vs. cost optimality).
3. **Run A\* Search**:
   - Select `A* Search` and Cost Objective `Distance`. Click **Run Algorithm**.
   - **Key Teaching Point**: Watch the frontier focus like a directional searchlight pointing straight from Satmasjid Road toward Dhanmondi Lake.
   - Point out the metrics: A* produces the **exact same 1566.66-meter optimal path** as UCS, but requires **only 162 expanded nodes compared to 1,547 for UCS** (an $89.5\%$ reduction in computational work).

---

### Act 3: Bounded Suboptimality with Weighted A*
1. **Heuristic & Detour Lab Tab**:
   - Click the **Heuristic Lab** tab in the top header.
   - Click **Evaluate Heuristic Trade-Offs**.
   - **Key Teaching Point**: Walk the instructor through the generated trade-off curve:
     - At $w = 1.0$: Exactly optimal ($1566.66\text{ m}$, 162 nodes expanded).
     - At $w = 1.5$: Search effort drops to **46 expanded nodes** ($71.6\%$ fewer than A*), while the path cost is $1618.31\text{ m}$ (only $+3.3\%$ cost suboptimality, well under the $50\%$ bound).
     - At $w = 2.0$: Search effort drops to **35 expanded nodes** ($1623.17\text{ m}$).

---

### Act 4: Dynamic Environmental Constraints & Route Replanning
1. **Save the Baseline Route**:
   - Run A* on the baseline graph.
   - Switch to **Experiment Log** tab and click **Save Current Run**.
   - Name it `Baseline A* Run (v0)`.
2. **Simulate Traffic Congestion**:
   - Open the **Environmental Conditions** panel.
   - Select `Severe (4.0x)` traffic.
   - Click on Satmasjid Road.
   - Switch objective to `Travel Time` and re-run search.
   - Show how the algorithm automatically diverts away from congested corridors onto parallel residential roads.
3. **Simulate a Road Closure**:
   - In the **Environmental Conditions** panel, enable **Road Closure Simulation**.
   - Click on a critical road segment along the active path.
   - Observe the road turn into a **Red Dashed Polyline** with blockage markers.
   - Click **Run Algorithm** to re-route.
   - Notice that the new route successfully computes an optimal detour around the blockage.

---

### Act 5: Simultaneous Before/After Route Comparison
1. **Activate Simultaneous Route Overlay**:
   - In the **Comparison Studio** or **Route Diff** panel, select the saved `Baseline A* Run (v0)` to compare against the active detour route.
   - Observe the Leaflet map:
     - **Original/Baseline Route**: Rendered as a distinct **Blue Dashed Polyline**.
     - **Updated/Detour Route**: Rendered as an **Emerald Solid Polyline**.
     - **Shared Segments**: Styled as **Cyan Solid** (showing where both routes agree).
     - **Blocked Segment**: Styled as **Red Dashed** (showing the exact blockage point).
2. **Interactive Comparison Filter Controls**:
   - Use the floating top-center control bar:
     - Click `Both Routes`: View dual overlay.
     - Click `Original Route`: Isolate the baseline path.
     - Click `Updated Route`: Isolate the replanned detour.
     - Click `Changed Segments`: Highlights only the detour branch and removed road sections.
     - Click `Clear Comparison`: Return to standard single-route visualizer.

---

### Act 6: Multi-Algorithm Tournament & CSV Export
1. **Launch Algorithm Tournament**:
   - Click the **Tournament Arena** tab.
   - Select Criterion: `Cost Optimality`, `Expansion Efficiency`, or `Runtime Speed`.
   - Click **Launch Tournament Arena**.
   - Show the podium ranking, gold/silver/bronze badges, and comparative bar charts.
2. **Export Telemetry to CSV**:
   - Click the **Experiment Log** tab.
   - Click **Export CSV (RFC 4180)**.
   - Open the downloaded `dhaka_ai_experiments.csv` in Excel or Notepad to demonstrate real persisted telemetry data.

---

## 4. Expected Demonstration Visuals Reference

1. **Initial Leaflet Map**:
   ![Initial Map](file:///C:/Users/DELL/.gemini/antigravity/brain/397fbee4-f0f1-45f6-b092-96f68a095007/test_phase8_step1_initial_map.png)

2. **A\* Search Solution Path & Metrics**:
   ![Search Solution](file:///C:/Users/DELL/.gemini/antigravity/brain/397fbee4-f0f1-45f6-b092-96f68a095007/test_phase8_step5_search_result.png)

3. **Step-by-Step Frontier Playback**:
   ![Playback](file:///C:/Users/DELL/.gemini/antigravity/brain/397fbee4-f0f1-45f6-b092-96f68a095007/test_phase8_step6_playback.png)

4. **Severe Traffic Congestion**:
   ![Traffic Applied](file:///C:/Users/DELL/.gemini/antigravity/brain/397fbee4-f0f1-45f6-b092-96f68a095007/test_phase8_step8_traffic_applied.png)

5. **Directed Road Closure**:
   ![Road Closure](file:///C:/Users/DELL/.gemini/antigravity/brain/397fbee4-f0f1-45f6-b092-96f68a095007/test_phase8_step9_road_closure.png)

6. **Simultaneous Before/After Route Comparison Overlay**:
   ![Simultaneous Overlay](file:///C:/Users/DELL/.gemini/antigravity/brain/397fbee4-f0f1-45f6-b092-96f68a095007/test_phase8_step11_simultaneous_overlay.png)

7. **Synchronized Cytoscape Directed Graph View**:
   ![Cytoscape View](file:///C:/Users/DELL/.gemini/antigravity/brain/397fbee4-f0f1-45f6-b092-96f68a095007/test_phase8_step12_cytoscape_view.png)

8. **Saved Experiments Log & Database**:
   ![Experiment Log](file:///C:/Users/DELL/.gemini/antigravity/brain/397fbee4-f0f1-45f6-b092-96f68a095007/test_phase8_step14_saved_experiments.png)

