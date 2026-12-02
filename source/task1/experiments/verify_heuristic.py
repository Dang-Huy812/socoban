"""Empirical verification of PushHeuristic admissibility and consistency.

Phương pháp (Methodology):
1. Khám phá không gian trạng thái (State-space exploration):
   - Với map nhỏ (số trạng thái đạt được <= `exhaustive_threshold`): duyệt BFS vét cạn
     toàn bộ không gian trạng thái S và toàn bộ cạnh chuyển tiếp E từ trạng thái đầu.
     Khi đó, chi phí tối ưu thực h*(s) cho MỌI trạng thái s thuộc S được tính chính xác
     bằng tìm kiếm ngược (reverse BFS) xuất phát đồng thời từ tất cả trạng thái đích
     trong S (vì mỗi bước đi có chi phí đơn vị 1).
   - Với map lớn (vượt ngưỡng `exhaustive_threshold`): lấy mẫu có kiểm soát (deterministic
     seed) gồm các trạng thái từ BFS giới hạn quanh trạng thái đầu, đi ngẫu nhiên
     (random walk), và các trạng thái dọc theo lời giải A* (nếu tìm được trong ngân sách)
     cùng lân cận 1 bước của chúng. Với mỗi trạng thái mẫu s, tính h*(s) bằng UCS
     có giới hạn node/thời gian (`solve_with_limits`).
2. Tiêu chí kiểm chứng (Verification criteria):
   - Admissibility: với mọi trạng thái s biết được h*(s), kiểm tra h(s) <= h*(s).
     Tính tỉ lệ h(s) / h*(s) trên các trạng thái giải được có h*(s) > 0.
   - Consistency: với mọi cạnh chuyển tiếp (s, s') có chi phí bước = 1,
     kiểm tra h(s) <= 1 + h(s').

Giới hạn (Limitations):
- Lấy mẫu KHÔNG phải là chứng minh toán học (Sampling is not a proof): trên map lớn,
  việc không phát hiện vi phạm trong tập mẫu chỉ là bằng chứng thực nghiệm, không đảm
  bảo tuyệt đối cho toàn bộ không gian trạng thái chưa duyệt.
- Ngay cả kiểm chứng vét cạn trên một số map nhỏ cũng chỉ khẳng định tính đúng đắn trên
  các map cụ thể đó, không thay thế cho chứng minh tổng quát theo tính chất nới lỏng
  (relaxation) của PushHeuristic.
- Trên map lớn, UCS xuất phát từ một số trạng thái xa đích hoặc deadlock phức tạp có thể
  chạm ngưỡng `ucs_max_nodes` hoặc `ucs_time_limit`; các trạng thái đó được ghi nhận là
  `unknown` (không gộp thành unsolvable) và loại khỏi thống kê tỉ lệ h/h*.
"""

import argparse
import csv
import random
import statistics
import sys
from collections import defaultdict, deque
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sokoban.game_map import GameMap
from sokoban.heuristic import PushHeuristic
from sokoban.problem import get_successors
from sokoban.search import solve_with_limits

MAPS_DIR = PROJECT_ROOT / "maps"
DEFAULT_CSV = PROJECT_ROOT / "results" / "heuristic_verification.csv"


def default_single_agent_maps():
    """Return all single-agent Sokoban maps in maps/ (excluding competitive maps)."""
    return sorted(
        p for p in MAPS_DIR.glob("*.txt") if not p.name.startswith("competitive")
    )


def _explore_exhaustive_or_detect_large(game_map, exhaustive_threshold):
    """Run BFS up to exhaustive_threshold + 1 states.

    Returns (is_exhaustive, states_list, edges_list).
    """
    start = game_map.get_initial_state()
    queue = deque([start])
    visited = {start}
    states = [start]
    edges = []

    while queue:
        state = queue.popleft()
        for _, nxt in get_successors(state, game_map.walls):
            edges.append((state, nxt))
            if nxt not in visited:
                visited.add(nxt)
                states.append(nxt)
                if len(states) > exhaustive_threshold:
                    return False, states, edges
                queue.append(nxt)
    return True, states, edges


def _reverse_bfs_exact_costs(game_map, states, edges):
    """Compute exact h*(s) for every state in a closed reachable graph."""
    reverse_adj = defaultdict(list)
    for src, dst in edges:
        reverse_adj[dst].append(src)

    h_star = {}
    queue = deque()
    for state in states:
        if game_map.is_goal(state):
            h_star[state] = 0
            queue.append(state)

    while queue:
        curr = queue.popleft()
        next_cost = h_star[curr] + 1
        for prev in reverse_adj[curr]:
            if prev not in h_star:
                h_star[prev] = next_cost
                queue.append(prev)
    return h_star


