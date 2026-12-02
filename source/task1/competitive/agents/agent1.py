"""Competitive Agent 1 implementation."""

from competitive.agents.base import BaseCompetitiveAgent


class Agent1(BaseCompetitiveAgent):
    """Prioritizes nearest unplaced box with North-South-East-West order."""

    name = "Agent1 (Nearest)"

    def __init__(self, player_id=1):
        super().__init__(
            player_id=player_id,
            move_order=("North", "South", "East", "West"),
            focus_far_box=False,
        )


def create_agent(player_id=1):
    """Factory entry point for the competitive match loader."""
    return Agent1(player_id=player_id)
