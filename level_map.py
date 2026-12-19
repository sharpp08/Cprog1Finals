"""
level_map.py
Candy Crush style level map (60 levels) with smooth vertical scrolling,
winding path, node states, and level popup cards.
"""

import math
import os
import json
import pygame
from button import Button

CAMPAIGN_SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "progress.json")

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

def load_progress():
    try:
        if os.path.exists(CAMPAIGN_SAVE_FILE):
            with open(CAMPAIGN_SAVE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {
        "max_unlocked": 1,
        "coins": 20,
        "upgrades": {"patience": 1.0, "tips": 1.0},
        "freeze_charges": 0,
        "max_hearts": 3,
        "high_score": 0,
        "levels": {str(i): {"stars": 0, "high_score": 0} for i in range(1, 61)}
    }

def save_progress(data):
    try:
        with open(CAMPAIGN_SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass

class LevelMap:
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
        self.dragging = False
        self.drag_start_y = 0
        self.drag_start_scroll = 0.0
        self.btn_back = Button(20, 16, 120, 40, "<- MENU", font=self.font_sm)
        self.btn_shop = Button(self.sw - 140, 16, 120, 40, "SHOP", font=self.font_sm)
        self.focus_on_level(self.data.get("max_unlocked", 1))

    def generate_nodes(self):
        start_y = 220
        spacing_y = 105
        center_x = self.sw // 2
        for i in range(1, 61):
            offset_x = int(math.sin(i * 0.35) * 230 + math.cos(i * 0.18) * 70)
            self.nodes[i] = {"level": i, "x": center_x + offset_x, "y": start_y + (i - 1) * spacing_y, "region": get_region_for_level(i), "is_boss": (i % 10 == 0)}

    def focus_on_level(self, lvl):
        if lvl in self.nodes:
            node_y = self.nodes[lvl]["y"]
            self.target_scroll_y = max(0, min(self.total_map_height - self.sh, node_y - self.sh // 2))
            self.scroll_y = self.target_scroll_y

    def handle_event(self, event, main_game_instance):
        if self.btn_back.handle_event(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            if self.popup_active:
                self.popup_active = False
            else:
                main_game_instance.state = "menu"
            return
        if self.btn_shop.handle_event(event):
            main_game_instance.return_state = "level_select"
            main_game_instance.state = "shop"
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F9:
            self.data["max_unlocked"] = 60
            for i in range(1, 61):
                if str(i) not in self.data["levels"]:
                    self.data["levels"][str(i)] = {"stars": 3, "high_score": 5000}
                else:
                    self.data["levels"][str(i)]["stars"] = max(3, self.data["levels"][str(i)].get("stars", 0))
            save_progress(self.data)
            main_game_instance.fx.banner("DEBUG: ALL LEVELS UNLOCKED!", (255, 215, 0), life=1.5)
            return
        if event.type == pygame.MOUSEWHEEL:
            self.target_scroll_y -= event.y * 60
            self.target_scroll_y = max(0, min(self.total_map_height - self.sh, self.target_scroll_y))
        if self.popup_active:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                pw, ph = 520, 440
                px = (self.sw - pw) // 2
                py = (self.sh - ph) // 2
                close_btn_rect = pygame.Rect(px + pw - 50, py + 15, 36, 36)
                play_btn_rect = pygame.Rect(px + 60, py + ph - 75, pw - 120, 48)
                if close_btn_rect.collidepoint(mx, my):
                    self.popup_active = False
                elif play_btn_rect.collidepoint(mx, my):
                    self.popup_active = False
                    main_game_instance.start_campaign_level(self.selected_level)
                elif not pygame.Rect(px, py, pw, ph).collidepoint(mx, my):
                    self.popup_active = False
            return
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mx, my = event.pos
                world_y = my + self.scroll_y
                max_unlocked = self.data.get("max_unlocked", 1)
                for lvl, node in self.nodes.items():
                    dist = ((mx - node["x"]) ** 2 + (world_y - node["y"]) ** 2) ** 0.5
                    radius = 34 if node["is_boss"] else 26
                    if dist <= radius:
                        if lvl <= max_unlocked:
                            self.selected_level = lvl
                            self.popup_active = True
                            main_game_instance.sfx.play("click")
                        else:
                            main_game_instance.sfx.play("buzz")
                            main_game_instance.fx.text("Level Locked!", mx, my - 20, (255, 100, 90), size=20, life=0.8, rise=25)
                        break
            elif event.button == 3:
                self.dragging = True
                self.drag_start_y = event.pos[1]
                self.drag_start_scroll = self.scroll_y
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 3:
                self.dragging = False
        elif event.type == pygame.MOUSEMOTION:
            if getattr(self, "dragging", False):
                dy = event.pos[1] - self.drag_start_y
                self.target_scroll_y = max(0, min(self.total_map_height - self.sh, self.drag_start_scroll - dy))
                self.scroll_y = self.target_scroll_y
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.target_scroll_y = max(0, self.target_scroll_y - 120)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.target_scroll_y = min(self.total_map_height - self.sh, self.target_scroll_y + 120)

    def update(self, dt):
        self.scroll_y += (self.target_scroll_y - self.scroll_y) * min(1.0, dt * 14)
