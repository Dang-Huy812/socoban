"""Concurrent 2-agent match runner with frame history and 1000 ms turn timeout."""

import threading
import time
from dataclasses import dataclass

from competitive.agents.base import AgentObservation
from competitive.rules import resolve_turn, score_boxes, winner
from sokoban.directions import COMPETITIVE_MOVES, MOVES


@dataclass(frozen=True)
class MatchFrame:
    """Immutable snapshot of a single turn in a 2-agent competitive match."""

    step: int
    a1_pos: tuple
    a2_pos: tuple
    a1_dir: str
    a2_dir: str
    boxes: frozenset
    box_owners: dict
    a1_score: int
    a2_score: int
    act1: str
    act2: str
    t1_ms: float
    t2_ms: float
    a1_timeouts: int
    a2_timeouts: int


class CompetitiveMatch:
    """Runs a 2-agent match concurrently in a background thread and records frames."""

    def __init__(self, game_map, agent1, agent2, n_steps=200, time_limit=1.0):
        self.game_map = game_map
        self.agent1 = agent1
        self.agent2 = agent2
        self.n_steps = max(1, int(n_steps))
        self.time_limit = min(max(float(time_limit), 0.05), 1.0)

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._worker_thread = None
        self.frames = []
        self.simulation_done = False

        self.reset(self.n_steps)

    def reset(self, n_steps=None):
        self.stop()
        if n_steps is not None:
            self.n_steps = max(1, int(n_steps))
        self.agent1.reset()
        self.agent2.reset()
        self._stop_event = threading.Event()
        self.simulation_done = False

        initial_boxes = frozenset(self.game_map.initial_boxes)
        initial_owners = {box: None for box in initial_boxes}
        initial_frame = MatchFrame(
            step=0,
            a1_pos=self.game_map.agent1_start,
            a2_pos=self.game_map.agent2_start,
            a1_dir="South",
            a2_dir="South",
            boxes=initial_boxes,
            box_owners=initial_owners,
            a1_score=0,
            a2_score=0,
            act1="Stay",
            act2="Stay",
            t1_ms=0.0,
            t2_ms=0.0,
            a1_timeouts=0,
            a2_timeouts=0,
        )
        with self._lock:
            self.frames = [initial_frame]

    def start(self):
        """Start simulating all match turns in a background daemon thread."""
        if self._worker_thread is not None and self._worker_thread.is_alive():
            return
        self._stop_event.clear()
        self._worker_thread = threading.Thread(target=self._run_loop, daemon=True)
        self._worker_thread.start()

    def stop(self):
        """Signal the background simulation thread to stop."""
        self._stop_event.set()
        if self._worker_thread is not None and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=0.2)
        self._worker_thread = None

    def _run_loop(self):
        while not self._stop_event.is_set():
            with self._lock:
                current_step = self.frames[-1].step
            if current_step >= self.n_steps:
                break
            self.step()
        self.simulation_done = True

    def _run_agents_concurrently(self, frame):
        steps_remaining = self.n_steps - frame.step
        turn_start = time.perf_counter()
        deadline = turn_start + self.time_limit

        obs1 = AgentObservation(
            player_id=1,
            agent_pos=frame.a1_pos,
            other_agent_pos=frame.a2_pos,
            boxes=frame.boxes,
            targets=frozenset(self.game_map.targets),
            walls=frozenset(self.game_map.walls),
            box_owners=dict(frame.box_owners),
            steps_remaining=steps_remaining,
            deadline=deadline,
        )
        obs2 = AgentObservation(
            player_id=2,
            agent_pos=frame.a2_pos,
            other_agent_pos=frame.a1_pos,
            boxes=frame.boxes,
            targets=frozenset(self.game_map.targets),
            walls=frozenset(self.game_map.walls),
            box_owners=dict(frame.box_owners),
            steps_remaining=steps_remaining,
            deadline=deadline,
        )

        results = {
            1: {"action": None, "elapsed_ms": self.time_limit * 1000.0, "error": False},
            2: {"action": None, "elapsed_ms": self.time_limit * 1000.0, "error": False},
        }
        done_events = {1: threading.Event(), 2: threading.Event()}

        def invoke(pid, agent, obs):
            t0 = time.perf_counter()
            try:
                action = agent.act(obs)
                elapsed = (time.perf_counter() - t0) * 1000.0
                results[pid]["action"] = action
                results[pid]["elapsed_ms"] = elapsed
            except Exception:
                results[pid]["error"] = True
                results[pid]["elapsed_ms"] = (time.perf_counter() - t0) * 1000.0
            finally:
                done_events[pid].set()

        t1 = threading.Thread(target=invoke, args=(1, self.agent1, obs1), daemon=True)
        t2 = threading.Thread(target=invoke, args=(2, self.agent2, obs2), daemon=True)
        t1.start()
        t2.start()

        for pid in (1, 2):
            remaining = max(0.0, deadline - time.perf_counter())
            done_events[pid].wait(timeout=remaining)

        final = {}
        for pid in (1, 2):
            timed_out = not done_events[pid].is_set()
            raw_act = results[pid]["action"]
            valid_act = raw_act in COMPETITIVE_MOVES
            if timed_out or results[pid]["error"] or not valid_act:
                final[pid] = ("Stay", results[pid]["elapsed_ms"], True)
            else:
                final[pid] = (raw_act, results[pid]["elapsed_ms"], False)
        return final[1], final[2]

    def step(self):
        """Advance the match by one turn and append a MatchFrame."""
        with self._lock:
            prev = self.frames[-1]
        if prev.step >= self.n_steps:
            return False

        (act1, t1_ms, to1), (act2, t2_ms, to2) = self._run_agents_concurrently(prev)
        new_a1, new_a2, new_boxes, new_owners = resolve_turn(
            prev.a1_pos,
            prev.a2_pos,
            act1,
            act2,
            prev.boxes,
            self.game_map.walls,
            prev.box_owners,
        )
        s1, s2 = score_boxes(new_boxes, self.game_map.targets, new_owners)
        d1 = act1 if act1 in MOVES else prev.a1_dir
        d2 = act2 if act2 in MOVES else prev.a2_dir

        nxt = MatchFrame(
            step=prev.step + 1,
            a1_pos=new_a1,
            a2_pos=new_a2,
            a1_dir=d1,
            a2_dir=d2,
            boxes=frozenset(new_boxes),
            box_owners=new_owners,
            a1_score=s1,
            a2_score=s2,
            act1=act1,
            act2=act2,
            t1_ms=t1_ms,
            t2_ms=t2_ms,
            a1_timeouts=prev.a1_timeouts + (1 if to1 else 0),
            a2_timeouts=prev.a2_timeouts + (1 if to2 else 0),
        )
        with self._lock:
            self.frames.append(nxt)
            if nxt.step >= self.n_steps:
                self.simulation_done = True
        return True

    def frame_count(self):
        with self._lock:
            return len(self.frames)

    def get_frame(self, index):
        with self._lock:
            clamped = max(0, min(index, len(self.frames) - 1))
            return self.frames[clamped]

    @staticmethod
    def winner_for_frame(frame):
        return winner((frame.a1_score, frame.a2_score))


Match = CompetitiveMatch
