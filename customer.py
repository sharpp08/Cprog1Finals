"""
customer.py
A customer who walks in from the street, waits at a counter slot with an order,
and has a patience bar that drains over time. Some guests are VIPs that pay double.
"""

import math
import random

import pygame
from order import Order, INGREDIENT_SPRITE

CUSTOMER_SPRITES = [f"customer_{i}" for i in range(8)]
SCREEN_W = 960

_SURF_CACHE = {}


def _soft_ellipse(w, h, color):
    key = ("ell", w, h, color)
    if key not in _SURF_CACHE:
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, color, surf.get_rect())
        _SURF_CACHE[key] = surf
    return _SURF_CACHE[key]


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


CUSTOMER_SCALE = 0.85


class Customer:
    def __init__(self, assets, slot_x, slot_y, level, patience_bonus, max_ingredients,
                 ingredient_tier=None, vip_chance=None):
        """patience_bonus: total patience multiplier (shop upgrade x level difficulty).
        ingredient_tier: 0..2 ingredient pool (defaults from level); vip_chance: 0..1."""
        self.assets = assets
        self.sprite_name = random.choice(CUSTOMER_SPRITES)
        raw = assets.load(self.sprite_name)
        self.surface = pygame.transform.smoothscale(
            raw, (int(raw.get_width() * CUSTOMER_SCALE), int(raw.get_height() * CUSTOMER_SCALE)))
        self.slot_x = slot_x          # centre x of the spot in front of the counter
        self.stand_x = slot_x - self.surface.get_width() / 2
        self.slot_y = slot_y          # feet baseline at counter
        self.lift = 0                 # extra height for the order bubble (set by main to avoid overlap)

        # spawn off-screen left (street entrance)
        self.x = -self.surface.get_width() - 10
        self.y = slot_y - self.assets.baseline(self.sprite_name) * CUSTOMER_SCALE

        self.level = level
        self.patience_bonus = patience_bonus
        self.max_ingredients = max_ingredients
        if ingredient_tier is None:
            ingredient_tier = min(level - 1, 2)
        if vip_chance is None:
            vip_chance = 0.18 if level >= 2 else 0.0
        self.ingredient_tier = ingredient_tier
        self.vip = random.random() < vip_chance

        self.patience_max = 20.0
        self.patience = self.patience_max
        self.state = "walking"        # walking -> waiting -> leaving -> gone
        self.order = None             # assigned on arrival
        self.timed_out = False        # set once when patience runs out
        self.frozen = False           # Time Freeze power-up active
        self.anim_t = random.random() * 6.0

    # ----------------- helpers -----------------
    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.surface.get_width(), self.surface.get_height())

    @property
    def center_x(self):
        return self.x + self.surface.get_width() / 2

    @property
    def patience_ratio(self):
        return self.patience / self.patience_max if self.patience_max else 0.0

    def leave(self):
        self.state = "leaving"

    def _arrive(self):
        self.x = self.stand_x
        self.state = "waiting"
        self.order = Order(self.ingredient_tier + 1, self.max_ingredients)
        n = len(self.order.ingredients)
        # more ingredients = more time; VIPs are pickier. Level difficulty is already
        # inside patience_bonus (levels.py patience_multiplier), so it is not applied twice.
        base = 9.0 + 3.0 * n
        if self.vip:
            base *= 0.85
        self.patience_max = base * self.patience_bonus
        self.patience = self.patience_max

    # ----------------- update -----------------
    def update(self, dt, speed=140.0):
        self.anim_t += dt
        if self.state == "walking":
            self.x += speed * dt
            if self.x >= self.stand_x:
                self._arrive()
        elif self.state == "waiting":
            if not self.frozen:
                self.patience -= dt
            if self.patience <= 0:
                self.patience = 0
                self.timed_out = True
                self.state = "leaving"
        elif self.state == "leaving":
            self.x -= speed * dt
            if self.x <= -self.surface.get_width() - 10:
                self.state = "gone"

    # ----------------- drawing -----------------
    def draw(self, screen, selected=False, built=None):
        """built: ingredients currently on the player's burger (only for the targeted customer)."""
        if self.state == "gone":
            return
        waiting = self.state == "waiting"
        bob = shake = 0.0
        if self.state in ("walking", "leaving"):
            bob = -abs(math.sin(self.anim_t * 12)) * 5
        elif waiting:
            bob = math.sin(self.anim_t * 3) * 1.5
            if self.patience_ratio < 0.25 and not self.frozen:
                shake = math.sin(self.anim_t * 45) * 2.5

        x = int(self.x + shake)
        y = int(self.y + bob)
        cx = int(self.center_x)

        # ground shadow
        screen.blit(_soft_ellipse(70, 14, (0, 0, 0, 70)), (cx - 35, int(self.slot_y) - 9))

        if waiting and selected:
            pulse = 0.5 + 0.5 * math.sin(self.anim_t * 6)
            ring = pygame.Surface((96, 26), pygame.SRCALPHA)
            pygame.draw.ellipse(ring, (255, 215, 80, int(150 + 90 * pulse)), ring.get_rect(), 4)
            screen.blit(ring, (cx - 48, int(self.slot_y) - 15))
        if self.vip and self.state != "leaving":
            glow = pygame.Surface((150, 170), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 215, 80, 40), (75, 90), 72)
            pygame.draw.circle(glow, (255, 215, 80, 40), (75, 90), 52)
            screen.blit(glow, (cx - 75, y - 5))

        screen.blit(self.surface, (x, y))

        if waiting and self.patience > 0:
            bar_y = y - 20
            self._draw_bar(screen, cx, bar_y)
            if self.order:
                self._draw_order(screen, cx, bar_y - 14 - self.lift, built)

    def _draw_bar(self, screen, cx, y):
        w, h = 96, 12
        x = cx - w // 2
        r = self.patience_ratio
        if self.frozen:
            color = (130, 205, 255)
        elif r > 0.5:
            color = _lerp((240, 200, 50), (90, 200, 60), (r - 0.5) / 0.5)
        else:
            color = _lerp((225, 60, 50), (240, 200, 50), r / 0.5)
        pygame.draw.rect(screen, (30, 25, 25), (x - 2, y - 2, w + 4, h + 4), border_radius=8)
        fill_w = max(4, int(w * r))
        pygame.draw.rect(screen, color, (x, y, fill_w, h), border_radius=6)
        pygame.draw.rect(screen, _lerp(color, (255, 255, 255), 0.45), (x + 2, y + 1, max(1, fill_w - 4), 3), border_radius=2)
        if self.vip:
            star = self.assets.fit("ui_star", 20, 20)
            screen.blit(star, (x + w + 4, y - 4))

    def _draw_order(self, screen, cx, bottom, built):
        names = self.order.ingredients
        isz, gap, pad = 26, 3, 10
        n = len(names)
        w = pad * 2 + n * isz + (n - 1) * gap
        h = isz + pad * 2
        bx = max(8, min(SCREEN_W - w - 8, cx - w // 2))
        by = bottom - 11 - h
        tx = max(bx + 16, min(bx + w - 16, cx))

        outline = (50, 35, 20)
        paper = (255, 250, 240)
        # tail first (outline polygon), then body, then the white tail over the seam
        pygame.draw.polygon(screen, outline, [(tx - 11, by + h), (tx + 11, by + h), (tx, by + h + 14)])
        pygame.draw.rect(screen, outline, (bx - 3, by - 3, w + 6, h + 6), border_radius=14)
        pygame.draw.rect(screen, paper, (bx, by, w, h), border_radius=12)
        pygame.draw.polygon(screen, paper, [(tx - 8, by + h), (tx + 8, by + h), (tx, by + h + 10)])
        pygame.draw.rect(screen, paper, (tx - 8, by + h - 4, 17, 5))

        ix = bx + pad
        for i, name in enumerate(names):
            icon = self.assets.fit(INGREDIENT_SPRITE[name], isz, isz)
            screen.blit(icon, (ix + (isz - icon.get_width()) // 2, by + pad + (isz - icon.get_height()) // 2))
            if built is not None and i < len(built):
                ok = built[i] == name
                pygame.draw.rect(screen, (60, 190, 80) if ok else (225, 70, 60),
                                 (ix, by + h - 6, isz, 3), border_radius=2)
            ix += isz + gap
