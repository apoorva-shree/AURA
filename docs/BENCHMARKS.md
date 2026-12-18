# AURA Measured Benchmarks

Generated directly by `scripts/run_benchmarks.py`.

## 1. Held-Out Intent Classification Evaluation

- **Dataset size:** 114 labelled sentences (held out from rule writing)
- **Correct:** 109 / 114
- **Accuracy:** **95.61%**

**Misclassified examples:**
- `Run A* Manhattan on this 8 puzzle: 4 1 3 7 2 5 0 8 6` — expected `puzzle_eight`, predicted `shortest_path_astar`
- `List approved memories` — expected `memory_list`, predicted `unknown`
- `List my saved memory notes` — expected `memory_list`, predicted `unknown`
- `Delete all saved memories` — expected `memory_delete`, predicted `unknown`
- `Please forget all my memories` — expected `memory_delete`, predicted `unknown`

## 2. Search Algorithm Benchmarks

| Scenario | Algorithm | Edges | Cost | Expanded | Runtime (ms) | Validated |
|---|---|---:|---:|---:|---:|---|
| campus_6_nodes | bfs | 2 | 11.0 | 2 | 0.0209 | True |
| campus_6_nodes | astar | 3 | 6.0 | 4 | 0.0258 | True |
| campus_6_nodes | dfs | 2 | 11.0 | 2 | 0.0165 | True |
| campus_6_nodes | ids | 2 | 11.0 | 3 | 0.021 | True |
| campus_6_nodes | dstar_lite | 3 | 6.0 | 6 | 0.135 | True |
| grid_25_nodes | bfs | 8 | 26.0 | 23 | 0.0261 | True |
| grid_25_nodes | astar | 8 | 17.0 | 23 | 0.0635 | True |
| grid_25_nodes | dfs | 8 | 26.0 | 8 | 0.0208 | True |
| grid_25_nodes | ids | 8 | 26.0 | 108 | 0.2424 | True |
| grid_25_nodes | dstar_lite | 8 | 17.0 | 24 | 0.4625 | True |

**D\* Lite Replan vs Fresh A\* (after `Hostel -> Cafeteria` cost changed from 2 to 25):**
- D\* Lite: cost `10.0`, expanded `5`, runtime `0.0858 ms`, validated `True`
- Fresh A\*: cost `10.0`, expanded `5`, runtime `0.0218 ms`, validated `True`
- Costs match: `True`

## 3. Hill Climbing vs Simulated Annealing (30 Fixed Seeds: `0..29`)

Problem: 10 tasks with priorities and deadlines under `8.0h` budget.

| Metric | Hill Climbing | Simulated Annealing |
|---|---:|---:|
| Mean Fitness | 240.375 | 243.992 |
| Median Fitness | 244.0 | 244.0 |
| Std Dev Fitness | 6.362 | 0.046 |
| Min / Max Fitness | 226.0 / 244.0 | 243.75 / 244.0 |
| Mean Runtime (ms) | 8.734 | 9.504 |
| Validated Runs | 30/30 | 30/30 |

**Head-to-head across 30 seeds:** Simulated Annealing won `8`, Hill Climbing won `1`, Ties `21`.
