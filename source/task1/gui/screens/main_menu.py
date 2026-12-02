"""Main Menu screen for Sokoban AI."""

import pygame

from gui.screen_manager import Screen
from gui.theme import COLORS
from gui.widgets import Button, ButtonGroup


class MainMenuScreen(Screen):
    """Entry screen with Play, Versus (2 agents), How to play, and Quit."""

    def __init__(self, manager):
        super().__init__(manager)
        self.buttons = ButtonGroup(
            [
                Button("Play", self._open_level_select, primary=True),
                Button("Versus (2 agents)", self._open_competitive),
                Button("How to play", self._open_how_to_play),
                Button("Quit", self.manager.quit),
            ]
        )

    def _open_level_select(self):
        from gui.screens.level_select import LevelSelectScreen

        self.manager.push(LevelSelectScreen(self.manager))

    def _open_competitive(self):
        from gui.screens.competitive import CompetitiveScreen

        map_path = self.manager.project_root / "maps" / "competitive_map.txt"
        self.manager.push(CompetitiveScreen(self.manager, map_path))

    def _open_how_to_play(self):
        from gui.screens.how_to_play import HowToPlayScreen

        self.manager.push(HowToPlayScreen(self.manager))

    def handle_event(self, event):
        if self.buttons.handle_event(event):
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.buttons.move_focus(-1)
            elif event.key == pygame.K_DOWN:
                self.buttons.move_focus(1)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.buttons.activate_focused()
            elif event.key == pygame.K_ESCAPE:
                self.manager.quit()

    def draw(self, surface, renderer):
        width, height = surface.get_size()
        surface.fill(COLORS["bg"])

        title_font = renderer.fonts.get(64)
        sub_font = renderer.fonts.get(26)
        btn_font = renderer.fonts.get(30)
        hint_font = renderer.fonts.get(22)

        title = title_font.render("SOKOBAN AI", True, COLORS["text"])
        subtitle = sub_font.render(
            "Single-Agent Search (UCS / A*) & 2-Agent Competitive",
            True,
            COLORS["text_muted"],
        )
        surface.blit(title, title.get_rect(center=(width // 2, height // 5)))
        surface.blit(subtitle, subtitle.get_rect(center=(width // 2, height // 5 + 48)))

        btn_w = min(320, width - 80)
        btn_h = 52
        gap = 16
        start_y = height // 2 - 70
        for i, btn in enumerate(self.buttons.buttons):
            btn.rect = pygame.Rect(
                (width - btn_w) // 2,
                start_y + i * (btn_h + gap),
                btn_w,
                btn_h,
            )

        self.buttons.draw(surface, btn_font)

        hint = hint_font.render(
            "Up/Down: Navigate | Enter: Select | Esc: Quit",
            True,
            COLORS["text_muted"],
        )
        surface.blit(hint, hint.get_rect(center=(width // 2, height - 32)))
