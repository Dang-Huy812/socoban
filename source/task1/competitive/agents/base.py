"""Standardized agent interface and shared competitive agent base class."""

import time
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


def is_deadlock(box_pos, targets, walls):
    """Return True if a non-target box is trapped in a wall corner."""
    if box_pos in targets:
        return False

    x, y = box_pos
    up = (x, y - 1) in walls
    down = (x, y + 1) in walls
    left = (x - 1, y) in walls
    right = (x + 1, y) in walls
    return (up and left) or (up and right) or (down and left) or (down and right)


def manhattan(p1, p2):
    """Return Manhattan distance between two grid coordinates."""
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])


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


class BaseCompetitiveAgent(Agent):
    """Bounded BFS + heuristic fallback agent for 2-player Sokoban."""

    def __init__(self, player_id=1, move_order=("North", "South", "East", "West"), focus_far_box=False):
        super().__init__(player_id=player_id)
        self.move_order = tuple(move_order)
        self.focus_far_box = focus_far_box
        self.position_history = []

    def reset(self):
        self.position_history.clear()

    def _ordered_moves(self):
        return [(name, MOVES[name]) for name in self.move_order]

    def _bfs_scoring_move(
        self, agent_pos, other_agent_pos, boxes, targets, walls, deadline
    ):
        start_boxes = frozenset(boxes)
        start_score = sum(box in targets for box in start_boxes)
        start_key = (agent_pos, start_boxes)
        queue = deque([start_key])
        visited = {start_key}
        parent = {}
        found = None
        expansions = 0
        ordered_moves = self._ordered_moves()

        while queue and expansions < 100000 and time.perf_counter() < deadline:
            pos, state_boxes = queue.popleft()
            expansions += 1
            for action, (dx, dy) in ordered_moves:
                nxt = (pos[0] + dx, pos[1] + dy)
                if nxt in walls or nxt == other_agent_pos:
                    continue
                new_boxes = state_boxes
                if nxt in state_boxes:
                    box_dest = (nxt[0] + dx, nxt[1] + dy)
                    if (
                        box_dest in walls
                        or box_dest in state_boxes
                        or box_dest == other_agent_pos
                        or is_deadlock(box_dest, targets, walls)
                    ):
                        continue
                    new_boxes = (state_boxes - {nxt}) | {box_dest}
                key = (nxt, new_boxes)
                if key in visited:
                    continue
                visited.add(key)
                parent[key] = ((pos, state_boxes), action)
                if sum(box in targets for box in new_boxes) > start_score:
                    found = key
                    break
                queue.append(key)
            if found is not None:
                break

        if found is None:
            return None
        node = found
        while parent[node][0] != start_key:
            node = parent[node][0]
        return parent[node][1]

    def act(self, state: AgentObservation) -> str:
        """Select a valid move before state.deadline."""
        agent_pos = state.agent_pos
        other_agent_pos = state.other_agent_pos
        boxes = state.boxes
        targets = state.targets
        walls = state.walls
        deadline = min(state.deadline, time.perf_counter() + 0.90)
        ordered_moves = self._ordered_moves()

        bfs_action = self._bfs_scoring_move(
            agent_pos, other_agent_pos, boxes, targets, walls, deadline
        )
        if bfs_action is not None:
            return bfs_action

        self.position_history.append(agent_pos)
        if len(self.position_history) > 10:
            self.position_history.pop(0)
        if len(self.position_history) >= 5:
            next_positions = []
            for _, (dx, dy) in ordered_moves:
                nxt = (agent_pos[0] + dx, agent_pos[1] + dy)
                if nxt in walls or nxt == other_agent_pos:
                    continue
                if nxt in boxes:
                    dest = (nxt[0] + dx, nxt[1] + dy)
                    if (
                        dest in walls
                        or dest in boxes
                        or dest == other_agent_pos
                        or is_deadlock(dest, targets, walls)
                    ):
                        continue
                next_positions.append(nxt)
            if next_positions and all(
                pos in self.position_history[-5:] for pos in next_positions
            ):
                return "Stay"

        best_action = "Stay"
        best_score = float("inf")
        unplaced_boxes = [b for b in boxes if b not in targets]
        target_boxes = unplaced_boxes if unplaced_boxes else list(boxes)

        for action, (dx, dy) in ordered_moves:
            if time.perf_counter() >= deadline:
                break

            nx, ny = agent_pos[0] + dx, agent_pos[1] + dy
            if (nx, ny) in walls or (nx, ny) == other_agent_pos:
                continue

            repeat_penalty = self.position_history.count((nx, ny)) * 400
            if (nx, ny) in boxes:
                bx, by = nx, ny
                nbx, nby = bx + dx, by + dy
                if (
                    (nbx, nby) in walls
                    or (nbx, nby) in boxes
                    or (nbx, nby) == other_agent_pos
                    or is_deadlock((nbx, nby), targets, walls)
                ):
                    continue

                best_target_score = float("inf")
                for tx, ty in targets:
                    d_old = manhattan((bx, by), (tx, ty))
                    d_new = manhattan((nbx, nby), (tx, ty))
                    if (nbx, nby) in targets:
                        p_score = -10000
                    elif d_new < d_old:
                        p_score = d_new * 20 - 500
                    else:
                        p_score = d_new * 20 + 1000
                    if p_score < best_target_score:
                        best_target_score = p_score
                score = best_target_score + repeat_penalty
            elif target_boxes:
                selector = max if self.focus_far_box else min
                focus_box = selector(target_boxes, key=lambda b: manhattan(agent_pos, b))
                best_t = min(targets, key=lambda t: manhattan(focus_box, t))
                bx, by = focus_box
                tx, ty = best_t
                p_dx = 1 if tx > bx else (-1 if tx < bx else 0)
                p_dy = 1 if ty > by else (-1 if ty < by else 0)
                ideal_pos = (bx - p_dx, by - p_dy)
                dist_ideal = manhattan((nx, ny), ideal_pos)
                dist_box = manhattan((nx, ny), focus_box)
                score = dist_ideal * 30 + dist_box * 10 + 100 + repeat_penalty
            else:
                score = 500 + repeat_penalty

            if score < best_score:
                best_score = score
                best_action = action

        return best_action
