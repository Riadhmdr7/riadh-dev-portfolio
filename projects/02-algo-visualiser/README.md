# 02 · algo-visualiser

A web app that animates **sorting** and **pathfinding** algorithms step by step.
The algorithms are my own Python implementations, served through a small REST API;
the browser only replays the steps the API sends back.

Eight algorithms: bubble, insertion, merge and quick sort; BFS, DFS, Dijkstra and A*.

## Demo

Same grid, same start and goal, two algorithms. Both routes take 37 moves, but
breadth-first search walks straight through the mud (cost 57) while Dijkstra goes
around it (cost 37):

| Breadth-first search | Dijkstra |
| --- | --- |
| ![BFS crosses the mud](docs/bfs.png) | ![Dijkstra goes around the mud](docs/dijkstra.png) |

A* finds the same cost-37 route as Dijkstra after expanding 212 cells instead of 458:

![A* expands fewer cells](docs/astar.png)

Sorting shows each comparison and write as it happens, with live counters:

![Quick sort finished](docs/quick-sort.png)

The API can be used on its own:

```console
$ curl -X POST localhost:8000/api/sort/insertion -H "Content-Type: application/json" -d '{"values": [3, 1, 2]}'
{"algorithm":"insertion","input":[3,1,2],"sorted":[1,2,3],"comparisons":3,"writes":4,
 "steps":[{"type":"compare","i":1,"j":0},{"type":"swap","i":0,"j":1},
          {"type":"compare","i":2,"j":1},{"type":"swap","i":1,"j":2},
          {"type":"compare","i":1,"j":0}]}

$ curl -X POST localhost:8000/api/path/bfs -H "Content-Type: application/json" -d '{"grid": [[0, 1]], "start": [0, 0], "goal": [0, 1]}'
{"detail":"the start (0, 0) is on a wall"}
```

## Problem

Algorithms are usually taught as pseudocode and a Big-O table. That makes it hard
to see *why* quick sort collapses to O(n²) on a sorted list, or what A* gains over
Dijkstra. Watching them run on the same input, with the comparisons and expanded
cells counted, makes the differences obvious, and writing them from scratch is the
best revision I know for an algorithms module and for interview questions.

## How it works

```
browser (static/app.js)            FastAPI (api.py)              pure Python
  list or grid  ───── POST ─────►  validates the input  ─────►  sorting.py / pathfinding.py
  replays the steps  ◄── JSON ───  returns every step   ◄─────  records each operation
```

1. **The algorithms record what they do.** Sorting functions emit `compare`, `swap`
   and `set` steps; grid searches emit `frontier` (cell queued) and `visit` (cell
   expanded) steps. They have no idea a browser exists.
2. **The API validates and limits the input** (at most 64 values, a 40 × 40 grid)
   and returns the steps with the result and the operation counts.
3. **The frontend replays the steps** at the chosen speed. It contains no sorting or
   search logic, so what is on screen is exactly what the Python code did.

On the grid, `0` is a wall and `1`–`9` is the cost of stepping onto a cell
(ground is 1, mud is 5). Moves go up, right, down or left.

### Complexity

| Algorithm | Best | Average | Worst | Space | Notes |
| --- | --- | --- | --- | --- | --- |
| Bubble sort | O(n) | O(n²) | O(n²) | O(1) | Stable. Stops after a pass with no swaps. |
| Insertion sort | O(n) | O(n²) | O(n²) | O(1) | Stable. One swap per inversion. |
| Merge sort | O(n log n) | O(n log n) | O(n log n) | O(n) | Stable. T(n) = 2T(n/2) + O(n). |
| Quick sort | O(n log n) | O(n log n) | O(n²) | O(log n) | Not stable. Last value as pivot, so a sorted list is the worst case. |
| BFS | O(1) | O(V + E) | O(V + E) | O(V) | Fewest moves; ignores costs. |
| DFS | O(1) | O(V + E) | O(V + E) | O(V) | Finds a route, not the shortest. |
| Dijkstra | O(1) | O((V + E) log V) | O((V + E) log V) | O(V) | Cheapest route; binary heap. |
| A* | O(1) | O((V + E) log V) | O((V + E) log V) | O(V) | Cheapest route; Manhattan-distance heuristic. |

