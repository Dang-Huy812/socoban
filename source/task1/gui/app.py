"""Main pygame application shell for Sokoban AI."""

from pathlib import Path

import pygame

from gui.renderer import Renderer
from gui.screens.competitive import CompetitiveScreen
from gui.screens.single_player import SinglePlayerScreen
from gui.theme import FPS, WINDOW_HEIGHT, WINDOW_TITLE, WINDOW_WIDTH


class SokobanApp:
    """Coordinates pygame initialization, screen switching, and the main loop."""

    def __init__(self, project_root=None):
        self.project_root = (
            Path(project_root)
            if project_root
            else Path(__file__).resolve().parent.parent
        )
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption(WINDOW_TITLE)
        self.font = pygame.font.Font(None, 24)
        self.renderer = Renderer(self.screen, self.font)

        maps_dir = self.project_root / "maps"
        self.single_screen = SinglePlayerScreen(maps_dir / "example_map.txt")
        self.competitive_screen = CompetitiveScreen(maps_dir / "competitive_map.txt")
        self.active_mode = "SINGLE"
        self.current_screen = self.single_screen

    def switch_mode(self):
        if self.active_mode == "SINGLE":
            self.active_mode = "COMPETITIVE"
            self.competitive_screen.load()
            self.current_screen = self.competitive_screen
        else:
            self.active_mode = "SINGLE"
            self.single_screen.load()
            self.current_screen = self.single_screen

    def run(self):
        running = True
        clock = pygame.time.Clock()
        while running:
            elapsed_ms = clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                    self.switch_mode()
                else:
                    self.current_screen.handle_event(event)

            self.current_screen.update(elapsed_ms)
            self.current_screen.draw(self.renderer)
            pygame.display.flip()

        pygame.quit()
