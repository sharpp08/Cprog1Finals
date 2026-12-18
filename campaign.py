import json
import os
import pygame

# ----------------- CAMPAIGN CONFIG & CONSTANTS -----------------
CAMPAIGN_SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "campaign_save.json")

# 6 Campaign Regions (10 levels each -> 60 levels total)
REGIONS = [
    {
        "id": 1,
        "name": "Beginner Kitchen",
        "levels": range(1, 11),
        "bg": "bg_town",
        "color": (90, 180, 110),
        "desc": "Cozy kitchen, warm colors, and beginner orders."
    },
    {
        "id": 2,
        "name": "Busy Burger Shop",
        "levels": range(11, 21),
        "bg": "bg_park",
        "color": (80, 150, 210),
        "desc": "Busy restaurant counters and faster customers."
    },
    {
        "id": 3,
        "name": "Advanced Kitchen",
        "levels": range(21, 31),
        "bg": "bg_city",
        "color": (160, 100, 220),
        "desc": "Professional kitchen environment with complex burgers."
    },
    {
        "id": 4,
        "name": "Rush Hour",
        "levels": range(31, 41),
        "bg": "bg_town",
        "color": (230, 140, 70),
        "desc": "Crowded restaurant and high-speed challenges."
    },
    {
        "id": 5,
        "name": "Master Chef",
        "levels": range(41, 51),
        "bg": "bg_park",
        "color": (220, 80, 90),
        "desc": "Premium restaurant with strict timing requirements."
    },
    {
        "id": 6,
        "name": "Burger Champion",
        "levels": range(51, 61),
        "bg": "bg_city",
        "color": (255, 215, 0),
        "desc": "Championship arena! The ultimate burger test."
    },
]

def get_region_for_level(lvl):
    for r in REGIONS:
        if lvl in r["levels"]:
            return r
    return REGIONS[0]

