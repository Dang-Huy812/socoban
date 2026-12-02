
MOVES = {
    "North": (0, -1), "East": (1, 0), "South": (0, 1),
    "West": (-1, 0), "Stay": (0, 0),
}


def resolve_turn(agent1, agent2, action1, action2, boxes, walls, box_owners):
    agents = [agent1, agent2]
    actions = [action1, action2]
    boxes = set(boxes)
    owners = dict(box_owners)
    candidates = []
    for i, action in enumerate(actions):
        dx, dy = MOVES.get(action, (0, 0))
        target = (agents[i][0] + dx, agents[i][1] + dy)
        if action == "Stay" or target in walls:
            candidates.append({"pos": agents[i], "box": None, "dest": None, "valid": action == "Stay"})
        elif target in boxes:
            dest = (target[0] + dx, target[1] + dy)
            valid = dest not in walls and dest not in boxes and dest not in agents
            candidates.append({"pos": target if valid else agents[i], "box": target if valid else None,
                               "dest": dest if valid else None, "valid": valid})
        else:
            candidates.append({"pos": target, "box": None, "dest": None, "valid": True})

    # Agents cannot occupy the same destination or exchange positions.
    if candidates[0]["pos"] == candidates[1]["pos"] or (
            candidates[0]["pos"] == agent2 and candidates[1]["pos"] == agent1):
        candidates = [dict(pos=agent1, box=None, dest=None, valid=False),
                      dict(pos=agent2, box=None, dest=None, valid=False)]

    # Both intents may try to push one box or occupy the same box destination.
    if candidates[0]["box"] is not None and candidates[0]["box"] == candidates[1]["box"]:
        for c, original in zip(candidates, agents):
            c.update(pos=original, box=None, dest=None, valid=False)
    elif (candidates[0]["dest"] is not None and
          candidates[0]["dest"] == candidates[1]["dest"]):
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
        candidates = [dict(pos=agent1, box=None, dest=None, valid=False),
                      dict(pos=agent2, box=None, dest=None, valid=False)]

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
    return tuple(sum(1 for box in boxes if box in targets and owners.get(box) == player)
                 for player in (1, 2))


def winner(scores):
    if scores[0] > scores[1]:
        return 1
    if scores[1] > scores[0]:
        return 2
    return 0
