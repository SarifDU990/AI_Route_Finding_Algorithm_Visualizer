import React, { useState } from 'react';
import {
  GraduationCap,
  ShieldCheck,
  Zap,
  CheckCircle2,
  Code2
} from 'lucide-react';

export const AcademicHandbookPanel: React.FC = () => {
  const [selectedAlgo, setSelectedAlgo] = useState<string>('ASTAR');

  const handbookData: Record<string, {
    title: string;
    category: string;
    frontier: string;
    evalFunction: string;
    timeComplexity: string;
    spaceComplexity: string;
    completeness: string;
    optimality: string;
    description: string;
    roadNetworkBehavior: string;
    pseudoCode: string;
  }> = {
    BFS: {
      title: 'Breadth-First Search (BFS)',
      category: 'Uninformed (Blind)',
      frontier: 'FIFO Queue',
      evalFunction: 'f(n) = depth(n)',
      timeComplexity: 'O(V + E)',
      spaceComplexity: 'O(V)',
      completeness: 'Complete on finite graphs',
      optimality: 'Hop-optimal (minimum road segments)',
      description: 'Systematically explores intersections layer by layer outward from the origin. Guarantees the route with the fewest road segments, but is blind to segment lengths and road speeds.',
      roadNetworkBehavior: 'On Dhaka\'s network, BFS finds routes with the minimum number of intersections. However, it often prefers a route with 3 very long 2 km segments (6 km total) over a route with 4 short 200 m segments (800 m total).',
      pseudoCode: `def BFS(graph, source, goal):
    queue = deque([source])
    visited = {source}
    while queue:
        u = queue.popleft()
        if u == goal: return reconstruct_path(u)
        for edge in graph.neighbors(u):
            v = edge.target
            if v not in visited:
                visited.add(v)
                queue.append(v)`
    },
    DFS: {
      title: 'Depth-First Search (DFS)',
      category: 'Uninformed (Blind)',
      frontier: 'LIFO Stack',
      evalFunction: 'None (Greedy depth plunge)',
      timeComplexity: 'O(V + E)',
      spaceComplexity: 'O(V) with visited set',
      completeness: 'Complete with cycle prevention',
      optimality: 'Not guaranteed (Highly suboptimal)',
      description: 'Explores deeply down a single road corridor until a dead-end or cycle is reached before backtracking. High variance in path quality.',
      roadNetworkBehavior: 'On Dhanmondi roads, DFS dives down alleys and residential lanes, frequently resulting in bizarre, winding paths that meander through the entire neighborhood before reaching a nearby destination.',
      pseudoCode: `def DFS(graph, source, goal):
    stack = [(source, [source])]
    visited = {source}
    while stack:
        u, path = stack.pop()
        if u == goal: return path
        for edge in graph.neighbors(u):
            v = edge.target
            if v not in visited:
                visited.add(v)
                stack.append((v, path + [v]))`
    },
    UCS: {
      title: 'Uniform Cost Search (Dijkstra)',
      category: 'Uninformed (Cost-Sensitive)',
      frontier: 'Min-Priority Queue keyed by g(n)',
      evalFunction: 'f(n) = g(n) = sum(cost(u, v))',
      timeComplexity: 'O((V + E) log V)',
      spaceComplexity: 'O(V)',
      completeness: 'Complete (all edge costs >= epsilon > 0)',
      optimality: 'Cost-optimal for any non-negative edge cost',
      description: 'Expands the frontier in uniform concentric contours of cumulative path cost g(n). Guarantees the absolute mathematically optimal route for distance, time, or generalized cost.',
      roadNetworkBehavior: 'UCS finds the true fastest or shortest path through Dhanmondi. Under heavy traffic on Mirpur Road, UCS naturally redirects flow into parallel secondary corridors as soon as their cumulative cost becomes lower.',
      pseudoCode: `def UCS(graph, source, goal):
    pq = [(0, source)]  # (g_cost, node)
    dist = {source: 0}
    while pq:
        g, u = heapq.heappop(pq)
        if u == goal: return reconstruct_path(u)
        if g > dist[u]: continue
        for edge in graph.neighbors(u):
            v, w = edge.target, edge.cost
            if dist.get(v, inf) > g + w:
                dist[v] = g + w
                heapq.heappush(pq, (g + w, v))`
    },
    IDS: {
      title: 'Iterative Deepening Search (IDS)',
      category: 'Uninformed',
      frontier: 'Iterative Stack (Depth-Limited Search)',
      evalFunction: 'Depth bound threshold',
      timeComplexity: 'O(b^d)',
      spaceComplexity: 'O(b * d) (Linear memory)',
      completeness: 'Complete',
      optimality: 'Hop-optimal (minimum road segments)',
      description: 'Combines the linear memory efficiency of DFS with the hop-optimality guarantee of BFS by progressively executing depth-limited searches with incrementing limits.',
      roadNetworkBehavior: 'Avoids keeping thousands of frontier intersections in memory. Re-generates upper tree levels, which is computationally negligible compared to the exponential size of the fringe.',
      pseudoCode: `def IDS(graph, source, goal, max_depth):
    for limit in range(max_depth):
        result = DLS(source, goal, limit)
        if result is not None: return result`
    },
    ASTAR: {
      title: 'A* Search',
      category: 'Informed (Heuristic-Guided)',
      frontier: 'Min-Priority Queue keyed by f(n) = g(n) + h(n)',
      evalFunction: 'f(n) = g(n) + h(n)',
      timeComplexity: 'O((V + E) log V) worst case; sub-exponential in practice',
      spaceComplexity: 'O(V)',
      completeness: 'Complete',
      optimality: 'Cost-optimal when h(n) is admissible and consistent',
      description: 'The golden standard of heuristic search. Combines cumulative cost g(n) with estimated remaining cost h(n). Drastically prunes search branches facing away from the goal.',
      roadNetworkBehavior: 'Uses projected planar Euclidean distance as an admissible lower bound: h(u) = Euclidean(u, goal). Because roads can never be shorter than a straight line, h(u) <= h*(u) holds unconditionally, guaranteeing optimal route discovery.',
      pseudoCode: `def ASTAR(graph, source, goal, h_func):
    pq = [(h_func(source), 0, source)]
    g_cost = {source: 0}
    while pq:
        f, g, u = heapq.heappop(pq)
        if u == goal: return reconstruct_path(u)
        for edge in graph.neighbors(u):
            v, w = edge.target, edge.cost
            if g_cost.get(v, inf) > g + w:
                g_cost[v] = g + w
                heapq.heappush(pq, (g + w + h_func(v), g + w, v))`
    },
    WEIGHTED_ASTAR: {
      title: 'Weighted A* Search',
      category: 'Informed (Epsilon-Admissible)',
      frontier: 'Min-Priority Queue keyed by f_w(n) = g(n) + w * h(n)',
      evalFunction: 'f_w(n) = g(n) + w * h(n),  w >= 1.0',
      timeComplexity: 'Significantly fewer node expansions than A*',
      spaceComplexity: 'O(V)',
      completeness: 'Complete',
      optimality: 'Bounded sub-optimal: Cost <= w * Cost*',
      description: 'Inflates the heuristic component by weight w >= 1.0 to bias search greedily toward the goal. Trade slight optimality slack for orders of magnitude reduction in search operations.',
      roadNetworkBehavior: 'With w = 1.5 or w = 2.0, Weighted A* laser-focuses toward the destination with almost zero backward or lateral search expansion, returning a 98% optimal path in 1/5th the runtime.',
      pseudoCode: `def WEIGHTED_ASTAR(graph, source, goal, h_func, w=1.5):
    pq = [(w * h_func(source), 0, source)]
    g_cost = {source: 0}
    while pq:
        f, g, u = heapq.heappop(pq)
        if u == goal: return reconstruct_path(u)
        for edge in graph.neighbors(u):
            v, cost = edge.target, edge.cost
            if g_cost.get(v, inf) > g + cost:
                g_cost[v] = g + cost
                heapq.heappush(pq, (g + cost + w * h_func(v), g + cost, v))`
    }
  };

  const selected = handbookData[selectedAlgo];

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-xl space-y-6">
      {/* Header Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div className="flex items-center space-x-3">
          <div className="p-2.5 bg-blue-600/10 border border-blue-500/20 rounded-xl text-blue-400">
            <GraduationCap className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              Academic Algorithm Theory & Comparative Handbook
              <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
                CSE 4101/4111 AI Curriculum
              </span>
            </h3>
            <p className="text-xs text-slate-400">
              Rigorous mathematical definitions, evaluation functions, optimality proofs, and asymptotic complexities.
            </p>
          </div>
        </div>
      </div>

      {/* Algorithm Tabs */}
      <div className="flex flex-wrap items-center gap-2">
        {Object.keys(handbookData).map((key) => {
          const isSelected = selectedAlgo === key;
          return (
            <button
              key={key}
              onClick={() => setSelectedAlgo(key)}
              className={`px-3.5 py-2 rounded-xl text-xs font-bold transition-all ${
                isSelected
                  ? 'bg-blue-600 text-white shadow-md shadow-blue-600/30 ring-1 ring-blue-400'
                  : 'bg-slate-950 text-slate-400 hover:text-white border border-slate-800 hover:border-slate-700'
              }`}
            >
              {key}
            </button>
          );
        })}
      </div>

      {/* Detailed Specification Card */}
      <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-5 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
          <div>
            <h4 className="text-base font-bold text-white flex items-center gap-2">
              {selected.title}
              <span className="text-xs font-mono px-2 py-0.5 rounded bg-blue-500/10 text-blue-300 border border-blue-500/20">
                {selected.category}
              </span>
            </h4>
            <p className="text-xs text-slate-400 mt-0.5">{selected.description}</p>
          </div>
        </div>

        {/* Specifications Matrix */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
          <div className="p-3 bg-slate-900/60 rounded-xl border border-slate-800 space-y-0.5">
            <span className="text-[10px] text-slate-400 uppercase font-semibold">Frontier Data Structure</span>
            <p className="font-mono text-cyan-300 font-semibold">{selected.frontier}</p>
          </div>
          <div className="p-3 bg-slate-900/60 rounded-xl border border-slate-800 space-y-0.5">
            <span className="text-[10px] text-slate-400 uppercase font-semibold">Evaluation Function</span>
            <p className="font-mono text-amber-300 font-semibold">{selected.evalFunction}</p>
          </div>
          <div className="p-3 bg-slate-900/60 rounded-xl border border-slate-800 space-y-0.5">
            <span className="text-[10px] text-slate-400 uppercase font-semibold">Time Complexity</span>
            <p className="font-mono text-purple-300 font-semibold">{selected.timeComplexity}</p>
          </div>
          <div className="p-3 bg-slate-900/60 rounded-xl border border-slate-800 space-y-0.5">
            <span className="text-[10px] text-slate-400 uppercase font-semibold">Space Complexity</span>
            <p className="font-mono text-emerald-300 font-semibold">{selected.spaceComplexity}</p>
          </div>
        </div>

        {/* Completeness & Optimality Badges */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          <div className="p-3 bg-slate-900/40 rounded-xl border border-slate-800 space-y-1">
            <span className="font-bold text-slate-300 flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              Completeness Guarantee
            </span>
            <p className="text-slate-400">{selected.completeness}</p>
          </div>
          <div className="p-3 bg-slate-900/40 rounded-xl border border-slate-800 space-y-1">
            <span className="font-bold text-slate-300 flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-blue-400" />
              Optimality Classification
            </span>
            <p className="text-slate-400">{selected.optimality}</p>
          </div>
        </div>

        {/* Real-World Road Network Behavior */}
        <div className="p-3.5 bg-blue-950/20 border border-blue-500/30 rounded-xl text-xs text-slate-300 space-y-1">
          <p className="font-bold text-blue-300 flex items-center gap-1.5">
            <Zap className="w-4 h-4 text-blue-400" />
            Behavior on Dhaka's Dhanmondi Road Network:
          </p>
          <p className="leading-relaxed">{selected.roadNetworkBehavior}</p>
        </div>

        {/* Python Reference Implementation Snippet */}
        <div className="space-y-1.5">
          <div className="flex items-center gap-1.5 text-xs font-bold text-slate-300">
            <Code2 className="w-4 h-4 text-slate-400" />
            <span>Algorithmic Core Structure:</span>
          </div>
          <pre className="p-3 bg-slate-950 border border-slate-800 rounded-xl font-mono text-xs text-cyan-300 overflow-x-auto leading-relaxed">
            {selected.pseudoCode}
          </pre>
        </div>
      </div>
    </div>
  );
};
