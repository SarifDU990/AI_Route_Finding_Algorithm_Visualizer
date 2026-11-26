# Final System Architecture Specification

**Course**: CSE 4101 & 4111 — Artificial Intelligence & AI Lab  
**Application**: AI-Powered Intelligent Route Finding & Search Algorithm Comparative Visualization Platform  
**Architecture Paradigm**: Decoupled Client-Server with Synchronized Dual-Engine Visualization

---

## 1. High-Level System Architecture

```
+---------------------------------------------------------------------------------------+
|                                    CLIENT BROWSER                                     |
|                                                                                       |
|  +-------------------------------------+   +---------------------------------------+  |
|  |       Real-World Leaflet Map        |   |       Cytoscape.js Graph View         |  |
|  | - OSM Vector Road Segments          |   | - Abstract Node-Link Topology         |  |
|  | - Dynamic Congestion Overlay        |   | - Force-Directed / Concentric Layout  |  |
|  | - Blocked Road Styling              |   | - Synchronized Active Exploration     |  |
|  | - Simultaneous Dual-Route Overlay   |   | - Segment Classification Classes      |  |
|  +-------------------------------------+   +---------------------------------------+  |
|                                     ^                 ^                               |
|                                     |                 |                               |
|                     +---------------------------------------+                         |
|                     |     Zustand Visualizer Store          |                         |
|                     | - Source & Destination Waypoints      |                         |
|                     | - Current Step Index & Playback Engine|                         |
|                     | - Search Event Replay Engine          |                         |
|                     | - Scenario History & Saved Experiments|                         |
|                     | - Route Comparison Overlay State      |                         |
|                     +---------------------------------------+                         |
|                                         ^                                             |
+-----------------------------------------|---------------------------------------------+
                                     HTTP / REST
                                          v
+---------------------------------------------------------------------------------------+
|                               FASTAPI BACKEND SERVER                                  |
|                                                                                       |
|  +------------------+  +----------------------+  +---------------------------------+  |
|  |  /api/graph      |  |  /api/algorithms     |  |  /api/scenarios & /experiments  |  |
|  | - GeoJSON Roads  |  | - Run Search         |  | - Apply Congestion / Closures   |  |
|  | - cKDTree Snap   |  | - Compare Multi-Run  |  | - History Revisions & Restore   |  |
|  | - Metadata       |  | - Tournament / Lab   |  | - SQLite Store & RFC 4180 CSV   |  |
|  +------------------+  +----------------------+  +---------------------------------+  |
|          |                        |                               |                   |
|          v                        v                               v                   |
|  +---------------------------------------------------------------------------------+  |
|  |                               Core Domain Services                              |  |
|  |                                                                                 |  |
|  |  [RoadGraphEngine]             [Algorithm Registry]       [ScenarioManager]     |  |
|  |  - dhanmondi.graphml           - BFS, DFS, UCS            - Modified Edges Map  |  |
|  |  - MultiDiGraph (3416N, 6961E) - IDS, A*, Weighted A*     - Version Counter     |  |
|  |  - SpatialNodeIndexer (cKDTree)- EventTracer & Metrics     - Revision History    |  |
|  |  - EdgeCostCalculator          - HeuristicCalculator      - Preset Scenarios    |  |
|  +---------------------------------------------------------------------------------+  |
|                                           |                                           |
|                                           v                                           |
|                              +-------------------------+                              |
|                              |  SQLite Persistence DB  |                              |
|                              |  data/experiments.db    |                              |
|                              +-------------------------+                              |
+---------------------------------------------------------------------------------------+
```

---

## 2. Backend Module Architecture

### 2.1 Core Modules (`backend/app/core/`)
- [`graph_engine.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/core/graph_engine.py):
  - Singleton `RoadGraphEngine` instance managing NetworkX `MultiDiGraph`.
  - Preserves directed edge identities `(u, v, key)`, one-way restrictions, and multi-lane parallel edges.
  - Maintains pre-indexed `edges_dict` and `nodes_dict` for $O(1)$ attribute lookups during search.
- [`cost_model.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/core/cost_model.py):
  - Evaluates non-negative scalar edge costs across `DISTANCE`, `TIME`, and `GENERALIZED`.
  - Returns `float("inf")` if `is_blocked = True`.

### 2.2 Spatial Indexing (`backend/app/network/`)
- [`spatial_indexer.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/network/spatial_indexer.py):
  - Builds 2D `scipy.spatial.cKDTree` from WGS84 $\rightarrow$ UTM Zone 46N ($\text{EPSG:32646}$) projected coordinates.
  - Guarantees $O(\log |V|)$ spatial snapping within configurable $r_{\max} = 1,000\text{ m}$.
  - Computes both projected planar and geodesic Haversine distance metrics.

### 2.3 Search Engine & Algorithm Modules (`backend/app/algorithms/`)
- [`base.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/algorithms/base.py): Abstract base class defining `run()` and structured `SearchResult`.
- [`events.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/algorithms/events.py): `EventTracer` emitting discrete `SearchEvent` objects (`START`, `NODE_EXPANDED`, `NODE_DISCOVERED`, `NODE_REVISITED`, `GOAL_FOUND`, `SEARCH_FAILED`).
- [`heuristics.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/algorithms/heuristics.py): Admissible and consistent heuristic bounds ($v_{\max} = 16.6667\text{ m/s}$).
- [`bfs.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/algorithms/bfs.py), [`dfs.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/algorithms/dfs.py), [`ucs.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/algorithms/ucs.py), [`ids.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/algorithms/ids.py), [`astar.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/algorithms/astar.py), [`weighted_astar.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/algorithms/weighted_astar.py): Independent implementations of each algorithm.

