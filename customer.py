"""
customer.py
A customer who walks in from the street, waits at a counter slot with an order,
and has a patience bar that shrinks over time.
"""

import pygame
from order import Order, INGREDIENT_SPRITE

CUSTOMER_SPRITES = [f"customer_{i}" for i in range(8)]


class Customer:
    def __init__(self, assets, slot_x, slot_y, level, patience_bonus, max_ingredients):
        self.assets = assets
        self.sprite_name = __import__("random").choice(CUSTOMER_SPRITES)
        self.surface = assets.load(self.sprite_name)
        self.slot_x = slot_x
        self.slot_y = slot_y          # feet baseline at counter

        # spawn off-screen left (street entrance)
        self.x = -self.surface.get_width() - 10
        self.y = slot_y - self.assets.baseline(self.sprite_name)

        # patience: base shrinks with level, shop bonus lengthens it
        base_patience = max(8.0, 30.0 - (level - 1) * 3.0)
        self.patience_max = base_patience * patience_bonus
        self.patience = self.patience_max
        self.max_ingredients = max_ingredients
        self.level = level

        self.state = "walking"        # walking -> waiting -> leaving -> gone
        self.order = None             # assigned on arrival
        self.leaving = False          # walks back out after being served / timeout
        self.anim_timer = 0.0
        self.expression = "neutral"   # neutral, happy, angry, celebration


    @property
    def at_slot(self):
        return abs(self.x - self.slot_x) < 2

    def update(self, dt, speed=140.0):
        self.anim_timer += dt
        if self.state == "walking" or self.state == "leaving":
            target = -self.surface.get_width() - 10 if self.state == "leaving" else self.slot_x
            if self.state == "leaving":
                target = -self.surface.get_width() - 10
            direction = 1 if self.slot_x > self.x and not self.leaving else (-1 if self.state == "leaving" else 1)
            if not self.leaving and self.x < self.slot_x:
                self.x += speed * dt
                direction = 1
                if self.x >= self.slot_x:
                    self.x = self.slot_x
                    self.state = "waiting"
                    self.order = Order(self.level, self.max_ingredients)
            elif self.leaving:
                self.x -= speed * dt
                if self.x <= -self.surface.get_width() - 10:
                    self.state = "gone"
            self.y = (self.slot_y - self.assets.baseline(self.sprite_name)) + int(3 * __import__("math").sin(self.anim_timer * 6))
        elif self.state == "waiting":
            self.patience -= dt
            if self.patience <= 0:
                self.patience = 0
                self.leaving = True
                self.expression = "angry"
                self.state = "leaving"

    def draw(self, screen, show_order_bubble, ui):
        if self.state == "gone":
            return
        screen.blit(self.surface, (int(self.x), int(self.y)))
        cx = self.x + self.surface.get_width() // 2
        top = self.y - 14

        # patience bar (green progress bar sprite, shrinks and turns red)
        if self.state == "waiting" and self.patience > 0:
            self._draw_patience_bar(screen, cx, top)

        # order bubble listing ingredients
        if show_order_bubble and self.order and self.state == "waiting":
            self._draw_order(screen, cx, top - 8)

    def _draw_patience_bar(self, screen, cx, top):
        bar = self.assets.load("ui_progress_bar")
        bw, bh = bar.get_size()
        bar_x = cx - bw // 2
        # mask off the depleted part: blit bar then fill depleted area with red
        ratio = self.patience / self.patience_max
        screen.blit(bar, (bar_x, top - bh))
        # turn the remaining tip red as patience drains
        if ratio < 0.35:
            overlay = pygame.Surface(bar.get_size(), pygame.SRCALPHA)
            pygame.draw.rect(overlay, (200, 40, 40, 90), overlay.get_rect())
            screen.blit(overlay, (bar_x, top - bh))
        # shrink marker: dim the lost portion
        lost_x = bar_x + int(bw * ratio)
        dim = pygame.Surface((bw - int(bw * ratio), bh), pygame.SRCALPHA)
        dim.fill((40, 40, 40, 130))
        screen.blit(dim, (lost_x, top - bh))

    def _draw_order(self, screen, cx, top):
        # Professional Restaurant Order Card with border, shadow, and icon sequence
        icons = [self.assets.load(INGREDIENT_SPRITE[name]) for name in self.order.ingredients]
        icon_size = 24
        icon_gap = 6
        padding = 14
        bubble_width = max(130, padding * 2 + len(icons) * icon_size + max(0, len(icons) - 1) * icon_gap)
        bubble_height = 54

        bx = int(cx - bubble_width // 2)
        by = int(top - bubble_height - 18)
        bx = max(10, min(bx, screen.get_width() - bubble_width - 10))

        # Order card background
        card_rect = pygame.Rect(bx, by, bubble_width, bubble_height)
        pygame.draw.rect(screen, (20, 25, 35, 240), card_rect, border_radius=12)
        pygame.draw.rect(screen, (255, 215, 100), card_rect, width=2, border_radius=12)

        content_width = len(icons) * icon_size + max(0, len(icons) - 1) * icon_gap
        x = bx + (bubble_width - content_width) // 2
        y = by + (bubble_height - icon_size) // 2
        for icon in icons:
            scaled = pygame.transform.smoothscale(icon, (icon_size, icon_size))
            screen.blit(scaled, (x, y))
            x += icon_size + icon_gap
