import json
import os
import pygame

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")

DEFAULT_SETTINGS = {
    "master_volume": 1.0,
    "music_volume": 0.8,
    "sfx_volume": 1.0,
    "muted": False,
    "fullscreen": False,
    "particles": True,
    "screen_shake": True,
    "floating_text": True,
    "ui_scale": 1.0,
}

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                config = DEFAULT_SETTINGS.copy()
                config.update(data)
                return config
        except Exception:
            pass
    return DEFAULT_SETTINGS.copy()

def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
    except Exception:
        pass

class Settings:
    def __init__(self):
        self.data = load_settings()

    def get(self, key):
        return self.data.get(key, DEFAULT_SETTINGS.get(key))

    def set(self, key, val):
        self.data[key] = val
        save_settings(self.data)
        self.apply()

    def apply(self):
        # Apply audio volumes
        master = 0.0 if self.data["muted"] else self.data["master_volume"]
        music = self.data["music_volume"] * master
        sfx = self.data["sfx_volume"] * master
        try:
            pygame.mixer.music.set_volume(music)
        except Exception:
            pass

class ToggleButton:
    def __init__(self, x, y, w, h, label, active, font):
        self.rect = pygame.Rect(x, y, w, h)
        self.label = label
        self.active = active
        self.font = font

    def draw(self, surface):
        bg_color = (60, 160, 90) if self.active else (180, 60, 60)
        pygame.draw.rect(surface, bg_color, self.rect, border_radius=8)
        pygame.draw.rect(surface, (255, 255, 255), self.rect, width=2, border_radius=8)
        status = "ON" if self.active else "OFF"
        txt = self.font.render(f"{self.label}: {status}", True, (255, 255, 255))
        surface.blit(txt, (self.rect.centerx - txt.get_width() // 2, self.rect.centery - txt.get_height() // 2))

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.active = not self.active
                return True
        return False

class Slider:
    def __init__(self, x, y, w, h, label, val, min_v=0.0, max_v=1.0, font=None):
        self.rect = pygame.Rect(x, y, w, h)
        self.label = label
        self.val = max(min_v, min(max_v, val))
        self.min_v = min_v
        self.max_v = max_v
        self.font = font
        self.dragging = False

    def draw(self, surface):
        # Label
        lbl = self.font.render(f"{self.label}: {int(self.val * 100)}%", True, (240, 230, 210))
        surface.blit(lbl, (self.rect.x, self.rect.y - 22))

        # Track
        track_rect = pygame.Rect(self.rect.x, self.rect.y + 10, self.rect.width, 10)
        pygame.draw.rect(surface, (50, 50, 60), track_rect, border_radius=5)
        pygame.draw.rect(surface, (255, 215, 0), track_rect, width=1, border_radius=5)

        # Fill
        fill_w = int(self.rect.width * ((self.val - self.min_v) / (self.max_v - self.min_v)))
        if fill_w > 0:
            fill_rect = pygame.Rect(self.rect.x, self.rect.y + 10, fill_w, 10)
            pygame.draw.rect(surface, (255, 215, 0), fill_rect, border_radius=5)

        # Handle
        handle_x = self.rect.x + fill_w
        pygame.draw.circle(surface, (255, 255, 255), (handle_x, self.rect.y + 15), 10)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos) or pygame.Rect(self.rect.x, self.rect.y - 5, self.rect.width, self.rect.height + 15).collidepoint(event.pos):
                self.dragging = True
                self._update_val(event.pos[0])
                return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._update_val(event.pos[0])
            return True
        return False

    def _update_val(self, mx):
        rel = max(0.0, min(1.0, (mx - self.rect.x) / self.rect.width))
        self.val = self.min_v + rel * (self.max_v - self.min_v)
