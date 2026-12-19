"""
button.py
Buttons with hover lift, press feedback, a soft gloss and cached auto-fit text.
IngredientButton shows an ingredient icon, its name and a key-number badge.
"""

import pygame

_FONT_CACHE = {}
_GLOSS_CACHE = {}


def _font(size, bold=True):
    key = (size, bold)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = pygame.font.SysFont("Arial", size, bold=bold)
    return _FONT_CACHE[key]


def _gloss(w, h):
    """Light highlight over the top half of a button (cached per size)."""
    key = (w, h)
    if key not in _GLOSS_CACHE:
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(surf, (255, 255, 255, 60), (4, 3, w - 8, h // 2 - 2), border_radius=8)
        _GLOSS_CACHE[key] = surf
    return _GLOSS_CACHE[key]


class Button:
    RADIUS = 10
    PRESS_MS = 130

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
        self.pressed_at = -1000

    def press(self):
        """Trigger the press animation (also used for keyboard shortcuts)."""
        self.pressed_at = pygame.time.get_ticks()

    def handle_event(self, event):
        """Return True if this button was clicked."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.enabled and self.rect.collidepoint(*event.pos):
                self.press()
                return True
        return False

    # -- shared look ------------------------------------------------------
    def _face_rect(self):
        pressed = pygame.time.get_ticks() - self.pressed_at < self.PRESS_MS
        hovered = self.enabled and self.rect.collidepoint(pygame.mouse.get_pos())
        dy = 2 if pressed else (-2 if hovered else 0)
        return self.rect.move(0, dy), hovered, pressed

    def _draw_face(self, screen):
        face, hovered, pressed = self._face_rect()
        color = self.hover_color if hovered else self.base_color
        if not self.enabled:
            color = (110, 110, 118)
        pygame.draw.rect(screen, (22, 16, 10), self.rect.move(0, 4), border_radius=self.RADIUS)
        pygame.draw.rect(screen, color, face, border_radius=self.RADIUS)
        screen.blit(_gloss(face.w, face.h), face.topleft)
        pygame.draw.rect(screen, (60, 40, 20), face, width=2, border_radius=self.RADIUS)
        return face

    def draw(self, screen):
        face = self._draw_face(screen)
        text_x, avail = face.x, face.w - 12
        if self.icon is not None:
            screen.blit(self.icon, (face.x + 6, face.centery - self.icon.get_height() // 2))
            text_x = face.x + 12 + self.icon.get_width()
            avail = face.right - text_x - 8

        if self.label:
            font = self.font or _font(18)
            size = int(font.get_height() * 0.8)                 # approx. point size of this font
            txt = font.render(self.label, True, (40, 25, 10) if self.enabled else (200, 200, 205))
            if txt.get_width() > avail:                         # shrink to fit
                for fs in range(size, 9, -1):
                    font = _font(fs)
                    txt = font.render(self.label, True, (40, 25, 10) if self.enabled else (200, 200, 205))
                    if txt.get_width() <= avail:
                        break
            cx = text_x + (face.right - text_x) // 2 if self.icon is not None else face.centerx
            screen.blit(txt, (cx - txt.get_width() // 2, face.centery - txt.get_height() // 2))


class IngredientButton(Button):
    """Big square-ish button: icon on top, name below, key badge in the corner."""

    def __init__(self, x, y, w, h, name, key, icon):
        super().__init__(x, y, w, h, name, icon=icon)
        self.key = key

    def draw(self, screen):
        face = self._draw_face(screen)
        screen.blit(self.icon, (face.centerx - self.icon.get_width() // 2,
                                face.y + 8 + (34 - self.icon.get_height()) // 2))
        font = _font(16)
        txt = font.render(self.label, True, (40, 25, 10))
        screen.blit(txt, (face.centerx - txt.get_width() // 2, face.bottom - txt.get_height() - 8))
        # key badge
        pygame.draw.circle(screen, (45, 32, 20), (face.x + 15, face.y + 15), 11)
        k = _font(14).render(self.key, True, (255, 225, 140))
        screen.blit(k, (face.x + 15 - k.get_width() // 2, face.y + 15 - k.get_height() // 2))
