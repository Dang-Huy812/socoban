"""Admissible push-distance heuristic for single-agent Sokoban."""

from collections import deque
from functools import lru_cache

from sokoban.directions import MOVES


class PushHeuristic:
    """Minimum push-distance matching between boxes and targets via reverse BFS."""

    def __init__(self, game_map):
        self.walls = frozenset(game_map.walls)
        self.targets = tuple(sorted(game_map.targets))
        self.floor = {
            (x, y)
            for y in range(game_map.height)
            for x in range(game_map.width)
            if (x, y) not in self.walls
        }
        self.distances = {
            target: self._reverse_bfs(target) for target in self.targets
        }

    def _reverse_bfs(self, target):
        distances = {target: 0}
        queue = deque([target])
        while queue:
            x, y = queue.popleft()
            for dx, dy in MOVES.values():
                previous_box = (x - dx, y - dy)
                player_stand = (x - 2 * dx, y - 2 * dy)
                if (
                    previous_box in self.floor
                    and player_stand in self.floor
                    and previous_box not in distances
                ):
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
    """Functional wrapper around PushHeuristic for ad-hoc state evaluation."""
    class _MapView:
        pass

    view = _MapView()
    view.targets = set(targets)
    view.walls = set(walls)
    points = (
        view.targets
        | set(state.boxes_pos)
        | {state.agent_pos}
        | {p for p in view.walls if p[0] >= 0 and p[1] >= 0}
    )
    max_x = max(p[0] for p in points)
    max_y = max(p[1] for p in points)
    min_x = min(p[0] for p in points)
    min_y = min(p[1] for p in points)
    view.width, view.height = max_x + 1, max_y + 1
    if min_x < 0 or min_y < 0:
        return 0
    return PushHeuristic(view)(state)
