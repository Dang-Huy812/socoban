import time
from collections import deque

position_history = []

def is_deadlock(box_pos, targets, walls):
    if box_pos in targets:
        return False
        
    x, y = box_pos
    up = (x, y - 1) in walls
    down = (x, y + 1) in walls
    left = (x - 1, y) in walls
    right = (x + 1, y) in walls
    
    if (up and left) or (up and right) or (down and left) or (down and right):
        return True

    return False

def manhattan(p1, p2):
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])

def get_action(agent_pos, other_agent_pos, boxes, targets, walls, time_limit=0.90):
    global position_history
    start_time = time.perf_counter()
    
    # Hướng di chuyển đảo thứ tự để Agent 2 tìm đường theo góc khác
    moves = {'East': (1, 0), 'West': (-1, 0), 'South': (0, 1), 'North': (0, -1)}

    # Bounded breadth-first search, with a different successor order from
    # Agent 1 so its tie-breaking explores another part of the board first.
    start_boxes = frozenset(boxes)
    start_score = sum(box in targets for box in start_boxes)
    start_key = (agent_pos, start_boxes)
    queue = deque([start_key])
    visited = {start_key}
    parent = {}
    found = None
    deadline = start_time + min(max(time_limit, 0.0), 0.90)
    expansions = 0
    while queue and expansions < 100000 and time.perf_counter() < deadline:
        pos, state_boxes = queue.popleft()
        expansions += 1
        for action, (dx, dy) in moves.items():
            nxt = (pos[0] + dx, pos[1] + dy)
            if nxt in walls or nxt == other_agent_pos:
                continue
            new_boxes = state_boxes
            if nxt in state_boxes:
                box_dest = (nxt[0] + dx, nxt[1] + dy)
                if box_dest in walls or box_dest in state_boxes or box_dest == other_agent_pos:
                    continue
                if is_deadlock(box_dest, targets, walls):
                    continue
                new_boxes = (state_boxes - {nxt}) | {box_dest}
            key = (nxt, new_boxes)
            if key in visited:
                continue
            visited.add(key)
            parent[key] = ((pos, state_boxes), action)
            if sum(box in targets for box in new_boxes) > start_score:
                found = key
                break
            queue.append(key)
        if found is not None:
            break
    if found is not None:
        node = found
        while parent[node][0] != start_key:
            node = parent[node][0]
        return parent[node][1]

    position_history.append(agent_pos)
    if len(position_history) > 10:
        position_history.pop(0)
    if len(position_history) >= 5:
        next_positions = []
        for _, (dx, dy) in moves.items():
            nxt = (agent_pos[0] + dx, agent_pos[1] + dy)
            if nxt in walls or nxt == other_agent_pos:
                continue
            if nxt in boxes:
                dest = (nxt[0] + dx, nxt[1] + dy)
                if dest in walls or dest in boxes or dest == other_agent_pos or is_deadlock(dest, targets, walls):
                    continue
            next_positions.append(nxt)
        if next_positions and all(pos in position_history[-5:] for pos in next_positions):
            return 'Stay'

    best_action = 'Stay'
    best_score = float('inf')

    unplaced_boxes = [b for b in boxes if b not in targets]
    target_boxes = unplaced_boxes if unplaced_boxes else list(boxes)

    for action, (dx, dy) in moves.items():
        if time.perf_counter() >= deadline:
            break

        nx, ny = agent_pos[0] + dx, agent_pos[1] + dy

        if (nx, ny) in walls or (nx, ny) == other_agent_pos:
            continue

        repeat_penalty = position_history.count((nx, ny)) * 400
        score = float('inf')

        if (nx, ny) in boxes:
            bx, by = nx, ny
            nbx, nby = bx + dx, by + dy

            if (nbx, nby) in walls or (nbx, nby) in boxes or (nbx, nby) == other_agent_pos:
                continue

            if is_deadlock((nbx, nby), targets, walls):
                continue

            best_target_score = float('inf')
            for tx, ty in targets:
                d_old = manhattan((bx, by), (tx, ty))
                d_new = manhattan((nbx, nby), (tx, ty))

                if (nbx, nby) in targets:
                    p_score = -10000
                elif d_new < d_old:
                    p_score = d_new * 20 - 500
                else:
                    p_score = d_new * 20 + 1000

                if p_score < best_target_score:
                    best_target_score = p_score

            score = best_target_score + repeat_penalty

        else:
            if target_boxes:
                # Agent 2 ưu tiên chọn chiếc hộp XA Agent 2 hơn để tránh giành hộp của Agent 1
                focus_box = max(target_boxes, key=lambda b: manhattan(agent_pos, b))
                best_t = min(targets, key=lambda t: manhattan(focus_box, t))
                
                bx, by = focus_box
                tx, ty = best_t
                p_dx = 1 if tx > bx else (-1 if tx < bx else 0)
                p_dy = 1 if ty > by else (-1 if ty < by else 0)
                ideal_pos = (bx - p_dx, by - p_dy)

                dist_ideal = manhattan((nx, ny), ideal_pos)
                dist_box = manhattan((nx, ny), focus_box)

                score = dist_ideal * 30 + dist_box * 10 + 100 + repeat_penalty
            else:
                score = 500 + repeat_penalty

        if score < best_score:
            best_score = score
            best_action = action

    return best_action
