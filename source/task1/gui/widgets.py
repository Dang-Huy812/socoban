"""Reusable UI button and keyboard-navigable button group widgets."""

import pygame

from gui.theme import COLORS


class Button:
    """Clickable and keyboard-focusable rectangular button."""

    def __init__(
        self,
        label,
        callback,
        rect=None,
        enabled=True,
        selected=False,
        primary=False,
    ):
        self.label = label
        self.callback = callback
        self.rect = pygame.Rect(rect) if rect is not None else pygame.Rect(0, 0, 120, 36)
        self.enabled = enabled
        self.selected = selected
        self.primary = primary
        self.hovered = False
        self.focused = False

    def handle_mouse_motion(self, pos):
        self.hovered = self.enabled and self.rect.collidepoint(pos)

    def handle_click(self, pos):
        if self.enabled and self.rect.collidepoint(pos):
            self.callback()
            return True
        return False

    def draw(self, surface, font):
        if not self.enabled:
            bg = COLORS["button_disabled"]
            fg = COLORS["text_muted"]
        elif self.primary:
            bg = (
                COLORS["button_primary_hover"]
                if (self.hovered or self.focused)
                else COLORS["button_primary"]
            )
            fg = (255, 255, 255)
        elif self.selected:
            bg = COLORS["button_selected"]
            fg = COLORS["text"]
        elif self.hovered or self.focused:
            bg = COLORS["button_hover"]
            fg = COLORS["text"]
        else:
            bg = COLORS["button"]
            fg = COLORS["text"]

        pygame.draw.rect(surface, bg, self.rect, border_radius=6)
        border_width = 3 if (self.focused or self.selected) else 1
        border_color = COLORS["accent"] if (self.focused or self.selected) else COLORS["button_border"]
        pygame.draw.rect(surface, border_color, self.rect, width=border_width, border_radius=6)

        text_surf = font.render(self.label, True, fg)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)


class ButtonGroup:
    """Manages mouse hover/click and Up/Down/Enter keyboard focus for buttons."""

    def __init__(self, buttons=None):
        self.buttons = list(buttons or [])
        self.focus_index = 0 if self.buttons else -1
        self._sync_focus()

    def set_buttons(self, buttons, keep_index=True):
        old_index = self.focus_index
        self.buttons = list(buttons)
        if not self.buttons:
            self.focus_index = -1
        elif keep_index and 0 <= old_index < len(self.buttons):
            self.focus_index = old_index
        else:
            self.focus_index = 0
        self._sync_focus()

    def _sync_focus(self):
        for i, btn in enumerate(self.buttons):
            btn.focused = (i == self.focus_index) and btn.enabled

    def move_focus(self, delta):
        if not self.buttons:
            return
        n = len(self.buttons)
        for step in range(1, n + 1):
            idx = (self.focus_index + delta * step) % n
            if self.buttons[idx].enabled:
                self.focus_index = idx
                break
        self._sync_focus()

    def activate_focused(self):
        if 0 <= self.focus_index < len(self.buttons):
            btn = self.buttons[self.focus_index]
            if btn.enabled:
                btn.callback()
                return True
        return False

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            for i, btn in enumerate(self.buttons):
                btn.handle_mouse_motion(event.pos)
                if btn.hovered:
                    self.focus_index = i
            self._sync_focus()
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for btn in self.buttons:
                if btn.handle_click(event.pos):
                    return True
        return False

    def draw(self, surface, font):
        for btn in self.buttons:
            btn.draw(surface, font)
