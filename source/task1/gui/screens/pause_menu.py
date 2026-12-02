"""Pause Menu overlay screen."""

import pygame

from gui.screen_manager import Screen
from gui.theme import COLORS
from gui.widgets import Button, ButtonGroup


class PauseMenuScreen(Screen):
    """Modal overlay with Resume, Restart, Change level, Main menu, and Quit."""

    is_overlay = True

    def __init__(self, manager, play_screen, allow_change_level=True):
        super().__init__(manager)
        self.play_screen = play_screen
        buttons = [
            Button("Resume", self._resume, primary=True),
            Button("Restart", self._restart),
        ]
        if allow_change_level:
            buttons.append(Button("Change level", self._change_level))
        buttons.extend(
            [
                Button("Main menu", self._main_menu),
                Button("Quit", self.manager.quit),
            ]
        )
        self.buttons = ButtonGroup(buttons)

    def _resume(self):
        self.manager.pop()

    def _restart(self):
        self.manager.pop()
        self.play_screen.restart()

    def _change_level(self):
        self.manager.pop()  # PauseMenu
        self.manager.pop()  # PlayScreen -> back to LevelSelectScreen

    def _main_menu(self):
        from gui.screens.main_menu import MainMenuScreen

        self.manager.reset_to(MainMenuScreen(self.manager))

    def handle_event(self, event):
        if self.buttons.handle_event(event):
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._resume()
            elif event.key == pygame.K_UP:
                self.buttons.move_focus(-1)
            elif event.key == pygame.K_DOWN:
                self.buttons.move_focus(1)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.buttons.activate_focused()

    def draw(self, surface, renderer):
        width, height = surface.get_size()
        renderer.draw_dim_overlay(surface)

        panel_w = min(360, width - 60)
        panel_h = 64 + len(self.buttons.buttons) * 54 + 24
        panel_rect = pygame.Rect(
            (width - panel_w) // 2,
            (height - panel_h) // 2,
            panel_w,
            panel_h,
        )
        pygame.draw.rect(surface, COLORS["bg"], panel_rect, border_radius=10)
        pygame.draw.rect(surface, COLORS["panel_border"], panel_rect, width=2, border_radius=10)

        title_font = renderer.fonts.get(36)
        btn_font = renderer.fonts.get(26)
        title = title_font.render("Paused", True, COLORS["text"])
        surface.blit(title, title.get_rect(center=(panel_rect.centerx, panel_rect.y + 34)))

        btn_w = panel_w - 48
        for i, btn in enumerate(self.buttons.buttons):
            btn.rect = pygame.Rect(
                panel_rect.x + 24,
                panel_rect.y + 68 + i * 54,
                btn_w,
                42,
            )
        self.buttons.draw(surface, btn_font)
