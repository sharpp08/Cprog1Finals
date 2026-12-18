"""
asset_manager.py
Loads every sprite from assets/sprites/ once, caches it as a pygame Surface
(convert_alpha), and applies the global scale factor from config.
Missing sprite files fall back to a colored rectangle so the game never crashes.
"""

import os
import json
import pygame

# ----------------- config (scale factor lives here) -----------------
SCALE = 1          # sprite scale factor; raise to 2 for big screens
ROOT = os.path.dirname(os.path.abspath(__file__))
SPRITE_DIR = os.path.join(ROOT, "assets", "sprites")
ATLAS_PATH = os.path.join(ROOT, "assets", "atlas.json")

# fallback colors used when a sprite file is missing
FALLBACK_COLORS = {
    "chef": (255, 255, 255), "customer": (255, 180, 90),
    "food": (160, 110, 60), "ui": (120, 120, 220),
    "bg": (70, 130, 200), "restaurant": (220, 90, 80),
    "furniture": (190, 140, 90),
}


class AssetManager:
    """Cache of all game sprites with scale + fallback support."""

    def __init__(self, scale=SCALE):
        self.scale = scale
        self.cache = {}          # name -> Surface
        self.atlas = {}
        if os.path.exists(ATLAS_PATH):
            try:
                with open(ATLAS_PATH, "r", encoding="utf-8") as f:
                    self.atlas = json.load(f)
            except Exception:
                self.atlas = {}

    def load(self, name, size_hint=(64, 96)):
        """Return a cached Surface for name; create fallback rectangle if missing."""
        if name in self.cache:
            return self.cache[name]

        # Special check for root bg.webp asset
        if name == "bg.webp":
            path = os.path.join(ROOT, "assets", "bg.webp")
            if os.path.exists(path):
                try:
                    surface = pygame.image.load(path)
                    if pygame.display.get_surface() is not None:
                        surface = surface.convert_alpha()
                    self.cache[name] = surface
                    return surface
                except Exception:
                    pass

        entry = self.atlas.get(name)
        surface = None
        if entry:
            filename = entry["file"].split("/")[-1]
            path = os.path.join(SPRITE_DIR, filename)
            if os.path.exists(path):
                try:
                    surface = pygame.image.load(path)
                    if pygame.display.get_surface() is not None:
                        surface = surface.convert_alpha()
                except Exception:
                    surface = None

        if surface is None:
            # Check direct sprite directory
            path = os.path.join(SPRITE_DIR, f"{name}.png")
            if os.path.exists(path):
                try:
                    surface = pygame.image.load(path)
                    if pygame.display.get_surface() is not None:
                        surface = surface.convert_alpha()
                except Exception:
                    surface = None

        if surface is None:
            print(f"[AssetManager] Missing sprite: {name!r} - using fallback rectangle")
            # Fallback colored rectangle (proportional to what the atlas says or size_hint)
            if entry and "size" in entry:
                w, h = entry["size"]
            else:
                w, h = size_hint
            surface = pygame.Surface((max(1, int(w)), max(1, int(h))), pygame.SRCALPHA)
            prefix = name.split("_")[0]
            color = FALLBACK_COLORS.get(prefix, (150, 150, 150))
            surface.fill(color)

        if self.scale != 1:
            surface = pygame.transform.smoothscale(
                surface, (max(1, int(surface.get_width() * self.scale)),
                          max(1, int(surface.get_height() * self.scale))))

        self.cache[name] = surface
        return surface

    def baseline(self, name):
        """Y offset of the feet baseline within the (scaled) sprite."""
        entry = self.atlas.get(name)
        if not entry:
            return self.load(name).get_height()
        bl = entry.get("baseline", entry.get("size", [0, 96])[1])
        return int(bl * self.scale)

