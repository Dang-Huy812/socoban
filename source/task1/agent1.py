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
    
    # 1. Corner Deadlock (Bị kẹt ở góc bởi 2 bức tường vuông góc)
    if (up and left) or (up and right) or (down and left) or (down and right):
        return True

    return False

def manhattan(p1, p2):
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])

def get_action(agent_pos, other_agent_pos, boxes, targets, walls, time_limit=0.90):
    global position_history
    start_time = time.perf_counter()
    
    moves = {'North': (0, -1), 'South': (0, 1), 'East': (1, 0), 'West': (-1, 0)}

    # Bounded breadth-first search over the Sokoban state space. The goal is
    # to increase the number of boxes on targets; return its first action.
    start_boxes = frozenset(boxes)
    start_score = sum(box in targets for box in start_boxes)
    queue = deque([(agent_pos, start_boxes, None)])
    visited = {(agent_pos, start_boxes)}
    parent = {}
    found = None
    deadline = start_time + min(max(time_limit, 0.0), 0.90)
    expansions = 0
    while queue and expansions < 100000 and time.perf_counter() < deadline:
        pos, state_boxes, _ = queue.popleft()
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
            queue.append((nxt, new_boxes, None))
        if found is not None:
            break
    if found is not None:
        node = found
        while parent[node][0] != (agent_pos, start_boxes):
            node = parent[node][0]
        return parent[node][1]

    # Ghi nhớ 10 bước gần nhất để triệt tiêu hoàn toàn bẫy lặp tiến-lùi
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

        # Không đi vào tường hoặc đụng Agent đối thủ
        if (nx, ny) in walls or (nx, ny) == other_agent_pos:
            continue

        # Phạt rất nặng các bước đi trùng lặp gần đây
        repeat_penalty = position_history.count((nx, ny)) * 400
        score = float('inf')

        # TH1: HÀNH ĐỘNG ĐẨY HỘP
        if (nx, ny) in boxes:
            bx, by = nx, ny
            nbx, nby = bx + dx, by + dy # Vị trí mới của hộp

            # Không đẩy vào tường, hộp khác hoặc Agent đối thủ
            if (nbx, nby) in walls or (nbx, nby) in boxes or (nbx, nby) == other_agent_pos:
                continue

            # BỎ QUA TUYỆT ĐỐI nếu vị trí mới làm hộp bị Deadlock!
            if is_deadlock((nbx, nby), targets, walls):
                continue

            # Đánh giá hiệu quả nước đẩy
            best_target_score = float('inf')
            for tx, ty in targets:
                d_old = manhattan((bx, by), (tx, ty))
                d_new = manhattan((nbx, nby), (tx, ty))

                if (nbx, nby) in targets:
                    p_score = -10000 # Đẩy thẳng vào đích -> Thưởng tối đa!
                elif d_new < d_old:
                    p_score = d_new * 20 - 500 # Tiến về phía đích
                else:
                    p_score = d_new * 20 + 1000 # Phạt nặng nếu đẩy xa đích

                if p_score < best_target_score:
                    best_target_score = p_score

            score = best_target_score + repeat_penalty

        # TH2: HÀNH ĐỘNG DI CHUYỂN Ô TRỐNG (Tìm vị trí đứng đón đằng sau hộp)
        else:
            if target_boxes:
                # Agent 1 chọn hộp mục tiêu ở gần mình nhất
                focus_box = min(target_boxes, key=lambda b: manhattan(agent_pos, b))
                best_t = min(targets, key=lambda t: manhattan(focus_box, t))
                
                # Tính vị trí đứng lý tưởng đằng sau hộp hướng về ô đích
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
