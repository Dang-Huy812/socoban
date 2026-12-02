"""Standardized agent interface and shared push-distance / deadlock helpers."""

from collections import deque
from dataclasses import dataclass

from sokoban.directions import MOVES


@dataclass(frozen=True)
class AgentObservation:
    """Full turn observation passed to a competitive agent."""

    player_id: int
    agent_pos: tuple
    other_agent_pos: tuple
    boxes: frozenset
    targets: frozenset
    walls: frozenset
    box_owners: dict
    steps_remaining: int
    deadline: float


def is_corner_deadlock(box_pos, targets, walls):
    """Return True if a non-target box is trapped in a wall corner."""
    if box_pos in targets:
        return False
    x, y = box_pos
    up = (x, y - 1) in walls
    down = (x, y + 1) in walls
    left = (x - 1, y) in walls
    right = (x + 1, y) in walls
    return (up and left) or (up and right) or (down and left) or (down and right)


def is_deadlock(box_pos, targets, walls):
    """Backward-compatible alias for corner deadlock check."""
    return is_corner_deadlock(box_pos, targets, walls)


def manhattan(p1, p2):
    """Return Manhattan distance between two grid coordinates."""
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])


class PushDistanceTable:
    """Precomputes exact single-box push distances from every cell to each target."""

    def __init__(self, walls, targets):
        self.walls = frozenset(walls)
        self.targets = frozenset(targets)
        points = self.walls | self.targets
        if points:
            self.max_x = max(p[0] for p in points)
            self.max_y = max(p[1] for p in points)
        else:
            self.max_x = self.max_y = 0
        self.floor = {
            (x, y)
            for y in range(self.max_y + 1)
            for x in range(self.max_x + 1)
            if (x, y) not in self.walls
        }
        self.distances = {t: self._reverse_bfs(t) for t in sorted(self.targets)}

    def _reverse_bfs(self, target):
        dist = {target: 0}
        queue = deque([target])
        while queue:
            x, y = queue.popleft()
            for dx, dy in MOVES.values():
                prev_box = (x - dx, y - dy)
                player_stand = (x - 2 * dx, y - 2 * dy)
                if (
                    prev_box in self.floor
                    and player_stand in self.floor
                    and prev_box not in dist
                ):
                    dist[prev_box] = dist[(x, y)] + 1
                    queue.append(prev_box)
        return dist

    def distance(self, box_pos, target):
        """Return push distance from box_pos to target, or inf if unreachable."""
        return self.distances.get(target, {}).get(box_pos, float("inf"))

    def min_distance(self, box_pos, candidate_targets=None):
        """Return minimum push distance from box_pos to any candidate target."""
        targets = candidate_targets if candidate_targets is not None else self.targets
        best = float("inf")
        for t in targets:
            d = self.distance(box_pos, t)
            if d < best:
                best = d
        return best

    def is_deadlocked(self, box_pos):
        """Return True if box_pos cannot reach any target via valid pushes."""
        if box_pos in self.targets:
            return False
        if is_corner_deadlock(box_pos, self.targets, self.walls):
            return True
        return self.min_distance(box_pos) == float("inf")


def bfs_walk_distances(start, walls, obstacles):
    """Return shortest-path walk distances from start avoiding walls and obstacles."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        d = dist[(x, y)] + 1
        for dx, dy in MOVES.values():
            nxt = (x + dx, y + dy)
            if nxt in walls or nxt in obstacles or nxt in dist:
                continue
            dist[nxt] = d
            queue.append(nxt)
    return dist


class Agent:
    """Base class for all 2-agent competitive Sokoban agents."""

    name = "Agent"

    def __init__(self, player_id=1):
        self.player_id = player_id

    def reset(self):
        """Reset any per-match internal state before a new match starts."""
        pass

    def act(self, state: AgentObservation) -> str:
        """Return one action in {'North', 'East', 'South', 'West', 'Stay'}."""
        raise NotImplementedError("Subclasses must implement act(state)")
