"""
level_map.py
Candy Crush style level map (60 levels) with smooth vertical scrolling,
winding path, node states (locked / current / cleared + stars) and a level popup card.
"""

import json
import math
import os

import pygame

from button import Button
from levels import get_level_config

CAMPAIGN_SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "progress.json")
NUM_LEVELS = 60

REGIONS = [
    {"id": 1, "name": "World 1 - Beginner Kitchen", "levels": range(1, 11), "bg": "bg_town", "color": (90, 180, 110), "desc": "Cozy kitchen, warm colors, and beginner orders."},
    {"id": 2, "name": "World 2 - Park Cafe", "levels": range(11, 21), "bg": "bg_park", "color": (80, 150, 210), "desc": "Busy restaurant counters and faster customers."},
    {"id": 3, "name": "World 3 - Advanced Diner", "levels": range(21, 31), "bg": "bg_city", "color": (160, 100, 220), "desc": "Professional kitchen environment with complex burgers."},
    {"id": 4, "name": "World 4 - Rush Hour Arena", "levels": range(31, 41), "bg": "bg_town", "color": (230, 140, 70), "desc": "Crowded restaurant and high-speed challenges."},
    {"id": 5, "name": "World 5 - Master Restaurant", "levels": range(41, 51), "bg": "bg_park", "color": (220, 80, 90), "desc": "Premium restaurant with strict timing requirements."},
    {"id": 6, "name": "World 6 - Burger Championship", "levels": range(51, 61), "bg": "bg_city", "color": (255, 215, 0), "desc": "Championship arena! The ultimate burger test."},
]


def get_region_for_level(lvl):
    for r in REGIONS:
        if lvl in r["levels"]:
            return r
    return REGIONS[0]


def _default_progress():
    return {
        "max_unlocked": 1,
        "coins": 20,
        "upgrades": {"patience": 1.0, "tips": 1.0},
        "freeze_charges": 0,
        "max_hearts": 3,
        "high_score": 0,
        "levels": {str(i): {"stars": 0, "high_score": 0} for i in range(1, NUM_LEVELS + 1)},
    }


