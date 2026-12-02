"""Competitive Agent 1 implementation."""

from competitive.agents.base import BaseCompetitiveAgent


class Agent1(BaseCompetitiveAgent):
    """Prioritizes nearest unplaced box with North-South-East-West order."""

    def __init__(self):
        super().__init__(
            move_order=("North", "South", "East", "West"),
            focus_far_box=False,
        )


_default_agent = Agent1()
position_history = _default_agent.position_history


def get_action(agent_pos, other_agent_pos, boxes, targets, walls, time_limit=0.90):
    """Module-level entry point compatible with competitive match runners."""
    return _default_agent.choose_action(
        agent_pos, other_agent_pos, boxes, targets, walls, time_limit=time_limit
    )
