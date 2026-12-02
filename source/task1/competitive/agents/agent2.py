"""Competitive Agent 2 implementation."""

from competitive.agents.base import BaseCompetitiveAgent


class Agent2(BaseCompetitiveAgent):
    """Prioritizes farthest unplaced box with East-West-South-North order."""

    def __init__(self):
        super().__init__(
            move_order=("East", "West", "South", "North"),
            focus_far_box=True,
        )


_default_agent = Agent2()
position_history = _default_agent.position_history


def get_action(agent_pos, other_agent_pos, boxes, targets, walls, time_limit=0.90):
    """Module-level entry point compatible with competitive match runners."""
    return _default_agent.choose_action(
        agent_pos, other_agent_pos, boxes, targets, walls, time_limit=time_limit
    )