### 2.4 Environmental Scenario Manager (`backend/app/scenarios/`)
- [`scenario_manager.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/scenarios/scenario_manager.py):
  - Maintains integer `version` incremented on every scenario modification.
  - In-memory `modified_edges` map overlaying the underlying graph.
  - History stack supporting rollback via `restore_version(target)`.
  - Built-in presets: `satmasjid_rush_hour`, `mirpur_road_blockage`, `lake_perimeter_closure`.

### 2.5 Experiment Persistence (`backend/app/experiments/`)
- [`experiment_db.py`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/experiments/experiment_db.py):
  - SQLite database storing complete execution records, telemetry, and paths.
  - RFC 4180 standard CSV exporter stream.

---

## 3. REST API Endpoint Catalog

| HTTP Method | Path | Summary | Key Payload / Query Params |
|---|---|---|---|
| `GET` | `/api/health` | Health Check & Environment Status | Returns status, version, and platform specs |
| `GET` | `/api/graph/metadata` | Road Graph Topology Metrics | Returns node count, edge count, bounding box |
| `GET` | `/api/graph/geojson` | Complete Dhanmondi GeoJSON | Returns FeatureCollection of all road lines |
| `POST` | `/api/graph/snap` | Nearest Node Spatial Snapping | `{"latitude": float, "longitude": float}` |
| `GET` | `/api/algorithms/list` | Supported Search Algorithms | Returns metadata on all 6 algorithms |
| `POST` | `/api/algorithms/run` | Execute Search Algorithm | `{"source_node_id": int, "destination_node_id": int, "algorithm": str, "cost_objective": str, "weight": float}` |
| `POST` | `/api/algorithms/compare` | Multi-Algorithm Comparison Matrix | Executes all 6 algorithms on same snapshot |
| `POST` | `/api/algorithms/tournament`| Tournament Arena Evaluation | Compares algorithms based on criterion |
| `POST` | `/api/algorithms/heuristic-lab`| Bounded Suboptimality Trade-Offs | Evaluates Weighted A* across multiple weights |
| `POST` | `/api/algorithms/route-diff` | Segment Difference Breakdown | Partitions two routes into common, removed, added |
| `GET` | `/api/scenarios/current` | Active Environmental State | Returns modified edges and version number |
| `POST` | `/api/scenarios/traffic` | Apply Traffic Multipliers | `{"edge_ids": list, "traffic_level": str, "multiplier": float}` |
| `POST` | `/api/scenarios/closure` | Apply Directed Road Closures | `{"edge_ids": list, "is_blocked": bool, "both_directions": bool}` |
| `POST` | `/api/scenarios/reset` | Reset Road Conditions | Reverts edges back to Free Flow baseline |
| `POST` | `/api/scenarios/restore` | Rollback Scenario Version | `{"target_version": int}` |
| `GET` | `/api/experiments/` | List Saved Experiments | Query params: `limit`, `offset`, `algorithm` |
| `POST` | `/api/experiments/` | Persist Search Experiment Run | Saves telemetry, paths, metrics, and scenario version |
| `GET` | `/api/experiments/export/csv`| Export RFC 4180 CSV File | Stream downloads `dhaka_ai_experiments.csv` |

---

## 4. Frontend Architecture & State Management

### 4.1 State Store Architecture (`visualizerStore.ts`)
The visualizer relies on a centralized Zustand store maintaining:
1. **Waypoints State**: `source`, `destination` (with snapped node IDs and coordinates).
2. **Execution State**: `selectedAlgorithm`, `selectedObjective`, `weightedAStarWeight`, `isExecuting`, `result`.
3. **Playback Engine State**: `currentStepIndex`, `isPlaying`, `playbackSpeed`, `expandedNodes`, `discoveredNodes`, `exploredEdges`, `currentActiveNode`.
4. **Environmental State**: `scenarioState`, `selectedEdgeIds`, `scenarioRevisions`.
5. **Comparison Overlay State**: `comparisonOverlay` carrying baseline vs updated path coordinates, segmented edge IDs (`commonEdgeIds`, `removedEdgeIds`, `addedDetourEdgeIds`), and active filter (`BOTH`, `ORIGINAL`, `UPDATED`, `CHANGED_ONLY`, `NONE`).

### 4.2 Search Event Trace Replay Engine
When `/api/algorithms/run` responds with a sequence of discrete `SearchEvent` objects:
- Replay state at step $k$ is computed deterministically via `computeVisualStateAtStep(events, k, result)`:
  - Iterates events $e_0, \dots, e_k$.
  - Reconstructs frontier sets, expanded sets, and explored edge polylines without re-executing search.
  - Allows zero-latency scrubbing, stepping forward, stepping backward, and instantaneous jumping to solution.

### 4.3 Synchronized Dual Viewports
- **Real-World Leaflet Map (`RoadNetworkMap.tsx`)**:
  - Renders vector road network with priority styling: Priority 0 for comparison overlays, Priority 1 for active playback, Priority 2 for environmental conditions (traffic colors / blocked dashes).
- **Abstract Cytoscape Directed Graph (`CytoscapeGraphView.tsx`)**:
  - Direct translation of OSM nodes and directed edges into Cytoscape elements.
  - Preserves directed arrowheads, parallel edge curves, and updates active/frontier node classes in lockstep with the Leaflet map.

