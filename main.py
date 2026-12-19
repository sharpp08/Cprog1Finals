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
import sys

import pygame
from PIL import Image

from asset_manager import AssetManager
from burger import Burger
from button import Button, IngredientButton
from chef import Chef
from customer import Customer
from effects import Effects, render_outline
from level_map import LevelMap, load_progress, save_progress
from levels import get_level_config, get_region_for_level
from order import INGREDIENT_SPRITE, INGREDIENT_KEY
from settings import Settings
from settings_menu import SettingsMenu
from sound import Sfx, Music

# ----------------- CONFIG & CONSTANTS -----------------
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 640
FPS = 60
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "high_score.json")

COLOR_BG = (40, 30, 20)
COLOR_GOLD = (255, 225, 145)
PANEL_TOP = 470
# Customers stand on the dining-room side of the counter (centre x of each spot), facing the chef,
# who works behind the counter next to the cashier / prep station.
SLOT_POSITIONS = (395, 645, 290)   # left of the chef, right of the chef, far left (nobody hides the chef)
CUSTOMER_FEET_Y = 366              # just in front of the counter
CHEF_KITCHEN_X = 481               # chef sprite left edge: middle of the counter
CHEF_COUNTER_X = 440
CHEF_FEET_Y = 306                  # feet hidden behind the counter front
COUNTER_RECT = (383, 276, 280, 58)  # counter top + front in the background: drawn over the chef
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


_real_get_pos = pygame.mouse.get_pos


def _install_mouse_mapper(game):
    """Make pygame.mouse.get_pos() return canvas coordinates (buttons / hover use it)."""
    pygame.mouse.get_pos = lambda: game.to_canvas(_real_get_pos())


