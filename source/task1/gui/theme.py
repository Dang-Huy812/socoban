"""Visual theme constants and font cache for the Sokoban pygame GUI."""

import pygame

WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 700
MIN_WINDOW_WIDTH = 760
MIN_WINDOW_HEIGHT = 560
WINDOW_TITLE = "Sokoban AI - Midterm Project"
FPS = 60

SPEED_LEVELS_MS = [100, 150, 250, 400, 700, 1000]
DEFAULT_SPEED_INDEX = 2  # 250 ms/step

COLORS = {
    "bg": (246, 245, 240),
    "panel": (234, 232, 224),
    "panel_border": (90, 92, 98),
    "floor": (252, 252, 249),
    "grid_line": (236, 236, 230),
    "wall_base": (76, 80, 86),
    "wall_brick": (104, 108, 116),
    "wall_mortar": (50, 52, 58),
    "target": (215, 35, 55),
    "target_ring": (145, 20, 38),
    "box_normal": (188, 122, 62),
    "box_normal_border": (110, 66, 28),
    "box_on_target": (62, 168, 96),
    "box_on_target_border": (28, 102, 50),
    "box_agent1": (48, 156, 235),
    "box_agent2": (238, 128, 42),
    "agent1": (36, 118, 220),
    "agent1_border": (18, 64, 128),
    "agent2": (226, 84, 34),
    "agent2_border": (138, 44, 16),
    "text": (22, 24, 28),
    "text_muted": (86, 90, 98),
    "button": (255, 255, 255),
    "button_hover": (224, 236, 252),
    "button_selected": (200, 222, 252),
    "button_primary": (36, 118, 220),
    "button_primary_hover": (28, 98, 190),
    "button_border": (68, 72, 82),
    "button_disabled": (218, 218, 214),
    "accent": (36, 118, 220),
    "danger": (198, 42, 52),
    "success": (36, 142, 76),
    "overlay_rgba": (20, 22, 26, 165),
}


class FontCache:
    """Caches pygame Font objects by pixel size."""

    def __init__(self):
        self._fonts = {}

    def get(self, size):
        if size not in self._fonts:
            self._fonts[size] = pygame.font.Font(None, size)
        return self._fonts[size]
