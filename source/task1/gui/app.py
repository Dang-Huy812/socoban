"""Main pygame application shell powered by ScreenManager."""

from pathlib import Path

import pygame

from gui.renderer import Renderer
from gui.screen_manager import ScreenManager
from gui.screens.main_menu import MainMenuScreen
from gui.theme import (
    FPS,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    WINDOW_HEIGHT,
    WINDOW_TITLE,
    WINDOW_WIDTH,
)


class SokobanApp:
    """Coordinates pygame initialization, resizable window, and ScreenManager loop."""

    def __init__(self, project_root=None):
        self.project_root = (
            Path(project_root)
            if project_root
            else Path(__file__).resolve().parent.parent
        )
        pygame.init()
        self.screen = pygame.display.set_mode(
            (WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE
        )
        pygame.display.set_caption(WINDOW_TITLE)
        self.renderer = Renderer()
        self.manager = ScreenManager(self.project_root)
        self.manager.push(MainMenuScreen(self.manager))

    def run(self):
        clock = pygame.time.Clock()
        while self.manager.running:
            elapsed_ms = clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.manager.quit()
                    break
                if event.type == pygame.VIDEORESIZE:
                    new_w = max(MIN_WINDOW_WIDTH, event.w)
                    new_h = max(MIN_WINDOW_HEIGHT, event.h)
                    self.screen = pygame.display.set_mode(
                        (new_w, new_h), pygame.RESIZABLE
                    )
                    continue
                self.manager.handle_event(event)

            if not self.manager.running:
                break
            self.manager.update(elapsed_ms)
            self.manager.draw(self.screen, self.renderer)
            pygame.display.flip()

        pygame.quit()
