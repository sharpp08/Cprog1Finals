"""
effects.py
Juice: floating text, sparkles, flying coins, screen shake, flash and banners.
All effects are drawn by one Effects manager so the game code stays simple.
"""

import math
import random

import pygame

W, H = 960, 640


def render_outline(font, text, color, outline=(30, 20, 10), width=2):
    """Text with a dark outline so it stays readable on any background."""
    base = font.render(text, True, color)
    edge = font.render(text, True, outline)
    w, h = base.get_size()
    surf = pygame.Surface((w + 2 * width, h + 2 * width), pygame.SRCALPHA)
    for dx in range(-width, width + 1):
        for dy in range(-width, width + 1):
            if dx or dy:
                surf.blit(edge, (width + dx, width + dy))
    surf.blit(base, (width, width))
    return surf


def _ease_out(p):
    return 1 - (1 - p) ** 3


class Effects:
    def __init__(self, assets):
        self.assets = assets
        self._fonts = {}
        self.items = []
        self.banners = []
        self.on_coin = None           # called when a flying coin lands
        self.shake_time = self.shake_total = self.shake_mag = 0.0
        self.flash_time = self.flash_total = 0.0
        self.flash_color = (220, 40, 40)
        self.flash_alpha = 110
        # user toggles (set from Settings by Game.apply_settings)
        self.particles_on = True
        self.shake_on = True
        self.text_on = True

    def clear(self):
        self.items.clear()
        self.banners.clear()
        self.shake_time = self.flash_time = 0.0

    def font(self, size):
        if size not in self._fonts:
            self._fonts[size] = pygame.font.SysFont("Arial", size, bold=True)
        return self._fonts[size]

    # ----------------- spawners -----------------
    def text(self, s, x, y, color=(255, 255, 255), size=26, life=1.1, rise=48):
        if not self.text_on:
            return
        surf = render_outline(self.font(size), s, color)
        self.items.append(dict(kind="text", surf=surf, x=x, y=y, t=0.0, life=life, rise=rise))

    def icon(self, name, x, y, size=36, life=1.2, rise=30):
        surf = self.assets.fit(name, size, size).copy()
        self.items.append(dict(kind="icon", surf=surf, x=x, y=y, t=0.0, life=life, rise=rise))

    def burst(self, x, y, colors, n=16, speed=(80, 230), life=(0.4, 0.9), gravity=280, size=(3, 6)):
        if not self.particles_on:
            return
        for _ in range(n):
            a = random.uniform(0, math.tau)
            sp = random.uniform(*speed)
            self.items.append(dict(
                kind="spark", x=x, y=y, vx=math.cos(a) * sp, vy=math.sin(a) * sp - 70,
                g=gravity, t=0.0, life=random.uniform(*life),
                color=random.choice(colors), size=random.uniform(*size)))

    def stars(self, x, y, n=6):
        if not self.particles_on:
            return
        for _ in range(n):
            a = random.uniform(0, math.tau)
            sp = random.uniform(60, 190)
            sz = random.randint(14, 24)
            self.items.append(dict(
                kind="star", surf=self.assets.fit("ui_star", sz, sz).copy(), x=x, y=y,
                vx=math.cos(a) * sp, vy=math.sin(a) * sp - 90, g=240,
                t=0.0, life=random.uniform(0.6, 1.0)))

    def coins(self, x, y, target, n=4):
        for _ in range(n):
            self.items.append(dict(
                kind="coin", sx=x + random.uniform(-14, 14), sy=y + random.uniform(-10, 10),
                tx=target[0], ty=target[1], delay=random.uniform(0.0, 0.25),
                t=0.0, dur=0.7))

    def shake(self, mag=8, dur=0.35):
        if not self.shake_on:
            return
        self.shake_mag, self.shake_time, self.shake_total = mag, dur, dur

    def flash(self, color=(220, 40, 40), dur=0.35, alpha=110):
        self.flash_color, self.flash_time, self.flash_total, self.flash_alpha = color, dur, dur, alpha

    def banner(self, text, color=(255, 225, 115), life=1.8, sub=None):
        self.banners.append(dict(
            surf=render_outline(self.font(56), text, color, width=3),
            sub=render_outline(self.font(22), sub, (235, 235, 235)) if sub else None,
            t=0.0, life=life))

    # ----------------- update -----------------
    def update(self, dt):
        alive = []
        for it in self.items:
            kind = it["kind"]
            if kind == "coin":
                if it["delay"] > 0:
                    it["delay"] -= dt
                    alive.append(it)
                    continue
                it["t"] += dt
                if it["t"] >= it["dur"]:
                    if self.on_coin:
                        self.on_coin()
                    continue
            else:
                it["t"] += dt
                if it["t"] >= it["life"]:
                    continue
                if kind in ("spark", "star"):
                    it["x"] += it["vx"] * dt
                    it["y"] += it["vy"] * dt
                    it["vy"] += it["g"] * dt
            alive.append(it)
        self.items = alive

        for b in self.banners:
            b["t"] += dt
        self.banners = [b for b in self.banners if b["t"] < b["life"]]
        self.shake_time = max(0.0, self.shake_time - dt)
        self.flash_time = max(0.0, self.flash_time - dt)

    def offset(self):
        if self.shake_time <= 0:
            return 0, 0
        m = self.shake_mag * (self.shake_time / self.shake_total)
        return random.randint(-int(m), int(m)), random.randint(-int(m), int(m))

    # ----------------- draw -----------------
    @staticmethod
    def _fade(p):
        return 255 if p < 0.6 else int(255 * max(0.0, 1 - (p - 0.6) / 0.4))

    def draw(self, screen):
        for it in self.items:
            kind = it["kind"]
            if kind in ("text", "icon"):
                p = it["t"] / it["life"]
                surf = it["surf"]
                surf.set_alpha(self._fade(p))
                y = it["y"] - it["rise"] * _ease_out(p)
                screen.blit(surf, (int(it["x"] - surf.get_width() / 2), int(y - surf.get_height() / 2)))
            elif kind == "spark":
                p = it["t"] / it["life"]
                r = max(1, int(it["size"] * (1 - p * 0.7)))
                pygame.draw.circle(screen, it["color"], (int(it["x"]), int(it["y"])), r)
            elif kind == "star":
                p = it["t"] / it["life"]
                surf = it["surf"]
                surf.set_alpha(self._fade(p))
                screen.blit(surf, (int(it["x"] - surf.get_width() / 2), int(it["y"] - surf.get_height() / 2)))
            elif kind == "coin":
                p = max(0.0, it["t"] / it["dur"]) if it["delay"] <= 0 else 0.0
                e = p * p * (3 - 2 * p)
                x = it["sx"] + (it["tx"] - it["sx"]) * e
                y = it["sy"] + (it["ty"] - it["sy"]) * e - math.sin(math.pi * p) * 50
                coin = self.assets.fit("ui_coin", 22, 22)
                screen.blit(coin, (int(x - 11), int(y - 11)))

    def draw_overlay(self, screen):
        if self.flash_time > 0:
            a = int(self.flash_alpha * (self.flash_time / self.flash_total))
            veil = pygame.Surface((W, H), pygame.SRCALPHA)
            veil.fill((*self.flash_color, a))
            screen.blit(veil, (0, 0))

        for b in self.banners:
            t, life = b["t"], b["life"]
            slide = _ease_out(min(1.0, t / 0.35))
            alpha = 255 if t < life - 0.4 else int(255 * max(0.0, (life - t) / 0.4))
            band = pygame.Surface((W, 110), pygame.SRCALPHA)
            band.fill((10, 12, 18, int(170 * alpha / 255)))
            screen.blit(band, (0, 220))
            surf = b["surf"]
            surf.set_alpha(alpha)
            cx = W / 2 + (1 - slide) * -W * 0.6
            ty = 238 if b["sub"] else 250
            screen.blit(surf, (int(cx - surf.get_width() / 2), ty))
            if b["sub"]:
                b["sub"].set_alpha(alpha)
                screen.blit(b["sub"], (int(cx - b["sub"].get_width() / 2), ty + surf.get_height() - 2))