def load_progress():
    """Always returns a complete progress dict (missing keys are filled with defaults)."""
    data = _default_progress()
    try:
        if os.path.exists(CAMPAIGN_SAVE_FILE):
            with open(CAMPAIGN_SAVE_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if isinstance(saved, dict):
                for key, val in saved.items():
                    if key == "levels" and isinstance(val, dict):
                        data["levels"].update(val)
                    elif key == "upgrades" and isinstance(val, dict):
                        data["upgrades"].update(val)
                    else:
                        data[key] = val
    except (OSError, ValueError):
        pass
    return data


def save_progress(data):
    try:
        with open(CAMPAIGN_SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class LevelMap:
    TOP_BAR = 72
    POPUP_W, POPUP_H = 520, 440
    REGION_GAP = 50                 # extra vertical room between worlds for the world banner

    def __init__(self, screen_width, screen_height, font_sm, font_md, font_lg, assets):
        self.sw = screen_width
        self.sh = screen_height
        self.font_sm = font_sm
        self.font_md = font_md
        self.font_lg = font_lg
        self.assets = assets
        self.data = load_progress()
        self.scroll_y = 0.0
        self.target_scroll_y = 0.0
        self.total_map_height = 6800
        self.nodes = {}
        self.generate_nodes()
        self.selected_level = None
        self.popup_active = False
        self.t = 0.0

        # drag-scrolling (left button with a small dead-zone so clicks still select levels)
        self._press_pos = None
        self._press_scroll = 0.0
        self._drag_moved = False
        self.dragging = False                 # right-button drag
        self.drag_start_y = 0
        self.drag_start_scroll = 0.0

        self._bands = {}
        self._dim_stars = {}
        self.btn_back = Button(20, 16, 120, 40, "<- MENU", font=self.font_sm)
        self.btn_shop = Button(self.sw - 140, 16, 120, 40, "SHOP", font=self.font_sm)

        pw, ph = self.POPUP_W, self.POPUP_H
        self.popup_rect = pygame.Rect((self.sw - pw) // 2, (self.sh - ph) // 2, pw, ph)
        px, py = self.popup_rect.topleft
        self.btn_close = Button(px + pw - 50, py + 15, 36, 36, "X", font=self.font_sm)
        self.btn_play = Button(px + 60, py + ph - 75, pw - 120, 48, "PLAY", font=self.font_md)

        self.focus_on_level(self.data.get("max_unlocked", 1))

    # ----------------------------------------------------------------- layout
    def generate_nodes(self):
        start_y = 220
        spacing_y = 105
        center_x = self.sw // 2
        for i in range(1, NUM_LEVELS + 1):
            offset_x = int(math.sin(i * 0.35) * 230 + math.cos(i * 0.18) * 70)
            world_idx = (i - 1) // 10
            self.nodes[i] = {"level": i, "x": center_x + offset_x,
                             "y": start_y + (i - 1) * spacing_y + world_idx * self.REGION_GAP,
                             "region": get_region_for_level(i), "is_boss": (i % 10 == 0)}

    def _max_scroll(self):
        return max(0, self.total_map_height - self.sh)

    def _clamp_scroll(self, v):
        return max(0, min(self._max_scroll(), v))

    def focus_on_level(self, lvl):
        if lvl in self.nodes:
            self.target_scroll_y = self._clamp_scroll(self.nodes[lvl]["y"] - self.sh // 2)
            self.scroll_y = self.target_scroll_y

    def _level_info(self, lvl):
        return self.data.get("levels", {}).get(str(lvl), {"stars": 0, "high_score": 0})

    # ------------------------------------------------------------------ input
    def handle_event(self, event, game):
        if self.popup_active:
            self._handle_popup(event, game)
            return

        if self.btn_back.handle_event(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            game.sfx.play("click")
            game.state = "menu"
            return
        if self.btn_shop.handle_event(event):
            game.sfx.play("click")
            game.open_shop("level_select")
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F9:
            self._debug_unlock_all(game)
            return

        if event.type == pygame.MOUSEWHEEL:
            self.target_scroll_y = self._clamp_scroll(self.target_scroll_y - event.y * 60)

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                self._press_pos = event.pos
                self._press_scroll = self.scroll_y
                self._drag_moved = False
            elif event.button == 3:
                self.dragging = True
                self.drag_start_y = event.pos[1]
                self.drag_start_scroll = self.scroll_y

        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1 and self._press_pos is not None:
                if not self._drag_moved:
                    self._click_node(event.pos, game)
                self._press_pos = None
            elif event.button == 3:
                self.dragging = False

        elif event.type == pygame.MOUSEMOTION:
            if self._press_pos is not None:
                dy = event.pos[1] - self._press_pos[1]
                if self._drag_moved or abs(dy) > 6:
                    self._drag_moved = True
                    self.target_scroll_y = self._clamp_scroll(self._press_scroll - dy)
                    self.scroll_y = self.target_scroll_y
            elif self.dragging:
                dy = event.pos[1] - self.drag_start_y
                self.target_scroll_y = self._clamp_scroll(self.drag_start_scroll - dy)
                self.scroll_y = self.target_scroll_y

        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.target_scroll_y = self._clamp_scroll(self.target_scroll_y - 120)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.target_scroll_y = self._clamp_scroll(self.target_scroll_y + 120)
            elif event.key == pygame.K_HOME:
                self.focus_on_level(self.data.get("max_unlocked", 1))
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.open_popup(min(self.data.get("max_unlocked", 1), NUM_LEVELS), game)

    def _click_node(self, pos, game):
        mx, my = pos
        if my < self.TOP_BAR:
            return
        world_y = my + self.scroll_y
        max_unlocked = self.data.get("max_unlocked", 1)
        for lvl, node in self.nodes.items():
            radius = 34 if node["is_boss"] else 26
            if math.hypot(mx - node["x"], world_y - node["y"]) <= radius + 4:
                if lvl <= max_unlocked:
                    self.open_popup(lvl, game)
                else:
                    game.sfx.play("buzz")
                    game.fx.text("Level Locked!", mx, my - 20, (255, 100, 90), size=20, life=0.8, rise=25)
                return

    def open_popup(self, lvl, game):
        self.selected_level = lvl
        self.popup_active = True
        game.sfx.play("click")

    def _handle_popup(self, event, game):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.popup_active = False
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._start_selected(game)
            return
        if self.btn_close.handle_event(event):
            self.popup_active = False
        elif self.btn_play.handle_event(event):
            self._start_selected(game)
        elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
              and not self.popup_rect.collidepoint(event.pos)):
            self.popup_active = False

    def _start_selected(self, game):
        self.popup_active = False
        game.start_campaign_level(self.selected_level)

    def _debug_unlock_all(self, game):
        """Developer shortcut (F9): unlock every level."""
        self.data["max_unlocked"] = NUM_LEVELS
        levels = self.data.setdefault("levels", {})
        for i in range(1, NUM_LEVELS + 1):
            entry = levels.setdefault(str(i), {"stars": 0, "high_score": 0})
            entry["stars"] = max(3, entry.get("stars", 0))
        save_progress(self.data)
        game.fx.banner("DEBUG: ALL LEVELS UNLOCKED!", (255, 215, 0), life=1.5)

    # ----------------------------------------------------------------- update
    def update(self, dt):
        self.t += dt
        self.scroll_y += (self.target_scroll_y - self.scroll_y) * min(1.0, dt * 14)
        if abs(self.target_scroll_y - self.scroll_y) < 0.5:
            self.scroll_y = self.target_scroll_y

    # ------------------------------------------------------------------- draw
    def _region_span(self, idx):
        """World-space (top, bottom) of the background band for REGIONS[idx]."""
        first = self.nodes[REGIONS[idx]["levels"][0]]["y"]
        top = 0 if idx == 0 else first - 125
        if idx + 1 < len(REGIONS):
            bottom = self.nodes[REGIONS[idx + 1]["levels"][0]]["y"] - 125
        else:
            bottom = self.total_map_height
        return top, bottom

    def _band(self, idx):
        if idx not in self._bands:
            top, bottom = self._region_span(idx)
            h = bottom - top
            color = REGIONS[idx]["color"]
            c1 = _lerp((18, 22, 32), color, 0.22)
            c2 = _lerp((18, 22, 32), color, 0.38)
            surf = pygame.Surface((self.sw, h))
            for y in range(h):
                pygame.draw.line(surf, _lerp(c1, c2, y / max(1, h - 1)), (0, y), (self.sw, y))
            # soft dotted pattern so the long map doesn't look flat
            dot = _lerp(c2, (255, 255, 255), 0.07)
            for yy in range(20, h, 46):
                for xx in range(((yy // 46) % 2) * 23 + 10, self.sw, 46):
                    pygame.draw.circle(surf, dot, (xx, yy), 3)
            self._bands[idx] = surf
        return self._bands[idx]

    def _dim_star(self, size):
        if size not in self._dim_stars:
            s = self.assets.fit("ui_star", size, size).copy()
            s.fill((60, 62, 74, 255), special_flags=pygame.BLEND_RGBA_MULT)
            self._dim_stars[size] = s
        return self._dim_stars[size]

    def _draw_stars(self, surf, cx, y, count, size, gap=2):
        full = self.assets.fit("ui_star", size, size)
        dim = self._dim_star(size)
        total_w = 3 * size + 2 * gap
        x = cx - total_w // 2
        for i in range(3):
            surf.blit(full if i < count else dim, (x + i * (size + gap), y))

    def draw(self, surf):
        scroll = int(self.scroll_y)
        max_unlocked = self.data.get("max_unlocked", 1)

        # --- region backgrounds + headers
        for idx, region in enumerate(REGIONS):
            top, bottom = self._region_span(idx)
            if bottom - scroll < 0 or top - scroll > self.sh:
                continue
            surf.blit(self._band(idx), (0, top - scroll))

        # --- path between consecutive levels
        for i in range(1, NUM_LEVELS):
            a, b = self.nodes[i], self.nodes[i + 1]
            ay, by = a["y"] - scroll, b["y"] - scroll
            if max(ay, by) < -20 or min(ay, by) > self.sh + 20:
                continue
            open_path = (i + 1) <= max_unlocked
            pygame.draw.line(surf, (24, 18, 12), (a["x"], ay), (b["x"], by), 16)
            pygame.draw.line(surf, (255, 222, 140) if open_path else (74, 78, 94), (a["x"], ay), (b["x"], by), 9)
        for i in range(1, NUM_LEVELS + 1):
            n = self.nodes[i]
            ny = n["y"] - scroll
            if -20 < ny < self.sh + 20:
                pygame.draw.circle(surf, (24, 18, 12), (n["x"], ny), 8)
                pygame.draw.circle(surf, (255, 222, 140) if i <= max_unlocked else (74, 78, 94), (n["x"], ny), 4)

        # --- world banners (over the path, under the nodes)
        for region in REGIONS:
            hy = self.nodes[region["levels"][0]]["y"] - 88 - scroll
            if -60 < hy < self.sh:
                self._draw_region_header(surf, region, hy)

        # --- nodes
        mouse = pygame.mouse.get_pos()
        for lvl, node in self.nodes.items():
            ny = node["y"] - scroll
            if ny < -60 or ny > self.sh + 60:
                continue
            hover = (not self.popup_active and mouse[1] > self.TOP_BAR and
                     math.hypot(mouse[0] - node["x"], mouse[1] - ny) <= (34 if node["is_boss"] else 26) + 4)
            self._draw_node(surf, lvl, node, ny, max_unlocked, hover)

        self._draw_top_bar(surf)

        hint = self.font_sm.render("Click a level to play   |   Scroll: mouse wheel, UP/DOWN or drag", True, (225, 220, 205))
        pill = pygame.Surface((hint.get_width() + 28, 30), pygame.SRCALPHA)
        pygame.draw.rect(pill, (8, 12, 18, 170), pill.get_rect(), border_radius=15)
        surf.blit(pill, (self.sw // 2 - pill.get_width() // 2, self.sh - 40))
        surf.blit(hint, (self.sw // 2 - hint.get_width() // 2, self.sh - 36))

        if self.popup_active:
            self._draw_popup(surf)

    def _draw_region_header(self, surf, region, y):
        w, h = 520, 44
        rect = pygame.Rect(self.sw // 2 - w // 2, int(y), w, h)
        pygame.draw.rect(surf, (20, 24, 34), rect, border_radius=14)
        pygame.draw.rect(surf, region["color"], rect, width=3, border_radius=14)
        txt = self.font_md.render(region["name"], True, (255, 240, 200))
        surf.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))

    def _draw_node(self, surf, lvl, node, ny, max_unlocked, hover):
        info = self._level_info(lvl)
        stars = info.get("stars", 0)
        locked = lvl > max_unlocked
        current = (lvl == max_unlocked and stars == 0)
        boss = node["is_boss"]
        r = (34 if boss else 26) + (3 if hover and not locked else 0)
        x = node["x"]
        region_color = node["region"]["color"]

        pygame.draw.ellipse(surf, (10, 8, 6), (x - r, ny + r - 10, r * 2, 16))

        if locked:
            fill, ring = (84, 88, 102), (50, 52, 62)
        elif current:
            fill, ring = (255, 205, 80), (255, 245, 200)
        else:
            fill, ring = _lerp(region_color, (255, 255, 255), 0.1), (255, 245, 200)

        if current:
            pulse = 0.5 + 0.5 * math.sin(self.t * 5)
            glow = pygame.Surface((r * 4, r * 4), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 225, 120, int(60 + 80 * pulse)), (r * 2, r * 2), int(r + 8 + 6 * pulse))
            surf.blit(glow, (x - r * 2, ny - r * 2))

        pygame.draw.circle(surf, (28, 20, 12), (x, ny), r + 4)
        pygame.draw.circle(surf, ring, (x, ny), r + 1)
        pygame.draw.circle(surf, fill, (x, ny), r - 3)
        pygame.draw.circle(surf, _lerp(fill, (255, 255, 255), 0.35), (x - r // 4, ny - r // 3), max(3, r // 4))

        if locked:
            self._draw_lock(surf, x, ny)
        else:
            font = self.font_lg if boss else self.font_md
            txt = font.render(str(lvl), True, (45, 28, 10) if current else (255, 255, 255))
            shadow = font.render(str(lvl), True, (20, 14, 8))
            if not current:
                surf.blit(shadow, (x - txt.get_width() // 2 + 1, ny - txt.get_height() // 2 + 2))
            surf.blit(txt, (x - txt.get_width() // 2, ny - txt.get_height() // 2))

        if boss:
            tag = self.font_sm.render("BOSS", True, (255, 120, 100))
            surf.blit(tag, (x - tag.get_width() // 2, ny - r - 24))
        if not locked and stars > 0:
            self._draw_stars(surf, x, ny + r + 4, stars, 16)

    @staticmethod
    def _draw_lock(surf, x, y):
        pygame.draw.arc(surf, (205, 208, 220), pygame.Rect(x - 8, y - 17, 16, 20), 0, math.pi, 4)
        pygame.draw.rect(surf, (205, 208, 220), (x - 11, y - 4, 22, 17), border_radius=4)
        pygame.draw.circle(surf, (70, 72, 86), (x, y + 4), 3)

    def _draw_top_bar(self, surf):
        bar = pygame.Surface((self.sw, self.TOP_BAR), pygame.SRCALPHA)
        bar.fill((20, 28, 36, 235))
        surf.blit(bar, (0, 0))
        pygame.draw.line(surf, (255, 205, 90), (0, self.TOP_BAR - 1), (self.sw, self.TOP_BAR - 1), 2)
        title = self.font_lg.render("LEVEL MAP", True, (255, 225, 115))
        surf.blit(title, (self.sw // 2 - title.get_width() // 2, 16))

        coin = self.assets.fit("ui_coin", 26, 26)
        cx = self.sw - 290
        surf.blit(coin, (cx, 22))
        surf.blit(self.font_md.render(str(self.data.get("coins", 0)), True, (255, 220, 100)), (cx + 34, 22))

        done = sum(1 for i in range(1, NUM_LEVELS + 1) if self._level_info(i).get("stars", 0) > 0)
        prog = self.font_sm.render(f"Cleared {done}/{NUM_LEVELS}", True, (200, 215, 230))
        surf.blit(prog, (170, 27))

        self.btn_back.draw(surf)
        self.btn_shop.draw(surf)

    def _draw_popup(self, surf):
        lvl = self.selected_level
        cfg = get_level_config(lvl)
        region = get_region_for_level(lvl)
        info = self._level_info(lvl)

        dim = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 175))
        surf.blit(dim, (0, 0))

        p = self.popup_rect
        pygame.draw.rect(surf, (30, 38, 52), p, border_radius=16)
        pygame.draw.rect(surf, (255, 215, 100), p, width=3, border_radius=16)

        title_txt = f"BOSS LEVEL {lvl}" if cfg["is_boss"] else f"LEVEL {lvl}"
        title = self.font_lg.render(title_txt, True, (255, 110, 95) if cfg["is_boss"] else (255, 225, 115))
        surf.blit(title, (p.centerx - title.get_width() // 2, p.y + 20))
        sub = self.font_sm.render(region["name"], True, region["color"])
        surf.blit(sub, (p.centerx - sub.get_width() // 2, p.y + 68))

        self._draw_stars(surf, p.centerx, p.y + 98, info.get("stars", 0), 36, gap=6)

        goal_lbl = self.font_sm.render("GOAL", True, (150, 158, 170))
        surf.blit(goal_lbl, (p.centerx - goal_lbl.get_width() // 2, p.y + 150))
        goal = self.font_md.render(cfg["goal_desc"], True, (130, 235, 150))
        surf.blit(goal, (p.centerx - goal.get_width() // 2, p.y + 172))

        lines = [
            f"Customers at once: {cfg['max_customers']}",
            f"Burger size: up to {cfg['max_ingredients']} ingredients",
            f"Customer patience: {int(cfg['patience_multiplier'] * 100)}%",
            f"VIP guests: {int(cfg['vip_chance'] * 100)}% of customers",
            f"Best score: {info.get('high_score', 0)}",
        ]
        for i, line in enumerate(lines):
            t = self.font_sm.render(line, True, (235, 228, 210))
            surf.blit(t, (p.centerx - t.get_width() // 2, p.y + 218 + i * 27))

        self.btn_close.draw(surf)
        self.btn_play.label = "REPLAY" if info.get("stars", 0) > 0 else "PLAY"
        self.btn_play.draw(surf)
