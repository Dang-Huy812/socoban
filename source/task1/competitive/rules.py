"""Competitive 2-agent Sokoban map loader and turn resolution rules."""

from sokoban.directions import COMPETITIVE_MOVES


class CompetitiveMap:
    """Parses and validates a 2-agent competitive Sokoban map."""

    ALLOWED_CHARS = frozenset({"%", "1", "2", "B", "D", "C", " "})

    def __init__(self, filepath):
        self.walls = set()
        self.targets = set()
        self.initial_boxes = set()
        self.agent1_start = None
        self.agent2_start = None
        self.width = 0
        self.height = 0
        self.load_map(filepath)

    def load_map(self, filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            lines = [line.rstrip("\r\n") for line in f.readlines()]

        self.height = len(lines)
        for y, line in enumerate(lines):
            self.width = max(self.width, len(line))
            for x, char in enumerate(line):
                if char not in self.ALLOWED_CHARS:
                    raise ValueError(
                        f"Invalid map character {char!r} at line {y + 1}, column {x + 1} in {filepath}"
                    )
                if char == "%":
                    self.walls.add((x, y))
                elif char == "1":
                    if self.agent1_start is not None:
                        raise ValueError(
                            f"Duplicate agent '1' at line {y + 1}, column {x + 1} in {filepath}"
                        )
                    self.agent1_start = (x, y)
                elif char == "2":
                    if self.agent2_start is not None:
                        raise ValueError(
                            f"Duplicate agent '2' at line {y + 1}, column {x + 1} in {filepath}"
                        )
                    self.agent2_start = (x, y)
                elif char == "B":
                    self.initial_boxes.add((x, y))
                elif char == "D":
                    self.targets.add((x, y))
                elif char == "C":
                    self.initial_boxes.add((x, y))
                    self.targets.add((x, y))

        if self.agent1_start is None or self.agent2_start is None:
            raise ValueError(f"Competitive map {filepath} must define both '1' and '2'")


def resolve_turn(agent1, agent2, action1, action2, boxes, walls, box_owners):
    """Resolve simultaneous actions from both agents and return updated state."""
    agents = [agent1, agent2]
    actions = [action1, action2]
    boxes = set(boxes)
    owners = dict(box_owners)
    candidates = []
    for i, action in enumerate(actions):
        dx, dy = COMPETITIVE_MOVES.get(action, (0, 0))
        target = (agents[i][0] + dx, agents[i][1] + dy)
        if action == "Stay" or target in walls:
            candidates.append(
                {"pos": agents[i], "box": None, "dest": None, "valid": action == "Stay"}
            )
        elif target in boxes:
            dest = (target[0] + dx, target[1] + dy)
            valid = dest not in walls and dest not in boxes and dest not in agents
            candidates.append(
                {
                    "pos": target if valid else agents[i],
                    "box": target if valid else None,
                    "dest": dest if valid else None,
                    "valid": valid,
                }
            )
        else:
            candidates.append({"pos": target, "box": None, "dest": None, "valid": True})

    # Agents cannot occupy the same destination or exchange positions.
    if candidates[0]["pos"] == candidates[1]["pos"] or (
        candidates[0]["pos"] == agent2 and candidates[1]["pos"] == agent1
    ):
        candidates = [
            dict(pos=agent1, box=None, dest=None, valid=False),
            dict(pos=agent2, box=None, dest=None, valid=False),
        ]

    # Both intents may try to push one box or occupy the same box destination.
    if candidates[0]["box"] is not None and candidates[0]["box"] == candidates[1]["box"]:
        for c, original in zip(candidates, agents):
            c.update(pos=original, box=None, dest=None, valid=False)
    elif (
        candidates[0]["dest"] is not None
        and candidates[0]["dest"] == candidates[1]["dest"]
    ):
        for c, original in zip(candidates, agents):
            if c["dest"] is not None:
                c.update(pos=original, box=None, dest=None, valid=False)

    # A pushed box may not end underneath the other agent's final position.
    for i, c in enumerate(candidates):
        other = candidates[1 - i]
        if c["dest"] is not None and c["dest"] == other["pos"]:
            c.update(pos=agents[i], box=None, dest=None, valid=False)

    # If one agent's move now enters a canceled/stationary agent, cancel it too.
    if candidates[0]["pos"] == candidates[1]["pos"]:
        candidates = [
            dict(pos=agent1, box=None, dest=None, valid=False),
            dict(pos=agent2, box=None, dest=None, valid=False),
        ]

    new_boxes = set(boxes)
    new_owners = dict(owners)
    for i, c in enumerate(candidates):
        if c["box"] is not None:
            new_boxes.remove(c["box"])
            new_boxes.add(c["dest"])
            new_owners.pop(c["box"], None)
            new_owners[c["dest"]] = i + 1
    return candidates[0]["pos"], candidates[1]["pos"], new_boxes, new_owners


def score_boxes(boxes, targets, owners):
    """Count boxes on targets owned by player 1 and player 2."""
    return tuple(
        sum(1 for box in boxes if box in targets and owners.get(box) == player)
        for player in (1, 2)
    )


def winner(scores):
    """Return 1 if player 1 leads, 2 if player 2 leads, or 0 for a draw."""
    if scores[0] > scores[1]:
        return 1
    if scores[1] > scores[0]:
        return 2
    return 0
