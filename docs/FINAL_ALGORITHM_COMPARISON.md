# Comparative Analysis of AI Search Algorithms on the Dhanmondi Road Network

**Course**: CSE 4101 & 4111 — Artificial Intelligence & AI Lab  
**Evaluation Scope**: Breadth-First Search (BFS), Depth-First Search (DFS), Uniform Cost Search (UCS), Iterative Deepening Search (IDS), A* Search, and Weighted A* Search  
**Dataset**: OpenStreetMap Dhanmondi Road Network ($|V| = 3,416$, $|E| = 6,961$)

---

## 1. Algorithmic Overview & Theoretical Framework

| Dimension | BFS | DFS | UCS | IDS | A* | Weighted A* ($w > 1$) |
|---|---|---|---|---|---|---|
| **Strategy** | FIFO Level-order | LIFO Depth-first | Lowest cumulative cost $g(n)$ | Iterative Depth-Limited | Lowest estimated total $f(n) = g(n) + h(n)$ | Inflated heuristic $f(n) = g(n) + w \cdot h(n)$ |
| **Frontier Structure** | Queue (`collections.deque`) | Stack (`list`) | Min-Heap (`heapq`) | Stack (`list`) | Min-Heap (`heapq`) | Min-Heap (`heapq`) |
| **Goal Test Timing** | At node discovery (generation) | At node pop (expansion) | At node pop (expansion) | At node expansion | At node pop (expansion) | At node pop (expansion) |
| **Completeness** | Complete (finite $b$) | Complete (with cycle visited set) | Complete (for $c \ge \epsilon > 0$) | Complete (finite $b$) | Complete (for $c \ge \epsilon > 0$) | Complete (for $c \ge \epsilon > 0$) |
| **Optimality** | Hop-Optimal Only | Non-Optimal | Strictly Cost-Optimal | Hop-Optimal Only | Strictly Cost-Optimal | Bounded: $C \le w \cdot C^*$ |
| **Time Complexity** | $O(b^d)$ | $O(b^m)$ | $O(b^{1 + \lfloor C^*/\epsilon \rfloor})$ | $O(b^d)$ | $O(b^{d})$ (Heuristic guided) | Sub-exponential in practice |
| **Space Complexity** | $O(b^d)$ | $O(b \cdot m)$ | $O(b^{1 + \lfloor C^*/\epsilon \rfloor})$ | $O(b \cdot d)$ | $O(b^d)$ | $O(b^d)$ |

---

## 2. Objective-Specific Benchmark Tables

### Benchmark Configuration
- **Pair 1**: Cross-Dhanmondi (Node `12633560757` on Satmasjid Road $\rightarrow$ Node `4957614023` on Dhanmondi Lake / Rd 8A)
- **Pair 2**: North-to-South Dhanmondi (Node `1787155368` near Asad Gate $\rightarrow$ Node `9974487404` near Science Lab)
- **Graph Scenario**: Version 0 (Baseline Free Flow, 0 closures)

### 2.1 Distance Objective ($c_{\text{dist}} = \text{length in meters}$)

| Benchmark Pair | Algorithm | Path Cost (m) | Path Hops | Nodes Expanded | Max Frontier | Runtime (ms) | Optimality Ratio ($C / C^*$) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Pair 1** | **BFS** | 2440.05 | **23** | 1,264 | 25 | 23.36 | 1.558 |
| Pair 1 | **DFS** | 19552.98 | 215 | 1,985 | 118 | 45.57 | 12.481 |
| Pair 1 | **UCS** | **1566.66** | 26 | 1,547 | 108 | 32.69 | **1.000** |
| Pair 1 | **IDS** | 2440.05 | **23** | 52,375 | 25 | 906.01 | 1.558 |
| Pair 1 | **A\*** | **1566.66** | 26 | 162 | 53 | 3.92 | **1.000** |
| Pair 1 | **Weighted A\* ($w=1.5$)** | 1618.31 | 25 | **46** | 21 | 1.25 | **1.033** |
| Pair 1 | **Weighted A\* ($w=2.0$)** | 1623.17 | 25 | **35** | 17 | 0.90 | **1.036** |
|---|---|---|---|---|---|---|---|
| **Pair 2** | **BFS** | 4010.65 | **34** | 2,602 | 38 | 60.13 | 1.210 |
| Pair 2 | **DFS** | 15361.31 | 184 | 2,328 | 126 | 52.48 | 4.633 |
| Pair 2 | **UCS** | **3315.52** | 38 | 2,878 | 134 | 64.16 | **1.000** |
| Pair 2 | **IDS** | Cutoff ($d>35$) | N/A | 67,853 | 36 | 1234.83 | N/A |
| Pair 2 | **A\*** | **3315.52** | 38 | 1,151 | 82 | 35.62 | **1.000** |
| Pair 2 | **Weighted A\* ($w=1.5$)** | 3340.32 | 38 | **244** | 32 | 7.14 | **1.007** |
| Pair 2 | **Weighted A\* ($w=2.0$)** | 3430.22 | 40 | **138** | 24 | 3.66 | **1.035** |

