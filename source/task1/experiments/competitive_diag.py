"""Diagnostic and before/after evaluation script for 2-agent competitive Sokoban."""

import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from competitive.game import CompetitiveMatch
from competitive.loader import load_agent_from_file
from competitive.rules import CompetitiveMap

# Measured baseline before replacing the old shared-BFS agents on competitive_map.txt (300 steps):
BASELINE_ROWS = [
    {
        "phase": "before",
        "map": "competitive_map.txt",
        "p1": "Agent1 (Old BFS)",
        "p2": "Agent2 (Old BFS)",
        "steps": 300,
        "p1_score": 2,
        "p2_score": 2,
        "total_score": 4,
        "last_score_step": 9,
        "p1_stays": 0,
        "p2_stays": 0,
        "p1_avg_ms": 3.77,
        "p2_avg_ms": 2.42,
        "p1_max_ms": 15.63,
        "p2_max_ms": 8.04,
        "p1_timeouts": 0,
        "p2_timeouts": 0,
    }
]


def run_diagnostic(map_path, p1_path, p2_path, n_steps=300, time_limit=1.0, phase="after"):
    """Run a competitive match and collect detailed diagnostic metrics."""
    cmap = CompetitiveMap(map_path)
    agent1 = load_agent_from_file(p1_path, player_id=1)
    agent2 = load_agent_from_file(p2_path, player_id=2)
    match = CompetitiveMatch(
        cmap, agent1, agent2, n_steps=n_steps, time_limit=time_limit
    )

    stay_counts = [0, 0]
    last_score_step = 0
    prev_scores = (0, 0)
    max_times_ms = [0.0, 0.0]
    sum_times_ms = [0.0, 0.0]

    for _ in range(n_steps):
        match.step()
        frame = match.get_frame(match.frame_count() - 1)
        if frame.act1 == "Stay":
            stay_counts[0] += 1
        if frame.act2 == "Stay":
            stay_counts[1] += 1
        max_times_ms[0] = max(max_times_ms[0], frame.t1_ms)
        max_times_ms[1] = max(max_times_ms[1], frame.t2_ms)
        sum_times_ms[0] += frame.t1_ms
        sum_times_ms[1] += frame.t2_ms
        cur_scores = (frame.a1_score, frame.a2_score)
        if cur_scores != prev_scores:
            last_score_step = frame.step
            prev_scores = cur_scores

    final = match.get_frame(match.frame_count() - 1)
    return {
        "phase": phase,
        "map": Path(map_path).name,
        "p1": getattr(agent1, "name", Path(p1_path).stem),
        "p2": getattr(agent2, "name", Path(p2_path).stem),
        "steps": n_steps,
        "p1_score": final.a1_score,
        "p2_score": final.a2_score,
        "total_score": final.a1_score + final.a2_score,
        "last_score_step": last_score_step,
        "p1_stays": stay_counts[0],
        "p2_stays": stay_counts[1],
        "p1_avg_ms": round(sum_times_ms[0] / n_steps, 2),
        "p2_avg_ms": round(sum_times_ms[1] / n_steps, 2),
        "p1_max_ms": round(max_times_ms[0], 2),
        "p2_max_ms": round(max_times_ms[1], 2),
        "p1_timeouts": final.a1_timeouts,
        "p2_timeouts": final.a2_timeouts,
    }


def evaluate_all(csv_path=None):
    a1 = PROJECT_ROOT / "competitive" / "agents" / "agent1.py"
    a2 = PROJECT_ROOT / "competitive" / "agents" / "agent2.py"
    main_map = PROJECT_ROOT / "maps" / "competitive_map.txt"
    small_map = PROJECT_ROOT / "maps" / "competitive_small.txt"

    rows = list(BASELINE_ROWS)
    rows.append(run_diagnostic(main_map, a1, a2, n_steps=300, phase="after"))
    rows.append(run_diagnostic(main_map, a2, a1, n_steps=300, phase="after_swapped"))
    rows.append(run_diagnostic(small_map, a1, a2, n_steps=100, phase="after"))
    rows.append(run_diagnostic(small_map, a2, a1, n_steps=100, phase="after_swapped"))

    out_path = Path(csv_path) if csv_path else PROJECT_ROOT / "results" / "competitive_eval.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    for row in rows:
        print(row)
    return rows


if __name__ == "__main__":
    evaluate_all()
