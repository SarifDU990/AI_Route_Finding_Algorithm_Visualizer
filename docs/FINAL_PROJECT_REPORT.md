# Final Project Report: AI-Powered Intelligent Route Finding & Search Algorithm Comparative Visualization Platform

**Course**: CSE 4101 & 4111 — Artificial Intelligence & AI Lab  
**Department**: Computer Science and Engineering, University of Dhaka (CSEDU)  
**Study Area**: Dhanmondi, Dhaka, Bangladesh  
**Status**: Production Ready & Academically Verified

---

## 1. Introduction and Motivation

Urban navigation in mega-cities like Dhaka presents severe algorithmic and logistical challenges. The road network of Dhanmondi is characterized by high topological complexity, non-planar road intersections, strict one-way traffic restrictions, parallel carriageways, dynamic traffic congestion, and frequent road closures. 

Traditional navigation software packages provide black-box routing that conceals the underlying state-space exploration mechanisms. In the context of academic computer science education (CSE 4101 & 4111), there is a critical need for an interactive, deterministic, and visually rigorous platform capable of executing, visualizing, and comparing classical artificial intelligence search algorithms on real-world geospatial infrastructure.

This project implements an end-to-end, production-grade system that couples real OpenStreetMap (OSM) spatial data with custom, library-independent implementations of six foundational search algorithms:
1. Breadth-First Search (BFS)
2. Depth-First Search (DFS)
3. Uniform Cost Search (UCS / Dijkstra)
4. Iterative Deepening Search (IDS / IDDFS)
5. A* Search
6. Weighted A* Search ($w \ge 1.0$)

---

## 2. Problem Statement

Given a directed road network graph $G = (V, E)$, an arbitrary user-selected origin coordinate $q_s = (\text{lat}_s, \text{lon}_s)$, an arbitrary destination coordinate $q_d = (\text{lat}_d, \text{lon}_d)$, and a cost objective $J \in \{\text{Distance}, \text{Travel Time}, \text{Generalized Cost}\}$:

1. **Spatial Snapping**: Project $q_s$ and $q_d$ onto valid topological intersection nodes $s, d \in V$ such that $\text{dist}(q_s, s) \le r_{\max}$ using metric-projected spatial indexing.
2. **Deterministic State-Space Search**: Compute a directed walk $P = (s = v_0, v_1, \dots, v_k = d)$ minimizing the objective cost $c(P) = \sum_{i=0}^{k-1} c(v_i, v_{i+1})$ while respecting one-way constraints, parallel edge identities, and dynamic edge blockages.
3. **Execution Telemetry**: Record every search decision (discovery, expansion, frontier modification, pruning, backtracking) as a discrete event trace for step-by-step educational visualization.
4. **Dynamic Adaptation**: Allow interactive imposition of traffic congestion multipliers and road closures, recalculating optimal detours and comparing baseline vs updated routes simultaneously.

---

## 3. System Objectives

- **Data Authenticity**: Ingest and preserve authentic OpenStreetMap road network geometry and metadata for Dhanmondi without synthetic road generation or destructive graph simplification.
- **Algorithmic Autonomy**: Implement all six search algorithms from first principles without using NetworkX built-in search functions.
- **Mathematical Rigor**: Formulate provably admissible and consistent heuristics for all evaluation objectives.
- **Dual Visual Synchronization**: Maintain synchronized real-world Leaflet geospatial rendering and abstract directed Cytoscape graph topology.
- **Empirical Reproducibility**: Guarantee exact benchmark reproducibility with persisted experiment tracking and CSV export.

---

## 4. System Architecture

The application adopts a decoupled, client-server architecture:
- **Backend Engine (FastAPI / Python 3.11)**:
  - Graph Engine & Spatial Snapping: [`RoadGraphEngine`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/core/graph_engine.py), [`SpatialNodeIndexer`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/network/spatial_indexer.py)
  - Cost Modeling: [`EdgeCostCalculator`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/core/cost_model.py)
  - Algorithms: [`BaseSearchAlgorithm`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/algorithms/base.py), [`EventTracer`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/algorithms/events.py)
  - Scenario & Environmental Manager: [`ScenarioManager`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/scenarios/scenario_manager.py)
  - Persistence Store: [`ExperimentDatabase`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/backend/app/experiments/experiment_db.py) (SQLite)
