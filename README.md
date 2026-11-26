# AI-Powered Intelligent Route Finding & Search Algorithm Comparative Visualization System

**Course:** CSE 4101 & 4111 — Artificial Intelligence & AI Lab  
**Institution:** Department of Computer Science & Engineering, University of Dhaka (CSEDU)  
**Study Area:** Dhanmondi, Dhaka, Bangladesh (Real OpenStreetMap Road Network)

An interactive, full-stack geospatial AI search and dynamic rerouting platform built on real OpenStreetMap (OSM) infrastructure for Dhanmondi, Dhaka. Designed for deterministic, first-principles algorithm execution, synchronized step-by-step visual tracing, traffic & waterlogging simulation, and reproducible empirical comparison.

---

## Key Features

- **Authentic Dhanmondi OSM Network (`3,416` Nodes, `6,961` Directed Edges):**
  - Preserves `MultiDiGraph` topology, strict one-way street semantics, and parallel carriageway edges (`u_v_key`).
  - No synthetic roads and no NetworkX built-in search/shortest-path routines.
- **Metric-Projected Spatial Snapping:**
  - Projects WGS84 coordinates (`EPSG:4326`) into UTM Zone 46N (`EPSG:32646`) meters using `pyproj` and resolves arbitrary map clicks in $O(\log |V|)$ via `scipy.spatial.cKDTree` (with `1,000 m` out-of-bounds validation).
- **Six Independent Search Algorithms (Python Backend Single Source of Truth):**
  - **Uninformed:** Breadth-First Search (`BFS`), Depth-First Search (`DFS`), Uniform Cost Search (`UCS` / Dijkstra), Iterative Deepening Search (`IDS` with branch cycle checking and iteration depth pruning).
  - **Informed:** `A*` Search and `Weighted A*` Search ($w \ge 1.0$, with closed-node reopening to preserve $C \le w \cdot C^*$).
- **Multi-Objective Cost Modeling & Admissible Heuristics:**
  - **Distance (meters):** $h_{\text{dist}}(n) = \text{Haversine}(n, \text{goal})$
  - **Travel Time (seconds):** $h_{\text{time}}(n) = \text{Haversine}(n, \text{goal}) / v_{\max}$, with $v_{\max} = 60\text{ km/h}$ ($16.67\text{ m/s}$)
  - **Generalized Cost:** Composite weighted sum ($\alpha \cdot t + \beta \cdot d + \text{penalty}$, with $\alpha = 1.0, \beta = 0.001$)
- **Unified Control Studio Sidebar & Synchronized Dual Views:**
  - Collapsible **Control Studio** sidebar hosting waypoints (with street/intersection names), algorithm controls, multi-speed step playback (`1x`–`50x`), environmental simulation, live telemetry, and turn-by-turn **Route Path** street/edge inspection.
  - Synchronized **Leaflet.js** geospatial map (tracing exact OSM road geometries) and **Cytoscape.js** abstract directed graph view.
- **Dynamic Environmental Constraints & Heavy Rain Waterlogging:**
  - **Traffic Multipliers:** `Free Flow (1.0x)`, `Moderate (1.5x)`, `Heavy (2.5x)`, `Severe (4.0x)`, affecting effective speed and travel time while preserving physical distance invariance.
  - **Road Closures:** One-way or two-way directed road blocking with versioned snapshot rollback.
  - **Heavy Rain & Waterlogging Simulation:** Click anywhere on the map (or apply Preset 9) to submerge and block a `120 m` flooded core while applying `2.5x` spillover slowdown across a `300 m` perimeter buffer.
- **Comparative Analysis & SQLite Experiment Log:**
  - Side-by-side 6-algorithm comparison charts in **Comparison Studio**, immutable SQLite experiment persistence (`data/experiments.db`), CSV export, and **Before/After Simultaneous Map Overlay** (`Original` vs. `Updated Detour`).

---

## Visual Showcase

| Initial Network & Waypoint Snapping | A* Search Result & Exploration |
|:---:|:---:|
| ![Initial Map](docs/images/test_phase8_step1_initial_map.png) | ![A* Search Result](docs/images/test_phase8_step5_search_result.png) |

| Dynamic Road Closure & Rerouting | Before/After Simultaneous Overlay |
|:---:|:---:|
| ![Road Closure](docs/images/test_phase8_step9_road_closure.png) | ![Simultaneous Overlay](docs/images/test_phase8_step11_simultaneous_overlay.png) |

---

## Benchmark Summary (Cross-Dhanmondi Pair 1 — Distance Objective)

Source & Destination: Satmasjid Road (`#12633560757`) $\rightarrow$ Road 7 / Lake (`#4957614023`), Baseline Free Flow:

