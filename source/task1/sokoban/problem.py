"""Sokoban search problem definition and transition model."""

from sokoban.directions import MOVES
from sokoban.state import State


def get_successors(state, walls):
    """Return valid (action, next_state) pairs from the given state."""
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


class SokobanProblem:
    """Encapsulates initial state, goal test, and successor generation."""

    def __init__(self, game_map):
        self.game_map = game_map

    def get_initial_state(self):
        return self.game_map.get_initial_state()

    def is_goal(self, state):
        return self.game_map.is_goal(state)

    def get_successors(self, state):
        return get_successors(state, self.game_map.walls)
