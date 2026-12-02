"""Agent 1: Single-Box A* Search with Push-Distance Heuristic.

Algorithm:
- Precomputes exact reverse-BFS push distances to all targets (PushDistanceTable),
  which also detects non-corner deadlocks (boxes with infinite push distance).
- Ranks candidate (box, target) pairs by walk_distance + push_distance, including
  opportunities to steal opponent-owned boxes on targets.
- Runs A* (f = g + h, where h is push-distance to the chosen target) on the
  single-box subproblem to compute a complete action plan.
- Caches the plan across turns and only replans when blocked by the opponent,
  when the target box moves, or when stuck in a corridor.
"""

import heapq
import itertools
import time
from collections import deque

from competitive.agents.base import (
    Agent,
    AgentObservation,
    PushDistanceTable,
    bfs_walk_distances,
)
from sokoban.directions import MOVES


class Agent1(Agent):
    """A* planner with Push-Distance heuristic and plan caching."""

    name = "Agent1 (A* Push)"
    INTERNAL_BUDGET_S = 0.55

    def __init__(self, player_id=1):
        super().__init__(player_id=player_id)
        self._push_table = None
        self._table_key = None
        self._plan = deque()
        self._target_box = None
        self._recent_positions = deque(maxlen=8)
        self._cooldowns = {}
        self._last_pos = None
        self._last_action = "Stay"

    def reset(self):
        self._plan.clear()
        self._target_box = None
        self._recent_positions.clear()
        self._cooldowns.clear()
        self._last_pos = None
        self._last_action = "Stay"

    def _ensure_table(self, state):
        key = (state.walls, state.targets)
        if self._table_key != key:
            self._push_table = PushDistanceTable(state.walls, state.targets)
            self._table_key = key

    def _is_step_valid(self, action, state):
        if action not in MOVES:
            return False
        dx, dy = MOVES[action]
        nxt = (state.agent_pos[0] + dx, state.agent_pos[1] + dy)
        if nxt in state.walls or nxt == state.other_agent_pos:
            return False
        if nxt in state.boxes:
            dest = (nxt[0] + dx, nxt[1] + dy)
            if (
                dest in state.walls
                or dest in state.boxes
                or dest == state.other_agent_pos
                or self._push_table.is_deadlocked(dest)
            ):
                return False
        return True

    def _astar_single_box(self, state, box_pos, goal_targets, deadline, steal_mode=False):
        """Plan shortest action sequence to push box_pos to goal_targets via A*."""
        other_boxes = state.boxes - {box_pos}
        blocked = state.walls | other_boxes
        start = (state.agent_pos, box_pos)
        serial = itertools.count()

        def h_fn(b_pos):
            if steal_mode and b_pos != box_pos:
                return 0
            return self._push_table.min_distance(b_pos, goal_targets)

        h0 = h_fn(box_pos)
        if h0 == float("inf"):
            return None

        frontier = [(h0, 0, next(serial), start)]
        best_g = {start: 0}
        parent = {start: None}
        expansions = 0

        while frontier and expansions < 15000 and time.perf_counter() < deadline:
            _, g, _, node = heapq.heappop(frontier)
            if g != best_g.get(node):
                continue
            expansions += 1
            a_pos, b_pos = node

            if (not steal_mode and b_pos in goal_targets) or (
                steal_mode and b_pos != box_pos and not self._push_table.is_deadlocked(b_pos)
            ):
                actions = []
                cur = node
                while parent[cur] is not None:
                    prev_node, act = parent[cur]
                    actions.append(act)
                    cur = prev_node
                actions.reverse()
                return actions

            for action, (dx, dy) in MOVES.items():
                nxt_a = (a_pos[0] + dx, a_pos[1] + dy)
                if nxt_a in blocked:
                    continue
                # Avoid stepping onto opponent's current square on the first move.
                if g == 0 and nxt_a == state.other_agent_pos:
                    continue
                nxt_b = b_pos
                if nxt_a == b_pos:
                    nxt_b = (b_pos[0] + dx, b_pos[1] + dy)
                    if nxt_b in blocked or self._push_table.is_deadlocked(nxt_b):
                        continue
                    if g == 0 and nxt_b == state.other_agent_pos:
                        continue

                h = h_fn(nxt_b)
                if h == float("inf"):
                    continue
                nxt_node = (nxt_a, nxt_b)
                new_g = g + 1
                if new_g < best_g.get(nxt_node, float("inf")):
                    best_g[nxt_node] = new_g
                    parent[nxt_node] = (node, action)
                    heapq.heappush(frontier, (new_g + h, new_g, next(serial), nxt_node))
        return None

    def _select_candidates(self, state):
        free_targets = frozenset(t for t in state.targets if t not in state.boxes)
        walk_dists = bfs_walk_distances(
            state.agent_pos, state.walls, state.boxes | {state.other_agent_pos}
        )
        opp_id = 3 - state.player_id
        candidates = []

        for box in sorted(state.boxes):
            owner = state.box_owners.get(box)
            if box in state.targets:
                if owner == opp_id:
                    # Steal opponent's scored box (push off target, then reclaim).
                    adj_min = min(
                        (
                            walk_dists.get((box[0] + dx, box[1] + dy), 9999)
                            for dx, dy in MOVES.values()
                        ),
                        default=9999,
                    )
                    if adj_min < 9999:
                        candidates.append((adj_min + 12, box, free_targets or state.targets, True))
                continue

            if not free_targets:
                continue
            p_dist = self._push_table.min_distance(box, free_targets)
            if p_dist == float("inf"):
                continue
            adj_min = min(
                (
                    walk_dists.get((box[0] + dx, box[1] + dy), 9999)
                    for dx, dy in MOVES.values()
                ),
                default=9999,
            )
            if adj_min >= 9999:
                continue
            candidates.append((adj_min + p_dist, box, free_targets, False))

        candidates.sort(key=lambda item: (item[0] + (1000 if item[1] in self._cooldowns else 0), item[1]))
        return candidates

    def _sidestep_action(self, state):
        for action, (dx, dy) in MOVES.items():
            nxt = (state.agent_pos[0] + dx, state.agent_pos[1] + dy)
            if nxt not in state.walls and nxt not in state.boxes and nxt != state.other_agent_pos:
                if nxt not in self._recent_positions:
                    return action
        for action, (dx, dy) in MOVES.items():
            nxt = (state.agent_pos[0] + dx, state.agent_pos[1] + dy)
            if nxt not in state.walls and nxt not in state.boxes and nxt != state.other_agent_pos:
                return action
        return "Stay"

    def act(self, state: AgentObservation) -> str:
        self._ensure_table(state)
        deadline = min(state.deadline, time.perf_counter() + self.INTERNAL_BUDGET_S)
        for box in list(self._cooldowns):
            self._cooldowns[box] -= 1
            if self._cooldowns[box] <= 0:
                del self._cooldowns[box]

        self._recent_positions.append(state.agent_pos)
        collided = self._last_pos == state.agent_pos and self._last_action != "Stay"
        if collided and self._target_box is not None:
            self._cooldowns[self._target_box] = 12
            self._plan.clear()
            self._target_box = None

        oscillating = (
            len(self._recent_positions) >= 4
            and self._recent_positions[-1] == self._recent_positions[-3]
            and self._recent_positions[-2] == self._recent_positions[-4]
        )

        # Follow cached plan if target box is still there and next action is valid.
        if (
            not oscillating
            and self._plan
            and self._target_box in state.boxes
            and self._is_step_valid(self._plan[0], state)
        ):
            action = self._plan.popleft()
            dx, dy = MOVES[action]
            nxt = (state.agent_pos[0] + dx, state.agent_pos[1] + dy)
            if nxt == self._target_box:
                self._target_box = (nxt[0] + dx, nxt[1] + dy)
            self._last_pos = state.agent_pos
            self._last_action = action
            return action

        if self._target_box is not None and (self._plan or oscillating):
            self._cooldowns[self._target_box] = 12
        self._plan.clear()
        self._target_box = None

        candidates = self._select_candidates(state)
        for _, box, targets, steal_mode in candidates[:8]:
            if time.perf_counter() >= deadline:
                break
            plan = self._astar_single_box(state, box, targets, deadline, steal_mode=steal_mode)
            if plan:
                self._plan = deque(plan)
                self._target_box = box
                action = self._plan.popleft()
                dx, dy = MOVES[action]
                nxt = (state.agent_pos[0] + dx, state.agent_pos[1] + dy)
                if nxt == self._target_box:
                    self._target_box = (nxt[0] + dx, nxt[1] + dy)
                self._last_pos = state.agent_pos
                self._last_action = action
                return action

        action = self._sidestep_action(state)
        self._last_pos = state.agent_pos
        self._last_action = action
        return action


def create_agent(player_id=1):
    """Factory entry point for the competitive match loader."""
    return Agent1(player_id=player_id)
