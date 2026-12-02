"""Competitive 2-agent Match playback screen with background simulation."""

from pathlib import Path

import pygame

from competitive.game import CompetitiveMatch
from competitive.loader import load_agent_from_file
from competitive.rules import CompetitiveMap
from gui.screen_manager import Screen
from gui.theme import COLORS, DEFAULT_SPEED_INDEX, SPEED_LEVELS_MS
from gui.widgets import Button


class CompetitiveScreen(Screen):
    """Plays back a 2-agent competitive match computed in a background thread."""

    def __init__(self, manager, map_path, p1_path, p2_path, n_steps=200):
        super().__init__(manager)
        self.map_path = Path(map_path)
        self.p1_path = Path(p1_path)
        self.p2_path = Path(p2_path)
        self.n_steps = max(1, int(n_steps))

        self.match = None
        self.agent1_name = self.p1_path.stem
        self.agent2_name = self.p2_path.stem

        self.view_step = 0
        self.paused = False
        self.speed_index = DEFAULT_SPEED_INDEX
        self.autoplay_elapsed = 0
        self.show_result_overlay = False
        self.result_dismissed = False

        self._pause_btn = Button("Pause", self._toggle_pause)
        self._prev_btn = Button("Prev", self._step_backward)
        self._next_btn = Button("Next", self._step_forward)
        self._slower_btn = Button("Speed -", lambda: self._change_speed(1))
        self._faster_btn = Button("Speed +", lambda: self._change_speed(-1))
        self._restart_btn = Button("Restart", self.restart)
        self._menu_btn = Button("Pause Menu", self._open_pause_menu)
        self._toolbar_buttons = [
            self._pause_btn,
            self._prev_btn,
            self._next_btn,
            self._slower_btn,
            self._faster_btn,
            self._restart_btn,
            self._menu_btn,
        ]
        self._overlay_buttons = []
        self.restart()

    def on_exit(self):
        if self.match is not None:
            self.match.stop()

    def restart(self):
        if self.match is not None:
            self.match.stop()
        game_map = CompetitiveMap(self.map_path)
        agent1 = load_agent_from_file(self.p1_path, player_id=1)
        agent2 = load_agent_from_file(self.p2_path, player_id=2)
        self.agent1_name = getattr(agent1, "name", self.p1_path.stem)
        self.agent2_name = getattr(agent2, "name", self.p2_path.stem)

        self.match = CompetitiveMatch(
            game_map=game_map,
            agent1=agent1,
            agent2=agent2,
            n_steps=self.n_steps,
            time_limit=1.0,
        )
        self.view_step = 0
        self.paused = False
        self.autoplay_elapsed = 0
        self.show_result_overlay = False
        self.result_dismissed = False
        self._overlay_buttons = []
        self._pause_btn.label = "Pause"
        self.match.start()

    def _swap_sides(self):
        self.p1_path, self.p2_path = self.p2_path, self.p1_path
        self.restart()

    def _go_main_menu(self):
        from gui.screens.main_menu import MainMenuScreen

        self.manager.reset_to(MainMenuScreen(self.manager))

    def _open_pause_menu(self):
        from gui.screens.pause_menu import PauseMenuScreen

        self.manager.push(PauseMenuScreen(self.manager, self, allow_change_level=True))

    def _toggle_pause(self):
        self.paused = not self.paused
        self._pause_btn.label = "Resume" if self.paused else "Pause"

    def _step_forward(self):
        max_ready = self.match.frame_count() - 1
        if self.view_step < max_ready:
            self.view_step += 1
            self.autoplay_elapsed = 0
            if (
                self.view_step == self.n_steps
                and self.match.simulation_done
                and not self.result_dismissed
            ):
                self.show_result_overlay = True

    def _step_backward(self):
        if self.view_step > 0:
            self.view_step -= 1
            self.autoplay_elapsed = 0
            self.show_result_overlay = False

    def _change_speed(self, delta):
        self.speed_index = max(0, min(len(SPEED_LEVELS_MS) - 1, self.speed_index + delta))

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            for btn in self._overlay_buttons or self._toolbar_buttons:
                btn.handle_mouse_motion(event.pos)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            active = self._overlay_buttons if self._overlay_buttons else self._toolbar_buttons
            for btn in active:
                if btn.handle_click(event.pos):
                    return
            return
        if event.type != pygame.KEYDOWN:
            return

        if event.key == pygame.K_ESCAPE:
            if self.show_result_overlay:
                self.show_result_overlay = False
                self.result_dismissed = True
                self._overlay_buttons = []
            else:
                self._open_pause_menu()
        elif event.key == pygame.K_p:
            self._open_pause_menu()
        elif event.key == pygame.K_SPACE:
            self._toggle_pause()
        elif event.key == pygame.K_RIGHT:
            self._step_forward()
        elif event.key == pygame.K_LEFT:
            self._step_backward()
        elif event.key == pygame.K_UP:
            self._change_speed(-1)
        elif event.key == pygame.K_DOWN:
            self._change_speed(1)
        elif event.key == pygame.K_r:
            self.restart()

    def update(self, elapsed_ms):
        if not self.paused and not self.show_result_overlay:
            interval = SPEED_LEVELS_MS[self.speed_index]
            self.autoplay_elapsed += elapsed_ms
            if self.autoplay_elapsed >= interval:
                self.autoplay_elapsed = 0
                max_ready = self.match.frame_count() - 1
                if self.view_step < max_ready:
                    self.view_step += 1
                    if (
                        self.view_step == self.n_steps
                        and self.match.simulation_done
                        and not self.result_dismissed
                    ):
                        self.show_result_overlay = True

    def draw(self, surface, renderer):
        width, height = surface.get_size()
        surface.fill(COLORS["bg"])

        header_font = renderer.fonts.get(24)
        small_font = renderer.fonts.get(20)
        btn_font = renderer.fonts.get(20)

        frame = self.match.get_frame(self.view_step)
        ready_steps = self.match.frame_count() - 1

        hud_rect = pygame.Rect(16, 12, width - 32, 64)
        pygame.draw.rect(surface, COLORS["panel"], hud_rect, border_radius=8)
        pygame.draw.rect(surface, COLORS["panel_border"], hud_rect, width=1, border_radius=8)

        status = "Finished" if (self.view_step == self.n_steps and self.match.simulation_done) else ("Paused" if self.paused else "Playing")
        line1 = (
            f"Step: {frame.step}/{self.n_steps} (Sim: {ready_steps}/{self.n_steps})  |  "
            f"P1 [{self.agent1_name}]: {frame.a1_score}  vs  "
            f"P2 [{self.agent2_name}]: {frame.a2_score}  |  {status}"
        )
        line2 = (
            f"Turn Time: P1 {frame.t1_ms:.1f} ms (TO: {frame.a1_timeouts}) | "
            f"P2 {frame.t2_ms:.1f} ms (TO: {frame.a2_timeouts})  |  "
            f"Speed: {SPEED_LEVELS_MS[self.speed_index]} ms/step"
        )
        surface.blit(header_font.render(line1, True, COLORS["text"]), (hud_rect.x + 14, hud_rect.y + 8))
        surface.blit(small_font.render(line2, True, COLORS["text_muted"]), (hud_rect.x + 14, hud_rect.y + 38))

        board_area = pygame.Rect(24, 88, width - 48, height - 188)
        renderer.draw_sokoban_board(
            surface,
            board_area,
            walls=self.match.game_map.walls,
            targets=self.match.game_map.targets,
            boxes=frame.boxes,
            map_width=self.match.game_map.width,
            map_height=self.match.game_map.height,
            agent1=frame.a1_pos,
            agent1_dir=frame.a1_dir,
            agent2=frame.a2_pos,
            agent2_dir=frame.a2_dir,
            box_owners=frame.box_owners,
        )

        toolbar_y = height - 88
        n_btns = len(self._toolbar_buttons)
        btn_w = min(116, max(78, (width - 32 - (n_btns - 1) * 8) // n_btns))
        total_w = n_btns * btn_w + (n_btns - 1) * 8
        start_x = (width - total_w) // 2
        for i, btn in enumerate(self._toolbar_buttons):
            btn.rect = pygame.Rect(start_x + i * (btn_w + 8), toolbar_y, btn_w, 34)
            btn.draw(surface, btn_font)

        hint = small_font.render(
            "Space: Pause | Left/Right: Step | Up/Down: Speed | R: Restart | Esc/P: Pause Menu",
            True,
            COLORS["text_muted"],
        )
        surface.blit(hint, hint.get_rect(center=(width // 2, height - 24)))

        self._overlay_buttons = []
        if self.show_result_overlay:
            self._draw_result_overlay(surface, renderer, width, height, frame)

    def _draw_result_overlay(self, surface, renderer, width, height, frame):
        renderer.draw_dim_overlay(surface)
        card = pygame.Rect((width - 440) // 2, (height - 230) // 2, 440, 230)
        pygame.draw.rect(surface, COLORS["bg"], card, border_radius=10)
        pygame.draw.rect(surface, COLORS["panel_border"], card, width=2, border_radius=10)

        t_font = renderer.fonts.get(38)
        b_font = renderer.fonts.get(23)

        win_id = self.match.winner_for_frame(frame)
        if win_id == 0:
            headline = "Match Draw!"
            h_color = COLORS["text"]
        elif win_id == 1:
            headline = f"Player 1 Wins!"
            h_color = COLORS["agent1"]
        else:
            headline = f"Player 2 Wins!"
            h_color = COLORS["agent2"]

        title_surf = t_font.render(headline, True, h_color)
        surface.blit(title_surf, title_surf.get_rect(center=(card.centerx, card.y + 44)))

        score_text = (
            f"P1 ({self.agent1_name}): {frame.a1_score}   —   "
            f"P2 ({self.agent2_name}): {frame.a2_score}"
        )
        score_surf = b_font.render(score_text, True, COLORS["text"])
        surface.blit(score_surf, score_surf.get_rect(center=(card.centerx, card.y + 94)))

        rematch_btn = Button("Rematch", self.restart, rect=(card.x + 24, card.y + 150, 120, 44), primary=True)
        swap_btn = Button("Swap sides", self._swap_sides, rect=(card.x + 160, card.y + 150, 128, 44))
        menu_btn = Button("Menu", self._go_main_menu, rect=(card.x + 304, card.y + 150, 112, 44))
        self._overlay_buttons = [rematch_btn, swap_btn, menu_btn]
        for btn in self._overlay_buttons:
            btn.draw(surface, b_font)
