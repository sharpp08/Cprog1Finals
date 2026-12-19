"""
chef.py
The playable chef: stands at the counter or kitchen station, walks between
them, and reacts to order results with a happy/sparkle or dizzy animation.
"""

import math

import pygame
from animation import Animation
from asset_manager import AssetManager

# ----------------- atlas sprite names -----------------
IDLE_FRAMES = [f"chef_idle_{i}" for i in range(4)]
WALK_FRAMES = [f"chef_walk_{i}" for i in range(4)]
RUN_FRAMES = [f"chef_run_{i}" for i in range(4)]
INTERACT_NAMES = {
    "neutral": "chef_interact_neutral",
    "pointing": "chef_interact_pointing",
    "grabbing": "chef_interact_grabbing",
    "holding_burger": "chef_interact_holding_burger",
}
HAPPY_NAME = "chef_other_happy"
DIZZY_NAME = "chef_other_dizzy"

SERVE_DURATION = 1.2          # seconds the chef holds the serving pose
GRAB_DURATION = 1.0          # seconds the chef holds the grabbing pose
DIZZY_DURATION = 2.2         # seconds the chef stays dizzy
CELEBRATE_DURATION = 1.4     # seconds the happy/sparkle plays


CHEF_SCALE = 0.85


class Chef:
    def __init__(self, assets: AssetManager, stations, ground_y):
        """
        assets:  shared AssetManager
        stations: mapping of station name -> x (left edge), e.g.
                  {"counter": 220, "kitchen": 620}
        ground_y: feet baseline y for the whole play area
        """
        self.assets = assets
        self.stations = dict(stations)
        self.ground_y = ground_y

        self.station = "kitchen"
        self.x = float(self.stations[self.station])
        self.target_x = self.x
        self._scaled = {}
        self.speed = 150.0
        self.run_speed = 300.0
        self.facing = 1               # 1 = right, -1 = left

        # ----------------- animations -----------------
        self.animations = {}
        self._anim_names = {}        # anim key -> list of sprite names

        def _add(key, frame_names, fps, loop=True):
            self.animations[key] = Animation(
                [assets.load(name) for name in frame_names], fps=fps, loop=loop)
            self._anim_names[key] = frame_names

        _add("idle", IDLE_FRAMES, 6)
        _add("walk", WALK_FRAMES, 10)
        _add("run", RUN_FRAMES, 14)
        for pose, name in INTERACT_NAMES.items():
            _add(f"interact_{pose}", [name], 1)
        _add("happy", [HAPPY_NAME], 1, loop=False)
        _add("dizzy", [DIZZY_NAME], 1, loop=False)

        # ----------------- state -----------------
        self.state = "idle"          # idle | walking | serving | grabbing_ingredient | dizzy
        self.current = "idle"        # animation key being played
        self.state_timer = 0.0       # time left in serving/grabbing/dizzy
        self.fx_timer = 0.0         # happy/sparkle timer
        self.fx_time = 0.0          # total elapsed time, for sparkle motion

    # ----------------- movement -----------------
    def move_to(self, x):
        """Walk (or run, when far) toward an absolute x."""
        self.target_x = float(x)
        self.state = "walking"

    def go_to_station(self, name):
        """Move to one of the known stations (counter / kitchen)."""
        self.station = name
        self.move_to(self.stations[name])

    @property
    def moving(self):
        return self.state == "walking"

    @property
    def at_station(self):
        return not self.moving and abs(self.x - self.target_x) < 2

    # ----------------- action triggers -----------------
    def serve(self, holding_burger=True):
        """Hold the serving pose for a moment (hands off a burger, etc.)."""
        self.target_x = self.x        # cancel any pending movement
        self.state = "serving"
        self.current = ("interact_holding_burger" if holding_burger
                        else "interact_neutral")
        self.state_timer = SERVE_DURATION

    def grab_ingredient(self, ingredient=None):
        """Bend down and grab an ingredient at the station."""
        self.ingredient = ingredient
        self.target_x = self.x
        self.state = "grabbing_ingredient"
        self.current = "interact_grabbing"
        self.state_timer = GRAB_DURATION

    def point_at(self, x):
        """Briefly point at a target x (no state change)."""
        self.current = "interact_pointing"
        self.facing = 1 if x > self.x else -1

    def celebrate(self, duration=CELEBRATE_DURATION):
        """Trigger the happy pose + sparkles (correct order)."""
        self.current = "happy"
        self.fx_timer = duration
        self.animations["happy"].restart()

    def get_dizzy(self, duration=DIZZY_DURATION):
        """Trigger the dizzy animation (wrong order)."""
        self.state = "dizzy"
        self.current = "dizzy"
        self.state_timer = duration
        self.animations["dizzy"].restart()

    def set_idle(self):
        self.state = "idle"
        self.current = "idle"
        self.state_timer = 0.0

    # ----------------- update -----------------
    def update(self, dt):
        self.fx_time += dt
        if self.fx_timer > 0:
            self.fx_timer -= dt
            if self.fx_timer <= 0 and self.state == "idle":
                self.current = "idle"

        # timed action states return to idle when their timer runs out
        if self.state in ("serving", "grabbing_ingredient", "dizzy"):
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.set_idle()

        # walk / run toward the target
        if self.state == "walking":
            dist = self.target_x - self.x
            speed = self.run_speed if abs(dist) > 240 else self.speed
            step = speed * dt
            if abs(dist) <= step:
                self.x = self.target_x
                self.set_idle()
            else:
                self.x += math.copysign(step, dist)
                self.facing = 1 if dist > 0 else -1
                self.current = "run" if speed == self.run_speed else "walk"

        # advance whatever animation is playing
        self.animations[self.current].update(dt)

    # ----------------- drawing -----------------
    def _foot_y(self, anim_key, frame_index):
        """Feet-aligned y for a frame: top of the sprite above the ground."""
        name = self._anim_names[anim_key][frame_index]
        return self.ground_y - self.assets.baseline(name) * CHEF_SCALE

    def draw(self, screen):
        anim = self.animations[self.current]
        frame = anim.frames[anim.index]
        if self.facing == -1:
            frame = pygame.transform.flip(frame, True, False)

        key = (self.current, anim.index, self.facing)
        scaled = self._scaled.get(key)
        if scaled is None:
            scaled = pygame.transform.smoothscale(
                frame, (int(frame.get_width() * CHEF_SCALE), int(frame.get_height() * CHEF_SCALE)))
            self._scaled[key] = scaled
        frame = scaled
        y = self._foot_y(self.current, anim.index)
        screen.blit(frame, (int(self.x), int(y)))

        # sparkles while celebrating a correct order
        if self.current == "happy" and self.fx_timer > 0:
            self._draw_sparkles(screen, int(self.x), int(y), frame.get_width())

    def _draw_sparkles(self, screen, x, y, w):
        star = self.assets.load("ui_star")
        star = pygame.transform.smoothscale(star, (14, 14))
        cx = x + w // 2
        top = y + 10
        for i in range(3):
            angle = self.fx_time * 3.0 + i * (math.tau / 3.0)
            sx = int(cx + math.cos(angle) * 34)
            sy = int(top + math.sin(angle * 1.3) * 18 - 10)
            screen.blit(star, (sx, sy))
