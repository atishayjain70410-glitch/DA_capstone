"""
Intelligent Courier Planning System (Capstone)
----------------------------------------------
Pipeline:
  1. Sort parcels by deadline/priority      -> Merge Sort  O(n log n)
  2. Choose best parcels for one trip       -> 0/1 Knapsack DP  O(n * W)
  3. Shortest paths between points          -> Dijkstra  O((V+E) log V)
  4. Overall delivery route                 -> Nearest-Neighbour TSP (approximation)
  5. Benchmark all steps on growing inputs  -> runtime table + chart
"""
import heapq
import random
import time
from dataclasses import dataclass

# ---------------------------------------------------------------- Phase 1: data design
@dataclass
class Parcel:
    pid: int
    weight: int      # kg (integer, needed for the DP table)
    priority: int    # 1 (low) .. 10 (high)
    deadline: int    # hours from now
    dest: int        # graph node where it must be delivered

    @property
    def value(self):
        """Knapsack value: high priority and tight deadline = more valuable."""
        return self.priority * 10 + max(0, 24 - self.deadline)

# Graph format: adjacency list  {node: [(neighbour, distance_km), ...]}
# Node 0 is the depot (courier start point).

# ---------------------------------------------------------------- Phase 2: sorting + DP
def merge_sort(items, key):
    """Stable merge sort, written by hand. O(n log n)."""
    if len(items) <= 1:
        return items
    mid = len(items) // 2
    left, right = merge_sort(items[:mid], key), merge_sort(items[mid:], key)
    merged, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            merged.append(left[i]); i += 1
        else:
            merged.append(right[j]); j += 1
    merged.extend(left[i:]); merged.extend(right[j:])
    return merged

def sort_parcels(parcels):
    """Earliest deadline first; ties broken by higher priority."""
    return merge_sort(parcels, key=lambda p: (p.deadline, -p.priority))

def knapsack(parcels, capacity):
    """0/1 knapsack. Returns (best_value, chosen_parcels, dp_table)."""
    n = len(parcels)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        p = parcels[i - 1]
        for w in range(capacity + 1):
            dp[i][w] = dp[i - 1][w]                       # skip parcel
            if p.weight <= w:                              # or take it
                dp[i][w] = max(dp[i][w], dp[i - 1][w - p.weight] + p.value)
    chosen, w = [], capacity                               # backtrack
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            chosen.append(parcels[i - 1])
            w -= parcels[i - 1].weight
    chosen.reverse()
    return dp[n][capacity], chosen, dp

