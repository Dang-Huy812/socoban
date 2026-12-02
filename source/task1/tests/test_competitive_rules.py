"""Unit tests for competitive Sokoban rules, loader, and concurrent match runner."""

import time
from pathlib import Path

import pytest

from competitive.agents.base import Agent
from competitive.game import CompetitiveMatch
from competitive.loader import AgentLoadError, load_agent_from_file
from competitive.rules import CompetitiveMap, resolve_turn, score_boxes


def test_two_agents_push_two_boxes_to_same_destination():
    walls = set()
    boxes = {(2, 2), (4, 2)}
    owners = {(2, 2): None, (4, 2): None}
    a1, a2, new_boxes, new_owners = resolve_turn(
        (1, 2), (5, 2), "East", "West", boxes, walls, owners
    )
    assert a1 == (1, 2)
    assert a2 == (5, 2)
    assert new_boxes == boxes
    assert new_owners == owners


def test_push_box_into_opponent_standing_square_is_canceled():
    walls = set()
    boxes = {(2, 2)}
    owners = {(2, 2): None}
    a1, a2, new_boxes, _ = resolve_turn(
        (1, 2), (3, 2), "East", "Stay", boxes, walls, owners
    )
    assert a1 == (1, 2)
    assert a2 == (3, 2)
    assert new_boxes == {(2, 2)}


def test_agents_cannot_swap_positions():
    walls = set()
    boxes = set()
    owners = {}
    a1, a2, new_boxes, _ = resolve_turn(
        (2, 2), (3, 2), "East", "West", boxes, walls, owners
    )
    assert a1 == (2, 2)
    assert a2 == (3, 2)
    assert new_boxes == set()


def test_two_agents_push_same_box_is_canceled():
    walls = set()
    boxes = {(2, 2)}
    owners = {(2, 2): None}
    a1, a2, new_boxes, _ = resolve_turn(
        (1, 2), (2, 1), "East", "South", boxes, walls, owners
    )
    assert a1 == (1, 2)
    assert a2 == (2, 1)
    assert new_boxes == {(2, 2)}


def test_push_opponent_box_off_target_and_reclaim_ownership():
    walls = set()
    targets = {(3, 2)}
    boxes = {(3, 2)}
    owners = {(3, 2): 2}
    assert score_boxes(boxes, targets, owners) == (0, 1)

    # Agent 1 pushes Agent 2's box off target (3, 2) -> (4, 2)
    a1, a2, boxes, owners = resolve_turn(
        (2, 2), (1, 1), "East", "Stay", boxes, walls, owners
    )
    assert a1 == (3, 2)
    assert boxes == {(4, 2)}
    assert owners[(4, 2)] == 1
    assert score_boxes(boxes, targets, owners) == (0, 0)

    # Agent 1 moves around to (5, 2) and pushes the box back onto target (3, 2)
    a1, a2, boxes, owners = resolve_turn(
        (5, 2), (1, 1), "West", "Stay", boxes, walls, owners
    )
    assert a1 == (4, 2)
    assert boxes == {(3, 2)}
    assert owners[(3, 2)] == 1
    assert score_boxes(boxes, targets, owners) == (1, 0)


def test_agent_loader_valid_and_invalid(tmp_path):
    agents_dir = Path(__file__).resolve().parent.parent / "competitive" / "agents"
    a1 = load_agent_from_file(agents_dir / "agent1.py", player_id=1)
    a2 = load_agent_from_file(agents_dir / "agent2.py", player_id=2)
    tmpl = load_agent_from_file(agents_dir / "agent_template.py", player_id=1)
    assert a1.player_id == 1 and a2.player_id == 2 and tmpl.player_id == 1

    with pytest.raises(AgentLoadError):
        load_agent_from_file(tmp_path / "missing.py", player_id=1)

    bad_syntax = tmp_path / "bad_syntax.py"
    bad_syntax.write_text("def broken(:\n", encoding="utf-8")
    with pytest.raises(AgentLoadError):
        load_agent_from_file(bad_syntax, player_id=1)

    no_agent = tmp_path / "no_agent.py"
    no_agent.write_text("X = 42\n", encoding="utf-8")
    with pytest.raises(AgentLoadError):
        load_agent_from_file(no_agent, player_id=1)


class _SlowAgent(Agent):
    def act(self, state):
        time.sleep(1.5)
        return "East"


class _FastMoveAgent(Agent):
    def act(self, state):
        return "West"


def test_concurrent_match_handles_1500ms_slow_agent_without_hanging():
    map_path = Path(__file__).resolve().parent.parent / "maps" / "competitive_map.txt"
    cmap = CompetitiveMap(map_path)
    match = CompetitiveMatch(
        cmap, _SlowAgent(1), _FastMoveAgent(2), n_steps=2, time_limit=1.0
    )
    t0 = time.perf_counter()
    match.step()
    elapsed = time.perf_counter() - t0
    frame = match.get_frame(1)
    assert elapsed < 1.25
    assert frame.act1 == "Stay"
    assert frame.a1_timeouts == 1
    assert frame.a2_timeouts == 0
    assert frame.act2 == "West"
    assert frame.a2_pos != cmap.agent2_start


def test_diagnosed_contention_breaks_ping_pong_and_scores():
    map_path = Path(__file__).resolve().parent.parent / "maps" / "competitive_map.txt"
    cmap = CompetitiveMap(map_path)
    a1_path = Path(__file__).resolve().parent.parent / "competitive" / "agents" / "agent1.py"
    a2_path = Path(__file__).resolve().parent.parent / "competitive" / "agents" / "agent2.py"

    a1 = load_agent_from_file(a1_path, player_id=1)
    a2 = load_agent_from_file(a2_path, player_id=2)
    match = CompetitiveMatch(cmap, a1, a2, n_steps=120, time_limit=1.0)
    for _ in range(120):
        match.step()
    final = match.get_frame(120)
    assert final.a1_timeouts == 0
    assert final.a2_timeouts == 0
    assert (final.a1_score + final.a2_score) >= 5