---

### 2.2 Travel Time Objective ($c_{\text{time}} = \text{duration in seconds}$)

| Benchmark Pair | Algorithm | Path Cost (s) | Path Hops | Nodes Expanded | Max Frontier | Runtime (ms) | Optimality Ratio ($C / C^*$) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Pair 1** | **BFS** | 406.36 | 23 | 1,264 | 25 | 30.11 | 1.649 |
| Pair 1 | **DFS** | 3367.45 | 215 | 1,985 | 118 | 92.68 | 13.669 |
| Pair 1 | **UCS** | **246.36** | 28 | 1,669 | 115 | 37.94 | **1.000** |
| Pair 1 | **IDS** | 406.36 | 23 | 52,375 | 25 | 1147.17 | 1.649 |
| Pair 1 | **A\*** | **246.36** | 28 | 1,016 | 98 | 37.84 | **1.000** |
| Pair 1 | **Weighted A\* ($w=1.5$)** | **246.36** | 28 | **719** | 82 | 28.88 | **1.000** |
| Pair 1 | **Weighted A\* ($w=2.0$)** | **246.36** | 28 | **422** | 56 | 26.48 | **1.000** |
|---|---|---|---|---|---|---|---|
| **Pair 2** | **BFS** | 587.11 | 34 | 2,602 | 38 | 110.16 | 1.786 |
| Pair 2 | **DFS** | 2457.69 | 184 | 2,328 | 126 | 46.46 | 7.475 |
| Pair 2 | **UCS** | **328.77** | 39 | 1,663 | 112 | 37.42 | **1.000** |
| Pair 2 | **IDS** | Cutoff ($d>35$) | N/A | 67,853 | 36 | 1491.97 | N/A |
| Pair 2 | **A\*** | **328.77** | 39 | 814 | 74 | 22.65 | **1.000** |
| Pair 2 | **Weighted A\* ($w=1.5$)** | **328.77** | 39 | **332** | 46 | 11.55 | **1.000** |
| Pair 2 | **Weighted A\* ($w=2.0$)** | **328.77** | 39 | **314** | 41 | 11.32 | **1.000** |

---

### 2.3 Generalized Cost Objective ($c_{\text{gen}} = 1.0 \cdot t + 0.001 \cdot d$)

| Benchmark Pair | Algorithm | Path Cost | Path Hops | Nodes Expanded | Max Frontier | Runtime (ms) | Optimality Ratio ($C / C^*$) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Pair 1** | **BFS** | 408.81 | 23 | 1,264 | 25 | 46.32 | 1.649 |
| Pair 1 | **DFS** | 3387.07 | 215 | 1,985 | 118 | 62.18 | 13.659 |
| Pair 1 | **UCS** | **247.98** | 28 | 1,665 | 115 | 51.22 | **1.000** |
| Pair 1 | **IDS** | 408.81 | 23 | 52,375 | 25 | 1149.54 | 1.649 |
| Pair 1 | **A\*** | **247.98** | 28 | 1,008 | 96 | 32.47 | **1.000** |
| Pair 1 | **Weighted A\* ($w=1.5$)** | **247.98** | 28 | **710** | 80 | 24.84 | **1.000** |
| Pair 1 | **Weighted A\* ($w=2.0$)** | **247.98** | 28 | **411** | 54 | 12.62 | **1.000** |
|---|---|---|---|---|---|---|---|
| **Pair 2** | **BFS** | 591.13 | 34 | 2,602 | 38 | 63.04 | 1.779 |
| Pair 2 | **DFS** | 2473.14 | 184 | 2,328 | 126 | 54.74 | 7.443 |
| Pair 2 | **UCS** | **332.27** | 39 | 1,674 | 112 | 48.35 | **1.000** |
| Pair 2 | **IDS** | Cutoff ($d>35$) | N/A | 67,853 | 36 | 1541.04 | N/A |
| Pair 2 | **A\*** | **332.27** | 39 | 815 | 74 | 30.38 | **1.000** |
| Pair 2 | **Weighted A\* ($w=1.5$)** | **332.27** | 39 | **329** | 45 | 12.30 | **1.000** |
| Pair 2 | **Weighted A\* ($w=2.0$)** | **332.27** | 39 | **318** | 42 | 10.56 | **1.000** |