class Game:
    def __init__(self):
        pygame.init()
        # Audio is optional; allow startup when no audio device is available.
        try:
            pygame.mixer.init()
        except pygame.error:
            pass
        self.settings = Settings()
        self.apply_display_mode()
        self.view = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))   # everything draws here (screen shake)
        self.clock = pygame.time.Clock()

        self.assets = AssetManager(scale=1)
        self.sfx = Sfx()
        self.music = Music()
        self.fx = Effects(self.assets)
        self.fx.on_coin = self._coin_landed
        # Apply saved settings: volumes, mute, effect toggles - and start the background music.
        self.apply_audio_settings()
        self.apply_settings()

        self.font_xs = pygame.font.SysFont("Arial", 14, bold=True)
        self.font_sm = pygame.font.SysFont("Arial", 18, bold=True)
        self.font_md = pygame.font.SysFont("Arial", 24, bold=True)
        self.font_lg = pygame.font.SysFont("Arial", 36, bold=True)
        self.title_surf = render_outline(pygame.font.SysFont("Arial", 46, bold=True),
                                         "BURGER-ASSEMBLY MASTER", (255, 225, 115), (60, 30, 10), 3)

        self.state = "menu"
        self.return_state = "menu"          # where the settings / shop screens go back to
        self.level_map = None
        self.settings_menu = None
        self._level_completion_committed = False
        self.t = 0.0
        self.high_score = self.load_high_score()
        self.new_record = False
        self._overlays = {}
        self._empty_heart = None
        self._outline_cache = {}

        # the chef stands at the right end of the kitchen counter, next to the customers
        self.chef = Chef(self.assets, {"counter": CHEF_COUNTER_X, "kitchen": CHEF_KITCHEN_X}, ground_y=CHEF_FEET_Y)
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
        """Push the volume sliders to the music stream and the sound effects."""
        master = self.settings.get("master_volume")
        self.music.set_volume(self.settings.get("music_volume") * master)
        self.sfx.set_volume(self.settings.get("sfx_volume") * master)

    def apply_audio_settings(self):
        """Apply mute + volumes. Un-muting (re)starts the background music loop."""
        muted = bool(self.settings.get("muted"))
        self.sfx.enabled = not muted
        self.update_volumes()
        self.music.set_enabled(not muted)

    def set_audio_muted(self, muted):
        self.settings.set("muted", bool(muted))
        self.apply_audio_settings()

    def apply_settings(self):
        """Effect toggles from the settings menu."""
        self.fx.particles_on = bool(self.settings.get("particles"))
        self.fx.shake_on = bool(self.settings.get("screen_shake"))
        self.fx.text_on = bool(self.settings.get("floating_text"))

    def apply_display_mode(self):
        """Windowed: a plain 960x640 window (1:1, sharp). Fullscreen: the real desktop
        resolution; the 960x640 canvas is smooth-scaled and letterboxed in draw()
        (pygame.SCALED made fullscreen look blurry), and the mouse is mapped back."""
        self.fullscreen = bool(self.settings.get("fullscreen"))
        try:
            if self.fullscreen:
                self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            else:
                self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        except pygame.error:
            self.fullscreen = False
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        sw, sh = self.screen.get_size()
        self.view_scale = min(sw / SCREEN_WIDTH, sh / SCREEN_HEIGHT) if self.fullscreen else 1.0
        self.view_size = (round(SCREEN_WIDTH * self.view_scale), round(SCREEN_HEIGHT * self.view_scale))
        self.view_origin = ((sw - self.view_size[0]) // 2, (sh - self.view_size[1]) // 2)
        pygame.display.set_caption("Burger-Assembly Master")
        _install_mouse_mapper(self)

    def to_canvas(self, pos):
        """Window coordinates -> 960x640 canvas coordinates."""
        k = self.view_scale or 1.0
        return (int((pos[0] - self.view_origin[0]) / k), int((pos[1] - self.view_origin[1]) / k))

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
        self.btn_pause = Button(SCREEN_WIDTH - 112, 8, 92, 46, "PAUSE", font=self.font_sm)

        self.ingredient_buttons = []
        for i, (ing, label) in enumerate(INGREDIENT_LIST):
            icon = self.assets.fit(INGREDIENT_SPRITE[ing], 42, 34)
            self.ingredient_buttons.append(
                (str(i + 1), IngredientButton(16 + i * 156, 556, 148, 72, label, str(i + 1), icon)))
        self.btn_serve = Button(560, 490, 190, 44, "SERVE  [ENTER]", font=self.font_sm)
        self.btn_trash = Button(760, 490, 184, 44, "CLEAR  [BACKSPACE]", font=self.font_sm)

        self.btn_resume = Button(cx - 110, 270, 220, 50, "RESUME", font=self.font_md)
        self.btn_pause_map = Button(cx - 110, 335, 220, 50, "LEVEL MAP", font=self.font_md)
        self.btn_pause_settings = Button(cx - 110, 400, 220, 50, "SETTINGS", font=self.font_md)
        self.btn_menu = Button(cx - 110, 465, 220, 50, "MAIN MENU", font=self.font_md)
        self.btn_shop = {
            key: Button(cx - 210, 215 + i * 60, 420, 48, "", font=self.font_sm)
            for i, (key, _) in enumerate(SHOP_ITEMS)
        }
        self.btn_shop_next = Button(cx - 130, 485, 260, 52, "BACK  [ENTER]", font=self.font_md)

        # level complete panel (rect 60..600) and level failed panel - persistent so they get hover/press
        self.btn_lc_next = Button(cx - 130, 330, 260, 48, "NEXT LEVEL", font=self.font_md)
        self.btn_lc_retry = Button(cx - 130, 392, 260, 48, "RETRY", font=self.font_md)
        self.btn_lc_map = Button(cx - 130, 454, 260, 48, "LEVEL MAP", font=self.font_md)
        self.btn_lc_shop = Button(cx - 130, 516, 260, 48, "SHOP / UPGRADES", font=self.font_md)
        self.btn_lf_retry = Button(cx - 110, SCREEN_HEIGHT // 2 + 40, 220, 48, "RETRY LEVEL", font=self.font_md)
        self.btn_lf_map = Button(cx - 110, SCREEN_HEIGHT // 2 + 105, 220, 48, "LEVEL MAP", font=self.font_md)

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
        self.vip_served_count = 0
        self.level_cfg = get_level_config(1)
        self.completed_stars = 0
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
        self.max_hearts = max(1, prog.get("max_hearts", cfg.get("hearts", 3)))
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

    GOAL_UNITS = {"serve_customers": "customers", "score": "pts", "vip": "VIPs", "combo": "combo"}

    def goal_progress(self):
        """(current, target, unit) for the active level objective."""
        cfg = self.level_cfg
        g_type, target = cfg.get("goal_type"), cfg.get("goal_value", 0)
        current = {"serve_customers": self.served, "score": self.score,
                   "vip": self.vip_served_count, "combo": self.best_combo}.get(g_type, 0)
        return min(current, target), target, self.GOAL_UNITS.get(g_type, "")

    def check_level_goal_reached(self):
        # Only active gameplay can satisfy objectives; pause/menu states are inert.
        if self.state != "playing" or self._level_completion_committed:
            return False
        current, target, _ = self.goal_progress()
        if target > 0 and current >= target:
            self.trigger_level_complete()
            return True
        return False

    def trigger_level_complete(self):
        # A level can only be awarded once, from active gameplay.
        if self.state != "playing" or self._level_completion_committed:
            return
        self._level_completion_committed = True
        # Stars: 3 = no hearts lost, 2 = lost one, 1 = lost more (extra shop hearts don't hide mistakes)
        lost = self.max_hearts - self.hearts
        stars = 3 if lost <= 0 else (2 if lost == 1 else 1)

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
        self.save_high_score()

        self.completed_stars = stars
        self.state = "level_complete"
        self.sfx.play("levelup")

    def trigger_level_failed(self):
        if self.state != "playing":
            return
        self.save_high_score()
        self.state = "level_failed"
        self.sfx.play("gameover")

    # ----------------- helpers -----------------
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
                if hasattr(event, "pos") and self.view_scale != 1.0:
                    data = dict(event.dict)
                    data["pos"] = self.to_canvas(event.pos)
                    event = pygame.event.Event(event.type, data)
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
    def open_level_map(self):
        self.level_map = LevelMap(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg, self.assets)
        self.state = "level_select"

    def open_settings(self, return_state):
        self.settings_menu = SettingsMenu(self)       # rebuilt so it always shows the current values
        self.return_state = return_state
        self.state = "settings"

    def open_shop(self, return_state):
        """Shop works on the saved campaign progress so purchases persist between levels."""
        prog = load_progress()
        self.coins = prog.get("coins", 20)
        self.upgrades = dict(prog.get("upgrades", {"patience": 1.0, "tips": 1.0}))
        self.freeze_charges = prog.get("freeze_charges", 0)
        self.max_hearts = prog.get("max_hearts", 3)
        self.return_state = return_state
        self.state = "shop"

    def close_shop(self):
        self.sfx.play("click")
        if self.return_state == "level_select":
            self.open_level_map()                      # refresh coins on the map
        else:
            self.state = self.return_state

    def save_shop_progress(self):
        prog = load_progress()
        prog["coins"] = self.coins
        prog["upgrades"] = self.upgrades
        prog["freeze_charges"] = self.freeze_charges
        prog["max_hearts"] = self.max_hearts
        save_progress(prog)

    def handle_event(self, event):
        """Returns False when the game should quit."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            new_muted = not self.settings.get("muted")
            self.set_audio_muted(new_muted)
            self.fx.text("Sound OFF" if new_muted else "Sound ON", SCREEN_WIDTH // 2, 100, size=24, life=1.0, rise=20)

        if self.state == "menu":
            if self.btn_play.handle_event(event) or (event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)):
                self.sfx.play("click")
                self.open_level_map()
            elif self.btn_settings.handle_event(event):
                self.sfx.play("click")
                self.open_settings("menu")
            elif self.btn_quit.handle_event(event):
                return False

        elif self.state == "level_select":
            self.level_map.handle_event(event, self)

        elif self.state == "level_complete":
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._next_campaign_level()
            elif self.btn_lc_next.handle_event(event):
                self._next_campaign_level()
            elif self.btn_lc_retry.handle_event(event):
                self.start_campaign_level(self.level)
            elif self.btn_lc_map.handle_event(event):
                self.open_level_map()
            elif self.btn_lc_shop.handle_event(event):
                self.sfx.play("click")
                self.open_shop("level_complete")

        elif self.state == "level_failed":
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.start_campaign_level(self.level)
            elif self.btn_lf_retry.handle_event(event):
                self.start_campaign_level(self.level)
            elif self.btn_lf_map.handle_event(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                self.open_level_map()

        elif self.state == "settings":
            self.settings_menu.handle_event(event)

        elif self.state == "playing":
            self._handle_playing(event)

        elif self.state == "paused":
            # Route pause-screen input only to pause controls, never gameplay.
            if self.btn_resume.handle_event(event) or (event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_p)):
                self.state = "playing"
            elif self.btn_pause_map.handle_event(event):
                self.open_level_map()
            elif self.btn_pause_settings.handle_event(event):
                self.sfx.play("click")
                self.open_settings("paused")
            elif self.btn_menu.handle_event(event):
                self.state = "menu"

        elif self.state == "shop":
            self._handle_shop(event)
        return True

    def _next_campaign_level(self):
        if self.level < 60:
            self.start_campaign_level(self.level + 1)
        else:
            self.open_level_map()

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
        if self.btn_shop_next.handle_event(event) or (
                event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE)):
            self.close_shop()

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
                self.vip_served_count += 1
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
        if self.hearts <= 0:
            self.trigger_level_failed()          # plays its own sound; the music keeps looping
        else:
            self.sfx.play("lose")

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
        self.save_shop_progress()
        r = self.btn_shop[key].rect
        self.fx.burst(r.centerx, r.centery, [(255, 225, 90), (255, 255, 255)], n=14)
        self.sfx.play("coin")

    # ----------------- update -----------------
    def update(self, dt):
        self.t += dt
        # quieter music behind the pause screen (and the settings opened from it)
        paused_view = self.state == "paused" or (self.state == "settings" and self.return_state == "paused")
        if paused_view:
            self.music.duck()
        else:
            self.music.unduck()
        if self.state == "level_select":
            self.level_map.update(dt)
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
        # the chef turns to face the customer he is serving
        target = self.target_customer()
        if target is not None and not self.chef.moving:
            dx = target.center_x - (self.chef.x + 39)
            if abs(dx) > 25:
                self.chef.facing = 1 if dx > 0 else -1
        frozen = self.freeze_time > 0
        if frozen:
            self.freeze_time = max(0.0, self.freeze_time - dt)

        # spawn customers on free slots
        cfg = self.level_cfg
        self.spawn_timer += dt
        active = [c for c in self.customers if c.state != "gone"]
        if self.spawn_timer >= cfg["spawn_interval"] and len(active) < min(len(SLOT_POSITIONS), cfg["max_customers"]):
            free = [p for p in SLOT_POSITIONS if p not in {c.slot_x for c in active}]
            if free:
                cust = Customer(
                    self.assets, free[0], CUSTOMER_FEET_Y, self.level,
                    self.upgrades["patience"] * cfg["patience_multiplier"], cfg["max_ingredients"],
                    ingredient_tier=cfg["ingredient_tier"], vip_chance=cfg["vip_chance"])
                cust.lift = 58 if free[0] == SLOT_POSITIONS[2] else 0   # keep neighbouring bubbles apart
                self.customers.append(cust)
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
        elif self.state == "level_select":
            self.level_map.draw(s)
        elif self.state == "settings":
            if self.return_state == "paused":
                self.draw_game()
            else:
                s.blit(self.assets.stretched("restaurant_exterior", SCREEN_WIDTH, SCREEN_HEIGHT), (0, 0))
            self.settings_menu.draw(s)
        else:
            self.draw_game()
            if self.state == "paused":
                self.draw_pause_overlay()
            elif self.state == "shop":
                self.draw_shop()
            elif self.state == "level_complete":
                self.draw_level_complete()
            elif self.state == "level_failed":
                self.draw_level_failed()
        self.fx.draw(s)
        self.fx.draw_overlay(s)

        self.screen.fill((0, 0, 0))
        ox, oy = self.fx.offset()
        if self.view_scale == 1.0:
            self.screen.blit(s, (ox, oy))
        else:
            scaled = pygame.transform.smoothscale(s, self.view_size)
            k = self.view_scale
            self.screen.blit(scaled, (self.view_origin[0] + int(ox * k), self.view_origin[1] + int(oy * k)))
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

    def _pill(self, rect):
        pill = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(pill, (8, 12, 18, 150), pill.get_rect(), border_radius=rect.h // 2)
        self.view.blit(pill, rect.topleft)

    def _draw_star_row(self, surf, cx, y, count, size):
        full = self.assets.fit("ui_star", size, size)
        dim = full.copy()
        dim.fill((60, 62, 74, 255), special_flags=pygame.BLEND_RGBA_MULT)
        gap = 8
        x = cx - (3 * size + 2 * gap) // 2
        for i in range(3):
            surf.blit(full if i < count else dim, (x + i * (size + gap), y))

    def draw_level_complete(self):
        s = self.view
        s.blit(self._overlay((10, 20, 15, 220)), (0, 0))
        cx = SCREEN_WIDTH // 2

        panel = pygame.Rect(cx - 240, 60, 480, 540)
        pygame.draw.rect(s, (30, 38, 52), panel, border_radius=16)
        pygame.draw.rect(s, (255, 215, 100), panel, width=3, border_radius=16)

        title = self.font_lg.render(f"LEVEL {self.level} COMPLETE!", True, (130, 235, 150))
        s.blit(title, (cx - title.get_width() // 2, 80))
        self._draw_star_row(s, cx, 132, self.completed_stars, 54)

        stats = [
            f"Final Score: {self.score}",
            f"Best Combo: x{self.best_combo}",
            f"Customers Served: {self.served}",
            f"Coins: {self.coins}",
        ]
        for idx, stat in enumerate(stats):
            st = self.font_sm.render(stat, True, (240, 230, 210))
            s.blit(st, (cx - st.get_width() // 2, 205 + idx * 27))

        self.btn_lc_next.label = "NEXT LEVEL  [ENTER]" if self.level < 60 else "BACK TO MAP  [ENTER]"
        for b in (self.btn_lc_next, self.btn_lc_retry, self.btn_lc_map, self.btn_lc_shop):
            b.draw(s)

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
        goal = self.font_sm.render(f"Goal: {self.level_cfg['goal_desc']}", True, (255, 225, 145))
        s.blit(goal, (cx - goal.get_width() // 2, cy - 50))
        score = self.font_sm.render(f"Score: {self.score}", True, (240, 230, 210))
        s.blit(score, (cx - score.get_width() // 2, cy - 22))

        self.btn_lf_retry.draw(s)
        self.btn_lf_map.draw(s)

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
        # chef works BEHIND the counter: draw him, then paint the counter (from the background) over his legs
        counter = pygame.Rect(COUNTER_RECT)
        strip = s.subsurface(counter).copy()
        self.chef.draw(s)
        s.blit(strip, counter.topleft)
        for c in self.customers:
            c.draw(s, selected=(c is target), built=built if c is target else None)

        if not self.customers:
            self._text_center(s, 300, self.font_md, "Waiting for customers...", (255, 255, 255))

        if self.freeze_time > 0:
            s.blit(self._overlay((140, 210, 255, 36)), (0, 0))

        self._draw_hud()
        self._draw_panel(target)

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

        # level number + progress toward this level's goal
        self._pill(pygame.Rect(332, 10, 212, 42))
        s.blit(self.font_md.render(f"Lvl {self.level}", True, (100, 220, 250)), (344, 18))
        cur, target, unit = self.goal_progress()
        frac = max(0.0, min(1.0, cur / target)) if target else 0.0
        bx, by, bw = 420, 17, 112
        pygame.draw.rect(s, (35, 45, 58), (bx, by, bw, 10), border_radius=5)
        if frac > 0:
            pygame.draw.rect(s, (100, 220, 250), (bx, by, max(6, int(bw * frac)), 10), border_radius=5)
        pygame.draw.rect(s, (200, 230, 245), (bx, by, bw, 10), width=1, border_radius=5)
        s.blit(self.font_xs.render(f"{cur}/{target} {unit}", True, (200, 230, 245)), (bx, by + 13))

        # combo
        if self.streak >= 2:
            badge = self._outlined(f"COMBO x{self.streak}", 20, (255, 160, 70))
            s.blit(badge, (556, 31 - badge.get_height() // 2))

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
        self._text_center(s, 200, self.font_lg, "PAUSED", (255, 255, 255))
        self.btn_resume.draw(s)
        self.btn_pause_map.draw(s)
        self.btn_pause_settings.draw(s)
        self.btn_menu.draw(s)
        self._text_center(s, 545, self.font_xs, CONTROLS_HINT, (225, 220, 205))

    def draw_shop(self):
        s = self.view
        s.blit(self._overlay((12, 14, 22, 225)), (0, 0))
        if self.return_state == "level_complete":
            self._text_center(s, 80, self.font_lg, f"LEVEL {self.level} COMPLETE!", (130, 235, 150))
        else:
            self._text_center(s, 80, self.font_lg, "UPGRADE SHOP", (255, 225, 115))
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


if __name__ == "__main__":
    Game().run()
