"""
button.py
Sprite-based button (icon surface + optional label) with hover and click support.
"""

import pygame


class Button:
    def __init__(self, x, y, width, height, label="", icon=None,
                 base_color=(255, 210, 80), hover_color=(255, 235, 140),
                 font=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.label = label
        self.icon = icon
        self.base_color = base_color
        self.hover_color = hover_color
        self.font = font
        self.enabled = True

    def handle_event(self, event):
        """Return True if this button was clicked."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.enabled and self.rect.collidepoint(*event.pos):
                return True
        return False

    def draw(self, screen):
        hovered = self.enabled and self.rect.collidepoint(pygame.mouse.get_pos())
        color = self.hover_color if hovered else self.base_color
        if not self.enabled:
            color = (120, 120, 120)

        fill = pygame.Rect(self.rect)
        pygame.draw.rect(screen, color, fill, border_radius=8)
        pygame.draw.rect(screen, (60, 40, 20), fill, width=2, border_radius=8)

        if self.icon is not None:
            screen.blit(self.icon, (fill.x + 6, fill.y + 6))
            text_x = fill.x + 6 + self.icon.get_width() + 6
        else:
            text_x = fill.x

        if self.label and self.font:
            txt = self.font.render(self.label, True, (50, 30, 10))
            max_width = max(8, fill.w - (text_x - fill.x) - 12)
            if txt.get_width() > max_width:
                fitted_size = max(12, int(self.font.get_height() * max_width / txt.get_width()))
                fitted_font = pygame.font.SysFont("Arial", fitted_size, bold=True)
                txt = fitted_font.render(self.label, True, (50, 30, 10))
            tx = fill.centerx - txt.get_width() // 2
            screen.blit(txt, (tx, fill.y + (fill.h - txt.get_height()) // 2))
