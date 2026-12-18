"""
main.py
Complete playable 2D burger-assembly game in Python with pygame.
Features menu, game loop, pause, shop, high scores, burger assembly, and chef/customer animations.
"""

import os
import sys
import json
import random
import pygame
from PIL import Image, ImageFilter

from asset_manager import AssetManager
from burger import Burger
from chef import Chef
from customer import Customer
from order import INGREDIENT_SPRITE, INGREDIENT_KEY
from button import Button
from campaign import CampaignMap, get_region_for_level, load_campaign_data, save_campaign_data
from settings_menu import SettingsMenu

# ----------------- CONFIG & CONSTANTS -----------------
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 640
FPS = 60
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "high_score.json")

COLOR_BG = (40, 30, 20)
COLOR_TEXT = (240, 230, 210)

INGREDIENT_LIST = [
    ("bun_bottom", "Bottom Bun (1)"),
    ("patty", "Patty (2)"),
    ("cheese", "Cheese (3)"),
    ("lettuce", "Lettuce (4)"),
    ("tomato", "Tomato (5)"),
    ("bun_top", "Top Bun (6)"),
]

class Game:
    def __init__(self):
        pygame.init()
        # Audio is optional; allow startup when no audio device is available.
        try:
            pygame.mixer.init()
        except pygame.error:
            pass
        # Keep a fixed logical canvas for all existing game/UI coordinates.
        # The display surface may use the monitor's native resolution in fullscreen.
        self.display = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.screen = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)).convert()
        # Cache display-sized artwork so static backgrounds are not resampled
        # every frame. Pillow is already a project dependency.
        self._scaled_asset_cache = {}
        self._present_size = None
        self._present_surface = None
        pygame.display.set_caption("Burger-Assembly Master")
        self.clock = pygame.time.Clock()

        self.assets = AssetManager(scale=1)
        self.font_sm = pygame.font.SysFont("Arial", 18, bold=True)
        self.font_md = pygame.font.SysFont("Arial", 24, bold=True)
        self.font_lg = pygame.font.SysFont("Arial", 36, bold=True)

        self.state = "menu"
        self.score = 0
        self.coins = 50
        self.hearts = 3
        self.level = 1
        self.high_score = self.load_high_score()

        self.upgrades = {"patience": 1.0, "tips": 1.0, "speed": 1.0}

        stations = {"counter": 280, "kitchen": 680}
        self.chef = Chef(self.assets, stations, ground_y=465)
        self.burger = Burger()
        self.customers = []
        self.spawn_timer = 5.0
        self.spawn_interval = 5.5

        self.feedbacks = []
        self.bg_name = "bg_city"
        self.exterior_bg = self.assets.load("restaurant_exterior")
        self.interior_bg = self.assets.load("restaurant_interior")

        self.campaign_map = CampaignMap(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg, self.assets)

        self.setup_buttons()

    def load_high_score(self):
        """Load the saved high score, falling back safely when no save exists."""
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
                data = json.load(save_file)
            return max(0, int(data.get("high_score", 0)))
        except (OSError, ValueError, TypeError):
            return 0

    def save_high_score(self):
        """Persist the best score without interrupting gameplay on I/O errors."""
        self.high_score = max(self.high_score, self.score)
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as save_file:
                json.dump({"high_score": self.high_score}, save_file, indent=2)
        except OSError:
            pass

    def setup_buttons(self):
        """Create all menu, gameplay, pause, and shop controls."""
        cx = SCREEN_WIDTH // 2
        self.btn_play = Button(cx - 140, 395, 280, 52, "PLAY", font=self.font_lg)
        self.btn_settings = Button(cx - 140, 460, 280, 52, "SETTINGS", font=self.font_lg)
        self.btn_quit = Button(cx - 140, 525, 280, 52, "QUIT", font=self.font_lg)
        self.btn_pause = Button(SCREEN_WIDTH - 112, 8, 92, 46, "PAUSE", font=self.font_sm)

        self.ingredient_buttons = []
        for index, (_, label) in enumerate(INGREDIENT_LIST):
            key = str(index + 1)
            self.ingredient_buttons.append(
                (key, Button(16 + index * 156, 578, 148, 48, label.replace(" (", " [").replace(")", "]"), font=self.font_sm))
            )
        self.btn_serve = Button(375, 508, 175, 42, "SERVE  [ENT]", font=self.font_sm)
        self.btn_trash = Button(560, 508, 175, 42, "CLEAR  [BKSP]", font=self.font_sm)

        self.btn_resume = Button(cx - 110, 260, 220, 45, "RESUME", font=self.font_md)
        self.btn_pause_settings = Button(cx - 110, 320, 220, 45, "SETTINGS", font=self.font_md)
        self.btn_menu = Button(cx - 110, 380, 220, 45, "MAIN MENU", font=self.font_md)
        self.btn_shop_patience = Button(cx - 180, 230, 360, 48, "PATIENCE +25% (30 coins)", font=self.font_sm)
        self.btn_shop_tips = Button(cx - 180, 290, 360, 48, "TIPS +20% (40 coins)", font=self.font_sm)
        self.btn_shop_speed = Button(cx - 180, 350, 360, 48, "CHEF SPEED +15% (35 coins)", font=self.font_sm)
        self.btn_shop_next = Button(cx - 110, 430, 220, 50, "CONTINUE", font=self.font_md)
        self.btn_restart = Button(cx - 110, 350, 220, 50, "RESTART", font=self.font_md)

    def start_campaign_level(self, lvl):
        self.level = lvl
        self.score = 0
        self.coins = 20 + lvl * 5
        self.hearts = 3
        self.customers = []
        self.burger.clear()
        self.spawn_timer = 0.0
        self.spawn_interval = max(2.5, 5.5 - lvl * 0.05)
        
        region = get_region_for_level(lvl)
        self.bg_name = region["bg"]
        self.exterior_bg = self.assets.load("restaurant_exterior")
        self.state = "playing"

    def complete_current_level(self):
        # Calculate stars based on remaining hearts & score
        target_score = self.level * 500
        stars = 3 if self.score >= target_score * 1.2 else (2 if self.score >= target_score else 1)
        
        # Save campaign progress
        cdata = self.campaign_map.data
        lvl_str = str(self.level)
        if lvl_str not in cdata["levels"]:
            cdata["levels"][lvl_str] = {"stars": 0, "high_score": 0}
        
        cdata["levels"][lvl_str]["stars"] = max(cdata["levels"][lvl_str].get("stars", 0), stars)
        cdata["levels"][lvl_str]["high_score"] = max(cdata["levels"][lvl_str].get("high_score", 0), self.score)
        
        # Unlock next level
        next_lvl = self.level + 1
        if next_lvl <= 60:
            cdata["max_unlocked"] = max(cdata["max_unlocked"], next_lvl)
            
        save_campaign_data(cdata)
        
        # Return to campaign map
        self.campaign_map = CampaignMap(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg, self.assets)
        self.campaign_map.focus_on_level(min(60, self.level + 1))
        self.state = "campaign_map"

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                # Convert physical display mouse coordinates to the game's
                # fixed 960x640 logical coordinate space.
                if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                    event_data = event.dict.copy()
                    display_w, display_h = self.display.get_size()
                    if "pos" in event_data:
                        event_data["pos"] = (
                            round(event_data["pos"][0] * SCREEN_WIDTH / max(1, display_w)),
                            round(event_data["pos"][1] * SCREEN_HEIGHT / max(1, display_h)),
                        )
                    if event.type == pygame.MOUSEMOTION and "rel" in event_data:
                        event_data["rel"] = (
                            round(event_data["rel"][0] * SCREEN_WIDTH / max(1, display_w)),
                            round(event_data["rel"][1] * SCREEN_HEIGHT / max(1, display_h)),
                        )
                    event = pygame.event.Event(event.type, event_data)
                self.handle_event(event)

            self.update(dt)
            self.draw()

        self.save_high_score()
        pygame.quit()
        sys.exit()

    def handle_event(self, event):
        if self.state == "menu":
            if self.btn_play.handle_event(event):
                # Open Candy Crush style campaign map instead of instantly starting level 1
                self.campaign_map = CampaignMap(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg, self.assets)
                self.state = "campaign_map"
            elif self.btn_settings.handle_event(event):
                self.return_state = "menu"
                self.settings_menu = SettingsMenu(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg)
                self.state = "settings"
            elif self.btn_quit.handle_event(event):
                pygame.quit()
                sys.exit()

        elif self.state == "campaign_map":
            self.campaign_map.handle_event(event, self)

        elif self.state == "settings":
            self.settings_menu.handle_event(event, self)

        elif self.state == "playing":
            if self.btn_pause.handle_event(event):
                self.state = "paused"
            elif self.btn_serve.handle_event(event):
                self.try_serve_burger()
            elif self.btn_trash.handle_event(event):
                self.burger.clear()
                self.chef.grab_ingredient()

            for ing_key, btn in self.ingredient_buttons:
                if btn.handle_event(event):
                    if self.burger.add_from_key(ing_key):
                        self.chef.grab_ingredient(ing_key)

            if event.type == pygame.KEYDOWN:
                if event.key in KEY_MAP:
                    ing_key = KEY_MAP[event.key]
                    if self.burger.add_from_key(ing_key):
                        self.chef.grab_ingredient(ing_key)
                elif event.key == pygame.K_RETURN:
                    self.try_serve_burger()
                elif event.key == pygame.K_BACKSPACE:
                    self.burger.clear()
                    self.chef.grab_ingredient()
                elif event.key == pygame.K_ESCAPE:
                    self.state = "paused"

        elif self.state == "paused":
            if self.btn_resume.handle_event(event):
                self.state = "playing"
            elif self.btn_pause_settings.handle_event(event):
                self.return_state = "paused"
                self.settings_menu = SettingsMenu(SCREEN_WIDTH, SCREEN_HEIGHT, self.font_sm, self.font_md, self.font_lg)
                self.state = "settings"
            elif self.btn_menu.handle_event(event):
                self.state = "menu"
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.state = "playing"

        elif self.state == "shop":
            if self.btn_shop_patience.handle_event(event):
                if self.coins >= 30:
                    self.coins -= 30
                    self.upgrades["patience"] += 0.25
            elif self.btn_shop_tips.handle_event(event):
                if self.coins >= 40:
                    self.coins -= 40
                    self.upgrades["tips"] += 0.20
            elif self.btn_shop_speed.handle_event(event):
                if self.coins >= 35:
                    self.coins -= 35
                    self.upgrades["speed"] += 0.15
                    self.chef.speed *= 1.15
                    self.chef.run_speed *= 1.15
            elif self.btn_shop_next.handle_event(event):
                self.level += 1
                if self.level == 2:
                    self.bg_name = "bg_park"
                elif self.level >= 3:
                    self.bg_name = "bg_town"
                self.customers = []
                self.state = "playing"

        elif self.state == "game_over":
            if self.btn_restart.handle_event(event):
                self.reset_game()
                self.state = "playing"
            elif self.btn_menu.handle_event(event):
                self.state = "menu"





    def try_serve_burger(self):
        if self.burger.empty:
            return

        waiting_customer = next((c for c in self.customers if c.state == "waiting"), None)
        if not waiting_customer:
            return

        served_stack = self.burger.serve_and_reset()
        result = waiting_customer.order.score_against(served_stack)

        if result == "correct":
            pts = 100 * self.level
            tip = int(20 * self.upgrades["tips"])
            self.score += pts + tip
            self.coins += 10 + int(5 * self.upgrades["tips"])
            waiting_customer.leaving = True
            waiting_customer.state = "leaving"
            self.chef.serve(holding_burger=True)
            self.chef.celebrate()
            self.feedbacks.append(("ui_check", 1.2, waiting_customer.slot_x, waiting_customer.slot_y - 80))
        elif result == "close":
            pts = 40 * self.level
            self.score += pts
            self.coins += 5
            waiting_customer.leaving = True
            waiting_customer.state = "leaving"
            self.chef.serve(holding_burger=True)
            self.feedbacks.append(("ui_check", 1.2, waiting_customer.slot_x, waiting_customer.slot_y - 80))
        else:
            self.chef.get_dizzy()
            self.hearts -= 1
            self.feedbacks.append(("ui_x", 1.2, waiting_customer.slot_x, waiting_customer.slot_y - 80))
            if self.hearts <= 0:
                self.state = "game_over"
                self.save_high_score()

    def update(self, dt):
        if self.state == "playing":
            self.chef.update(dt)

            self.spawn_timer += dt
            max_customers = min(3, 1 + self.level)
            active_customers = [c for c in self.customers if c.state != "gone"]
            if self.spawn_timer >= self.spawn_interval and len(active_customers) < max_customers:
                self.spawn_timer = 0.0
                slot_positions = (190, 450, 710)
                taken = {c.slot_x for c in active_customers}
                free_slots = [p for p in slot_positions if p not in taken]
                slot_x = free_slots[0] if free_slots else slot_positions[-1]
                new_customer = Customer(self.assets, slot_x, 455, self.level, self.upgrades["patience"], max_ingredients=4 + min(2, self.level))
                self.customers.append(new_customer)

            for c in self.customers:
                was_waiting = c.state == "waiting"
                c.update(dt)
                if was_waiting and c.state == "leaving" and c.patience <= 0:
                    c.leaving = True
                    c.state = "leaving"
                    self.hearts -= 1
                    self.feedbacks.append(("ui_x", 1.2, c.slot_x, c.slot_y - 80))
                    self.chef.get_dizzy()
                    if self.hearts <= 0:
                        self.state = "game_over"
                        self.save_high_score()

            self.customers = [c for c in self.customers if c.state != "gone"]

            if self.score >= self.level * 500:
                self.complete_current_level()

        for fb in list(self.feedbacks):
            icon_name, timer, fx, fy = fb
            timer -= dt
            if timer <= 0:
                self.feedbacks.remove(fb)
            else:
                self.feedbacks[self.feedbacks.index(fb)] = (icon_name, timer, fx, fy)


    def draw(self):
        self.screen.fill(COLOR_BG)

        if self.state == "menu":
            self.draw_menu()
        elif self.state == "campaign_map":
            self.campaign_map.update(1.0 / FPS) # or animate
            self.campaign_map.draw(self.screen)
        elif self.state == "settings":
            if getattr(self, "return_state", "menu") == "paused":
                # Draw underlying game/pause state first so it's visible behind settings
                self.draw_game()
                self.draw_pause_overlay()
            else:
                self.draw_menu()
            self.settings_menu.draw(self.screen)
        elif self.state in ("playing", "paused"):
            self.draw_game()
            if self.state == "paused":
                self.draw_pause_overlay()
        elif self.state == "shop":
            self.draw_shop()
        elif self.state == "game_over":
            self.draw_game_over()

        self._present_frame()
        pygame.display.flip()

    def _present_frame(self):
        """Present the logical canvas with high-quality, sharpened fullscreen scaling."""
        display_size = self.display.get_size()
        if display_size == (SCREEN_WIDTH, SCREEN_HEIGHT):
            self.display.blit(self.screen, (0, 0))
            return

        # Lanczos retains more edge detail than bilinear smoothscale. A mild
        # unsharp mask restores crisp outlines without harsh halos.
        frame_bytes = pygame.image.tostring(self.screen, "RGB")
        image = Image.frombytes("RGB", (SCREEN_WIDTH, SCREEN_HEIGHT), frame_bytes)
        image = image.resize(display_size, Image.Resampling.LANCZOS)
        image = image.filter(ImageFilter.UnsharpMask(radius=1.0, percent=125, threshold=3))
        pygame_frame = pygame.image.fromstring(image.tobytes(), display_size, "RGB")
        self.display.blit(pygame_frame, (0, 0))

    def _scaled_asset(self, name, size):
        """Return a cached, high-quality scaled asset for the logical canvas."""
        key = (name, tuple(size))
        cached = self._scaled_asset_cache.get(key)
        if cached is None:
            source = self.assets.load(name)
            cached = pygame.transform.smoothscale(source, size)
            self._scaled_asset_cache[key] = cached
        return cached

    def draw_menu(self):
        bg = self._scaled_asset("restaurant_exterior", (SCREEN_WIDTH, SCREEN_HEIGHT))
        self.screen.blit(bg, (0, 0))

        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((20, 20, 30, 160))
        self.screen.blit(overlay, (0, 0))

        title_font = pygame.font.SysFont("Arial", 30, bold=True)
        title = title_font.render("BURGER-ASSEMBLY MASTER", True, (255, 225, 115))
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 330))

        hs_txt = self.font_md.render(f" HIGH SCORE: {self.high_score} ", True, (255, 255, 255))
        self.screen.blit(hs_txt, (SCREEN_WIDTH // 2 - hs_txt.get_width() // 2, 382))

        self.btn_play.draw(self.screen)
        self.btn_settings.draw(self.screen)
        self.btn_quit.draw(self.screen)

    def draw_game(self):
        # Use provided bg.webp as the full-screen immersive gameplay background
        bg_img = self._scaled_asset("bg.webp", (SCREEN_WIDTH, SCREEN_HEIGHT))
        self.screen.blit(bg_img, (0, 0))

        # Atmospheric lighting overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((30, 20, 10, 40))
        self.screen.blit(overlay, (0, 0))

        for c in self.customers:
            c.draw(self.screen, show_order_bubble=True, ui=None)

        self.chef.draw(self.screen)

        for icon_name, timer, fx, fy in self.feedbacks:
            ic = self.assets.load(icon_name)
            ic = pygame.transform.smoothscale(ic, (36, 36))
            self.screen.blit(ic, (int(fx - 18), int(fy - int(1.2 - timer) * 20)))

        # Professional Top HUD Bar with rounded pill container and drop shadow
        hud_rect = pygame.Rect(12, 12, SCREEN_WIDTH - 24, 56)
        pygame.draw.rect(self.screen, (15, 20, 30, 220), hud_rect, border_radius=28)
        pygame.draw.rect(self.screen, (255, 205, 90, 180), hud_rect, width=2, border_radius=28)

        # Coins Badge
        coin_icon = pygame.transform.smoothscale(self.assets.load("ui_coin"), (26, 26))
        self.screen.blit(coin_icon, (28, 27))
        c_txt = self.font_md.render(str(self.coins), True, (255, 230, 120))
        self.screen.blit(c_txt, (62, 24))

        # Score Badge with Star
        star_icon = pygame.transform.smoothscale(self.assets.load("ui_star"), (26, 26))
        self.screen.blit(star_icon, (160, 27))
        s_txt = self.font_md.render(f"{self.score}", True, (255, 255, 255))
        self.screen.blit(s_txt, (194, 24))

        # Level Objective Progress Badge
        target_score = self.level * 500
        prog_pct = min(1.0, self.score / max(1, target_score))
        lvl_badge = pygame.Rect(320, 22, 190, 36)
        pygame.draw.rect(self.screen, (30, 40, 55), lvl_badge, border_radius=18)
        pygame.draw.rect(self.screen, (100, 220, 250), lvl_badge, width=2, border_radius=18)
        
        # Progress fill inside badge
        if prog_pct > 0:
            fill_rect = pygame.Rect(322, 24, int(186 * prog_pct), 32)
            fill_surf = pygame.Surface((fill_rect.width, fill_rect.height), pygame.SRCALPHA)
            fill_surf.fill((60, 140, 200, 100))
            self.screen.blit(fill_surf, (fill_rect.x, fill_rect.y))

        lvl_txt = self.font_sm.render(f"LEVEL {self.level}  ({int(prog_pct * 100)}%)", True, (220, 245, 255))
        self.screen.blit(lvl_txt, (lvl_badge.centerx - lvl_txt.get_width() // 2, lvl_badge.centery - lvl_txt.get_height() // 2))

        # Hearts / Lives
        heart_icon = pygame.transform.smoothscale(self.assets.load("ui_heart"), (26, 26))
        for i in range(self.hearts):
            self.screen.blit(heart_icon, (SCREEN_WIDTH - 150 - i * 36, 27))

        self.btn_pause.draw(self.screen)

        # Bottom Kitchen Preparation Tray & Toolbar Panel
        panel_rect = pygame.Rect(10, 460, SCREEN_WIDTH - 20, 172)
        pygame.draw.rect(self.screen, (22, 28, 38, 245), panel_rect, border_radius=18)
        pygame.draw.rect(self.screen, (255, 195, 80), panel_rect, width=3, border_radius=18)

        # Burger Assembly Tray Header
        build_label = self.font_sm.render(f"BURGER ASSEMBLY TRAY ({len(self.burger.list())}/{self.burger.max_height})", True, (255, 215, 110))
        self.screen.blit(build_label, (25, 474))

        # Visual Burger Tray Slot
        tray_slot = pygame.Rect(20, 502, 330, 60)
        pygame.draw.rect(self.screen, (35, 45, 60), tray_slot, border_radius=10)
        pygame.draw.rect(self.screen, (90, 110, 140), tray_slot, width=2, border_radius=10)

        stack_x = 30
        stack_y = 514
        for ing in self.burger.list():
            icon_name = INGREDIENT_SPRITE.get(ing)
            if icon_name:
                ic = self.assets.load(icon_name)
                ic = pygame.transform.smoothscale(ic, (36, 36))
                self.screen.blit(ic, (stack_x, stack_y))
                stack_x += 38

        # Action Buttons (Serve & Clear)
        self.btn_serve.draw(self.screen)
        self.btn_trash.draw(self.screen)

        # Ingredient Toolbar (Interactive Buttons)
        for ing_key, btn in self.ingredient_buttons:
            btn.draw(self.screen)

    def draw_pause_overlay(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        title = self.font_lg.render("PAUSED", True, (255, 220, 100))
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 190))

        self.btn_resume.draw(self.screen)
        self.btn_pause_settings.draw(self.screen)
        self.btn_menu.draw(self.screen)

    def draw_shop(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((20, 25, 35, 240))
        self.screen.blit(overlay, (0, 0))

        title = self.font_lg.render("UPGRADE SHOP", True, (255, 220, 100))
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 100))

        coin_icon = pygame.transform.smoothscale(self.assets.load("ui_coin"), (24, 24))
        self.screen.blit(coin_icon, (SCREEN_WIDTH // 2 - 60, 155))
        c_txt = self.font_md.render(f"Coins: {self.coins}", True, (255, 220, 100))
        self.screen.blit(c_txt, (SCREEN_WIDTH // 2 - 28, 153))

        self.btn_shop_patience.draw(self.screen)
        self.btn_shop_tips.draw(self.screen)
        self.btn_shop_speed.draw(self.screen)
        self.btn_shop_next.draw(self.screen)

    def draw_game_over(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((40, 10, 10, 220))
        self.screen.blit(overlay, (0, 0))

        title = self.font_lg.render("GAME OVER", True, (255, 100, 100))
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 160))

        score_txt = self.font_md.render(f"Final Score: {self.score}", True, (240, 240, 240))
        self.screen.blit(score_txt, (SCREEN_WIDTH // 2 - score_txt.get_width() // 2, 230))

        hs_txt = self.font_md.render(f"High Score: {max(self.high_score, self.score)}", True, (255, 220, 100))
        self.screen.blit(hs_txt, (SCREEN_WIDTH // 2 - hs_txt.get_width() // 2, 280))

        self.btn_restart.draw(self.screen)
        self.btn_menu.draw(self.screen)


KEY_MAP = {
    pygame.K_1: "1",
    pygame.K_2: "2",
    pygame.K_3: "3",
    pygame.K_4: "4",
    pygame.K_5: "5",
    pygame.K_6: "6",
}


if __name__ == "__main__":
    game = Game()
    game.run()
