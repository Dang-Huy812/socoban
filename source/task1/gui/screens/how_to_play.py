"""How to Play screen explaining controls and board symbols."""

import pygame

from gui.screen_manager import Screen
from gui.theme import COLORS
from gui.widgets import Button


class HowToPlayScreen(Screen):
    """Displays controls for AI playback, manual play, and competitive mode."""

    def __init__(self, manager):
        super().__init__(manager)
        self.back_btn = Button("Back to Menu", self.manager.pop, primary=True)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.back_btn.handle_mouse_motion(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.back_btn.handle_click(event.pos)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self.manager.pop()

    def draw(self, surface, renderer):
        width, height = surface.get_size()
        surface.fill(COLORS["bg"])

        title_font = renderer.fonts.get(44)
        section_font = renderer.fonts.get(28)
        body_font = renderer.fonts.get(23)
        btn_font = renderer.fonts.get(26)

        surface.blit(title_font.render("How to Play", True, COLORS["text"]), (40, 28))

        card = pygame.Rect(40, 86, width - 80, height - 180)
        pygame.draw.rect(surface, COLORS["panel"], card, border_radius=8)
        pygame.draw.rect(surface, COLORS["panel_border"], card, width=1, border_radius=8)

        sections = [
            (
                "Single-Agent AI Mode",
                [
                    "Select a map and choose UCS or A* (Push-Distance heuristic) in Level Select.",
                    "Space: Pause / Resume playback   |   Left / Right: Step backward / forward",
                    "Up / Down: Adjust playback speed   |   R: Restart   |   P or Esc: Pause Menu",
                ],
            ),
            (
                "Manual Play Mode",
                [
                    "Move the agent with Arrow Keys or WASD to push all boxes onto red targets.",
                    "Z: Undo last move   |   R: Reset level   |   M: Toggle AI / Manual mode",
                ],
            ),
            (
                "2-Agent Competitive Mode & Box Ownership Rules",
                [
                    "Both agents act simultaneously (1000 ms turn limit). Over-limit or invalid moves = Stay.",
                    "Box Ownership: Pushing a box claims ownership for that agent. Pushing an opponent's",
                    "box off a target transfers ownership to you. Score = owned boxes on targets.",
                    "Space: Pause/Resume  |  Left/Right: Step  |  Up/Down: Speed  |  R: Restart",
                ],
            ),
            (
                "Board Legend",
                [
                    "Brick tiles = Walls   |   Red dots = Targets   |   Brown crates = Boxes",
                    "Green crates = Boxes on targets   |   Blue/Orange circles = Agents",
                ],
            ),
        ]

        y = card.y + 20
        for heading, lines in sections:
            surface.blit(section_font.render(heading, True, COLORS["accent"]), (card.x + 24, y))
            y += 32
            for line in lines:
                surface.blit(body_font.render(line, True, COLORS["text"]), (card.x + 36, y))
                y += 26
            y += 14

        self.back_btn.rect = pygame.Rect((width - 200) // 2, height - 72, 200, 44)
        self.back_btn.draw(surface, btn_font)
