"""Procedural pygame renderer with responsive tile scaling."""

import pygame

from gui.theme import COLORS, FontCache

_DIRECTION_OFFSETS = {
    "North": (0, -1),
    "East": (1, 0),
    "South": (0, 1),
    "West": (-1, 0),
}


class Renderer:
    """Draws auto-scaled Sokoban boards, entities, and overlays using code."""

    def __init__(self):
        self.fonts = FontCache()

    @staticmethod
    def compute_board_layout(area_rect, map_width, map_height):
        if map_width <= 0 or map_height <= 0:
            return 32, area_rect.x, area_rect.y
        tile_w = area_rect.width // map_width
        tile_h = area_rect.height // map_height
        tile_size = max(10, min(tile_w, tile_h, 64))
        board_w = tile_size * map_width
        board_h = tile_size * map_height
        origin_x = area_rect.x + (area_rect.width - board_w) // 2
        origin_y = area_rect.y + (area_rect.height - board_h) // 2
        return tile_size, origin_x, origin_y

    def _draw_wall_tile(self, surface, rect):
        pygame.draw.rect(surface, COLORS["wall_base"], rect)
        if rect.width < 12:
            return
        mortar = max(1, rect.width // 16)
        half_h = rect.height // 2
        brick_top = pygame.Rect(
            rect.x + mortar,
            rect.y + mortar,
            rect.width - 2 * mortar,
            half_h - mortar,
        )
        brick_bl = pygame.Rect(
            rect.x + mortar,
            rect.y + half_h + mortar,
            rect.width // 2 - mortar,
            rect.height - half_h - 2 * mortar,
        )
        brick_br = pygame.Rect(
            rect.x + rect.width // 2 + mortar,
            rect.y + half_h + mortar,
            rect.width - rect.width // 2 - 2 * mortar,
            rect.height - half_h - 2 * mortar,
        )
        for brick in (brick_top, brick_bl, brick_br):
            if brick.width > 0 and brick.height > 0:
                pygame.draw.rect(surface, COLORS["wall_brick"], brick)
        pygame.draw.rect(surface, COLORS["wall_mortar"], rect, width=1)

    def _draw_target_tile(self, surface, center, tile_size):
        radius = max(3, tile_size // 5)
        pygame.draw.circle(surface, COLORS["target"], center, radius)
        if radius >= 5:
            pygame.draw.circle(surface, COLORS["target_ring"], center, radius, width=2)

    def _draw_box_tile(self, surface, rect, on_target, owner=None, competitive=False):
        pad = max(2, rect.width // 10)
        box_rect = rect.inflate(-2 * pad, -2 * pad)
        if box_rect.width <= 0 or box_rect.height <= 0:
            return
        if competitive:
            if on_target:
                if owner == 1:
                    fill = COLORS["box_agent1"]
                    border = COLORS["agent1_border"]
                elif owner == 2:
                    fill = COLORS["box_agent2"]
                    border = COLORS["agent2_border"]
                else:
                    fill = COLORS["box_on_target"]
                    border = COLORS["box_on_target_border"]
            else:
                fill = COLORS["box_normal"]
                border = COLORS["box_normal_border"]
        elif on_target:
            fill = COLORS["box_on_target"]
            border = COLORS["box_on_target_border"]
        else:
            fill = COLORS["box_normal"]
            border = COLORS["box_normal_border"]

        pygame.draw.rect(surface, fill, box_rect, border_radius=max(2, pad))
        pygame.draw.rect(surface, border, box_rect, width=2, border_radius=max(2, pad))
        if box_rect.width >= 14:
            inner = box_rect.inflate(-max(4, box_rect.width // 3), -max(4, box_rect.height // 3))
            if inner.width > 2 and inner.height > 2:
                pygame.draw.rect(surface, border, inner, width=1)
            if on_target:
                cx, cy = box_rect.center
                r = max(2, box_rect.width // 6)
                pygame.draw.circle(surface, (255, 255, 255), (cx, cy), r)

    def _draw_agent(self, surface, center, tile_size, fill, border, direction="South", label=None):
        radius = max(4, int(tile_size * 0.36))
        pygame.draw.circle(surface, fill, center, radius)
        pygame.draw.circle(surface, border, center, radius, width=2)

        if label is not None and radius >= 7:
            font = self.fonts.get(max(14, int(radius * 1.35)))
            txt = font.render(str(label), True, (255, 255, 255))
            surface.blit(txt, txt.get_rect(center=center))
            return

        dx, dy = _DIRECTION_OFFSETS.get(direction, (0, 1))
        if radius >= 8:
            # Draw two eyes / visor shifted toward facing direction
            px, py = -dy, dx  # perpendicular vector
            eye_dist = radius * 0.42
            eye_sep = radius * 0.34
            eye_r = max(1, radius // 5)
            for sign in (-1, 1):
                ex = int(center[0] + dx * eye_dist + px * eye_sep * sign)
                ey = int(center[1] + dy * eye_dist + py * eye_sep * sign)
                pygame.draw.circle(surface, (255, 255, 255), (ex, ey), eye_r)

    def draw_sokoban_board(
        self,
        surface,
        area_rect,
        walls,
        targets,
        boxes,
        map_width,
        map_height,
        agent1=None,
        agent1_dir="South",
        agent2=None,
        agent2_dir="South",
        box_owners=None,
    ):
        tile_size, ox, oy = self.compute_board_layout(area_rect, map_width, map_height)
        board_rect = pygame.Rect(ox, oy, tile_size * map_width, tile_size * map_height)
        pygame.draw.rect(surface, COLORS["floor"], board_rect)
        pygame.draw.rect(surface, COLORS["panel_border"], board_rect, width=1)

        if tile_size >= 16:
            for gx in range(1, map_width):
                x = ox + gx * tile_size
                pygame.draw.line(surface, COLORS["grid_line"], (x, oy), (x, oy + board_rect.height))
            for gy in range(1, map_height):
                y = oy + gy * tile_size
                pygame.draw.line(surface, COLORS["grid_line"], (ox, y), (ox + board_rect.width, y))

        for wx, wy in walls:
            if 0 <= wx < map_width and 0 <= wy < map_height:
                rect = pygame.Rect(ox + wx * tile_size, oy + wy * tile_size, tile_size, tile_size)
                self._draw_wall_tile(surface, rect)

        for tx, ty in targets:
            center = (
                ox + tx * tile_size + tile_size // 2,
                oy + ty * tile_size + tile_size // 2,
            )
            self._draw_target_tile(surface, center, tile_size)

        competitive_mode = box_owners is not None
        for bx, by in boxes:
            rect = pygame.Rect(ox + bx * tile_size, oy + by * tile_size, tile_size, tile_size)
            owner = box_owners.get((bx, by)) if box_owners else None
            self._draw_box_tile(
                surface,
                rect,
                on_target=(bx, by) in targets,
                owner=owner,
                competitive=competitive_mode,
            )

        if agent1 is not None:
            center = (
                ox + agent1[0] * tile_size + tile_size // 2,
                oy + agent1[1] * tile_size + tile_size // 2,
            )
            self._draw_agent(
                surface,
                center,
                tile_size,
                COLORS["agent1"],
                COLORS["agent1_border"],
                direction=agent1_dir,
                label="1" if competitive_mode else None,
            )

        if agent2 is not None:
            center = (
                ox + agent2[0] * tile_size + tile_size // 2,
                oy + agent2[1] * tile_size + tile_size // 2,
            )
            self._draw_agent(
                surface,
                center,
                tile_size,
                COLORS["agent2"],
                COLORS["agent2_border"],
                direction=agent2_dir,
                label="2" if competitive_mode else None,
            )

    def draw_dim_overlay(self, surface):
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill(COLORS["overlay_rgba"])
        surface.blit(overlay, (0, 0))
