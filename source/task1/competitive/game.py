"""Competitive 2-agent match controller."""

import time

from competitive.rules import resolve_turn, score_boxes, winner


class CompetitiveMatch:
    """Manages state, turn stepping, and scoring for a 2-agent Sokoban match."""

    def __init__(self, game_map, agent1, agent2, n_steps=100, time_limit=0.90):
        self.game_map = game_map
        self.agent1 = agent1
        self.agent2 = agent2
        self.n_steps = max(1, int(n_steps))
        self.time_limit = min(max(time_limit, 0.0), 0.95)
        self.reset(self.n_steps)

    def reset(self, n_steps=None):
        if n_steps is not None:
            self.n_steps = max(1, int(n_steps))
        self.agent1.reset()
        self.agent2.reset()
        self.a1_pos = self.game_map.agent1_start
        self.a2_pos = self.game_map.agent2_start
        self.boxes = set(self.game_map.initial_boxes)
        self.box_owners = {box: None for box in self.boxes}
        self.current_step = 0
        self.a1_score = 0
        self.a2_score = 0
        self.last_times_ms = (0.0, 0.0)

    def is_finished(self):
        return self.current_step >= self.n_steps

    def step(self):
        if self.is_finished():
            return False

        t0 = time.perf_counter()
        act1 = self.agent1.choose_action(
            self.a1_pos,
            self.a2_pos,
            self.boxes,
            self.game_map.targets,
            self.game_map.walls,
            time_limit=self.time_limit,
        )
        t1 = time.perf_counter()
        act2 = self.agent2.choose_action(
            self.a2_pos,
            self.a1_pos,
            self.boxes,
            self.game_map.targets,
            self.game_map.walls,
            time_limit=self.time_limit,
        )
        t2 = time.perf_counter()
        self.last_times_ms = ((t1 - t0) * 1000.0, (t2 - t1) * 1000.0)

        self.a1_pos, self.a2_pos, self.boxes, self.box_owners = resolve_turn(
            self.a1_pos,
            self.a2_pos,
            act1,
            act2,
            self.boxes,
            self.game_map.walls,
            self.box_owners,
        )
        self.a1_score, self.a2_score = score_boxes(
            self.boxes, self.game_map.targets, self.box_owners
        )
        self.current_step += 1
        return True

    def winner(self):
        return winner((self.a1_score, self.a2_score))