def load_campaign_data():
    try:
        if os.path.exists(CAMPAIGN_SAVE_FILE):
            with open(CAMPAIGN_SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data
    except Exception:
        pass
    # Default initial data: level 1 unlocked
    return {
        "max_unlocked": 1,
        "levels": {str(i): {"stars": 0, "high_score": 0} for i in range(1, 61)}
    }

def save_campaign_data(data):
    try:
        with open(CAMPAIGN_SAVE_FILE, "w", encoding="str" if False else "utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass

class CampaignMap:
    def __init__(self, screen_width, screen_height, font_sm, font_md, font_lg, assets):
        self.sw = screen_width
        self.sh = screen_height
        self.font_sm = font_sm
        self.font_md = font_md
        self.font_lg = font_lg
        self.assets = assets

        self.data = load_campaign_data()
        self.scroll_y = 0.0
        self.target_scroll_y = 0.0
        
        # Total map height: 60 levels spaced out vertically (~110 pixels per level + regions)
        self.total_map_height = 6500
        self.visible_height = self.sh - 80 # leave header space

        # Generate node positions along a winding path
        self.nodes = {}
        self.generate_nodes()

        # Popup state
        self.selected_level = None
        self.popup_active = False

        # Back button to main menu
        from button import Button
        self.btn_back = Button(20, 16, 120, 40, "<- MENU", font=self.font_sm)
        
        # Focus camera on current highest unlocked level initially
        self.focus_on_level(self.data.get("max_unlocked", 1))

    def generate_nodes(self):
        # 60 levels placed top-to-bottom with a winding X path (sine wave or zig-zag)
        import math
        start_y = 200
        spacing_y = 100
        center_x = self.sw // 2

        for i in range(1, 61):
            # Winding X offset using sine wave + zig zag
            offset_x = int(math.sin(i * 0.4) * 220 + math.cos(i * 0.2) * 80)
            x = center_x + offset_x
            y = start_y + (i - 1) * spacing_y

            region = get_region_for_level(i)
            is_boss = (i % 10 == 0)

            self.nodes[i] = {
                "level": i,
                "x": x,
                "y": y,
                "region": region,
                "is_boss": is_boss,
                "name": f"Level {i}: {region['name']} {'Boss' if is_boss else 'Stage'}"
            }

    def focus_on_level(self, lvl):
        if lvl in self.nodes:
            node_y = self.nodes[lvl]["y"]
            # Center this node on screen
            self.target_scroll_y = max(0, min(self.total_map_height - self.sh, node_y - self.sh // 2))
            self.scroll_y = self.target_scroll_y

    def handle_event(self, event, main_game_instance):
        if self.btn_back.handle_event(event):
            main_game_instance.state = "menu"
            return

        if event.type == pygame.MOUSEWHEEL:
            self.target_scroll_y -= event.y * 50
            self.target_scroll_y = max(0, min(self.total_map_height - self.sh, self.target_scroll_y))

        if self.popup_active:
            # Handle popup buttons
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                # Check popup bounds
                pw, ph = 500, 420
                px = (self.sw - pw) // 2
                py = (self.sh - ph) // 2
                
                # Close (X or outside or close button)
                close_btn_rect = pygame.Rect(px + pw - 45, py + 15, 30, 30)
                play_btn_rect = pygame.Rect(px + 60, py + ph - 70, pw - 120, 45)
                
                if close_btn_rect.collidepoint(mx, my):
                    self.popup_active = False
                elif play_btn_rect.collidepoint(mx, my):
                    # Launch level!
                    self.popup_active = False
                    main_game_instance.start_campaign_level(self.selected_level)
                elif not pygame.Rect(px, py, pw, ph).collidepoint(mx, my):
                    self.popup_active = False
            return

        # Map node clicking & drag scrolling
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mx, my = event.pos
                world_y = my + self.scroll_y
                
                # Check node clicks
                max_unlocked = self.data.get("max_unlocked", 1)
                for lvl, node in self.nodes.items():
                    dist = ((mx - node["x"]) ** 2 + (world_y - node["y"]) ** 2) ** 0.5
                    radius = 32 if node["is_boss"] else 24
                    if dist <= radius:
                        if lvl <= max_unlocked:
                            self.selected_level = lvl
                            self.popup_active = True
                        else:
                            # Locked feedback or click
                            pass
            elif event.button == 3: # Right click or drag start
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

    def update(self, dt):
        # Smooth scrolling interpolation
        self.scroll_y += (self.target_scroll_y - self.scroll_y) * min(1.0, dt * 12)

    def draw(self, surface):
        # 1. Draw scrolling background & winding path
        surface.fill((30, 25, 35))

        # Draw decorative background strips for regions
        for region in REGIONS:
            # find min/max y for this region
            region_lvls = list(region["levels"])
            min_y = self.nodes[region_lvls[0]]["y"] - 60
            max_y = self.nodes[region_lvls[-1]]["y"] + 60
            
            screen_y1 = min_y - self.scroll_y
            screen_y2 = max_y - self.scroll_y
            
            if screen_y2 > 0 and screen_y1 < self.sh:
                # Region banner / background tint
                reg_surf = pygame.Surface((self.sw, max(10, screen_y2 - screen_y1)), pygame.SRCALPHA)
                base_color = region["color"]
                reg_surf.fill((base_color[0], base_color[1], base_color[2], 25))
                surface.blit(reg_surf, (0, screen_y1))

                # Region Header label if visible
                if screen_y1 < self.sh / 2 < screen_y2:
                    banner_rect = pygame.Rect(self.sw // 2 - 180, screen_y1 + 10, 360, 36)
                    pygame.draw.rect(surface, (20, 20, 30, 200), banner_rect, border_radius=18)
                    pygame.draw.rect(surface, base_color, banner_rect, width=2, border_radius=18)
                    rtxt = self.font_md.render(f"=== {region['name'].upper()} ===", True, base_color)
                    surface.blit(rtxt, (banner_rect.centerx - rtxt.get_width() // 2, banner_rect.centery - rtxt.get_height() // 2))

        # 2. Draw winding path connecting lines
        import math
        prev_pt = None
        for i in range(1, 61):
            node = self.nodes[i]
            pt = (node["x"], node["y"] - self.scroll_y)
            if prev_pt:
                # Draw connecting dashed / glowing path
                pygame.draw.line(surface, (200, 180, 140), prev_pt, pt, 6)
            prev_pt = pt

        # 3. Draw level nodes
        max_unlocked = self.data.get("max_unlocked", 1)
        levels_data = self.data.get("levels", {})

        for i in range(1, 61):
            node = self.nodes[i]
            nx, ny = node["x"], node["y"] - self.scroll_y
            
            if ny < -80 or ny > self.sh + 80:
                continue # off screen optimization

            is_unlocked = (i <= max_unlocked)
            is_current = (i == max_unlocked)
            is_boss = node["is_boss"]
            radius = 30 if is_boss else 22
            
            lvl_info = levels_data.get(str(i), {"stars": 0})
            stars = lvl_info.get("stars", 0)

            # Node background color
            if not is_unlocked:
                node_color = (70, 70, 80)
                border_color = (40, 40, 50)
            elif is_current:
                # Pulsing current node glow
                pulse = int(200 + 55 * math.sin(pygame.time.get_ticks() * 0.008))
                node_color = (255, 215, 0)
                border_color = (pulse, pulse, 100)
            elif stars > 0:
                node_color = (90, 220, 130) # Completed
                border_color = (40, 150, 70)
            else:
                node_color = (100, 180, 250) # Unlocked but unplayed
                border_color = (40, 100, 180)

            # Draw circle
            pygame.draw.circle(surface, border_color, (nx, ny + 3), radius) # shadow
            pygame.draw.circle(surface, node_color, (nx, ny), radius)
            pygame.draw.circle(surface, (255, 255, 255), (nx, ny), radius - 4, width=3)

            # Node label / icon
            if not is_unlocked:
                # Lock icon text or symbol
                lock_txt = self.font_sm.render("X", True, (150, 150, 150))
                surface.blit(lock_txt, (nx - lock_txt.get_width() // 2, ny - lock_txt.get_height() // 2))
            else:
                num_txt = self.font_md.render(str(i), True, (30, 30, 40) if is_current else (255, 255, 255))
                surface.blit(num_txt, (nx - num_txt.get_width() // 2, ny - num_txt.get_height() // 2))

            # Draw stars below node if completed
            if is_unlocked and stars > 0:
                star_str = "*" * stars + "-" * (3 - stars)
                star_txt = self.font_sm.render(star_str, True, (255, 215, 0))
                surface.blit(star_txt, (nx - star_txt.get_width() // 2, ny + radius + 2))

        # 4. Top UI Header
        header_surf = pygame.Surface((self.sw, 70), pygame.SRCALPHA)
        header_surf.fill((25, 20, 30, 230))
        surface.blit(header_surf, (0, 0))
        pygame.draw.line(surface, (255, 215, 0), (0, 70), (self.sw, 70), 3)

        title_txt = self.font_lg.render("BURGER CAMPAIGN MAP", True, (255, 225, 120))
        surface.blit(title_txt, (self.sw // 2 - title_txt.get_width() // 2, 15))

        self.btn_back.draw(surface)

        # 5. Level Info Popup if active
        if self.popup_active and self.selected_level:
            self.draw_popup(surface)

    def draw_popup(self, surface):
        # Dim background
        dim = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 185))
        surface.blit(dim, (0, 0))

        pw, ph = 520, 440
        px = (self.sw - pw) // 2
        py = (self.sh - ph) // 2

        popup_rect = pygame.Rect(px, py, pw, ph)
        pygame.draw.rect(surface, (35, 30, 45), popup_rect, border_radius=16)
        pygame.draw.rect(surface, (255, 215, 0), popup_rect, width=3, border_radius=16)

        lvl = self.selected_level
        node = self.nodes[lvl]
        region = node["region"]
        lvl_data = self.data.get("levels", {}).get(str(lvl), {"stars": 0, "high_score": 0})

        # Header inside popup
        title = self.font_lg.render(f"LEVEL {lvl}", True, (255, 225, 100))
        surface.blit(title, (px + 30, py + 25))

        reg_txt = self.font_md.render(region["name"], True, region["color"])
        surface.blit(reg_txt, (px + 30, py + 68))

        # Details
        desc = region["desc"]
        d_txt = self.font_sm.render(desc, True, (220, 220, 220))
        surface.blit(d_txt, (px + 30, py + 110))

        # Objectives / stats
        target_score = lvl * 500
        customers_count = 3 + min(5, lvl // 5)
        difficulty = "Boss Battle" if node["is_boss"] else ("Normal" if lvl < 20 else ("Hard" if lvl < 40 else "Expert"))

        details = [
            f"Target Score: {target_score} pts",
            f"Customer Wave: {customers_count} max active",
            f"Difficulty: {difficulty}",
            f"Best High Score: {lvl_data.get('high_score', 0)}",
            f"Earned Stars: {'*' * lvl_data.get('stars', 0)}"
        ]

        for idx, det in enumerate(details):
            dt = self.font_sm.render(det, True, (240, 230, 200))
            surface.blit(dt, (px + 40, py + 155 + idx * 30))

        # Play Button & Close X
        from button import Button
        btn_play_popup = Button(px + 60, py + ph - 75, pw - 120, 48, f"START LEVEL {lvl}", font=self.font_md)
        btn_play_popup.draw(surface)
        
        # Save reference for clicking
        self.btn_play_popup = btn_play_popup
