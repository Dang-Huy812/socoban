"""Single-agent Sokoban GUI screen."""

import threading

import pygame

from gui.theme import AUTOPLAY_INTERVAL_MS
from sokoban.game_map import GameMap
from sokoban.problem import get_successors
from sokoban.search import a_star_search, ucs_search


class SinglePlayerScreen:
    """Handles single-agent search execution, playback, and user controls."""

    def __init__(self, map_path):
        self.map_path = map_path
        self.algo = "A*"
        self.search_generation = 0
        self.search_result = None
        self.search_status = ""
        self.actions = None
        self.state_history = []
        self.action_index = 0
        self.paused = False
        self.autoplay_elapsed = 0
        self.game_map = None
        self.load()

    def load(self):
        self.game_map = GameMap(self.map_path)
        initial_state = self.game_map.get_initial_state()
        self.search_generation += 1
        generation = self.search_generation
        selected_map = self.game_map
        selected_algo = self.algo

        self.actions = None
        self.state_history = [initial_state]
        self.action_index = 0
        self.paused = False
        self.autoplay_elapsed = 0
        self.search_status = "Solving..."
        self.search_result = None

        def solve():
            search = a_star_search if selected_algo == "A*" else ucs_search
            actions, cost, *_ = search(selected_map)
            history = [selected_map.get_initial_state()]
            state = history[0]
            for action in actions or []:
                state = next(
                    nxt
                    for name, nxt in get_successors(state, selected_map.walls)
                    if name == action
                )
                history.append(state)
            if self.search_generation == generation:
                self.search_result = (generation, actions, cost, history)

        threading.Thread(target=solve, daemon=True).start()

    def _collect_search_result(self):
        result = self.search_result
        if result is None or result[0] != self.search_generation:
            return
        _, actions, cost, history = result
        self.actions = actions or []
        self.state_history = history
        self.search_status = (
            f"Solved (cost {cost})" if actions is not None else "No solution found"
        )
        self.search_result = None

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_SPACE:
            self.paused = not self.paused
        elif event.key == pygame.K_RIGHT:
            if self.actions is not None and self.action_index < len(self.actions):
                self.action_index += 1
        elif event.key == pygame.K_LEFT:
            if self.action_index > 0:
                self.action_index -= 1
        elif event.key == pygame.K_1:
            self.algo = "UCS"
            self.load()
        elif event.key == pygame.K_2:
            self.algo = "A*"
            self.load()

    def update(self, elapsed_ms):
        self._collect_search_result()
        if not self.paused and self.actions is not None:
            self.autoplay_elapsed += elapsed_ms
            if (
                self.autoplay_elapsed >= AUTOPLAY_INTERVAL_MS
                and self.action_index < len(self.actions)
            ):
                self.action_index += 1
                self.autoplay_elapsed = 0

    def draw(self, renderer):
        state = self.state_history[self.action_index]
        total = None if self.actions is None else len(self.actions)
        completed = bool(self.actions and self.action_index == len(self.actions))
        renderer.draw_single_player(
            game_map=self.game_map,
            state=state,
            algo=self.algo,
            action_index=self.action_index,
            total_actions=total,
            search_status=self.search_status,
            paused=self.paused,
            completed=completed,
        )
