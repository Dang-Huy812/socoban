"""Pygame rendering helpers for single-agent and competitive Sokoban."""

import pygame

from gui.theme import COLORS, TILE_SIZE


class Renderer:
    """Draws the game board, entities, and HUD text onto a pygame surface."""

    def __init__(self, screen, font):
        self.screen = screen
        self.font = font

    def _draw_board(self, walls, targets):
        self.screen.fill(COLORS["floor"])
        for wx, wy in walls:
            if wx < 0 or wy < 0:
                continue
            pygame.draw.rect(
                self.screen,
                COLORS["wall"],
                (wx * TILE_SIZE, wy * TILE_SIZE, TILE_SIZE, TILE_SIZE),
            )
        for tx, ty in targets:
            pygame.draw.circle(
                self.screen,
                COLORS["target"],
                (tx * TILE_SIZE + TILE_SIZE // 2, ty * TILE_SIZE + TILE_SIZE // 2),
                8,
            )

    def draw_single_player(
        self,
        game_map,
        state,
        algo,
        action_index,
        total_actions,
        search_status,
        paused,
        completed,
    ):
        self._draw_board(game_map.walls, game_map.targets)
        for bx, by in state.boxes_pos:
            pygame.draw.rect(
                self.screen,
                COLORS["box_neutral"],
                (bx * TILE_SIZE + 4, by * TILE_SIZE + 4, TILE_SIZE - 8, TILE_SIZE - 8),
            )
        ax, ay = state.agent_pos
        pygame.draw.circle(
            self.screen,
            COLORS["agent1"],
            (ax * TILE_SIZE + TILE_SIZE // 2, ay * TILE_SIZE + TILE_SIZE // 2),
            16,
        )

        action_total = "..." if total_actions is None else str(total_actions)
        playback = " | Completed" if completed else ""
        status_text = self.font.render(
            f"Single Agent | {algo} | Actions: {action_index}/{action_total} | {search_status}{playback}",
            True,
            COLORS["text"],
        )
        controls_text = self.font.render(
            "Space: Pause/Resume | Left/Right: Step | 1: UCS | 2: A* | M: Switch Mode",
            True,
            COLORS["text"],
        )
        self.screen.blit(status_text, (10, 580))
        self.screen.blit(controls_text, (10, 612))

        if paused:
            paused_label = self.font.render("PAUSED", True, COLORS["paused"])
            self.screen.blit(paused_label, (400, 10))

    def draw_competitive(self, match, steps_input):
        self._draw_board(match.game_map.walls, match.game_map.targets)
        for bx, by in match.boxes:
            owner = match.box_owners.get((bx, by))
            if owner == 1:
                color = COLORS["box_agent1"]
            elif owner == 2:
                color = COLORS["box_agent2"]
            else:
                color = COLORS["box_neutral"]
            pygame.draw.rect(
                self.screen,
                color,
                (bx * TILE_SIZE + 4, by * TILE_SIZE + 4, TILE_SIZE - 8, TILE_SIZE - 8),
            )

        pygame.draw.circle(
            self.screen,
            COLORS["agent1"],
            (
                match.a1_pos[0] * TILE_SIZE + TILE_SIZE // 2,
                match.a1_pos[1] * TILE_SIZE + TILE_SIZE // 2,
            ),
            16,
        )
        pygame.draw.circle(
            self.screen,
            COLORS["agent2"],
            (
                match.a2_pos[0] * TILE_SIZE + TILE_SIZE // 2,
                match.a2_pos[1] * TILE_SIZE + TILE_SIZE // 2,
            ),
            16,
        )

        status_text = self.font.render(
            f"2-Agent Competitive | Step: {match.current_step}/{match.n_steps} | "
            f"Agent 1 (Blue): {match.a1_score} vs Agent 2 (Orange): {match.a2_score}",
            True,
            COLORS["text"],
        )
        result = ""
        if match.is_finished():
            win_id = match.winner()
            result = " | Draw" if win_id == 0 else f" | Agent {win_id} wins!"
        shown_n = steps_input or str(match.n_steps)
        controls_text = self.font.render(
            f"Right: Next Step | R: Reset | M: Switch Mode | Steps (Enter): {shown_n}{result}",
            True,
            COLORS["text"],
        )
        self.screen.blit(status_text, (10, 580))
        self.screen.blit(controls_text, (10, 612))
