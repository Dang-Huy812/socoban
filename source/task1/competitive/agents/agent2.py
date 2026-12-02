"""Agent 2: Greedy Best-First Search (GBFS) with Value-over-Cost Target Selection.

Algorithm:
- Evaluates each candidate (box, target) pair by Value-over-Cost:
    * Unplaced box: value = 100
    * Opponent-owned box on target (steal): value = 150 (creates a 2-point swing)
    * Cost = walk_distance_to_box + push_distance(box, target) + 1
  using PushDistanceTable (no Manhattan scoring).
- Plans the single-box path via Greedy Best-First Search (priority = h, where h is
  push_distance * 4 + distance_to_box), expanding fewer nodes with a different
  search trajectory than A*.
- Caches plans across turns and replans on blockage or corridor contention.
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


class Agent2(Agent):
    """GBFS planner with Value-over-Cost target selection and plan caching."""

    name = "Agent2 (GBFS Value)"
    INTERNAL_BUDGET_S = 0.55

    def __init__(self, player_id=2):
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

    def _gbfs_single_box(self, state, box_pos, goal_targets, deadline, steal_mode=False):
        """Plan a path to push box_pos to goal_targets via Greedy Best-First Search."""
        other_boxes = state.boxes - {box_pos}
        blocked = state.walls | other_boxes
        start = (state.agent_pos, box_pos)
        serial = itertools.count()

        def priority(a_pos, b_pos):
            if steal_mode and b_pos != box_pos:
                return 0
            p_dist = self._push_table.min_distance(b_pos, goal_targets)
            if p_dist == float("inf"):
                return float("inf")
            # Walk-step proximity using grid steps (no Manhattan scoring of targets).
            gap = abs(a_pos[0] - b_pos[0]) + abs(a_pos[1] - b_pos[1])
            return p_dist * 4 + gap

        h0 = priority(*start)
        if h0 == float("inf"):
            return None

        frontier = [(h0, next(serial), start, 0)]
        visited = {start}
        parent = {start: None}
        expansions = 0

        while frontier and expansions < 15000 and time.perf_counter() < deadline:
            _, _, node, depth = heapq.heappop(frontier)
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

            for action in ("East", "West", "South", "North"):
                dx, dy = MOVES[action]
                nxt_a = (a_pos[0] + dx, a_pos[1] + dy)
                if nxt_a in blocked:
                    continue
                if depth == 0 and nxt_a == state.other_agent_pos:
                    continue
                nxt_b = b_pos
                if nxt_a == b_pos:
                    nxt_b = (b_pos[0] + dx, b_pos[1] + dy)
                    if nxt_b in blocked or self._push_table.is_deadlocked(nxt_b):
                        continue
                    if depth == 0 and nxt_b == state.other_agent_pos:
                        continue

                nxt_node = (nxt_a, nxt_b)
                if nxt_node in visited:
                    continue
                p = priority(nxt_a, nxt_b)
                if p == float("inf"):
                    continue
                visited.add(nxt_node)
                parent[nxt_node] = (node, action)
                heapq.heappush(frontier, (p, next(serial), nxt_node, depth + 1))
        return None

    def _rank_by_value_over_cost(self, state):
        free_targets = frozenset(t for t in state.targets if t not in state.boxes)
        walk_dists = bfs_walk_distances(
            state.agent_pos, state.walls, state.boxes | {state.other_agent_pos}
        )
        opp_id = 3 - state.player_id
        ranked = []

        for box in sorted(state.boxes):
            owner = state.box_owners.get(box)
            adj_min = min(
                (
                    walk_dists.get((box[0] + dx, box[1] + dy), 9999)
                    for dx, dy in MOVES.values()
                ),
                default=9999,
            )
            if adj_min >= 9999:
                continue

            if box in state.targets:
                if owner == opp_id:
                    steal_val = 40.0 if free_targets else 150.0
                    value_ratio = steal_val / (adj_min + 2.0)
                    ranked.append((-value_ratio, box, free_targets or state.targets, True))
                continue

            if not free_targets:
                continue
            p_dist = self._push_table.min_distance(box, free_targets)
            if p_dist == float("inf"):
                continue
            value_ratio = 100.0 / (adj_min + p_dist + 1.0)
            ranked.append((-value_ratio, box, free_targets, False))

        ranked.sort(key=lambda item: (item[0] + (1000.0 if item[1] in self._cooldowns else 0.0), item[1]))
        return ranked

    def _unstick_action(self, state):
        for action in ("East", "West", "South", "North"):
            dx, dy = MOVES[action]
            nxt = (state.agent_pos[0] + dx, state.agent_pos[1] + dy)
            if nxt not in state.walls and nxt not in state.boxes and nxt != state.other_agent_pos:
                if nxt not in self._recent_positions:
                    return action
        for action in ("East", "West", "South", "North"):
            dx, dy = MOVES[action]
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

        for _, box, targets, steal_mode in self._rank_by_value_over_cost(state)[:8]:
            if time.perf_counter() >= deadline:
                break
            plan = self._gbfs_single_box(state, box, targets, deadline, steal_mode=steal_mode)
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

        action = self._unstick_action(state)
        self._last_pos = state.agent_pos
        self._last_action = action
        return action


def create_agent(player_id=2):
    """Factory entry point for the competitive match loader."""
    return Agent2(player_id=player_id)