def _sample_large_map(
    game_map,
    sample_limit=1200,
    seed=42,
    astar_time_limit=5.0,
):
    """Sample states and edges on a large map using BFS, solution path, and random walks."""
    rng = random.Random(seed)
    start = game_map.get_initial_state()
    sampled_set = {start}
    sampled_list = [start]

    # 1. Bounded BFS around the initial state (up to half of sample_limit).
    bfs_cap = max(1, sample_limit // 2)
    queue = deque([start])
    while queue and len(sampled_list) < bfs_cap:
        state = queue.popleft()
        for _, nxt in get_successors(state, game_map.walls):
            if nxt not in sampled_set:
                sampled_set.add(nxt)
                sampled_list.append(nxt)
                queue.append(nxt)
                if len(sampled_list) >= bfs_cap:
                    break

    # 2. Trace states along an A* solution path (if found within budget) so
    #    states near the goal are also represented in the sample.
    path_states = []
    outcome = solve_with_limits(
        game_map,
        algorithm="A*",
        deadlock_pruning=True,
        time_limit=astar_time_limit,
    )
    if outcome.status == "solved" and outcome.actions:
        curr = start
        for action in outcome.actions:
            for act, nxt in get_successors(curr, game_map.walls):
                if act == action:
                    path_states.append(nxt)
                    if nxt not in sampled_set and len(sampled_list) < sample_limit:
                        sampled_set.add(nxt)
                        sampled_list.append(nxt)
                    curr = nxt
                    break

    # 3. Random walks from already-sampled states until sample_limit is reached.
    attempts = 0
    max_attempts = sample_limit * 6
    while len(sampled_list) < sample_limit and attempts < max_attempts:
        attempts += 1
        curr = rng.choice(sampled_list)
        for _ in range(rng.randint(1, 12)):
            succs = get_successors(curr, game_map.walls)
            if not succs:
                break
            _, nxt = rng.choice(succs)
            if nxt not in sampled_set:
                sampled_set.add(nxt)
                sampled_list.append(nxt)
                if len(sampled_list) >= sample_limit:
                    break
            curr = nxt

    # Collect all outgoing edges from the sampled states.
    edges = []
    for state in sampled_list:
        for _, nxt in get_successors(state, game_map.walls):
            edges.append((state, nxt))
    return sampled_list, edges, path_states


def verify_map(
    map_path,
    exhaustive_threshold=5000,
    sample_limit=1200,
    admissibility_sample_limit=120,
    ucs_max_nodes=40000,
    ucs_time_limit=0.5,
    seed=42,
):
    """Verify admissibility and consistency of PushHeuristic on a single map."""
    map_path = Path(map_path)
    game_map = GameMap(map_path)
    heuristic = PushHeuristic(game_map)

    is_exhaustive, states, edges = _explore_exhaustive_or_detect_large(
        game_map, exhaustive_threshold=exhaustive_threshold
    )

    if is_exhaustive:
        mode = "exhaustive"
        h_star_map = _reverse_bfs_exact_costs(game_map, states, edges)
        admissibility_targets = states
        unknown_h_star = 0
    else:
        mode = "sampled"
        states, edges, path_states = _sample_large_map(
            game_map, sample_limit=sample_limit, seed=seed
        )
        rng = random.Random(seed)
        # Prioritize states from the A* solution tail (guaranteed solvable and
        # tractable for bounded UCS) alongside random states from the sample.
        selected = []
        selected_set = set()
        for s in reversed(path_states):
            if len(selected) >= max(1, admissibility_sample_limit // 2):
                break
            if s not in selected_set:
                selected.append(s)
                selected_set.add(s)
        remaining_pool = [s for s in states if s not in selected_set]
        need = max(0, admissibility_sample_limit - len(selected))
        if len(remaining_pool) > need:
            selected.extend(rng.sample(remaining_pool, need))
        else:
            selected.extend(remaining_pool)
        admissibility_targets = selected

        h_star_map = {}
        unknown_h_star = 0
        for state in admissibility_targets:
            if game_map.is_goal(state):
                h_star_map[state] = 0
                continue
            res = solve_with_limits(
                game_map,
                algorithm="UCS",
                start_state=state,
                max_nodes=ucs_max_nodes,
                time_limit=ucs_time_limit,
            )
            if res.status == "solved":
                h_star_map[state] = res.cost
            elif res.status == "unsolvable":
                # Proved unsolvable -> h*(s) = inf (omitted from finite map).
                continue
            else:
                unknown_h_star += 1

    # Check admissibility: h(s) <= h*(s).
    admissible_checked = 0
    solvable_checked = 0
    unsolvable_checked = 0
    admissible_violations = []
    ratios = []
    exact_matches = 0

    for state in admissibility_targets:
        if mode == "sampled" and state not in h_star_map:
            # Either proved unsolvable or unknown; distinguish only if needed.
            # In sampled mode, only states in h_star_map have known finite h*.
            continue
        h_val = heuristic(state)
        h_star = h_star_map.get(state, float("inf"))
        admissible_checked += 1
        if h_star == float("inf"):
            unsolvable_checked += 1
            # h(s) <= inf always holds.
            continue

        solvable_checked += 1
        if h_val > h_star:
            admissible_violations.append((state, h_val, h_star))
        if h_star > 0 and h_val < float("inf"):
            ratios.append(h_val / h_star)
            if h_val == h_star:
                exact_matches += 1

    # Check consistency on all collected edges: h(s) <= 1 + h(s').
    h_cache = {}
    consistency_violations = []
    for src, dst in edges:
        if src not in h_cache:
            h_cache[src] = heuristic(src)
        if dst not in h_cache:
            h_cache[dst] = heuristic(dst)
        h_src = h_cache[src]
        h_dst = h_cache[dst]
        if h_src > 1 + h_dst:
            consistency_violations.append((src, dst, h_src, h_dst))

    ratio_min = round(min(ratios), 4) if ratios else None
    ratio_mean = round(statistics.mean(ratios), 4) if ratios else None
    ratio_median = round(statistics.median(ratios), 4) if ratios else None
    ratio_max = round(max(ratios), 4) if ratios else None

    return {
        "map": map_path.name,
        "mode": mode,
        "states": len(states),
        "edges": len(edges),
        "admissible_checked": admissible_checked,
        "solvable_checked": solvable_checked,
        "unsolvable_checked": unsolvable_checked,
        "unknown_h_star": unknown_h_star,
        "admissible_violations": len(admissible_violations),
        "consistency_checked": len(edges),
        "consistency_violations": len(consistency_violations),
        "ratio_samples": len(ratios),
        "h_over_h_star_min": ratio_min,
        "h_over_h_star_mean": ratio_mean,
        "h_over_h_star_median": ratio_median,
        "h_over_h_star_max": ratio_max,
        "exact_h_matches": exact_matches,
    }


def verify_all_maps(
    map_paths=None,
    exhaustive_threshold=5000,
    sample_limit=1200,
    admissibility_sample_limit=120,
    ucs_max_nodes=40000,
    ucs_time_limit=0.5,
    seed=42,
    csv_path=DEFAULT_CSV,
):
    """Run heuristic verification across multiple maps and write a CSV report."""
    map_paths = list(map_paths) if map_paths is not None else default_single_agent_maps()
    rows = [
        verify_map(
            path,
            exhaustive_threshold=exhaustive_threshold,
            sample_limit=sample_limit,
            admissibility_sample_limit=admissibility_sample_limit,
            ucs_max_nodes=ucs_max_nodes,
            ucs_time_limit=ucs_time_limit,
            seed=seed,
        )
        for path in map_paths
    ]

    if csv_path is not None and rows:
        csv_path = Path(csv_path)
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    _print_report(rows)
    return rows


def _print_report(rows):
    header = (
        f"{'map':20s} {'mode':10s} {'states':>7s} {'edges':>8s} "
        f"{'adm_chk':>7s} {'adm_viol':>8s} {'con_chk':>8s} {'con_viol':>8s} "
        f"{'h/h* min':>8s} {'h/h* mean':>9s} {'h/h* max':>8s}"
    )
    print(header)
    print("-" * len(header))
    for r in rows:
        rmin = f"{r['h_over_h_star_min']:.4f}" if r["h_over_h_star_min"] is not None else "N/A"
        rmean = f"{r['h_over_h_star_mean']:.4f}" if r["h_over_h_star_mean"] is not None else "N/A"
        rmax = f"{r['h_over_h_star_max']:.4f}" if r["h_over_h_star_max"] is not None else "N/A"
        print(
            f"{r['map']:20s} {r['mode']:10s} {r['states']:7d} {r['edges']:8d} "
            f"{r['admissible_checked']:7d} {r['admissible_violations']:8d} "
            f"{r['consistency_checked']:8d} {r['consistency_violations']:8d} "
            f"{rmin:>8s} {rmean:>9s} {rmax:>8s}"
        )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Verify PushHeuristic admissibility and consistency across maps."
    )
    parser.add_argument(
        "--exhaustive-threshold",
        type=int,
        default=5000,
        help="Max reachable states for exhaustive reverse-BFS verification.",
    )
    parser.add_argument(
        "--sample-limit",
        type=int,
        default=1200,
        help="Number of states to sample on maps exceeding exhaustive threshold.",
    )
    parser.add_argument(
        "--admissibility-samples",
        type=int,
        default=120,
        help="Max sampled states to run bounded UCS on for h* on large maps.",
    )
    parser.add_argument(
        "--ucs-max-nodes",
        type=int,
        default=40000,
        help="Node budget per state for bounded UCS on large maps.",
    )
    parser.add_argument(
        "--ucs-time-limit",
        type=float,
        default=0.5,
        help="Time budget (seconds) per state for bounded UCS on large maps.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for deterministic sampling on large maps.",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=DEFAULT_CSV,
        help="Path to write verification CSV report.",
    )
    args = parser.parse_args(argv)

    verify_all_maps(
        exhaustive_threshold=args.exhaustive_threshold,
        sample_limit=args.sample_limit,
        admissibility_sample_limit=args.admissibility_samples,
        ucs_max_nodes=args.ucs_max_nodes,
        ucs_time_limit=args.ucs_time_limit,
        seed=args.seed,
        csv_path=args.csv,
    )


if __name__ == "__main__":
    main()
