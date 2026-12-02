"""Competitive Agent 2 implementation."""

from competitive.agents.base import BaseCompetitiveAgent


class Agent2(BaseCompetitiveAgent):
    """Prioritizes farthest unplaced box with East-West-South-North order."""

    name = "Agent2 (Farthest)"

    def __init__(self, player_id=2):
        super().__init__(
            player_id=player_id,
            move_order=("East", "West", "South", "North"),
            focus_far_box=True,
        )


def create_agent(player_id=2):
    """Factory entry point for the competitive match loader."""
    return Agent2(player_id=player_id)
