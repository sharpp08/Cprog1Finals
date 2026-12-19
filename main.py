"""
main.py
Burger-Assembly Master: a 2D burger-assembly game in Python with pygame.

Gameplay: build the burger each customer asks for and serve it before their
patience runs out. Chain correct orders for a combo multiplier, serve VIP guests
for double coins, spend coins in the shop between levels, and use Time Freeze
(SPACE) to save a rush hour.
"""

import json
import math
import os
import random
from level_map import LevelMap, load_progress, save_progress
from levels import level_config

import sys

import pygame
from PIL import Image, ImageFilter

from asset_manager import AssetManager
from burger import Burger
from levels import get_level_config, get_region_for_level
from level_map import LevelMap, load_progress, save_progress
from settings import Settings

from button import Button, IngredientButton
from chef import Chef
from customer import Customer
from effects import Effects, render_outline
from order import INGREDIENT_SPRITE, INGREDIENT_KEY
from sound import Sfx, Music

# ----------------- CONFIG & CONSTANTS -----------------
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 640
FPS = 60
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "high_score.json")

COLOR_BG = (40, 30, 20)
COLOR_GOLD = (255, 225, 145)
LEVEL_STEP = 500              # score needed per level (cumulative: level * LEVEL_STEP)
PANEL_TOP = 470
SLOT_POSITIONS = (190, 450, 710)
MAX_HEARTS_CAP = 5
MAX_FREEZE_CHARGES = 3
FREEZE_SECONDS = 6.0
COIN_TARGET = (32, 32)        # where flying coins land (HUD coin icon)

INGREDIENT_LIST = [
    ("bun_bottom", "Bottom Bun"),
    ("patty", "Patty"),
    ("cheese", "Cheese"),
    ("lettuce", "Lettuce"),
    ("tomato", "Tomato"),
    ("bun_top", "Top Bun"),
]
KEY_MAP = {
    pygame.K_1: "1", pygame.K_2: "2", pygame.K_3: "3",
    pygame.K_4: "4", pygame.K_5: "5", pygame.K_6: "6",
}
SHOP_ITEMS = [  # key, cost
    ("patience", 30),
    ("tips", 40),
    ("freeze", 40),
    ("heart", 60),
]
CONTROLS_HINT = ("1-6 add ingredient   ENTER serve   BACKSPACE clear   "
                 "TAB choose customer   SPACE time freeze   P pause   M mute")


