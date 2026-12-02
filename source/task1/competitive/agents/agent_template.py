"""Template for writing a custom 2-agent competitive Sokoban agent.

Copy this file (for example, `my_team_agent.py`) into `competitive/agents/`
or select it by file path in the Versus Setup screen.
"""

from competitive.agents.base import Agent, AgentObservation, manhattan
from sokoban.directions import MOVES


class CustomAgent(Agent):
    """Example custom agent that moves toward the nearest unplaced box."""

    name = "CustomTemplate"

    def __init__(self, player_id=1):
        super().__init__(player_id=player_id)

    def reset(self):
        # Reset any per-match state here.
        pass

    def act(self, state: AgentObservation) -> str:
        # Available fields on `state`:
        #   state.player_id, state.agent_pos, state.other_agent_pos,
        #   state.boxes, state.targets, state.walls, state.box_owners,
        #   state.steps_remaining, state.deadline
        unplaced = [b for b in state.boxes if b not in state.targets]
        if not unplaced:
            return "Stay"

        goal_box = min(unplaced, key=lambda b: manhattan(state.agent_pos, b))
        best_action = "Stay"
        best_dist = manhattan(state.agent_pos, goal_box)

        for action, (dx, dy) in MOVES.items():
            nxt = (state.agent_pos[0] + dx, state.agent_pos[1] + dy)
            if nxt in state.walls or nxt == state.other_agent_pos:
                continue
            if nxt in state.boxes:
                push_dest = (nxt[0] + dx, nxt[1] + dy)
                if (
                    push_dest in state.walls
                    or push_dest in state.boxes
                    or push_dest == state.other_agent_pos
                ):
                    continue
                return action
            dist = manhattan(nxt, goal_box)
            if dist < best_dist:
                best_dist = dist
                best_action = action

        return best_action


def create_agent(player_id=1):
    """Return an instance of your agent for the given player_id (1 or 2)."""
    return CustomAgent(player_id=player_id)
