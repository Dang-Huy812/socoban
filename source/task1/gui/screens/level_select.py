"""Level Select screen with auto-scanned maps, mini preview, and algorithm choice."""

import pygame

from gui.screen_manager import Screen
from gui.theme import COLORS
from gui.widgets import Button
from sokoban.game_map import GameMap


class LevelSelectScreen(Screen):
    """Lets the user pick a single-agent map, preview it, and choose UCS, A*, or Manual."""

    def __init__(self, manager):
        super().__init__(manager)
        self.maps = []
        self.selected_index = 0
        self.algo = "A*"
        self._scan_maps()
        self._map_buttons = []
        self._action_buttons = []
        self._build_buttons()

    def _scan_maps(self):
        maps_dir = self.manager.project_root / "maps"
        loaded = []
        if maps_dir.exists():
            for path in sorted(maps_dir.glob("*.txt")):
                try:
                    game_map = GameMap(path)
                    loaded.append((path, game_map))
                except ValueError:
                    continue
        # Keep example_map.txt first if present for convenience.
        loaded.sort(key=lambda item: (item[0].name != "example_map.txt", item[0].name))
        self.maps = loaded
        self.selected_index = 0

    def _build_buttons(self):
        self._map_buttons = [
            Button(
                path.name,
                lambda idx=i: self._select_map(idx),
                selected=(i == self.selected_index),
            )
            for i, (path, _) in enumerate(self.maps)
        ]
        self._ucs_btn = Button(
            "UCS", lambda: self._set_algo("UCS"), selected=(self.algo == "UCS")
        )
        self._astar_btn = Button(
            "A* (Push)", lambda: self._set_algo("A*"), selected=(self.algo == "A*")
        )
        self._start_ai_btn = Button(
            "Start AI",
            lambda: self._launch(manual=False),
            enabled=bool(self.maps),
            primary=True,
        )
        self._manual_btn = Button(
            "Manual Play",
            lambda: self._launch(manual=True),
            enabled=bool(self.maps),
        )
        self._back_btn = Button("Back", self.manager.pop)
        self._action_buttons = [
            self._ucs_btn,
            self._astar_btn,
            self._start_ai_btn,
            self._manual_btn,
            self._back_btn,
        ]

    def _select_map(self, idx):
        if 0 <= idx < len(self.maps):
            self.selected_index = idx
            for i, btn in enumerate(self._map_buttons):
                btn.selected = i == idx

    def _set_algo(self, algo):
        self.algo = algo
        self._ucs_btn.selected = algo == "UCS"
        self._astar_btn.selected = algo == "A*"

    def _launch(self, manual=False):
        if not self.maps:
            return
        from gui.screens.single_player import SinglePlayerScreen

        map_paths = [path for path, _ in self.maps]
        self.manager.push(
            SinglePlayerScreen(
                self.manager,
                map_paths=map_paths,
                map_index=self.selected_index,
                algo=self.algo,
                manual_mode=manual,
            )
        )

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            for btn in self._map_buttons + self._action_buttons:
                btn.handle_mouse_motion(event.pos)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for btn in self._map_buttons + self._action_buttons:
                if btn.handle_click(event.pos):
                    return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.pop()
            elif event.key == pygame.K_UP and self.maps:
                self._select_map((self.selected_index - 1) % len(self.maps))
            elif event.key == pygame.K_DOWN and self.maps:
                self._select_map((self.selected_index + 1) % len(self.maps))
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
                self._set_algo("UCS" if self.algo == "A*" else "A*")
            elif event.key == pygame.K_1:
                self._set_algo("UCS")
            elif event.key == pygame.K_2:
                self._set_algo("A*")
            elif event.key == pygame.K_m:
                self._launch(manual=True)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._launch(manual=False)

    def draw(self, surface, renderer):
        width, height = surface.get_size()
        surface.fill(COLORS["bg"])

        title_font = renderer.fonts.get(40)
        section_font = renderer.fonts.get(26)
        btn_font = renderer.fonts.get(24)
        info_font = renderer.fonts.get(22)

        header = title_font.render("Level Select", True, COLORS["text"])
        surface.blit(header, (32, 24))

        # Left column: map list
        left_rect = pygame.Rect(32, 82, max(240, int(width * 0.32)), height - 150)
        pygame.draw.rect(surface, COLORS["panel"], left_rect, border_radius=8)
        pygame.draw.rect(surface, COLORS["panel_border"], left_rect, width=1, border_radius=8)
        surface.blit(section_font.render("Maps (maps/)", True, COLORS["text"]), (left_rect.x + 14, left_rect.y + 12))

        if self._map_buttons:
            for i, btn in enumerate(self._map_buttons):
                btn.rect = pygame.Rect(
                    left_rect.x + 14,
                    left_rect.y + 50 + i * 48,
                    left_rect.width - 28,
                    40,
                )
                if btn.rect.bottom <= left_rect.bottom - 10:
                    btn.draw(surface, btn_font)
        else:
            empty_msg = info_font.render("No single-agent maps found.", True, COLORS["danger"])
            surface.blit(empty_msg, (left_rect.x + 14, left_rect.y + 56))

        # Right column: preview + algorithm & start buttons
        right_x = left_rect.right + 24
        right_w = width - right_x - 32
        preview_panel = pygame.Rect(right_x, 82, right_w, height - 270)
        pygame.draw.rect(surface, COLORS["panel"], preview_panel, border_radius=8)
        pygame.draw.rect(surface, COLORS["panel_border"], preview_panel, width=1, border_radius=8)

        if self.maps:
            path, game_map = self.maps[self.selected_index]
            meta = info_font.render(
                f"{path.name}  |  Size: {game_map.width}x{game_map.height}  |  "
                f"Boxes: {len(game_map.initial_boxes)}  |  Targets: {len(game_map.targets)}",
                True,
                COLORS["text"],
            )
            surface.blit(meta, (preview_panel.x + 16, preview_panel.y + 12))
            board_area = pygame.Rect(
                preview_panel.x + 20,
                preview_panel.y + 44,
                preview_panel.width - 40,
                preview_panel.height - 60,
            )
            renderer.draw_sokoban_board(
                surface,
                board_area,
                walls=game_map.walls,
                targets=game_map.targets,
                boxes=game_map.initial_boxes,
                map_width=game_map.width,
                map_height=game_map.height,
                agent1=game_map.initial_agent,
            )

        # Controls below preview
        controls_y = preview_panel.bottom + 18
        surface.blit(section_font.render("Algorithm:", True, COLORS["text"]), (right_x, controls_y + 8))
        self._ucs_btn.rect = pygame.Rect(right_x + 110, controls_y, 110, 40)
        self._astar_btn.rect = pygame.Rect(right_x + 232, controls_y, 130, 40)

        action_y = controls_y + 58
        self._start_ai_btn.rect = pygame.Rect(right_x, action_y, 150, 46)
        self._manual_btn.rect = pygame.Rect(right_x + 166, action_y, 150, 46)
        self._back_btn.rect = pygame.Rect(right_x + 332, action_y, 110, 46)

        for btn in self._action_buttons:
            btn.draw(surface, btn_font)

        hint = info_font.render(
            "Up/Down: Map | Left/Right or 1/2: Algorithm | Enter: Start AI | M: Manual Play | Esc: Back",
            True,
            COLORS["text_muted"],
        )
        surface.blit(hint, hint.get_rect(center=(width // 2, height - 28)))