- **Frontend Visualizer (React 18 / TypeScript / Vite / Tailwind CSS)**:
  - Visualizer Store: [`visualizerStore.ts`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/frontend/src/stores/visualizerStore.ts) (Zustand)
  - Real-World Geospatial Map: [`RoadNetworkMap.tsx`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/frontend/src/components/Map/RoadNetworkMap.tsx) (Leaflet)
  - Abstract Directed Graph: [`CytoscapeGraphView.tsx`](file:///d:/Study%20Materials%20DU/4th%20Year%201st%20Semester%20-%20CSEDU/CSE%20-%204101%20&%204111%20(AI)/Lab/Task_1/frontend/src/components/Graph/CytoscapeGraphView.tsx) (Cytoscape.js)
  - Analysis Panels: Tournament Arena, Heuristic Lab, Route Diff, Experiment Log, Academic Handbook.

---

## 5. OSM Road Network Modeling & Spatial Indexing

### 5.1 Graph Topology
- **Dataset**: OpenStreetMap extract of Dhanmondi bounding box $[23.7330^\circ\text{N}, 23.7600^\circ\text{N}] \times [90.3650^\circ\text{E}, 90.3880^\circ\text{E}]$.
- **Graph Primitive**: Directed MultiDiGraph ($G = (V, E)$).
- **Node Count ($|V|$)**: 3,416 intersection nodes.
- **Edge Count ($|E|$)**: 6,961 directed edge instances.
- **One-Way Preservation**: Enforced strictly via OSM `oneway` tags. Traversal in the reverse direction is prevented.
- **Parallel Edges**: Preserved using composite edge keys `(u, v, key)` ensuring multi-lane carriageways remain discrete.

### 5.2 Metric-Projected Spatial Snapping
Geographic coordinates $(\phi, \lambda)$ suffer from distortion under Euclidean metrics. The spatial snapping engine utilizes:
1. Coordinate Transformation: WGS84 ($\text{EPSG:4326}$) $\rightarrow$ UTM Zone 46N ($\text{EPSG:32646}$).
2. Spatial Index: 2D `scipy.spatial.cKDTree` built from UTM projected coordinates.
3. Query Complexity: $O(\log |V|)$ nearest-neighbor query.
4. Distance Metric: Both projected planar distance and spherical Haversine geodesic distance are computed:
   $$d_{\text{haversine}} = 2 R \arcsin \sqrt{\sin^2\left(\frac{\Delta \phi}{2}\right) + \cos \phi_1 \cos \phi_2 \sin^2\left(\frac{\Delta \lambda}{2}\right)}$$
5. Snapping Bound: Rejects clicks exceeding $r_{\max} = 1,000\text{ meters}$.

---

## 6. Search Algorithm Theory & Mathematical Foundations

### 6.1 Cost Objectives
1. **Distance Objective**:
   $$c_{\text{dist}}(e) = \text{length}(e) \quad (\text{meters})$$
2. **Travel Time Objective**:
   $$c_{\text{time}}(e) = \frac{\text{length}(e)}{v_{\text{effective}}(e)} \quad (\text{seconds}), \quad v_{\text{effective}} = \frac{v_{\text{base}}(e)}{\text{multiplier}_{\text{traffic}}}$$
3. **Generalized Cost Objective**:
   $$c_{\text{gen}}(e) = \alpha_{\text{time}} \cdot c_{\text{time}}(e) + \beta_{\text{dist}} \cdot c_{\text{dist}}(e) + \text{penalty}_{\text{road}}$$
   where $\alpha = 1.0, \beta = 0.001$.

### 6.2 Search Algorithm Classification
| Algorithm | Frontier Structure | Evaluation Function | Completeness | Optimality Guarantee | Space Complexity |
|---|---|---|---|---|---|
| **BFS** | FIFO Queue | $\text{depth}(n)$ | Complete on finite graphs | Hop-Optimal Only | $O(b^d)$ |
| **DFS** | LIFO Stack + Visited Set | $-\text{depth}(n)$ | Complete (with cycle check) | None | $O(b \cdot m)$ |
| **UCS** | Min-Heap Priority Queue | $g(n)$ | Complete (for $c \ge \epsilon > 0$) | Strictly Cost-Optimal | $O(b^{1 + \lfloor C^*/\epsilon \rfloor})$ |
| **IDS** | Recursive / Stack DLS | $\text{depth}(n) \le L$ | Complete on finite graphs | Hop-Optimal Only | $O(b \cdot d)$ |
| **A\*** | Min-Heap Priority Queue | $f(n) = g(n) + h(n)$ | Complete (for $c \ge \epsilon > 0$) | Strictly Cost-Optimal | $O(b^d)$ |
| **Weighted A\*** | Min-Heap Priority Queue | $f_w(n) = g(n) + w \cdot h(n)$ | Complete (for $c \ge \epsilon > 0$) | $C \le w \cdot C^*$ (Bounded) | $O(b^d)$ |

### 6.3 Heuristic Admissibility & Consistency
- **Distance**: $h(n) = \text{haversine}(n, \text{goal}) \le d^*(n)$ (Geodesic infimum).
- **Time**: $h(n) = \frac{\text{haversine}(n, \text{goal})}{v_{\max}}$, where $v_{\max} = 16.6667\text{ m/s}$ ($60\text{ km/h}$) $\ge \max v_e$.
- **Generalized**: $h(n) = 1.0 \cdot \left(\frac{\text{haversine}}{v_{\max}}\right) + 0.001 \cdot \text{haversine}$. Admissible and consistent by non-negative linear combination.

---

## 7. Environmental Simulation & Dynamic Replanning

### 7.1 Traffic Simulation
Four configurable traffic regimes modify traversal speed:
- **Free Flow**: $1.0\times$ multiplier
- **Moderate**: $1.5\times$ multiplier
- **Heavy**: $2.5\times$ multiplier
- **Severe**: $4.0\times$ multiplier

*Invariance Property*: Traffic strictly affects travel time and generalized cost; road length ($c_{\text{dist}}$) remains strictly invariant under traffic changes.

### 7.2 Directed Road Closures
- Individual directed edges can be marked blocked ($c(e) = \infty$).
- Bidirectional closures block both $(u, v)$ and $(v, u)$ if reciprocal road segments exist.
- Search algorithms gracefully discard blocked edges during neighbor expansion.

### 7.3 Simultaneous Before/After Route Comparison
When replanning occurs:
- The baseline route ($v_0$) is preserved immutably.
- The replanned route ($v_1$) avoids all blocked edges.
- Edge segments are partitioned into:
  $$\text{Shared} = E_{\text{base}} \cap E_{\text{new}}, \quad \text{Removed} = E_{\text{base}} \setminus E_{\text{new}}, \quad \text{Detour} = E_{\text{new}} \setminus E_{\text{base}}$$
- Visualized simultaneously on Leaflet (Blue dashed baseline, Emerald solid detour, Red dashed closures).

---

## 8. Experimental Results & Comparative Analysis

Empirical evaluation on Pair 1 (Satmasjid Road $\rightarrow$ Dhanmondi Lake):

| Algorithm | Objective | Path Cost | Nodes Expanded | Max Frontier | Runtime (ms) | Optimality Status |
|---|---|---:|---:|---:|---:|---|
| **BFS** | Distance | 2440.05 m | 1,264 | 25 | 23.36 ms | Hop-Optimal (23 hops) |
| **DFS** | Distance | 19552.98 m | 1,985 | 118 | 45.57 ms | Non-optimal |
| **UCS** | Distance | 1566.66 m | 1,547 | 108 | 32.69 ms | Strictly Cost-Optimal |
| **IDS** | Distance | 2440.05 m | 52,375 | 25 | 906.01 ms | Hop-Optimal (23 hops) |
| **A\*** | Distance | 1566.66 m | 162 | 53 | 3.92 ms | Strictly Cost-Optimal |
| **Weighted A\* ($w=1.5$)** | Distance | 1618.31 m | 46 | 21 | 1.25 ms | Bounded ($1.033 \times C^*$) |
| **Weighted A\* ($w=2.0$)** | Distance | 1623.17 m | 35 | 17 | 0.90 ms | Bounded ($1.036 \times C^*$) |

### Key Findings:
1. **A\* vs UCS**: Both guarantee the exact same optimal cost ($1566.66\text{ m}$), but A* requires **89.5% fewer node expansions** (162 vs 1,547) and runs **8.3x faster** due to the directed heuristic gradient.
2. **Weighted A\* Efficiency**: At $w = 1.5$, search effort drops to only **46 expanded nodes** ($97\%$ reduction vs UCS) with only a $3.3\%$ cost suboptimality, well within the $50\%$ bound.
3. **BFS vs UCS**: BFS finds a 23-hop path with distance 2440.05m, whereas UCS finds a 26-hop path with distance 1566.66m. This demonstrates that hop optimality does not imply metric cost optimality.

---

## 9. Verification & Quality Assurance

- **Backend Pytest Suite**: 100 / 100 passing tests (10.97s runtime).
- **Frontend Build**: Zero TypeScript errors; production bundle built cleanly via Vite in 16.79s.
- **E2E Verification**: 16-step automated Playwright execution passed with exit code 0.
- **Benchmark Reproducibility**: 49 benchmark records verified and serialized in `docs/data/academic_benchmarks.json`.

---

## 10. Conclusion and Future Work

The platform fulfills all requirements of CSE 4101/4111, bridging theoretical algorithmic principles with real geospatial infrastructure. Future enhancements may include time-dependent traffic profiles (e.g. rush-hour diurnal curves), multi-modal transit (rickshaw vs automobile restrictions), and bidirectional A* search.

