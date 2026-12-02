"""Unified best-first search supporting UCS and A*."""

import heapq
import itertools
import time

from sokoban.heuristic import PushHeuristic
from sokoban.problem import SokobanProblem


def _search(game_map, use_heuristic, deadlock_pruning=True, start_state=None):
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
            return actions, g_cost, generated, len(explored), time.perf_counter() - started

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

    return None, 0, generated, len(explored), time.perf_counter() - started


def ucs_search(game_map, start_state=None):
    """Run Uniform Cost Search on the given Sokoban map."""
    return _search(game_map, use_heuristic=False, start_state=start_state)


def a_star_search(game_map, deadlock_pruning=True, start_state=None):
    """Run A* Search with PushHeuristic on the given Sokoban map."""
    return _search(
        game_map,
        use_heuristic=True,
        deadlock_pruning=deadlock_pruning,
        start_state=start_state,
    )