V is the number of open cells and E the links between neighbours (at most 4 per cell).
The best case for the searches is the goal sitting next to the start.

The tests check these claims by counting operations: bubble sort makes exactly
n − 1 comparisons on a sorted list and n(n − 1)/2 on a reversed one, merge sort
never exceeds n⌈log₂ n⌉, and A* never expands more cells than Dijkstra.

```
src/algo_visualiser/
    sorting.py       # bubble, insertion, merge, quick + the step recorder
    pathfinding.py   # BFS, DFS, Dijkstra, A* on a grid
    catalogue.py     # name, summary and Big-O of each algorithm
    api.py           # FastAPI routes and input validation
    static/          # the frontend: plain HTML, CSS and JavaScript (no build step)
tests/               # 403 pytest tests
Dockerfile
```

## Run it

You need Python 3.11 or newer.

```bash
cd projects/02-algo-visualiser
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
pip install -e .                 # makes `algo_visualiser` importable from anywhere

python -m algo_visualiser        # then open http://127.0.0.1:8000
pytest
```

- **The app:** http://127.0.0.1:8000. On the Pathfinding tab, click or drag on the grid to draw
  walls and mud, and use the Start and Goal tools to move the two ends.
- **Interactive API docs** (generated by FastAPI): http://127.0.0.1:8000/docs
- **Links to a run:** `/?algorithm=astar&autorun#pathfinding` opens a tab and starts an algorithm.

| Endpoint | What it does |
| --- | --- |
| `GET /api/health` | Is the server up? |
| `GET /api/algorithms` | Name, summary and Big-O of every algorithm |
| `POST /api/sort/{bubble,insertion,merge,quick}` | Body `{"values": [5, 2, 4]}`; returns the sorted list, counts and steps |
| `POST /api/path/{bfs,dfs,dijkstra,astar}` | Body `{"grid": [[1, 0], [1, 1]], "start": [0, 0], "goal": [1, 1]}`; returns the route, cost and steps |

Unknown algorithms return `404`; invalid input returns `422` with the reason.

### Deploy

The `Dockerfile` runs the app with uvicorn on `$PORT`, which is what hosts such as
Render expect: create a Web Service from this repository with
`projects/02-algo-visualiser` as the root directory and Docker as the runtime.

```bash
docker build -t algo-visualiser .
docker run -p 8000:8000 algo-visualiser
```

## What I learned

- **Separating the algorithm from how it is shown.** Each algorithm records plain
  steps and knows nothing about the browser. That made them easy to test (replaying
  the steps must give a sorted list) and kept the frontend free of algorithm logic.
- **Big-O you can measure.** Counting comparisons turned the complexity table into
  tests. Quick sort on a sorted list really does make n(n − 1)/2 comparisons with
  this pivot choice.
- **Dijkstra and A\* are one loop.** They share the same priority-queue code; the only
  difference is the estimate added to the priority (0 for Dijkstra, Manhattan
  distance for A\*). The estimate must never overshoot, or the route stops being optimal.
- **Stale entries in a priority queue.** Python's `heapq` cannot lower a priority,
  so a cell is pushed again when a cheaper route is found and the out-of-date entry
  is skipped when it comes out.
- **Validating at the edge.** Pydantic rejects wrong types and oversized input before
  my code runs; the search functions raise `ValueError` for problems only they can
  see (a start on a wall), and the API turns that into a `422` with the message.

## Next steps

- [x] Sorting: bubble, insertion, merge, quick
- [x] Pathfinding: BFS, DFS, Dijkstra, A*
- [x] REST API with validation and generated docs
- [ ] Deploy a live demo and link it here
- [ ] Tree operations: binary search tree insert, search and delete
- [ ] Heap sort, and quick sort with a random pivot to compare against the last-value pivot
- [ ] Compare two algorithms side by side on the same input