class Game:
    def __init__(self):
        pygame.init()
        # Audio is optional; allow startup when no audio device is available.
        try:
            pygame.mixer.init()
        except pygame.error:
            pass
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Burger-Assembly Master")
        self.view = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))   # everything draws here (screen shake)
        self.clock = pygame.time.Clock()

        self.assets = AssetManager(scale=1)
        self.settings = Settings()
        self.sfx = Sfx()
        self.music = Music()
        # Apply initial settings
        self.update_volumes()
        self.sfx.enabled = not self.settings.get("muted")
        self.music.set_enabled(not self.settings.get("muted"))
        self.music.start()
        self.fx = Effects(self.assets)
        self.fx.on_coin = self._coin_landed


        self.font_xs = pygame.font.SysFont("Arial", 14, bold=True)
        self.font_sm = pygame.font.SysFont("Arial", 18, bold=True)
        self.font_md = pygame.font.SysFont("Arial", 24, bold=True)
        self.font_lg = pygame.font.SysFont("Arial", 36, bold=True)
        self.title_surf = render_outline(pygame.font.SysFont("Arial", 46, bold=True),
                                         "BURGER-ASSEMBLY MASTER", (255, 225, 115), (60, 30, 10), 3)

        self.state = "menu"
        self._level_completion_committed = False
        self.t = 0.0
        self.high_score = self.load_high_score()
        self.new_record = False
        self._overlays = {}
        self._empty_heart = None
        self._outline_cache = {}

        self.chef = Chef(self.assets, {"counter": 280, "kitchen": 680}, ground_y=465)
        self.burger = Burger()
        self.menu_items = [
            dict(sprite=s, y=random.randint(70, 300), x=random.randint(0, SCREEN_WIDTH),
                 v=random.choice((-1, 1)) * random.randint(25, 55), size=random.randint(46, 74),
                 phase=random.random() * 6)
            for s in ["food_burger", "food_fries", "food_soda", "food_milkshake", "food_cheese",
                      "food_tomato", "food_lettuce", "food_patty", "food_burger", "food_fries"]
        ]

        self.reset_game()
        self.setup_buttons()

    def update_volumes(self):
        master = 0.0 if self.settings.get("muted") else self.settings.get("master_volume")
        music_vol = self.settings.get("music_volume") * master
        sfx_vol = self.settings.get("sfx_volume") * master
        self.music.set_volume(music_vol)
        self.sfx.volume = sfx_vol

    def set_audio_muted(self, muted):
        self.settings.set("muted", muted)
        self.sfx.enabled = not muted
        self.music.set_enabled(not muted)
        self.update_volumes()

    # ----------------- persistence -----------------
    def load_high_score(self):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                return max(0, int(json.load(f).get("high_score", 0)))
        except (OSError, ValueError, TypeError):
            return 0

    def save_high_score(self):
        self.high_score = max(self.high_score, self.score)
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump({"high_score": self.high_score}, f, indent=2)
        except OSError:
            pass

    # ----------------- setup -----------------
    def setup_buttons(self):
        cx = SCREEN_WIDTH // 2
        self.btn_play = Button(cx - 140, 408, 280, 54, "PLAY", font=self.font_lg)
        self.btn_settings = Button(cx - 140, 470, 280, 54, "SETTINGS", font=self.font_lg)
        self.btn_quit = Button(cx - 140, 532, 280, 54, "QUIT", font=self.font_lg)
        self.btn_sound = Button(cx - 160, 250, 320, 54, "", font=self.font_md)
        self.btn_settings_back = Button(cx - 110, 420, 220, 50, "BACK", font=self.font_md)
        self.btn_pause = Button(SCREEN_WIDTH - 112, 8, 92, 46, "PAUSE", font=self.font_sm)

        self.ingredient_buttons = []
        for i, (ing, label) in enumerate(INGREDIENT_LIST):
            icon = self.assets.fit(INGREDIENT_SPRITE[ing], 42, 34)
            self.ingredient_buttons.append(
                (str(i + 1), IngredientButton(16 + i * 156, 556, 148, 72, label, str(i + 1), icon)))
        self.btn_serve = Button(560, 490, 190, 44, "SERVE  [ENTER]", font=self.font_sm)
        self.btn_trash = Button(760, 490, 184, 44, "CLEAR  [BACKSPACE]", font=self.font_sm)

        self.btn_resume = Button(cx - 110, 300, 220, 50, "RESUME", font=self.font_md)
        self.btn_pause_map = Button(cx - 110, 365, 220, 50, "LEVEL MAP", font=self.font_md)
        self.btn_menu = Button(cx - 110, 430, 220, 50, "MAIN MENU", font=self.font_md)
        self.btn_shop = {
            key: Button(cx - 210, 215 + i * 60, 420, 48, "", font=self.font_sm)
            for i, (key, _) in enumerate(SHOP_ITEMS)
        }
        self.btn_shop_next = Button(cx - 130, 485, 260, 52, "CONTINUE  [ENTER]", font=self.font_md)
        self.btn_restart = Button(cx - 110, 400, 220, 50, "RESTART", font=self.font_md)
        self.btn_go_menu = Button(cx - 110, 465, 220, 50, "MAIN MENU", font=self.font_md)

    def reset_game(self):
        self.score = 0
        self.shown_score = 0.0
        self.score_pulse = 0.0
        self.coin_pulse = 0.0
        self.coins = 20
        self.hearts = 3
        self.max_hearts = 3
        self.level = 1
        self.upgrades = {"patience": 1.0, "tips": 1.0}
        self.freeze_charges = 0
        self.freeze_time = 0.0
        self.streak = 0
        self.best_combo = 0
        self.served = 0
        self.customers = []
        self.selected = None
        self.burger.clear()
        self.stack_times = []
        self.spawn_timer = 99.0          # first customer arrives right away
        self.bg_name = "bg_city"
        self.new_record = False
        self.fx.clear()

    def start_campaign_level(self, level_num):
        self.level = level_num
        self._level_completion_committed = False
        cfg = get_level_config(level_num)
        self.level_cfg = cfg
        prog = load_progress()
        self.coins = prog.get("coins", 20)
        self.upgrades = prog.get("upgrades", {"patience": 1.0, "tips": 1.0})
        self.freeze_charges = prog.get("freeze_charges", 0)
        self.max_hearts = prog.get("max_hearts", cfg.get("hearts", 3))
        self.hearts = self.max_hearts

        self.score = 0
        self.shown_score = 0.0
        self.score_pulse = 0.0
        self.coin_pulse = 0.0
        self.freeze_time = 0.0
        self.streak = 0
        self.best_combo = 0
        self.served = 0
        self.vip_served_count = 0
        self.customers = []
        self.selected = None
        self.burger.clear()
        self.stack_times = []
        self.spawn_timer = 99.0
        
        # Region / bg
        region = get_region_for_level(level_num)
        self.bg_name = region["bg"]
        self.new_record = False
        self.fx.clear()
        
        self.state = "playing"
        self.sfx.play("levelup")
        self.fx.banner(f"LEVEL {level_num}", sub=cfg.get("goal_desc", "Fulfill the order objective!"), life=1.8)

    def check_level_goal_reached(self):
        # Only active gameplay can satisfy objectives; pause/menu states are inert.
        if self.state != "playing" or self._level_completion_committed:
            return False
        cfg = getattr(self, "level_cfg", get_level_config(self.level))
        g_type, val = cfg.get("goal_type"), cfg.get("goal_value", 0)
        if g_type in ("serve_customers", "customers"):
            reached = self.served >= val
        elif g_type == "score":
            reached = self.score >= val
        elif g_type in ("vip", "vips"):
            reached = getattr(self, "vip_served_count", 0) >= val
        elif g_type == "combo":
            reached = self.best_combo >= val
        else:
            reached = False
        if reached:
            self.trigger_level_complete()
            return True
        return False

    def trigger_level_complete(self):
        # A level can only be awarded once, from active gameplay.
        if self.state != "playing" or self._level_completion_committed:
            return
        self._level_completion_committed = True
        # Calculate stars
        cfg = self.level_cfg
        stars = 1
        if self.hearts >= cfg.get("hearts", 3):
            stars = 3
        elif self.hearts >= 2:
            stars = 2

        # Save progress
        prog = load_progress()
        lvl_str = str(self.level)
        existing_lvl_data = prog.get("levels", {}).get(lvl_str, {"stars": 0, "high_score": 0})
        old_stars = existing_lvl_data.get("stars", 0)
        old_hi = existing_lvl_data.get("high_score", 0)

        best_stars = max(old_stars, stars)
        best_hi = max(old_hi, self.score)

        if "levels" not in prog:
            prog["levels"] = {}
        prog["levels"][lvl_str] = {"stars": best_stars, "high_score": best_hi}
        prog["coins"] = self.coins
        prog["upgrades"] = self.upgrades
        prog["freeze_charges"] = self.freeze_charges
        prog["max_hearts"] = self.max_hearts

        # Unlock next level
        if self.level + 1 > prog.get("max_unlocked", 1) and self.level < 60:
            prog["max_unlocked"] = self.level + 1

        save_progress(prog)
        self.level_map = LevelMap(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg, self.assets)
        
        self.completed_stars = stars
        self.state = "level_complete"
        self.sfx.play("levelup")
        self.fx.banner(f"LEVEL {self.level} COMPLETE!", sub=f"Earned {stars} Stars!", life=2.0)

    def trigger_level_failed(self):
        if self.state != "playing":
            return
        self.state = "level_failed"
        self.sfx.play("lose")
        self.fx.banner("LEVEL FAILED", sub="Out of hearts! Try again.", life=1.5)

    # ----------------- input -----------------
    def handle_event(self, event):
        """Returns False when the game should quit."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            new_muted = not self.sfx.enabled
            self.set_audio_muted(new_muted)
            self.fx.text("Sound ON" if not new_muted else "Sound OFF", SCREEN_WIDTH // 2, 100, size=24, life=1.0, rise=20)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F9:
            # Debug: Unlock all levels
            prog = load_progress()
            prog["max_unlocked"] = 60
            for i in range(1, 61):
                if str(i) not in prog["levels"]:
                    prog["levels"][str(i)] = {"stars": 3, "high_score": 1000}
            save_progress(prog)
            self.level_map = LevelMap(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg, self.assets)
            self.fx.text("DEBUG: All 60 Levels Unlocked!", SCREEN_WIDTH // 2, 100, size=24, life=1.5, rise=20)
            self.sfx.play("levelup")

    # ----------------- helpers -----------------
    def level_goal(self):
        return self.level * LEVEL_STEP

    def spawn_interval(self):
        return max(2.8, 5.5 - 0.4 * (self.level - 1))

    def heart_pos(self, j):
        return SCREEN_WIDTH - 148 - (self.max_hearts - 1 - j) * 30, 19

    def _overlay(self, color):
        if color not in self._overlays:
            surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            surf.fill(color)
            self._overlays[color] = surf
        return self._overlays[color]

    def _outlined(self, text, size, color):

        key = (text, size, color)
        if key not in self._outline_cache:
            if len(self._outline_cache) > 200:
                self._outline_cache.clear()
            self._outline_cache[key] = render_outline(self.fx.font(size), text, color, width=2)
        return self._outline_cache[key]

    def _coin_landed(self):
        self.coin_pulse = 0.25
        self.sfx.play("coin")

    def add_score(self, pts):
        self.score += pts
        self.score_pulse = 0.3

    def waiting_customers(self):
        return [c for c in self.customers if c.state == "waiting"]

    def target_customer(self):
        waiting = self.waiting_customers()
        if not waiting:
            return None
        if self.selected in waiting:
            return self.selected
        return min(waiting, key=lambda c: c.patience)       # default: the most urgent one

    def cycle_target(self):
        waiting = sorted(self.waiting_customers(), key=lambda c: c.slot_x)
        if len(waiting) < 2:
            return
        cur = self.target_customer()
        self.selected = waiting[(waiting.index(cur) + 1) % len(waiting)]
        self.sfx.play("click")

    def _click_customer(self, pos):
        if pos[1] >= PANEL_TOP:
            return
        for c in self.waiting_customers():
            if c.rect.collidepoint(pos):
                self.selected = c
                self.sfx.play("click")
                return

    # ----------------- main loop -----------------
    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif not self.handle_event(event):
                    running = False

            self.update(dt)
            self.draw()
        self.save_high_score()
        pygame.quit()
        sys.exit()

    # ----------------- input -----------------
    def handle_event(self, event):
        """Returns False when the game should quit."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            new_muted = not self.sfx.enabled
            self.set_audio_muted(new_muted)
            self.fx.text("Sound ON" if not new_muted else "Sound OFF", SCREEN_WIDTH // 2, 100, size=24, life=1.0, rise=20)


        if self.state == "menu":
            if self.btn_play.handle_event(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN):
                self.sfx.play("click")
                self.level_map = LevelMap(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg, self.assets)
                self.state = "level_select"
            elif self.btn_settings.handle_event(event):
                self.sfx.play("click")
                self.state = "settings"
            elif self.btn_quit.handle_event(event):
                return False

        elif self.state == "level_select":
            self.level_map.handle_event(event, self)
        elif self.state == "level_complete":
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.level < 60:
                    self.start_campaign_level(self.level + 1)
                else:
                    self.state = "level_select"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                cx = SCREEN_WIDTH // 2
                cy = SCREEN_HEIGHT // 2
                if pygame.Rect(cx - 130, cy + 30, 260, 48).collidepoint(event.pos): # Next level
                    if self.level < 60:
                        self.start_campaign_level(self.level + 1)
                    else:
                        self.state = "level_select"
                elif pygame.Rect(cx - 130, cy + 90, 260, 48).collidepoint(event.pos): # Retry
                    self.start_campaign_level(self.level)
                elif pygame.Rect(cx - 130, cy + 150, 260, 48).collidepoint(event.pos): # Map
                    self.level_map = LevelMap(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg, self.assets)
                    self.state = "level_select"
                elif pygame.Rect(cx - 130, cy + 210, 260, 48).collidepoint(event.pos): # Shop
                    self.return_state = "level_complete"
                    self.state = "shop"
        elif self.state == "level_failed":
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.start_campaign_level(self.level)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                cx = SCREEN_WIDTH // 2
                cy = SCREEN_HEIGHT // 2
                if pygame.Rect(cx - 110, cy + 40, 220, 48).collidepoint(event.pos): # Retry
                    self.start_campaign_level(self.level)
                elif pygame.Rect(cx - 110, cy + 105, 220, 48).collidepoint(event.pos): # Map
                    self.level_map = LevelMap(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg, self.assets)
                    self.state = "level_select"

        elif self.state == "settings":
            if self.btn_sound.handle_event(event):
                self.sfx.toggle()
                self.sfx.play("click")
            elif self.btn_settings_back.handle_event(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                self.state = "menu"

        elif self.state == "playing":
            self._handle_playing(event)

        elif self.state == "paused":
            # Route pause-screen input only to pause controls, never gameplay.
            if self.btn_resume.handle_event(event) or (event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_p)):
                self.state = "playing"
            elif self.btn_pause_map.handle_event(event):
                self.level_map = LevelMap(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg, self.assets)
                self.state = "level_select"
            elif self.btn_menu.handle_event(event):
                self.state = "menu"

        elif self.state == "shop":
            self._handle_shop(event)

        elif self.state == "game_over":
            if self.btn_restart.handle_event(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN):
                self.sfx.play("click")
                self.reset_game()
                self.state = "playing"
            elif self.btn_go_menu.handle_event(event):
                self.state = "menu"
        return True

    def _handle_playing(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._click_customer(event.pos)

        if self.btn_pause.handle_event(event):
            self.state = "paused"
        elif self.btn_serve.handle_event(event):
            self.try_serve_burger()
        elif self.btn_trash.handle_event(event):
            self.clear_burger()
        for key, btn in self.ingredient_buttons:
            if btn.handle_event(event):
                self.add_ingredient(key)

        if event.type == pygame.KEYDOWN:
            if event.key in KEY_MAP:
                key = KEY_MAP[event.key]
                for k, btn in self.ingredient_buttons:
                    if k == key:
                        btn.press()
                self.add_ingredient(key)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.btn_serve.press()
                self.try_serve_burger()
            elif event.key == pygame.K_BACKSPACE:
                self.btn_trash.press()
                self.clear_burger()
            elif event.key == pygame.K_TAB:
                self.cycle_target()
            elif event.key == pygame.K_SPACE:
                self.use_freeze()
            elif event.key in (pygame.K_ESCAPE, pygame.K_p):
                self.state = "paused"

    def _handle_shop(self, event):
        for i, (key, _) in enumerate(SHOP_ITEMS):
            if self.btn_shop[key].handle_event(event):
                self.buy(key)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_1 + i:
                self.btn_shop[key].press()
                self.buy(key)
        if self.btn_shop_next.handle_event(event) or (event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)):
            self.next_level()

    # ----------------- actions -----------------
    def add_ingredient(self, key):
        if self.burger.add_from_key(key):
            self.stack_times.append(pygame.time.get_ticks())
            self.chef.grab_ingredient(INGREDIENT_KEY.get(key))
            self.sfx.play("add")
        elif self.burger.full:
            self.fx.text("Burger is full!", 480, 450, (255, 140, 120), size=22, life=0.9, rise=20)
            self.sfx.play("buzz")

    def clear_burger(self):
        if not self.burger.empty:
            self.sfx.play("click")
        self.burger.clear()
        self.stack_times = []
        self.chef.grab_ingredient()

    def use_freeze(self):
        if self.freeze_charges <= 0 or self.freeze_time > 0:
            self.sfx.play("buzz")
            return
        self.freeze_charges -= 1
        self.freeze_time = FREEZE_SECONDS
        self.sfx.play("freeze")
        self.fx.flash((140, 210, 255), 0.5, 90)
        self.fx.banner("TIME FREEZE!", (150, 220, 255), life=1.2)

    def try_serve_burger(self):
        # Serving is disabled outside active gameplay (especially while paused).
        if self.state != "playing":
            return
        if self.burger.empty:
            self.fx.text("Add ingredients first!", 480, 450, (255, 200, 120), size=22, life=0.9, rise=20)
            self.sfx.play("buzz")
            return

        target = self.target_customer()
        if target is None:
            self.fx.text("No customer waiting!", 480, 450, (255, 200, 120), size=22, life=0.9, rise=20)
            self.sfx.play("buzz")
            return

        stack = self.burger.serve_and_reset()
        self.stack_times = []
        result = target.order.score_against(stack)
        cx, head = int(target.center_x), int(target.y)

        if result == "correct":
            self.streak += 1
            self.best_combo = max(self.best_combo, self.streak)
            self.served += 1
            if target.vip:
                self.vip_served_count = getattr(self, "vip_served_count", 0) + 1
            mult = 1.0 + 0.1 * min(self.streak - 1, 10)
            ratio = target.patience_ratio
            tip = int(20 * (self.upgrades["tips"] - 1.0) / 0.2) if self.upgrades["tips"] > 1 else 0
            pts = int((100 * self.level + int(50 * ratio)) * mult) + tip
            earned = (10 + 5 * int(round((self.upgrades["tips"] - 1.0) / 0.2))) * (2 if target.vip else 1)
            self.add_score(pts)
            self.coins += earned
            self.fx.text(f"+{pts}", cx, head - 20, (255, 225, 90), size=34, life=1.3, rise=60)
            if self.streak >= 2:
                self.fx.text(f"COMBO x{self.streak}", cx, head - 52, (255, 150, 60), size=22, life=1.3, rise=60)
            if ratio > 0.7:
                self.fx.text("FAST!", cx, head - 78, (120, 230, 255), size=20, life=1.3, rise=60)
            if target.vip:
                self.fx.text("VIP BONUS! x2 coins", cx, head - 100, (255, 215, 80), size=18, life=1.4, rise=60)
            self.fx.stars(cx, head + 50, 7)
            self.fx.burst(cx, head + 60, [(255, 225, 90), (255, 170, 60), (255, 255, 255)], n=14)
            self.fx.coins(cx, head + 60, COIN_TARGET, n=5 if target.vip else 3)
            self.fx.icon("ui_check", cx, head + 20, 40)
            self.chef.serve(True)
            self.chef.celebrate()
            self.sfx.play("correct")
            target.leave()

        elif result == "close":
            self.served += 1
            pts = 40 * self.level
            self.add_score(pts)
            self.coins += 5
            self.fx.text(f"Close! +{pts}", cx, head - 20, (255, 240, 150), size=26, life=1.2, rise=50)
            self.fx.coins(cx, head + 60, COIN_TARGET, n=1)
            self.chef.serve(True)
            self.sfx.play("close")
            target.leave()
        else:
            self.streak = 0
            self.chef.get_dizzy()
            self.sfx.play("wrong")
            self.fx.icon("ui_x", cx, head + 20, 40)
            self.fx.burst(cx, head + 60, [(230, 70, 60), (120, 40, 30)], n=12)
            self.lose_heart("WRONG ORDER!", cx, head - 20)

        if self.hearts <= 0:
            self.trigger_level_failed()
            return

        # Evaluate the objective only after the order has changed level stats.
        self.check_level_goal_reached()

    def lose_heart(self, message, x, y):
        self.hearts -= 1
        self.streak = 0
        self.fx.shake(9, 0.4)
        self.fx.flash()
        self.fx.text(message, x, y, (255, 90, 80), size=28, life=1.3, rise=50)
        hx, hy = self.heart_pos(max(0, self.hearts))
        self.fx.burst(hx + 12, hy + 12, [(230, 50, 70), (255, 120, 130)], n=12, speed=(40, 140))
        self.sfx.play("lose")
        if self.hearts <= 0:
            self.end_game()

    def end_game(self):
        self.new_record = self.score > self.high_score
        self.save_high_score()
        self.state = "game_over"
        self.sfx.play("gameover")
        self.music.stop(fade_ms=800)

    # ----------------- shop -----------------
    def buy(self, key):
        cost = dict(SHOP_ITEMS)[key]
        blocked = ((key == "heart" and self.max_hearts >= MAX_HEARTS_CAP) or
                   (key == "freeze" and self.freeze_charges >= MAX_FREEZE_CHARGES))
        if self.coins < cost or blocked:
            self.sfx.play("buzz")
            return
        self.coins -= cost
        if key == "patience":
            self.upgrades["patience"] += 0.25
        elif key == "tips":
            self.upgrades["tips"] += 0.20
        elif key == "freeze":
            self.freeze_charges += 1
        elif key == "heart":
            self.max_hearts += 1
            self.hearts += 1
        r = self.btn_shop[key].rect
        self.fx.burst(r.centerx, r.centery, [(255, 225, 90), (255, 255, 255)], n=14)
        self.sfx.play("coin")

    def next_level(self):
        self.level += 1
        self.bg_name = "bg_city" if self.level == 1 else ("bg_park" if self.level == 2 else "bg_town")
        self.customers = []
        self.selected = None
        self.burger.clear()
        self.stack_times = []
        self.freeze_time = 0.0
        self.spawn_timer = 99.0
        self.state = "playing"
        self.sfx.play("levelup")
        self.fx.banner(f"LEVEL {self.level}", sub="Customers are getting hungrier!")

    # ----------------- update -----------------
    def update(self, dt):
        self.t += dt
        if self.state != "paused":
            self.fx.update(dt)
        self.shown_score += (self.score - self.shown_score) * min(1.0, 8 * dt)
        if abs(self.score - self.shown_score) < 1:
            self.shown_score = float(self.score)
        self.score_pulse = max(0.0, self.score_pulse - dt)
        self.coin_pulse = max(0.0, self.coin_pulse - dt)

        if self.state != "playing":
            return

        self.chef.update(dt)
        frozen = self.freeze_time > 0
        if frozen:
            self.freeze_time = max(0.0, self.freeze_time - dt)

        # spawn customers on free slots
        self.spawn_timer += dt
        active = [c for c in self.customers if c.state != "gone"]
        max_customers = min(3, 1 + self.level)
        if self.spawn_timer >= self.spawn_interval() and len(active) < max_customers:
            free = [p for p in SLOT_POSITIONS if p not in {c.slot_x for c in active}]
            if free:
                self.customers.append(Customer(
                    self.assets, free[0], 455, self.level,
                    self.upgrades["patience"], 3 + min(4, self.level)))
                self.spawn_timer = 0.0

        for c in self.customers:
            c.frozen = frozen
            c.update(dt)
            if c.timed_out:
                c.timed_out = False
                self.lose_heart("TOO SLOW!", int(c.center_x), int(c.y) - 10)
                if self.state != "playing":
                    return
        self.customers = [c for c in self.customers if c.state != "gone"]

    # ----------------- drawing -----------------
    def draw(self):
        s = self.view
        s.fill(COLOR_BG)
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "settings":
            self.draw_settings()
        else:
            self.draw_game()
            if self.state == "paused":
                self.draw_pause_overlay()
            elif self.state == "shop":
                self.draw_shop()
            elif self.state == "game_over":
                self.draw_game_over()
            elif self.state == "level_complete":
                self.draw_level_complete()
            elif self.state == "level_failed":
                self.draw_level_failed()
        self.fx.draw_overlay(s)

        self.screen.fill((0, 0, 0))
        self.screen.blit(s, self.fx.offset())
        pygame.display.flip()

    def _text_center(self, surf, y, font, text, color):
        img = font.render(text, True, color)
        surf.blit(img, (SCREEN_WIDTH // 2 - img.get_width() // 2, y))

    def draw_menu(self):
        s = self.view
        s.blit(self.assets.stretched("restaurant_exterior", SCREEN_WIDTH, SCREEN_HEIGHT), (0, 0))
        s.blit(self._overlay((20, 20, 30, 150)), (0, 0))

        for it in self.menu_items:
            x = (it["x"] + self.t * it["v"]) % (SCREEN_WIDTH + 160) - 80
            y = it["y"] + math.sin(self.t * 1.6 + it["phase"]) * 14
            s.blit(self.assets.fit(it["sprite"], it["size"], it["size"]), (int(x), int(y)))

        pulse = 1.0 + 0.03 * math.sin(self.t * 2.2)
        title = pygame.transform.smoothscale(
            self.title_surf, (int(self.title_surf.get_width() * pulse), int(self.title_surf.get_height() * pulse)))
        s.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 300 - title.get_height() // 2 + 20))

        self._text_center(s, 362, self.font_md, f"HIGH SCORE: {self.high_score}", (255, 255, 255))
        self.btn_play.draw(s)
        self.btn_settings.draw(s)
        self.btn_quit.draw(s)
        self._text_center(s, 608, self.font_xs, CONTROLS_HINT, (225, 220, 205))

    def draw_settings(self):
        s = self.view
        s.blit(self.assets.stretched("restaurant_exterior", SCREEN_WIDTH, SCREEN_HEIGHT), (0, 0))
        s.blit(self._overlay((10, 12, 20, 205)), (0, 0))
        self._text_center(s, 150, self.font_lg, "SETTINGS", (255, 225, 115))
        self.btn_sound.label = "SOUND:  ON" if self.sfx.enabled else "SOUND:  OFF"
        self.btn_sound.draw(s)
        self._text_center(s, 330, self.font_xs, "Press M at any time to mute or unmute.", (190, 196, 208))
        self.btn_settings_back.draw(s)

    def _pill(self, rect):
        pill = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(pill, (8, 12, 18, 150), pill.get_rect(), border_radius=rect.h // 2)
        self.view.blit(pill, rect.topleft)

    def _gameplay_background(self):
        """Full-screen bg.webp if the file exists (cached); otherwise None."""
        if not hasattr(self, "_bg_cache"):
            self._bg_cache = None
            here = os.path.dirname(os.path.abspath(__file__))
    def draw_pause_overlay(self):
        s = self.view
        cx = SCREEN_WIDTH // 2
        cy = SCREEN_HEIGHT // 2
        s.blit(self._overlay((0, 0, 0, 170)), (0, 0))
        self._text_center(s, cy - 100, self.font_lg, "PAUSED", (255, 255, 255))
        self.btn_resume.rect.center = (cx, cy - 35)
        self.btn_resume.draw(s)
        
        if not hasattr(self, "btn_pause_map"):
            self.btn_pause_map = Button(cx - 110, cy + 25, 220, 50, "LEVEL MAP", font=self.font_md)
        else:
            self.btn_pause_map.rect.center = (cx, cy + 25)
        self.btn_pause_map.draw(s)

        self.btn_menu.rect.center = (cx, cy + 85)
        self.btn_menu.draw(s)
        self._text_center(s, cy + 155, self.font_xs, CONTROLS_HINT, (225, 220, 205))

    def draw_level_complete(self):
        s = self.view
        s.blit(self._overlay((10, 20, 15, 220)), (0, 0))
        cx = SCREEN_WIDTH // 2
        cy = SCREEN_HEIGHT // 2
        
        panel = pygame.Rect(cx - 240, cy - 220, 480, 440)
        pygame.draw.rect(s, (30, 38, 52), panel, border_radius=16)
        pygame.draw.rect(s, (255, 215, 100), panel, width=3, border_radius=16)

        title = self.font_lg.render(f"LEVEL {self.level} COMPLETE!", True, (130, 235, 150))
        s.blit(title, (cx - title.get_width() // 2, cy - 195))

        # Stars
        stars = getattr(self, "completed_stars", 1)
        star_str = "★" * stars + "☆" * (3 - stars)
        st_txt = self.font_lg.render(star_str, True, (255, 215, 0))
        s.blit(st_txt, (cx - st_txt.get_width() // 2, cy - 145))

        stats = [
            f"Final Score: {self.score}",
            f"Best Combo: x{self.best_combo}",
            f"Customers Served: {self.served}"
        ]
        for idx, stat in enumerate(stats):
            st = self.font_sm.render(stat, True, (240, 230, 210))
            s.blit(st, (cx - st.get_width() // 2, cy - 90 + idx * 30))

        # Buttons
        from button import Button
        btn_next = Button(cx - 130, cy + 30, 260, 48, "NEXT LEVEL", font=self.font_md)
        btn_retry = Button(cx - 130, cy + 90, 260, 48, "RETRY", font=self.font_md)
        btn_map = Button(cx - 130, cy + 150, 260, 48, "LEVEL MAP", font=self.font_md)
        btn_shop = Button(cx - 130, cy + 210, 260, 48, "SHOP / UPGRADES", font=self.font_md)

        btn_next.draw(s)
        btn_retry.draw(s)
        btn_map.draw(s)
        btn_shop.draw(s)

    def draw_level_failed(self):
        s = self.view
        s.blit(self._overlay((25, 10, 10, 220)), (0, 0))
        cx = SCREEN_WIDTH // 2
        cy = SCREEN_HEIGHT // 2

        panel = pygame.Rect(cx - 200, cy - 160, 400, 320)
        pygame.draw.rect(s, (42, 25, 30), panel, border_radius=16)
        pygame.draw.rect(s, (255, 100, 90), panel, width=3, border_radius=16)

        title = self.font_lg.render("LEVEL FAILED", True, (255, 100, 90))
        s.blit(title, (cx - title.get_width() // 2, cy - 135))

        sub = self.font_sm.render("Out of hearts! Keep trying!", True, (220, 210, 210))
        s.blit(sub, (cx - sub.get_width() // 2, cy - 85))

        from button import Button
        btn_retry = Button(cx - 110, cy + 40, 220, 48, "RETRY LEVEL", font=self.font_md)
        btn_map = Button(cx - 110, cy + 105, 220, 48, "LEVEL MAP", font=self.font_md)

        btn_retry.draw(s)
        btn_map.draw(s)

    def _gameplay_background(self):
        """Full-screen bg.webp if the file exists (cached); otherwise None."""
        if not hasattr(self, "_bg_cache"):
            self._bg_cache = None
            here = os.path.dirname(os.path.abspath(__file__))
            for path in (os.path.join(here, "assets", "bg.webp"),
                         os.path.join(here, "assets", "sprites", "bg.webp"),
                         os.path.join(here, "bg.webp")):
                if not os.path.exists(path):
                    continue
                try:
                    img = Image.open(path).convert("RGB").resize((SCREEN_WIDTH, SCREEN_HEIGHT), Image.LANCZOS)
                    self._bg_cache = pygame.image.fromstring(img.tobytes(), img.size, "RGB").convert()
                except Exception as exc:           # unreadable file: fall back to the built-in scene
                    print(f"[bg] could not load {path}: {exc}")
                break
        return self._bg_cache

    def draw_game(self):
        s = self.view
        bg = self._gameplay_background()
        if bg is not None:
            # custom full-screen bg.webp, plus a light warm lighting overlay
            s.blit(bg, (0, 0))
            s.blit(self._overlay((30, 20, 10, 40)), (0, 0))
        else:
            s.blit(self.assets.stretched(self.bg_name, SCREEN_WIDTH, 225), (0, 0))
            s.blit(self.assets.stretched("restaurant_interior", SCREEN_WIDTH, 300), (0, 205))

        target = self.target_customer() if self.state == "playing" else None
        built = self.burger.list()
        for c in self.customers:
            c.draw(s, selected=(c is target), built=built if c is target else None)
        self.chef.draw(s)

        if not self.customers:
            self._text_center(s, 300, self.font_md, "Waiting for customers...", (255, 255, 255))

        if self.freeze_time > 0:
            s.blit(self._overlay((140, 210, 255, 36)), (0, 0))

        self._draw_hud()
        self._draw_panel(target)
        self.fx.draw(s)

    def _draw_hud(self):
        s = self.view
        hud = pygame.Surface((SCREEN_WIDTH, 62), pygame.SRCALPHA)
        hud.fill((20, 28, 36, 235))
        s.blit(hud, (0, 0))
        pygame.draw.line(s, (255, 205, 90), (0, 61), (SCREEN_WIDTH, 61), 2)

        # coins
        self._pill(pygame.Rect(10, 10, 96, 42))
        size = int(24 + self.coin_pulse * 28)
        coin = self.assets.fit("ui_coin", size, size)
        s.blit(coin, (32 - coin.get_width() // 2, 31 - coin.get_height() // 2))
        s.blit(self.font_md.render(str(self.coins), True, (255, 220, 100)), (52, 18))

        # score (counts up and pulses)
        self._pill(pygame.Rect(116, 10, 206, 42))
        s.blit(self.assets.fit("ui_star", 24, 24), (128, 19))
        txt = self.font_md.render(f"Score: {int(round(self.shown_score))}", True, (240, 240, 240))
        if self.score_pulse > 0:
            k = 1 + self.score_pulse * 0.5
            txt = pygame.transform.smoothscale(txt, (int(txt.get_width() * k), int(txt.get_height() * k)))
        s.blit(txt, (160, 31 - txt.get_height() // 2))

        # level + progress toward the shop
        self._pill(pygame.Rect(332, 10, 176, 42))
        s.blit(self.font_md.render(f"Lvl {self.level}", True, (100, 220, 250)), (346, 18))
        prev = (self.level - 1) * LEVEL_STEP
        prog = max(0.0, min(1.0, (self.score - prev) / LEVEL_STEP))
        pygame.draw.rect(s, (35, 45, 58), (418, 25, 80, 12), border_radius=6)
        if prog > 0:
            pygame.draw.rect(s, (100, 220, 250), (418, 25, max(6, int(80 * prog)), 12), border_radius=6)
        pygame.draw.rect(s, (200, 230, 245), (418, 25, 80, 12), width=1, border_radius=6)

        # combo
        if self.streak >= 2:
            mult = 1.0 + 0.1 * min(self.streak - 1, 10)
            badge = self._outlined(f"COMBO x{self.streak}  ({mult:.1f}x)", 20, (255, 160, 70))
            s.blit(badge, (518, 31 - badge.get_height() // 2))

        # hearts
        base = self.assets.fit("ui_heart", 26, 24)
        if self._empty_heart is None:
            self._empty_heart = base.copy()
            self._empty_heart.fill((60, 60, 72, 255), special_flags=pygame.BLEND_RGBA_MULT)
        for j in range(self.max_hearts):
            hx, hy = self.heart_pos(j)
            if j < self.hearts:
                icon = base
                if self.hearts == 1:
                    k = 1.0 + 0.18 * math.sin(self.t * 8)
                    icon = pygame.transform.smoothscale(base, (int(base.get_width() * k), int(base.get_height() * k)))
                s.blit(icon, (hx + 13 - icon.get_width() // 2, hy + 12 - icon.get_height() // 2))
            else:
                s.blit(self._empty_heart, (hx, hy))

        self.btn_pause.draw(s)

    def _draw_panel(self, target):
        s = self.view
        panel = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT - PANEL_TOP), pygame.SRCALPHA)
        panel.fill((24, 29, 36, 245))
        s.blit(panel, (0, PANEL_TOP))
        pygame.draw.line(s, (255, 205, 90), (0, PANEL_TOP), (SCREEN_WIDTH, PANEL_TOP), 3)

        stack = self.burger.list()
        order = target.order.ingredients if target and target.order else None
        s.blit(self.font_sm.render(f"YOUR BURGER  {len(stack)}/{self.burger.max_height}", True, COLOR_GOLD), (18, 484))

        # slot tray: green = matches the order here, red = mismatch, gold = no target
        now = pygame.time.get_ticks()
        for i in range(self.burger.max_height):
            r = pygame.Rect(18 + i * 40, 508, 36, 36)
            pygame.draw.rect(s, (38, 46, 58), r, border_radius=8)
            border = (70, 82, 98)
            if i < len(stack):
                if order is None:
                    border = (255, 205, 90)
                else:
                    ok = i < len(order) and order[i] == stack[i]
                    border = (90, 220, 110) if ok else (235, 80, 70)
                icon = self.assets.fit(INGREDIENT_SPRITE[stack[i]], 30, 26)
                age = (now - self.stack_times[i]) / 1000.0 if i < len(self.stack_times) else 1.0
                k = 1.0 + 0.4 * max(0.0, 1.0 - age / 0.2)
                if k > 1.01:
                    icon = pygame.transform.smoothscale(icon, (int(icon.get_width() * k), int(icon.get_height() * k)))
                s.blit(icon, icon.get_rect(center=r.center))
            pygame.draw.rect(s, border, r, width=2, border_radius=8)

        # power-up / hint area
        clock = self.assets.fit("ui_clock", 24, 24)
        s.blit(clock, (398, 486))
        if self.freeze_time > 0:
            s.blit(self.font_sm.render(f"FROZEN {self.freeze_time:.1f}s", True, (150, 220, 255)), (428, 487))
            pygame.draw.rect(s, (35, 45, 58), (398, 516, 140, 8), border_radius=4)
            pygame.draw.rect(s, (130, 205, 255), (398, 516, int(140 * self.freeze_time / FREEZE_SECONDS), 8), border_radius=4)
        else:
            col = (255, 240, 200) if self.freeze_charges else (120, 128, 140)
            s.blit(self.font_sm.render(f"FREEZE x{self.freeze_charges}", True, col), (428, 487))
            s.blit(self.font_xs.render("buy in the shop" if not self.freeze_charges else "press SPACE", True, (150, 158, 170)), (398, 516))
        s.blit(self.font_xs.render("TAB / click: pick target", True, (150, 158, 170)), (398, 534))

        self.btn_serve.draw(s)
        self.btn_trash.draw(s)
        for _, btn in self.ingredient_buttons:
            btn.draw(s)

    def draw_pause_overlay(self):
        s = self.view
        s.blit(self._overlay((0, 0, 0, 170)), (0, 0))
        self._text_center(s, 215, self.font_lg, "PAUSED", (255, 255, 255))
        self.btn_resume.draw(s)
        self.btn_pause_map.draw(s)
        self.btn_menu.draw(s)
        self._text_center(s, 510, self.font_xs, CONTROLS_HINT, (225, 220, 205))

    def draw_shop(self):
        s = self.view
        s.blit(self._overlay((12, 14, 22, 225)), (0, 0))
        self._text_center(s, 80, self.font_lg, f"LEVEL {self.level} COMPLETE!", (130, 235, 150))
        self._text_center(s, 135, self.font_md, "SHOP", (255, 225, 115))
        s.blit(self.assets.fit("ui_coin", 28, 28), (SCREEN_WIDTH // 2 - 60, 172))
        s.blit(self.font_md.render(f"{self.coins}", True, (255, 220, 100)), (SCREEN_WIDTH // 2 - 24, 170))

        for i, (key, cost) in enumerate(SHOP_ITEMS):
            btn = self.btn_shop[key]
            maxed = False
            if key == "patience":
                lvl = int(round((self.upgrades["patience"] - 1.0) / 0.25)) + 1
                label = f"[1] PATIENCE +25%   (Lv {lvl})   {cost} coins"
            elif key == "tips":
                lvl = int(round((self.upgrades["tips"] - 1.0) / 0.20)) + 1
                label = f"[2] TIPS +20%   (Lv {lvl})   {cost} coins"
            elif key == "freeze":
                maxed = self.freeze_charges >= MAX_FREEZE_CHARGES
                label = f"[3] TIME FREEZE   ({self.freeze_charges}/{MAX_FREEZE_CHARGES})   {cost} coins" if not maxed else "[3] TIME FREEZE   (MAX)"
            else:
                maxed = self.max_hearts >= MAX_HEARTS_CAP
                label = f"[4] EXTRA HEART   ({self.max_hearts}/{MAX_HEARTS_CAP})   {cost} coins" if not maxed else "[4] EXTRA HEART   (MAX)"
            btn.label = label
            btn.enabled = self.coins >= cost and not maxed
            btn.draw(s)

        self._text_center(s, 452, self.font_xs, "Time Freeze stops every patience bar for 6 seconds (SPACE).", (170, 178, 190))
        self.btn_shop_next.draw(s)

    def draw_game_over(self):
        s = self.view
        s.blit(self._overlay((10, 6, 6, 205)), (0, 0))
        self._text_center(s, 95, self.font_lg, "GAME OVER", (255, 100, 90))
        self._text_center(s, 160, self.font_md, f"Final Score: {self.score}", (255, 255, 255))
        if self.new_record:
            pulse = 0.5 + 0.5 * math.sin(self.t * 6)
            self._text_center(s, 197, self.font_md, "NEW HIGH SCORE!", (255, int(190 + 50 * pulse), 70))
        else:
            self._text_center(s, 197, self.font_sm, f"High Score: {self.high_score}", (200, 205, 215))
        self._text_center(s, 245, self.font_sm, f"Customers served: {self.served}", COLOR_GOLD)
        self._text_center(s, 275, self.font_sm, f"Best combo: x{self.best_combo}", COLOR_GOLD)
        self._text_center(s, 305, self.font_sm, f"Level reached: {self.level}", COLOR_GOLD)
        self.btn_restart.draw(s)
        self.btn_go_menu.draw(s)


if __name__ == "__main__":
    Game().run()
