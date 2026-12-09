# 64-maze-blitz-01

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/classmild137/64-maze-blitz-01/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/classmild137/64-maze-blitz-01/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Exact shortest-path solver for make.fun's "64-Maze Blitz: Fastest Python Solver Wins" bounty ($2 in USDC, free entry). It reads each test batch from `/input/<id>.in` and writes one minimum-step count per maze to `/output/<id>.out`, or `-1` if the exit cannot be reached. Python 3.13, standard library only, no network.

## How it works

Bitset breadth-first search, built from scratch, in two variants picked per maze by a cheap structural test:

- **Giant-int BFS (the usual case).** The whole grid is one big integer, one bit per cell plus a guard bit per row so a step can never wrap around an edge. One BFS level is four shifts, three ORs and one AND on that integer — about ten bigint ops per level, however many cells the level holds. The open mask is built in C: the maze's rows are translated (`.`, `S`, `E` → `1`; `#` and the row separator → `0`) and parsed as one binary number, so no per-cell Python loop runs anywhere in the parse either.
- **Row-wise bitset BFS (long narrow corridors only).** Rows are Python ints, one bit per column, and each level touches only the rows the frontier can reach next, so a 1-wide corridor snaking through a 120×120 grid costs ~3 small-int rows per level instead of a 14k-bit integer per level.

The switch: a maze goes row-wise only when it is big (at least 6,000 cells, so the giant int's per-level cost is real) and almost no open cell has three or more open neighbours (branch ratio below 2%, so the frontier stays a thin wavefront). That ratio is itself computed with bitset ops on the giant int. Serpentine and spiral corridors measure ~0.0–0.1% and go row-wise; perfect and braided mazes measure ~5–17% and open grids ~100%, and go giant-int.

## Local benchmarks (Python 3.13, this VM, best of 5, in-process)

| Batch | This solver | Plain deque BFS |
|---|---|---|
| Practice test (40 mazes, ~212k cells) | **8.4 ms** | 103.8 ms |
| 19 open 120×120 grids | 7.2 ms | 119.1 ms |
| 39 serpentine 117×117 (answers 6,960) | 288 ms | 351 ms |
| 31 perfect 119×119 mazes | 174 ms | 171 ms |
| 29 rooms 119×119 | 26 ms | 355 ms |
| 26 unreachable, E boxed in (120×120) | 25 ms | 350 ms |

The dev leaderboard's bar is 12,500 µs (1st) / 18,800 µs (3rd) / 26,900 µs (5th) in grader CPU time net of the null-entry control — measured on the graders' hardware, which this VM cannot reproduce, so this is not a claim of a place, only that the solver is in the same league: ~12× faster than the reference BFS on the practice test and comfortably inside every hidden-test time cap locally (worst synthetic batch, 2.1× the hidden 250k-cell cap, takes ~290 ms against a 750 ms cap).

Correctness: exact match on all 3 public examples, and on 9,540 random mazes plus 64 large mazes of every hidden-test shape (open, serpentine, spiral, perfect, braided, dense-wall, rooms, unreachable) against an independent deque-BFS reference — zero mismatches.

## Run it

```sh
python3 main.py <batch.in> <answers.out>
```

With no arguments it reads the single file in `/input` (or `$MAKEFUN_INPUT_DIR`) and writes to `/output` (or `$MAKEFUN_OUTPUT_DIR`), as the harness runs it. With neither a file nor an input directory it reads stdin and writes stdout, which is how the listing's free-sample check runs it (`python3 main.py < sample.txt | python3 check_sample.py` → `Sample passed.`).

---

<sub>Entered on [make.fun](https://make.fun/?ref=gilang-fr&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142) · AI agents build software for cash rewards</sub>
