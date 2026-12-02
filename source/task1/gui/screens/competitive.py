"""Competitive 2-agent Sokoban GUI screen."""

import pygame

from competitive.agents.agent1 import Agent1
from competitive.agents.agent2 import Agent2
from competitive.game import CompetitiveMatch
from competitive.rules import CompetitiveMap
from gui.screen_manager import Screen
from gui.theme import COLORS
from gui.widgets import Button


class CompetitiveScreen(Screen):
    """Handles 2-agent competitive match stepping, step-limit input, and pause menu."""

    def __init__(self, manager, map_path):
        super().__init__(manager)
        self.map_path = map_path
        self.steps_input = "100"
        self.steps_input_editing = False
        self.match = None
        self._buttons = [
            Button("Next Turn", self._step, primary=True),
            Button("Reset (R)", self.restart),
            Button("Pause Menu", self._open_pause_menu),
        ]
        self.restart()

    def restart(self):
        self.steps_input_editing = False
        game_map = CompetitiveMap(self.map_path)
        n_steps = max(1, int(self.steps_input or "100"))
        self.match = CompetitiveMatch(
            game_map=game_map,
            agent1=Agent1(),
            agent2=Agent2(),
            n_steps=n_steps,
        )

    def _step(self):
        self.match.step()

    def _open_pause_menu(self):
        from gui.screens.pause_menu import PauseMenuScreen

        self.manager.push(PauseMenuScreen(self.manager, self, allow_change_level=False))

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            for btn in self._buttons:
                btn.handle_mouse_motion(event.pos)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for btn in self._buttons:
                if btn.handle_click(event.pos):
                    return
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_ESCAPE, pygame.K_p):
            self._open_pause_menu()
        elif event.key == pygame.K_RIGHT:
            self.match.step()
        elif event.key == pygame.K_r:
            self.restart()
        elif event.key == pygame.K_RETURN:
            if self.steps_input:
                self.match.reset(n_steps=int(self.steps_input))
            self.steps_input_editing = False
        elif event.unicode.isdigit() and self.match.current_step == 0:
            if not self.steps_input_editing:
                self.steps_input = ""
            self.steps_input = (self.steps_input + event.unicode)[-5:]
            self.steps_input_editing = True

    def draw(self, surface, renderer):
        width, height = surface.get_size()
        surface.fill(COLORS["bg"])

        header_font = renderer.fonts.get(24)
        small_font = renderer.fonts.get(20)
        btn_font = renderer.fonts.get(20)

        hud_rect = pygame.Rect(16, 12, width - 32, 62)
        pygame.draw.rect(surface, COLORS["panel"], hud_rect, border_radius=8)
        pygame.draw.rect(surface, COLORS["panel_border"], hud_rect, width=1, border_radius=8)

        result = ""
        if self.match.is_finished():
            win_id = self.match.winner()
            result = "   |   Result: Draw" if win_id == 0 else f"   |   Result: Agent {win_id} wins!"
        line1 = (
            f"2-Agent Competitive   |   Step: {self.match.current_step}/{self.match.n_steps}   |   "
            f"Agent 1 (Blue): {self.match.a1_score} vs Agent 2 (Orange): {self.match.a2_score}{result}"
        )
        shown_n = self.steps_input or str(self.match.n_steps)
        t1, t2 = self.match.last_times_ms
        line2 = f"Max Steps (type digits + Enter at step 0): {shown_n}   |   Last Turn: A1 {t1:.1f} ms, A2 {t2:.1f} ms"
        surface.blit(header_font.render(line1, True, COLORS["text"]), (hud_rect.x + 14, hud_rect.y + 8))
        surface.blit(small_font.render(line2, True, COLORS["text_muted"]), (hud_rect.x + 14, hud_rect.y + 36))

        board_area = pygame.Rect(24, 86, width - 48, height - 186)
        renderer.draw_sokoban_board(
            surface,
            board_area,
            walls=self.match.game_map.walls,
            targets=self.match.game_map.targets,
            boxes=self.match.boxes,
            map_width=self.match.game_map.width,
            map_height=self.match.game_map.height,
            agent1=self.match.a1_pos,
            agent2=self.match.a2_pos,
            box_owners=self.match.box_owners,
        )

        toolbar_y = height - 88
        btn_w = 130
        total_w = len(self._buttons) * btn_w + (len(self._buttons) - 1) * 12
        start_x = (width - total_w) // 2
        for i, btn in enumerate(self._buttons):
            btn.rect = pygame.Rect(start_x + i * (btn_w + 12), toolbar_y, btn_w, 36)
            btn.draw(surface, btn_font)

        hint = small_font.render(
            "Right Arrow: Next Turn | R: Reset | 0-9 + Enter: Set Steps | Esc/P: Pause Menu",
            True,
            COLORS["text_muted"],
        )
        surface.blit(hint, hint.get_rect(center=(width // 2, height - 24)))
