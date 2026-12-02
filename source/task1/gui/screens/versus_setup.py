"""Versus Setup screen for configuring 2-agent competitive matches."""

from pathlib import Path

import pygame

from competitive.loader import AgentLoadError, discover_agent_files, load_agent_from_file
from competitive.rules import CompetitiveMap
from gui.screen_manager import Screen
from gui.theme import COLORS
from gui.widgets import Button


class VersusSetupScreen(Screen):
    """Lets users pick a competitive map, step limit n, and P1/P2 agent files."""

    def __init__(self, manager):
        super().__init__(manager)
        self.maps = []
        self.map_index = 0
        self.agent_files = []
        self.p1_index = 0
        self.p2_index = 0
        self.p1_custom = ""
        self.p2_custom = ""
        self.steps_text = "200"
        self.active_field = None  # None | "steps" | "p1" | "p2"
        self.error_message = ""

        self._scan_maps()
        self._scan_agents()
        self._map_buttons = []
        self._p1_buttons = []
        self._p2_buttons = []
        self._steps_rect = pygame.Rect(0, 0, 140, 36)
        self._p1_input_rect = pygame.Rect(0, 0, 260, 34)
        self._p2_input_rect = pygame.Rect(0, 0, 260, 34)

        self._start_btn = Button("Start Match", self._start_match, primary=True, enabled=bool(self.maps))
        self._back_btn = Button("Back", self.manager.pop)
        self._rebuild_buttons()

    def _scan_maps(self):
        maps_dir = self.manager.project_root / "maps"
        candidates = []
        search_dirs = [maps_dir]
        if (maps_dir / "competitive").exists():
            search_dirs.append(maps_dir / "competitive")
        for folder in search_dirs:
            if not folder.exists():
                continue
            for path in sorted(folder.glob("*.txt")):
                try:
                    cmap = CompetitiveMap(path)
                    candidates.append((path, cmap))
                except ValueError:
                    continue
        self.maps = candidates
        self.map_index = 0

    def _scan_agents(self):
        agents_dir = self.manager.project_root / "competitive" / "agents"
        self.agent_files = discover_agent_files(agents_dir)
        self.p1_index = 0
        self.p2_index = 1 if len(self.agent_files) > 1 else 0

    def _rebuild_buttons(self):
        self._map_buttons = [
            Button(
                path.name,
                lambda idx=i: self._select_map(idx),
                selected=(i == self.map_index),
            )
            for i, (path, _) in enumerate(self.maps)
        ]
        self._p1_buttons = [
            Button(
                path.name,
                lambda idx=i: self._select_agent(1, idx),
                selected=(not self.p1_custom and i == self.p1_index),
            )
            for i, path in enumerate(self.agent_files)
        ]
        self._p2_buttons = [
            Button(
                path.name,
                lambda idx=i: self._select_agent(2, idx),
                selected=(not self.p2_custom and i == self.p2_index),
            )
            for i, path in enumerate(self.agent_files)
        ]

    def _select_map(self, idx):
        self.map_index = idx
        self.error_message = ""
        for i, btn in enumerate(self._map_buttons):
            btn.selected = i == idx

    def _select_agent(self, player_id, idx):
        self.error_message = ""
        if player_id == 1:
            self.p1_index = idx
            self.p1_custom = ""
            for i, btn in enumerate(self._p1_buttons):
                btn.selected = i == idx
        else:
            self.p2_index = idx
            self.p2_custom = ""
            for i, btn in enumerate(self._p2_buttons):
                btn.selected = i == idx

    def _resolve_agent_path(self, player_id):
        custom = self.p1_custom.strip() if player_id == 1 else self.p2_custom.strip()
        if custom:
            p = Path(custom)
            if not p.is_absolute():
                p = self.manager.project_root / p
            return p
        idx = self.p1_index if player_id == 1 else self.p2_index
        if 0 <= idx < len(self.agent_files):
            return self.agent_files[idx]
        return None

    def _start_match(self):
        self.error_message = ""
        if not self.maps:
            self.error_message = "No valid competitive maps found in maps/."
            return
        try:
            n_steps = int(self.steps_text)
            if n_steps <= 0:
                raise ValueError
        except ValueError:
            self.error_message = "Steps (n) must be a positive integer (e.g. 200)."
            return

        p1_path = self._resolve_agent_path(1)
        p2_path = self._resolve_agent_path(2)
        if p1_path is None or p2_path is None:
            self.error_message = "Please select or enter agent files for both players."
            return

        try:
            load_agent_from_file(p1_path, player_id=1)
            load_agent_from_file(p2_path, player_id=2)
        except AgentLoadError as exc:
            self.error_message = str(exc)
            return

        from gui.screens.competitive import CompetitiveScreen

        map_path = self.maps[self.map_index][0]
        self.manager.push(
            CompetitiveScreen(
                self.manager,
                map_path=map_path,
                p1_path=p1_path,
                p2_path=p2_path,
                n_steps=n_steps,
            )
        )

    def handle_event(self, event):
        all_buttons = self._map_buttons + self._p1_buttons + self._p2_buttons + [self._start_btn, self._back_btn]
        if event.type == pygame.MOUSEMOTION:
            for btn in all_buttons:
                btn.handle_mouse_motion(event.pos)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._steps_rect.collidepoint(event.pos):
                self.active_field = "steps"
                return
            if self._p1_input_rect.collidepoint(event.pos):
                self.active_field = "p1"
                return
            if self._p2_input_rect.collidepoint(event.pos):
                self.active_field = "p2"
                return
            self.active_field = None
            for btn in all_buttons:
                if btn.handle_click(event.pos):
                    return
            return

        if event.type != pygame.KEYDOWN:
            return

        if event.key == pygame.K_ESCAPE:
            if self.active_field is not None:
                self.active_field = None
            else:
                self.manager.pop()
            return

        if self.active_field == "steps":
            if event.key == pygame.K_BACKSPACE:
                self.steps_text = self.steps_text[:-1]
            elif event.key == pygame.K_RETURN:
                self.active_field = None
            elif event.unicode.isdigit() and len(self.steps_text) < 5:
                self.steps_text += event.unicode
            return

        if self.active_field in ("p1", "p2"):
            attr = "p1_custom" if self.active_field == "p1" else "p2_custom"
            val = getattr(self, attr)
            if event.key == pygame.K_BACKSPACE:
                setattr(self, attr, val[:-1])
            elif event.key == pygame.K_RETURN:
                self.active_field = None
            elif event.unicode and event.unicode.isprintable():
                setattr(self, attr, val + event.unicode)
            self._rebuild_buttons()
            return

        if event.key == pygame.K_RETURN:
            self._start_match()

    def _draw_input_box(self, surface, rect, text, placeholder, active, font):
        bg = (255, 255, 255)
        border = COLORS["accent"] if active else COLORS["panel_border"]
        width = 2 if active else 1
        pygame.draw.rect(surface, bg, rect, border_radius=5)
        pygame.draw.rect(surface, border, rect, width=width, border_radius=5)
        shown = text if text else placeholder
        color = COLORS["text"] if text else COLORS["text_muted"]
        surf = font.render(shown[-32:], True, color)
        surface.blit(surf, (rect.x + 8, rect.y + (rect.height - surf.get_height()) // 2))

    def draw(self, surface, renderer):
        width, height = surface.get_size()
        surface.fill(COLORS["bg"])

        title_font = renderer.fonts.get(40)
        section_font = renderer.fonts.get(25)
        btn_font = renderer.fonts.get(22)
        small_font = renderer.fonts.get(20)

        surface.blit(title_font.render("Versus Setup (2 Agents)", True, COLORS["text"]), (32, 22))

        # Left column: Map selector + preview
        left_w = max(280, int(width * 0.36))
        left_rect = pygame.Rect(32, 76, left_w, height - 164)
        pygame.draw.rect(surface, COLORS["panel"], left_rect, border_radius=8)
        pygame.draw.rect(surface, COLORS["panel_border"], left_rect, width=1, border_radius=8)
        surface.blit(section_font.render("Competitive Map", True, COLORS["text"]), (left_rect.x + 14, left_rect.y + 12))

        list_bottom = left_rect.y + 50
        for i, btn in enumerate(self._map_buttons):
            btn.rect = pygame.Rect(left_rect.x + 14, left_rect.y + 48 + i * 42, left_rect.width - 28, 36)
            btn.draw(surface, btn_font)
            list_bottom = btn.rect.bottom + 12

        if self.maps:
            _, cmap = self.maps[self.map_index]
            preview_area = pygame.Rect(
                left_rect.x + 14,
                list_bottom,
                left_rect.width - 28,
                max(80, left_rect.bottom - list_bottom - 14),
            )
            renderer.draw_sokoban_board(
                surface,
                preview_area,
                walls=cmap.walls,
                targets=cmap.targets,
                boxes=cmap.initial_boxes,
                map_width=cmap.width,
                map_height=cmap.height,
                agent1=cmap.agent1_start,
                agent2=cmap.agent2_start,
                box_owners={b: None for b in cmap.initial_boxes},
            )

        # Right column: Steps n + P1 & P2 agents
        right_x = left_rect.right + 24
        right_w = width - right_x - 32
        right_rect = pygame.Rect(right_x, 76, right_w, height - 164)
        pygame.draw.rect(surface, COLORS["panel"], right_rect, border_radius=8)
        pygame.draw.rect(surface, COLORS["panel_border"], right_rect, width=1, border_radius=8)

        surface.blit(section_font.render("Steps (n):", True, COLORS["text"]), (right_x + 18, right_rect.y + 18))
        self._steps_rect = pygame.Rect(right_x + 120, right_rect.y + 14, 130, 34)
        self._draw_input_box(
            surface,
            self._steps_rect,
            self.steps_text,
            "200",
            self.active_field == "steps",
            btn_font,
        )

        # Player 1 & Player 2 columns inside right_rect
        col_w = (right_w - 52) // 2
        p1_x = right_x + 18
        p2_x = p1_x + col_w + 16
        col_y = right_rect.y + 68

        surface.blit(section_font.render("Player 1 (Blue)", True, COLORS["agent1"]), (p1_x, col_y))
        surface.blit(section_font.render("Player 2 (Orange)", True, COLORS["agent2"]), (p2_x, col_y))

        for i, btn in enumerate(self._p1_buttons):
            btn.rect = pygame.Rect(p1_x, col_y + 36 + i * 42, col_w, 36)
            btn.draw(surface, btn_font)
        for i, btn in enumerate(self._p2_buttons):
            btn.rect = pygame.Rect(p2_x, col_y + 36 + i * 42, col_w, 36)
            btn.draw(surface, btn_font)

        input_y = right_rect.bottom - 88
        surface.blit(small_font.render("Or custom .py path (P1):", True, COLORS["text_muted"]), (p1_x, input_y - 22))
        surface.blit(small_font.render("Or custom .py path (P2):", True, COLORS["text_muted"]), (p2_x, input_y - 22))
        self._p1_input_rect = pygame.Rect(p1_x, input_y, col_w, 34)
        self._p2_input_rect = pygame.Rect(p2_x, input_y, col_w, 34)
        self._draw_input_box(surface, self._p1_input_rect, self.p1_custom, "e.g. path/to/agent.py", self.active_field == "p1", small_font)
        self._draw_input_box(surface, self._p2_input_rect, self.p2_custom, "e.g. path/to/agent.py", self.active_field == "p2", small_font)

        if self.error_message:
            err_surf = small_font.render(self.error_message[:85], True, COLORS["danger"])
            surface.blit(err_surf, (right_x + 18, right_rect.bottom - 36))

        # Bottom action buttons
        self._start_btn.rect = pygame.Rect(width - 290, height - 68, 145, 44)
        self._back_btn.rect = pygame.Rect(width - 130, height - 68, 98, 44)
        self._start_btn.draw(surface, btn_font)
        self._back_btn.draw(surface, btn_font)

        hint = small_font.render(
            "Click fields to type | Enter: Start Match | Esc: Back",
            True,
            COLORS["text_muted"],
        )
        surface.blit(hint, (32, height - 54))
