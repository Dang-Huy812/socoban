import heapq
import itertools
import time
from collections import deque
from functools import lru_cache

from map_handler import State


MOVES = {
    "North": (0, -1),
    "East": (1, 0),
    "South": (0, 1),
    "West": (-1, 0),
}


class PushHeuristic:

    def __init__(self, game_map):
        self.walls = frozenset(game_map.walls)
        self.targets = tuple(sorted(game_map.targets))
        self.floor = {
            (x, y)
            for y in range(game_map.height)
            for x in range(game_map.width)
            if (x, y) not in self.walls
        }
        self.distances = {}
        for target in self.targets:
            self.distances[target] = self._reverse_bfs(target)

    def _reverse_bfs(self, target):
        distances = {target: 0}
        queue = deque([target])
        while queue:
            x, y = queue.popleft()
            for dx, dy in MOVES.values():
                previous_box = (x - dx, y - dy)
                player_stand = (x - 2 * dx, y - 2 * dy)
                if (previous_box in self.floor and player_stand in self.floor
                        and previous_box not in distances):
                    distances[previous_box] = distances[(x, y)] + 1
                    queue.append(previous_box)
        return distances

    def __call__(self, state):
        boxes = tuple(sorted(state.boxes_pos))
        if len(boxes) > len(self.targets):
            return float("inf")
        if not boxes:
            return 0
        # Assign every box to a distinct target; unused targets are allowed.
        @lru_cache(maxsize=None)
        def assign(box_index, used_mask):
            if box_index == len(boxes):
                return 0
            box = boxes[box_index]
            best = float("inf")
            for i, target in enumerate(self.targets):
                if used_mask & (1 << i):
                    continue
                distance = self.distances[target].get(box, float("inf"))
                if distance == float("inf"):
                    continue
                best = min(best, distance + assign(box_index + 1, used_mask | (1 << i)))
            return best
        return assign(0, 0)


def push_heuristic(state, targets, walls):
    class _MapView:
        pass
    view = _MapView()
    view.targets = set(targets)
    view.walls = set(walls)
    points = (view.targets | set(state.boxes_pos) | {state.agent_pos} |
              {p for p in view.walls if p[0] >= 0 and p[1] >= 0})
    max_x = max(p[0] for p in points)
    max_y = max(p[1] for p in points)
    min_x = min(p[0] for p in points)
    min_y = min(p[1] for p in points)
    view.width, view.height = max_x + 1, max_y + 1
    if min_x < 0 or min_y < 0:
        return 0
    return PushHeuristic(view)(state)


def chebyshev_heuristic(state, targets, walls):
    return push_heuristic(state, targets, walls)


def get_successors(state, walls):
    successors = []
    boxes = state.boxes_pos
    x, y = state.agent_pos
    for action, (dx, dy) in MOVES.items():
        next_agent = (x + dx, y + dy)
        if next_agent in walls:
            continue
        next_boxes = boxes
        if next_agent in boxes:
            next_box = (next_agent[0] + dx, next_agent[1] + dy)
            if next_box in walls or next_box in boxes:
                continue
            next_boxes = (boxes - {next_agent}) | {next_box}
        successors.append((action, State(next_agent, next_boxes)))
    return successors


def _search(game_map, use_heuristic, deadlock_pruning=True, start_state=None):
    started = time.perf_counter()
    start = start_state or game_map.get_initial_state()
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
        if game_map.is_goal(state):
            actions = []
            node = state
            while parent[node] is not None:
                previous, action = parent[node]
                actions.append(action)
                node = previous
            actions.reverse()
            return actions, g_cost, generated, len(explored), time.perf_counter() - started

        for action, nxt in get_successors(state, game_map.walls):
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
    return _search(game_map, use_heuristic=False, start_state=start_state)


def a_star_search(game_map, deadlock_pruning=True, start_state=None):
    return _search(game_map, use_heuristic=True, deadlock_pruning=deadlock_pruning,
                   start_state=start_state)
