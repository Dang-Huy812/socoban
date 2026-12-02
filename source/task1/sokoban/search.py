"""Unified best-first search supporting UCS, A*, and optional cancellation."""

import heapq
import itertools
import time
from dataclasses import dataclass

from sokoban.heuristic import PushHeuristic
from sokoban.problem import SokobanProblem


@dataclass
class SearchOutcome:
    """Detailed result returned by bounded/cancellable GUI search."""

    status: str  # "solved", "unsolvable", "timeout", "node_limit", "cancelled"
    actions: list | None
    cost: int
    generated: int
    explored: int
    elapsed: float


def _search(
    game_map,
    use_heuristic,
    deadlock_pruning=True,
    start_state=None,
    max_nodes=None,
    time_limit=None,
    cancel_event=None,
):
    started = time.perf_counter()
    problem = SokobanProblem(game_map)
    start = start_state or problem.get_initial_state()
    heuristic = PushHeuristic(game_map) if use_heuristic else None
    serial = itertools.count()
    h0 = heuristic(start) if heuristic else 0
    frontier = [(h0, 0, next(serial), start)]
    best_g = {start: 0}
    parent = {start: None}
    explored = set()
    generated = 0

    while frontier:
        if cancel_event is not None and cancel_event.is_set():
            return SearchOutcome(
                "cancelled", None, 0, generated, len(explored), time.perf_counter() - started
            )
        if time_limit is not None and (time.perf_counter() - started) >= time_limit:
            return SearchOutcome(
                "timeout", None, 0, generated, len(explored), time.perf_counter() - started
            )
        if max_nodes is not None and generated >= max_nodes:
            return SearchOutcome(
                "node_limit", None, 0, generated, len(explored), time.perf_counter() - started
            )

        _, g_cost, _, state = heapq.heappop(frontier)
        if g_cost != best_g.get(state):
            continue
        if state in explored:
            continue
        explored.add(state)
        if problem.is_goal(state):
            actions = []
            node = state
            while parent[node] is not None:
                previous, action = parent[node]
                actions.append(action)
                node = previous
            actions.reverse()
            return SearchOutcome(
                "solved",
                actions,
                g_cost,
                generated,
                len(explored),
                time.perf_counter() - started,
            )

        for action, nxt in problem.get_successors(state):
            generated += 1
            new_g = g_cost + 1
            if new_g >= best_g.get(nxt, float("inf")):
                continue
            h = heuristic(nxt) if heuristic else 0
            if deadlock_pruning and h == float("inf"):
                continue
            best_g[nxt] = new_g
            parent[nxt] = (state, action)
            heapq.heappush(frontier, (new_g + h, new_g, next(serial), nxt))

    return SearchOutcome(
        "unsolvable", None, 0, generated, len(explored), time.perf_counter() - started
    )


def solve_with_limits(
    game_map,
    algorithm="A*",
    deadlock_pruning=True,
    start_state=None,
    max_nodes=None,
    time_limit=None,
    cancel_event=None,
):
    """Run UCS or A* with optional cancellation, node limit, and time limit."""
    use_heuristic = algorithm == "A*"
    return _search(
        game_map,
        use_heuristic=use_heuristic,
        deadlock_pruning=deadlock_pruning if use_heuristic else False,
        start_state=start_state,
        max_nodes=max_nodes,
        time_limit=time_limit,
        cancel_event=cancel_event,
    )


def ucs_search(game_map, start_state=None):
    """Run Uniform Cost Search on the given Sokoban map."""
    outcome = _search(game_map, use_heuristic=False, start_state=start_state)
    return (
        outcome.actions,
        outcome.cost,
        outcome.generated,
        outcome.explored,
        outcome.elapsed,
    )


def a_star_search(game_map, deadlock_pruning=True, start_state=None):
    """Run A* Search with PushHeuristic on the given Sokoban map."""
    outcome = _search(
        game_map,
        use_heuristic=True,
        deadlock_pruning=deadlock_pruning,
        start_state=start_state,
    )
    return (
        outcome.actions,
        outcome.cost,
        outcome.generated,
        outcome.explored,
        outcome.elapsed,
    )
