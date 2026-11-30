# Intelligent Courier Planning System

A Python prototype that, given a list of parcels and delivery points, selects the best parcels for one trip and generates an ordered delivery route.

## Algorithms used

| Step | Algorithm | Complexity |
|---|---|---|
| Parcel prioritization | Merge Sort (by deadline, then priority) | O(n log n) |
| Box filling | 0/1 Knapsack (Dynamic Programming) | O(n * W) |
| Shortest paths | Dijkstra's Algorithm (min-heap) | O((V + E) log V) |
| Delivery route | Nearest-Neighbour TSP (approximation) | O(k^2) after Dijkstra |

## How to run

```bash
pip install matplotlib   # optional, only needed for the runtime chart
python courier_planner.py
```

This will:

1. Run the correctness tests.
2. Print a demo plan (12 parcels, 8 locations, 30 kg van).
3. Benchmark 10 to 800 parcels and save `runtime_chart.png`.

## Project structure

- `courier_planner.py` : all code (data model, algorithms, tests, benchmark)
- `runtime_chart.png` : runtime of the major steps
- `Courier_Planning_Report.pdf` : final report

## Design summary

- **Parcel:** id, weight, priority (1 to 10), deadline (hours), destination node.
- **Graph:** weighted adjacency list; node 0 is the depot.
- **Parcel value:** `priority * 10 + max(0, 24 - deadline)`.

## Limitations

- Plans a single trip only.
- Deadlines affect value but are not hard time constraints.
- Nearest-Neighbour is not guaranteed to find the shortest tour.

## Author

[Your Name], [Roll No]