| Algorithm | Path Cost (m) | Hops | Nodes Expanded | Runtime (ms) | Optimality Ratio ($C / C^*$) |
|---|---:|---:|---:|---:|---:|
| **BFS** | 2,440.05 | **23** | 1,264 | 23.36 | 1.558 (Hop-Optimal) |
| **DFS** | 19,552.98 | 215 | 1,985 | 45.57 | 12.481 (Suboptimal) |
| **UCS** | **1,566.66** | 26 | 1,547 | 32.69 | **1.000 (Optimal)** |
| **IDS** | 2,440.05 | **23** | 52,375 | 906.01 | 1.558 (Hop-Optimal) |
| **A\*** | **1,566.66** | 26 | **162** | **3.92** | **1.000 (Optimal)** |
| **Weighted A\* ($w=1.5$)** | 1,618.31 | 25 | **46** | **1.25** | **1.033** ($\le 1.500$) |
| **Weighted A\* ($w=2.0$)** | 1,623.17 | 25 | **35** | **0.90** | **1.036** ($\le 2.000$) |

---

## Project Architecture

```text
├── backend/
│   ├── app/
│   │   ├── algorithms/      # Independent BFS, DFS, UCS, IDS, A*, Weighted A*, heuristics, metrics, tracer
│   │   ├── api/             # FastAPI routers (graph, algorithms, scenarios, experiments, health)
│   │   ├── core/            # RoadGraphEngine & EdgeCostCalculator
│   │   ├── experiments/     # SQLite persistence & CSV export
│   │   ├── models/          # Pydantic request/response schemas
│   │   ├── network/         # OSMNetworkLoader & UTM cKDTree SpatialNodeIndexer
│   │   ├── scenarios/       # ScenarioManager (traffic, closures, waterlogging, presets, history)
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/               # 102 pytest unit, integration, benchmark, and audit tests
│   ├── requirements.txt
│   └── run_backend.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Graph/       # CytoscapeGraphView.tsx (abstract directed graph)
│   │   │   ├── Map/         # RoadNetworkMap.tsx (Leaflet OSM map + overlays)
│   │   │   ├── Panels/      # Comparison Studio, Experiment Log, Handbook
│   │   │   ├── Sidebar/     # VisualizerSidebar.tsx (Control Studio & Route Steps)
│   │   │   └── HealthStatusCard.tsx
│   │   ├── services/        # Axios API client
│   │   ├── stores/          # Zustand visualizerStore.ts
│   │   ├── types/           # TypeScript interfaces
│   │   ├── utils/           # Road/intersection label resolver
│   │   └── App.tsx
│   └── package.json
├── data/
│   └── road_networks/       # Pre-cached Dhanmondi OSM GraphML, GeoJSON, nodes & edges
├── docs/                    # Final reports, benchmarks, architecture, demo & evaluation guides
├── scripts/
│   └── run_academic_benchmarks.py
└── tests/e2e/               # Playwright end-to-end verification suites
```

---

## Getting Started (Run Locally)

### Prerequisites
- **Python 3.11+**
- **Node.js 18+** & **npm**

### 1. Start the FastAPI Backend
```bash
cd backend
python -m venv venv

# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
python run_backend.py
```
The API server starts at `http://127.0.0.1:8000` (interactive Swagger docs at `http://127.0.0.1:8000/docs`).

### 2. Start the React Frontend
Open a second terminal from the project root:
```bash
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173` in your browser.

---

## Testing & Verification

Run the complete backend test suite (`102` tests):
```bash
# From project root (using backend virtual environment)
backend\venv\Scripts\python.exe -m pytest backend/tests
```

Verify the frontend TypeScript check and Vite production bundle:
```bash
cd frontend
npm run build
```

---

## Core API Endpoints

- **Graph & Snapping:** `GET /api/graph/metadata`, `GET /api/graph/geojson`, `GET /api/graph/nodes`, `POST /api/graph/snap`
- **Search & Analysis:** `GET /api/algorithms/list`, `POST /api/algorithms/run`, `POST /api/algorithms/compare`
- **Dynamic Scenarios:** `POST /api/scenarios/traffic`, `POST /api/scenarios/closure`, `POST /api/scenarios/waterlogging`, `GET /api/scenarios/presets`, `POST /api/scenarios/preset`, `POST /api/scenarios/reset`, `POST /api/scenarios/restore`
- **Experiments & Diagnostics:** `GET /api/experiments/`, `POST /api/experiments/`, `POST /api/experiments/compare`, `GET /api/experiments/export/csv`, `GET /api/health`

---

## Academic Documentation

- [Final Project Report](docs/FINAL_PROJECT_REPORT.md)
- [Final Algorithm Comparison & Trade-Off Analysis](docs/FINAL_ALGORITHM_COMPARISON.md)
- [System Architecture](docs/FINAL_SYSTEM_ARCHITECTURE.md)
- [Demo Guide](docs/FINAL_DEMO_GUIDE.md)
