"""Immutable Sokoban search state representation."""


class State:
    """Represents the agent position and box coordinates in a Sokoban state."""

    def __init__(self, agent_pos, boxes_pos):
        self.agent_pos = agent_pos
        self.boxes_pos = frozenset(boxes_pos)

    def __eq__(self, other):
        return (
            isinstance(other, State)
            and self.agent_pos == other.agent_pos
            and self.boxes_pos == other.boxes_pos
        )

    def __hash__(self):
        return hash((self.agent_pos, self.boxes_pos))

    def __lt__(self, other):
        return False