# ---------------------------------------------------------------- Phase 3: graph algorithms
def dijkstra(graph, source):
    """Returns (dist, prev) from source to every node."""
    dist = {v: float("inf") for v in graph}
    prev = {v: None for v in graph}
    dist[source] = 0
    heap = [(0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w in graph[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(heap, (dist[v], v))
    return dist, prev

def path_to(prev, target):
    path = []
    while target is not None:
        path.append(target)
        target = prev[target]
    return path[::-1]

def nearest_neighbour_route(graph, depot, stops):
    """Greedy TSP approximation using Dijkstra distances.
    Returns (stop_order, total_km, full_path_with_intermediate_nodes)."""
    stops = set(stops) - {depot}
    cache = {}                                   # Dijkstra result per node
    def sp(u):
        if u not in cache:
            cache[u] = dijkstra(graph, u)
        return cache[u]

    order, total, full_path, cur = [depot], 0, [depot], depot
    while stops:
        dist, prev = sp(cur)
        nxt = min(stops, key=lambda s: dist[s])
        total += dist[nxt]
        full_path += path_to(prev, nxt)[1:]
        order.append(nxt); stops.remove(nxt); cur = nxt
    dist, prev = sp(cur)                         # return to depot
    total += dist[depot]
    full_path += path_to(prev, depot)[1:]
    order.append(depot)
    return order, total, full_path

# ---------------------------------------------------------------- test-data generators
def make_graph(n_nodes, extra_edges=None, seed=1):
    rnd = random.Random(seed)
    g = {i: [] for i in range(n_nodes)}
    def add(a, b, w):
        g[a].append((b, w)); g[b].append((a, w))
    for i in range(1, n_nodes):                  # spanning chain => connected
        add(i, rnd.randrange(i), rnd.randint(1, 20))
    for _ in range(extra_edges if extra_edges is not None else n_nodes):
        a, b = rnd.sample(range(n_nodes), 2)
        add(a, b, rnd.randint(1, 20))
    return g

def make_parcels(n, n_nodes, seed=1):
    rnd = random.Random(seed)
    return [Parcel(i, rnd.randint(1, 15), rnd.randint(1, 10),
                   rnd.randint(1, 48), rnd.randint(1, n_nodes - 1))
            for i in range(n)]

# ---------------------------------------------------------------- full pipeline
def plan_delivery(parcels, graph, capacity, depot=0, verbose=False):
    t = {}
    s = time.perf_counter(); ordered = sort_parcels(parcels);            t["sort"] = time.perf_counter() - s
    s = time.perf_counter(); val, chosen, _ = knapsack(ordered, capacity); t["knapsack"] = time.perf_counter() - s
    stops = {p.dest for p in chosen}
    s = time.perf_counter(); order, km, path = nearest_neighbour_route(graph, depot, stops); t["route"] = time.perf_counter() - s
    if verbose:
        print(f"Parcels received : {len(parcels)}")
        print("Sorted (first 5) :", [(p.pid, p.deadline, p.priority) for p in ordered[:5]])
        print(f"Capacity         : {capacity} kg")
        print(f"Selected parcels : {[p.pid for p in chosen]}")
        print(f"Total weight     : {sum(p.weight for p in chosen)} kg | total value: {val}")
        print(f"Delivery stops   : {order}")
        print(f"Full path        : {path}")
        print(f"Route length     : {km} km")
    return chosen, order, km, t

# ---------------------------------------------------------------- Phase 4: benchmarking
def benchmark(sizes=(10, 50, 100, 200, 400, 800), capacity=100):
    print(f"\n{'n':>6} {'sort(ms)':>10} {'knapsack(ms)':>14} {'route(ms)':>11} {'km':>6}")
    rows = []
    for n in sizes:
        nodes = max(10, n // 2)
        parcels, graph = make_parcels(n, nodes), make_graph(nodes)
        _, _, km, t = plan_delivery(parcels, graph, capacity)
        rows.append((n, t["sort"] * 1e3, t["knapsack"] * 1e3, t["route"] * 1e3))
        print(f"{n:>6} {rows[-1][1]:>10.3f} {rows[-1][2]:>14.3f} {rows[-1][3]:>11.3f} {km:>6}")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        ns = [r[0] for r in rows]
        for idx, name in ((1, "Merge sort"), (2, "Knapsack DP"), (3, "Dijkstra + NN route")):
            plt.plot(ns, [r[idx] for r in rows], marker="o", label=name)
        plt.xlabel("Number of parcels"); plt.ylabel("Runtime (ms)")
        plt.title("Runtime of major steps"); plt.legend(); plt.grid(True)
        plt.savefig("runtime_chart.png", dpi=150, bbox_inches="tight")
        print("Chart saved: runtime_chart.png")
    except ImportError:
        print("matplotlib not installed: run `pip install matplotlib` for the chart.")

# ---------------------------------------------------------------- correctness tests
def run_tests():
    # Sorting
    ps = [Parcel(1, 5, 3, 10, 1), Parcel(2, 5, 9, 2, 2), Parcel(3, 5, 5, 2, 3)]
    assert [p.pid for p in sort_parcels(ps)] == [2, 3, 1]
    # Knapsack (classic: weights 1,3,4,5 ; values via priority; capacity 7)
    ks = [Parcel(i, w, pr, 24, 1) for i, (w, pr) in enumerate([(1, 1), (3, 4), (4, 5), (5, 7)])]
    _, chosen, _ = knapsack(ks, 7)
    assert sum(p.weight for p in chosen) <= 7
    # Dijkstra on a known graph
    g = {0: [(1, 4), (2, 1)], 1: [(0, 4), (2, 2)], 2: [(0, 1), (1, 2), (3, 7)], 3: [(2, 7)]}
    d, prev = dijkstra(g, 0)
    assert d[1] == 3 and d[3] == 8 and path_to(prev, 1) == [0, 2, 1]
    # Route starts and ends at depot and visits every stop
    order, km, _ = nearest_neighbour_route(g, 0, [1, 3])
    assert order[0] == 0 and order[-1] == 0 and {1, 3} <= set(order)
    print("All tests passed.")

if __name__ == "__main__":
    run_tests()
    print("\n=== Demo: 12 parcels, 8 locations, van capacity 30 kg ===")
    plan_delivery(make_parcels(12, 8, seed=7), make_graph(8, seed=7), capacity=30, verbose=True)
    benchmark()