---

## 3. In-Depth Trade-Off Analysis: Weighted A*

The theoretical guarantee of Weighted A* states that for an admissible heuristic $h(n)$ and weight $w \ge 1.0$, the cost $C$ of the returned solution satisfies:
$$C \le w \cdot C^*$$

### Empirical Frontier Pruning Trade-off (Pair 1, Distance Objective)

| Heuristic Weight ($w$) | Solution Cost ($C$) | Optimal Cost ($C^*$) | Cost Inefficiency ($C/C^*$) | Allowed Bound ($w \cdot C^*$) | Nodes Expanded | Search Speedup vs UCS |
|---:|---:|---:|---:|---:|---:|---:|
| **1.00 (Standard A\*)** | 1566.66 m | 1566.66 m | **1.000** ($+0.0\%$) | 1566.66 m | 162 | **9.5x** |
| **1.25** | 1566.66 m | 1566.66 m | **1.000** ($+0.0\%$) | 1958.33 m | 84 | **18.4x** |
| **1.50** | 1618.31 m | 1566.66 m | **1.033** ($+3.3\%$) | 2349.99 m | 46 | **33.6x** |
| **2.00** | 1623.17 m | 1566.66 m | **1.036** ($+3.6\%$) | 3133.32 m | 35 | **44.2x** |
| **3.00** | 1623.17 m | 1566.66 m | **1.036** ($+3.6\%$) | 4699.98 m | 31 | **49.9x** |
| **5.00** | 1623.17 m | 1566.66 m | **1.036** ($+3.6\%$) | 7833.30 m | 30 | **51.6x** |

### Academic Insight:
As $w$ increases, the algorithm shifts from exhaustive Dijkstra-like exploration toward greedy best-first search. In the Dhanmondi network, setting $w = 1.5$ reduces node expansions by **$71.6\%$ compared to standard A\*** (from 162 down to 46) and by **$97.0\%$ compared to UCS** (from 1,547 down to 46), while the actual cost penalty incurred is merely **$3.3\%$**, demonstrating the enormous practical utility of bounded-suboptimal heuristic search for real-time mobile navigation engines.

---

## 4. Key Academic Lessons Learned

1. **Hop Optimality $\neq$ Cost Optimality**:
   BFS expands nodes strictly by hop distance. On Pair 1, BFS returned a 23-hop path of 2440.05 meters, while UCS/A* discovered a 26-hop path of 1566.66 meters. The 3 additional turns saved 873.39 meters of travel distance ($35.8\%$ shorter), proving that unweighted search is unsuitable for urban metric navigation.
2. **Heuristic Pruning Power**:
   Standard A* with Haversine geodesic distance provides substantial pruning on Euclidean graphs. For Pair 1, A* visited only 162 nodes compared to UCS's 1,547 nodes, cutting runtime by $88\%$.
3. **DFS Pathology on Cyclic Road Networks**:
   Without cycle checking, DFS enters infinite loops on directed road cycles. With visited-set tracking, DFS terminates, but its deep exploratory bias causes it to wander through residential cul-de-sacs, yielding paths over $12\times$ longer than optimal.
4. **Iterative Deepening Overhead**:
   While IDS combines the $O(bd)$ linear memory efficiency of DFS with BFS hop optimality, its repeated re-generation of earlier depth tiers ($52,375$ expansions on Pair 1) renders it computationally heavy on dense road graphs ($906\text{ ms}$ vs $23\text{ ms}$ for BFS).

