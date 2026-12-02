"""Benchmarking and heuristic verification experiments."""

import csv
import time
import tracemalloc
from collections import deque
from pathlib import Path

from sokoban.game_map import GameMap
from sokoban.heuristic import PushHeuristic
from sokoban.problem import get_successors
from sokoban.search import a_star_search, ucs_search

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MAPS_DIR = PROJECT_ROOT / "maps"


def _default_maps():
    return [
        MAPS_DIR / "easy_map.txt",
        MAPS_DIR / "example_map.txt",
        MAPS_DIR / "heuristic_map.txt",
        MAPS_DIR / "level3_detour.txt",
        MAPS_DIR / "level4_corridor.txt",
        MAPS_DIR / "level5_two_rooms.txt",
        MAPS_DIR / "level7_warehouse.txt",
        MAPS_DIR / "level8_challenge.txt",
    ]


def _measure(search, game_map):
    tracemalloc.start()
    started = time.perf_counter()
    result = search(game_map)
    wall_time = time.perf_counter() - started
    peak_kb = tracemalloc.get_traced_memory()[1] / 1024
    tracemalloc.stop()
    return result, wall_time, peak_kb


def benchmark(map_paths=None, repeats=3, csv_path=None):
    map_paths = map_paths or _default_maps()
    rows = []
    for path in map_paths:
        game_map = GameMap(path)
        for algorithm, search in (("UCS", ucs_search), ("A*", a_star_search)):
            measurements = []
            for _ in range(repeats):
                (actions, cost, generated, explored, _), elapsed, peak = _measure(
                    search, game_map
                )
                measurements.append(
                    (
                        elapsed,
                        peak,
                        generated,
                        explored,
                        cost,
                        len(actions) if actions is not None else None,
                    )
                )
            avg = [sum(m[i] for m in measurements) / repeats for i in range(4)]
            rows.append(
                {
                    "map": Path(path).name,
                    "algorithm": algorithm,
                    "runs": repeats,
                    "avg_seconds": round(avg[0], 6),
                    "avg_peak_kb": round(avg[1], 2),
                    "avg_generated": round(avg[2], 1),
                    "avg_expanded": round(avg[3], 1),
                    "cost": measurements[-1][4],
                    "actions": measurements[-1][5],
                }
            )
    print(
        "map,algorithm,runs,avg_seconds,avg_peak_kb,avg_generated,avg_expanded,cost,actions"
    )
    for row in rows:
        print(
            ",".join(
                str(row[key])
                for key in (
                    "map",
                    "algorithm",
                    "runs",
                    "avg_seconds",
                    "avg_peak_kb",
                    "avg_generated",
                    "avg_expanded",
                    "cost",
                    "actions",
                )
            )
        )
    csv_path = Path(csv_path) if csv_path else PROJECT_ROOT / "benchmark_results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def compare_deadlock_pruning(map_paths=None):
    map_paths = map_paths or _default_maps()
    rows = []
    for path in map_paths:
        game_map = GameMap(path)
        pruned = a_star_search(game_map, deadlock_pruning=True)
        unpruned = a_star_search(game_map, deadlock_pruning=False)
        rows.append(
            {
                "map": Path(path).name,
                "cost_with_pruning": pruned[1],
                "cost_without_pruning": unpruned[1],
                "same_optimal_cost": pruned[1] == unpruned[1],
                "expanded_with_pruning": pruned[3],
                "expanded_without_pruning": unpruned[3],
            }
        )
    print("Deadlock pruning comparison:")
    for row in rows:
        print(row)
    with (PROJECT_ROOT / "deadlock_comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def heuristic_checks(game_map=None, max_states=1000):
    game_map = game_map or GameMap(MAPS_DIR / "heuristic_map.txt")
    heuristic = PushHeuristic(game_map)
    start = game_map.get_initial_state()
    queue = deque([start])
    visited = {start}
    edges = []
    while queue and len(visited) <= max_states:
        state = queue.popleft()
        for _, nxt in get_successors(state, game_map.walls):
            edges.append((state, nxt))
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)

    violations = []
    checked_admissible = 0
    for state in visited:
        h_value = heuristic(state)
        exact_actions, exact_cost, *_ = ucs_search(game_map, start_state=state)
        if exact_actions is not None:
            checked_admissible += 1
            if h_value > exact_cost:
                violations.append(("admissible", state, h_value, exact_cost))
    for state, nxt in edges:
        h_state, h_next = heuristic(state), heuristic(nxt)
        if h_state > 1 + h_next:
            violations.append(("consistent", state, h_state, h_next))
    report = {
        "states": len(visited),
        "edges": len(edges),
        "solvable_states_checked_for_admissibility": checked_admissible,
        "violations": violations,
    }
    print("Heuristic check:", report)
    return report


def run_experiments():
    benchmark()
    compare_deadlock_pruning()
    heuristic_checks()
