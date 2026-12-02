"""Competitive 2-agent Sokoban GUI screen."""

import pygame

from competitive.agents.agent1 import Agent1
from competitive.agents.agent2 import Agent2
from competitive.game import CompetitiveMatch
from competitive.rules import CompetitiveMap


class CompetitiveScreen:
    """Handles 2-agent competitive match stepping and step-limit input."""

    def __init__(self, map_path):
        self.map_path = map_path
        self.steps_input = "100"
        self.steps_input_editing = False
        self.match = None
        self.load()

    def load(self):
        self.steps_input_editing = False
        game_map = CompetitiveMap(self.map_path)
        n_steps = max(1, int(self.steps_input or "100"))
        self.match = CompetitiveMatch(
            game_map=game_map,
            agent1=Agent1(),
            agent2=Agent2(),
            n_steps=n_steps,
        )

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_RIGHT:
            self.match.step()
        elif event.key == pygame.K_r:
            self.load()
        elif event.key == pygame.K_RETURN:
            if self.steps_input:
                self.match.reset(n_steps=int(self.steps_input))
            self.steps_input_editing = False
        elif event.unicode.isdigit() and self.match.current_step == 0:
            if not self.steps_input_editing:
                self.steps_input = ""
            self.steps_input = (self.steps_input + event.unicode)[-5:]
            self.steps_input_editing = True

    def update(self, elapsed_ms):
        pass

    def draw(self, renderer):
        renderer.draw_competitive(self.match, self.steps_input)
