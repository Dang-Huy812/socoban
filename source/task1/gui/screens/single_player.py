"""Single-agent Play screen supporting AI playback, manual play, and overlays."""

import threading
import time

import pygame

from gui.screen_manager import Screen
from gui.theme import COLORS, DEFAULT_SPEED_INDEX, SPEED_LEVELS_MS
from gui.widgets import Button
from sokoban.game_map import GameMap
from sokoban.problem import get_successors
from sokoban.search import solve_with_limits

_KEY_TO_DIRECTION = {
    pygame.K_UP: "North",
    pygame.K_w: "North",
    pygame.K_RIGHT: "East",
    pygame.K_d: "East",
    pygame.K_DOWN: "South",
    pygame.K_s: "South",
    pygame.K_LEFT: "West",
    pygame.K_a: "West",
}


class SinglePlayerScreen(Screen):
    """Play screen for single-agent AI solver playback and manual play."""

    SOLVE_TIME_LIMIT = 60.0
    SOLVE_MAX_NODES = 3_000_000

    def __init__(
        self,
        manager,
        map_paths,
        map_index=0,
        algo="A*",
        manual_mode=False,
    ):
        super().__init__(manager)
        self.map_paths = list(map_paths)
        self.map_index = map_index % len(self.map_paths)
        self.algo = algo
        self.manual_mode = manual_mode

        self.game_map = None
        self.search_generation = 0
        self.cancel_event = None
        self.search_started_at = 0.0
        self.pending_outcome = None
        self.outcome = None

        self.state_history = []
        self.dir_history = []
        self.actions = []
        self.action_index = 0
        self.paused = False
        self.speed_index = DEFAULT_SPEED_INDEX
        self.autoplay_elapsed = 0

        self.show_solved_overlay = False
        self.solved_dismissed = False

        self._toolbar_buttons = []
        self._overlay_buttons = []
        self._build_toolbar_buttons()
        self.load_level()

    @property
    def current_map_path(self):
        return self.map_paths[self.map_index]

    def on_exit(self):
        if self.cancel_event is not None:
            self.cancel_event.set()

    def _build_toolbar_buttons(self):
        self._pause_play_btn = Button("Pause", self._toggle_pause)
        self._prev_btn = Button("Prev", self._step_backward)
        self._next_btn = Button("Next", self._step_forward)
        self._slower_btn = Button("Speed -", lambda: self._change_speed(1))
        self._faster_btn = Button("Speed +", lambda: self._change_speed(-1))
        self._undo_btn = Button("Undo (Z)", self._undo_manual)
        self._restart_btn = Button("Restart", self.restart)
        self._mode_btn = Button("Manual", self._toggle_mode)
        self._menu_btn = Button("Pause Menu", self._open_pause_menu)

    def _sync_toolbar(self):
        if self.manual_mode:
            self._mode_btn.label = "AI Solver"
            self._toolbar_buttons = [
                self._undo_btn,
                self._restart_btn,
                self._mode_btn,
                self._menu_btn,
            ]
        else:
            self._mode_btn.label = "Manual Play"
            self._pause_play_btn.label = "Resume" if self.paused else "Pause"
            self._toolbar_buttons = [
                self._pause_play_btn,
                self._prev_btn,
                self._next_btn,
                self._slower_btn,
                self._faster_btn,
                self._restart_btn,
                self._mode_btn,
                self._menu_btn,
            ]

    def load_level(self):
        if self.cancel_event is not None:
            self.cancel_event.set()

        self.game_map = GameMap(self.current_map_path)
        initial = self.game_map.get_initial_state()
        self.state_history = [initial]
        self.dir_history = ["South"]
        self.actions = []
        self.action_index = 0
        self.paused = False
        self.autoplay_elapsed = 0
        self.outcome = None
        self.pending_outcome = None
        self.show_solved_overlay = False
        self.solved_dismissed = False
        self._overlay_buttons = []

        if self.manual_mode:
            if self.game_map.is_goal(initial):
                self.show_solved_overlay = True
            self._sync_toolbar()
            return

        self.search_generation += 1
        generation = self.search_generation
        cancel_event = threading.Event()
        self.cancel_event = cancel_event
        self.search_started_at = time.perf_counter()
        selected_map = self.game_map
        selected_algo = self.algo

        def solve():
            outcome = solve_with_limits(
                selected_map,
                algorithm=selected_algo,
                max_nodes=self.SOLVE_MAX_NODES,
                time_limit=self.SOLVE_TIME_LIMIT,
                cancel_event=cancel_event,
            )
            if outcome.status == "solved" and outcome.actions is not None:
                history = [selected_map.get_initial_state()]
                dirs = ["South"]
                state = history[0]
                for action in outcome.actions:
                    state = next(
                        nxt
                        for name, nxt in get_successors(state, selected_map.walls)
                        if name == action
                    )
                    history.append(state)
                    dirs.append(action)
            else:
                history = [selected_map.get_initial_state()]
                dirs = ["South"]
            if self.search_generation == generation:
                self.pending_outcome = (generation, outcome, history, dirs)

        threading.Thread(target=solve, daemon=True).start()
        self._sync_toolbar()

    def restart(self):
        if self.manual_mode:
            initial = self.game_map.get_initial_state()
            self.state_history = [initial]
            self.dir_history = ["South"]
            self.show_solved_overlay = self.game_map.is_goal(initial)
            self.solved_dismissed = False
        elif self.outcome is not None and self.outcome.status == "solved":
            self.action_index = 0
            self.paused = False
            self.autoplay_elapsed = 0
            self.show_solved_overlay = False
            self.solved_dismissed = False
        else:
            self.load_level()
        self._sync_toolbar()

    def _toggle_pause(self):
        if not self.manual_mode and self.outcome and self.outcome.status == "solved":
            self.paused = not self.paused
            self._sync_toolbar()

    def _step_forward(self):
        if not self.manual_mode and self.outcome and self.outcome.status == "solved":
            if self.action_index < len(self.actions):
                self.action_index += 1
                self.autoplay_elapsed = 0
                if self.action_index == len(self.actions) and not self.solved_dismissed:
                    self.show_solved_overlay = True

    def _step_backward(self):
        if not self.manual_mode and self.outcome and self.outcome.status == "solved":
            if self.action_index > 0:
                self.action_index -= 1
                self.autoplay_elapsed = 0
                self.show_solved_overlay = False

    def _change_speed(self, delta):
        self.speed_index = max(0, min(len(SPEED_LEVELS_MS) - 1, self.speed_index + delta))

    def _undo_manual(self):
        if self.manual_mode and len(self.state_history) > 1:
            self.state_history.pop()
            self.dir_history.pop()
            self.show_solved_overlay = False

    def _manual_move(self, direction):
        if self.show_solved_overlay:
            return
        current = self.state_history[-1]
        for action, nxt in get_successors(current, self.game_map.walls):
            if action == direction:
                self.state_history.append(nxt)
                self.dir_history.append(direction)
                if self.game_map.is_goal(nxt):
                    self.show_solved_overlay = True
                return

    def _toggle_mode(self):
        self.manual_mode = not self.manual_mode
        self.load_level()

    def _cancel_search(self):
        if self.cancel_event is not None:
            self.cancel_event.set()

    def _next_level(self):
        if len(self.map_paths) > 1:
            self.map_index = (self.map_index + 1) % len(self.map_paths)
        self.load_level()

    def _open_pause_menu(self):
        from gui.screens.pause_menu import PauseMenuScreen

        self.manager.push(PauseMenuScreen(self.manager, self, allow_change_level=True))

    def _go_main_menu(self):
        from gui.screens.main_menu import MainMenuScreen

        self.manager.reset_to(MainMenuScreen(self.manager))

    def _go_level_select(self):
        self.manager.pop()

    def _collect_pending_outcome(self):
        item = self.pending_outcome
        if item is None or item[0] != self.search_generation:
            return
        _, outcome, history, dirs = item
        self.outcome = outcome
        self.actions = outcome.actions or []
        self.state_history = history
        self.dir_history = dirs
        self.action_index = 0
        self.autoplay_elapsed = 0
        self.pending_outcome = None
        if outcome.status == "solved" and not self.actions:
            self.show_solved_overlay = True
        self._sync_toolbar()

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

        # While solving, Esc cancels the search.
        if not self.manual_mode and self.outcome is None:
            if event.key == pygame.K_ESCAPE:
                self._cancel_search()
            return

        if event.key == pygame.K_ESCAPE:
            if self.show_solved_overlay:
                self.show_solved_overlay = False
                self.solved_dismissed = True
                self._overlay_buttons = []
            else:
                self._open_pause_menu()
            return

        if event.key == pygame.K_p:
            self._open_pause_menu()
            return
        if event.key == pygame.K_r:
            self.restart()
            return
        if event.key == pygame.K_m:
            self._toggle_mode()
            return

        if self.manual_mode:
            if event.key == pygame.K_z:
                self._undo_manual()
            elif event.key in _KEY_TO_DIRECTION:
                self._manual_move(_KEY_TO_DIRECTION[event.key])
        else:
            if event.key == pygame.K_SPACE:
                self._toggle_pause()
            elif event.key == pygame.K_RIGHT:
                self._step_forward()
            elif event.key == pygame.K_LEFT:
                self._step_backward()
            elif event.key == pygame.K_UP:
                self._change_speed(-1)
            elif event.key == pygame.K_DOWN:
                self._change_speed(1)

    def update(self, elapsed_ms):
        self._collect_pending_outcome()
        if (
            not self.manual_mode
            and self.outcome is not None
            and self.outcome.status == "solved"
            and not self.paused
            and not self.show_solved_overlay
        ):
            interval = SPEED_LEVELS_MS[self.speed_index]
            self.autoplay_elapsed += elapsed_ms
            if self.autoplay_elapsed >= interval:
                self.autoplay_elapsed = 0
                if self.action_index < len(self.actions):
                    self.action_index += 1
                    if self.action_index == len(self.actions) and not self.solved_dismissed:
                        self.show_solved_overlay = True

    def _status_label(self):
        if self.manual_mode:
            return "Solved!" if self.game_map.is_goal(self.state_history[-1]) else "Manual Play"
        if self.outcome is None:
            return "Solving..."
        if self.outcome.status == "solved":
            if self.action_index == len(self.actions):
                return "Solved!"
            return "Paused" if self.paused else "Playing"
        labels = {
            "unsolvable": "No Solution",
            "timeout": "Timed Out",
            "node_limit": "Node Limit Reached",
            "cancelled": "Cancelled",
        }
        return labels.get(self.outcome.status, self.outcome.status)

    def draw(self, surface, renderer):
        width, height = surface.get_size()
        surface.fill(COLORS["bg"])

        header_font = renderer.fonts.get(24)
        small_font = renderer.fonts.get(20)
        btn_font = renderer.fonts.get(20)

        # Top HUD bar
        hud_rect = pygame.Rect(16, 12, width - 32, 62)
        pygame.draw.rect(surface, COLORS["panel"], hud_rect, border_radius=8)
        pygame.draw.rect(surface, COLORS["panel_border"], hud_rect, width=1, border_radius=8)

        algo_label = "Manual" if self.manual_mode else self.algo
        map_name = self.current_map_path.name
        status = self._status_label()

        if self.manual_mode:
            steps = len(self.state_history) - 1
            line1 = f"Map: {map_name}   |   Mode: {algo_label}   |   Steps: {steps}   |   Status: {status}"
            line2 = "Use Arrow Keys or WASD to move and push boxes onto red targets."
        else:
            total_actions = len(self.actions) if (self.outcome and self.outcome.status == "solved") else "--"
            cost_str = str(self.outcome.cost) if (self.outcome and self.outcome.status == "solved") else "--"
            nodes_str = (
                f"{self.outcome.generated}/{self.outcome.explored}"
                if self.outcome
                else "--"
            )
            time_str = f"{self.outcome.elapsed:.3f}s" if self.outcome else f"{time.perf_counter() - self.search_started_at:.1f}s"
            speed_ms = SPEED_LEVELS_MS[self.speed_index]
            line1 = f"Map: {map_name}   |   Algo: {algo_label}   |   Actions: {self.action_index}/{total_actions}   |   Status: {status}"
            line2 = f"Cost: {cost_str}   |   Nodes (gen/exp): {nodes_str}   |   Solve Time: {time_str}   |   Speed: {speed_ms} ms/step"

        surface.blit(header_font.render(line1, True, COLORS["text"]), (hud_rect.x + 14, hud_rect.y + 8))
        surface.blit(small_font.render(line2, True, COLORS["text_muted"]), (hud_rect.x + 14, hud_rect.y + 36))

        # Board area
        board_area = pygame.Rect(24, 86, width - 48, height - 186)
        idx = -1 if self.manual_mode else self.action_index
        state = self.state_history[idx]
        facing = self.dir_history[idx]
        renderer.draw_sokoban_board(
            surface,
            board_area,
            walls=self.game_map.walls,
            targets=self.game_map.targets,
            boxes=state.boxes_pos,
            map_width=self.game_map.width,
            map_height=self.game_map.height,
            agent1=state.agent_pos,
            agent1_dir=facing,
        )

        # Bottom toolbar + key hints
        toolbar_y = height - 88
        n_btns = len(self._toolbar_buttons)
        btn_w = min(110, max(74, (width - 32 - (n_btns - 1) * 8) // max(1, n_btns)))
        total_w = n_btns * btn_w + (n_btns - 1) * 8
        start_x = (width - total_w) // 2
        for i, btn in enumerate(self._toolbar_buttons):
            btn.rect = pygame.Rect(start_x + i * (btn_w + 8), toolbar_y, btn_w, 34)
            btn.draw(surface, btn_font)

        hints = (
            "Arrows/WASD: Move | Z: Undo | R: Reset | M: AI Mode | Esc/P: Pause"
            if self.manual_mode
            else "Space: Pause | Left/Right: Step | Up/Down: Speed | R: Restart | M: Manual | Esc/P: Pause"
        )
        hint_surf = small_font.render(hints, True, COLORS["text_muted"])
        surface.blit(hint_surf, hint_surf.get_rect(center=(width // 2, height - 24)))

        # Overlays: Solving, Error/Cancel, or Solved
        self._overlay_buttons = []
        if not self.manual_mode and self.outcome is None:
            self._draw_solving_overlay(surface, renderer, width, height)
        elif not self.manual_mode and self.outcome.status != "solved":
            self._draw_failure_overlay(surface, renderer, width, height)
        elif self.show_solved_overlay:
            self._draw_solved_overlay(surface, renderer, width, height)

    def _draw_solving_overlay(self, surface, renderer, width, height):
        renderer.draw_dim_overlay(surface)
        card = pygame.Rect((width - 360) // 2, (height - 170) // 2, 360, 170)
        pygame.draw.rect(surface, COLORS["bg"], card, border_radius=10)
        pygame.draw.rect(surface, COLORS["panel_border"], card, width=2, border_radius=10)

        elapsed = time.perf_counter() - self.search_started_at
        t_font = renderer.fonts.get(32)
        b_font = renderer.fonts.get(22)
        title = t_font.render(f"Solving with {self.algo}...", True, COLORS["text"])
        sub = b_font.render(f"Elapsed: {elapsed:.1f} s", True, COLORS["text_muted"])
        surface.blit(title, title.get_rect(center=(card.centerx, card.y + 42)))
        surface.blit(sub, sub.get_rect(center=(card.centerx, card.y + 78)))

        cancel_btn = Button(
            "Cancel (Esc)",
            self._cancel_search,
            rect=(card.centerx - 75, card.y + 108, 150, 40),
        )
        self._overlay_buttons = [cancel_btn]
        cancel_btn.draw(surface, b_font)

    def _draw_failure_overlay(self, surface, renderer, width, height):
        renderer.draw_dim_overlay(surface)
        card = pygame.Rect((width - 430) // 2, (height - 230) // 2, 430, 230)
        pygame.draw.rect(surface, COLORS["bg"], card, border_radius=10)
        pygame.draw.rect(surface, COLORS["panel_border"], card, width=2, border_radius=10)

        t_font = renderer.fonts.get(34)
        b_font = renderer.fonts.get(22)
        messages = {
            "unsolvable": ("No Solution Found", "This map has no valid solution."),
            "timeout": ("Search Timed Out", f"Exceeded {self.SOLVE_TIME_LIMIT:.0f}s time limit."),
            "node_limit": ("Node Limit Reached", f"Exceeded {self.SOLVE_MAX_NODES:,} generated nodes."),
            "cancelled": ("Search Cancelled", "You cancelled the solver."),
        }
        heading, detail = messages.get(self.outcome.status, ("Search Stopped", ""))
        surface.blit(t_font.render(heading, True, COLORS["danger"]), t_font.render(heading, True, COLORS["danger"]).get_rect(center=(card.centerx, card.y + 42)))
        surface.blit(b_font.render(detail, True, COLORS["text"]), b_font.render(detail, True, COLORS["text"]).get_rect(center=(card.centerx, card.y + 82)))
        stats = f"Generated: {self.outcome.generated} | Explored: {self.outcome.explored} | Time: {self.outcome.elapsed:.2f}s"
        surface.blit(b_font.render(stats, True, COLORS["text_muted"]), b_font.render(stats, True, COLORS["text_muted"]).get_rect(center=(card.centerx, card.y + 114)))

        retry_btn = Button("Retry", self.load_level, rect=(card.x + 24, card.y + 154, 115, 42), primary=True)
        manual_btn = Button("Manual Play", self._toggle_mode, rect=(card.x + 155, card.y + 154, 125, 42))
        lvl_btn = Button("Levels", self._go_level_select, rect=(card.x + 296, card.y + 154, 110, 42))
        self._overlay_buttons = [retry_btn, manual_btn, lvl_btn]
        for btn in self._overlay_buttons:
            btn.draw(surface, b_font)

    def _draw_solved_overlay(self, surface, renderer, width, height):
        renderer.draw_dim_overlay(surface)
        card = pygame.Rect((width - 420) // 2, (height - 220) // 2, 420, 220)
        pygame.draw.rect(surface, COLORS["bg"], card, border_radius=10)
        pygame.draw.rect(surface, COLORS["success"], card, width=2, border_radius=10)

        t_font = renderer.fonts.get(40)
        b_font = renderer.fonts.get(23)
        title = t_font.render("Solved!", True, COLORS["success"])
        surface.blit(title, title.get_rect(center=(card.centerx, card.y + 42)))

        if self.manual_mode:
            steps = len(self.state_history) - 1
            info = f"Completed manually in {steps} actions (cost {steps})."
        else:
            info = f"Algorithm: {self.algo}   |   Actions: {len(self.actions)}   |   Cost: {self.outcome.cost}"
        info_surf = b_font.render(info, True, COLORS["text"])
        surface.blit(info_surf, info_surf.get_rect(center=(card.centerx, card.y + 92)))

        replay_btn = Button("Replay", self.restart, rect=(card.x + 24, card.y + 144, 112, 44), primary=True)
        next_btn = Button(
            "Next level",
            self._next_level,
            rect=(card.x + 152, card.y + 144, 120, 44),
            enabled=len(self.map_paths) > 1,
        )
        menu_btn = Button("Menu", self._go_main_menu, rect=(card.x + 288, card.y + 144, 108, 44))
        self._overlay_buttons = [replay_btn, next_btn, menu_btn]
        for btn in self._overlay_buttons:
            btn.draw(surface, b_font)
