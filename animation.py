"""
animation.py
Plays a list of frame surfaces at a configurable FPS.
"""

import pygame


class Animation:
    def __init__(self, frames, fps=10, loop=True):
        self.frames = frames
        self.fps = fps
        self.loop = loop
        self.index = 0
        self._timer = 0.0
        self._done = not loop

    def update(self, dt):
        self._timer += dt
        frame_time = 1.0 / self.fps
        if self._timer >= frame_time:
            self._timer = 0.0
            self.index += 1
            if self.index >= len(self.frames):
                if self.loop:
                    self.index = 0
                else:
                    self.index = len(self.frames) - 1
                    self._done = True

    def draw(self, screen, x, y):
        surf = self.frames[self.index]
        screen.blit(surf, (int(x), int(y)))

    @property
    def done(self):
        return self._done

    def restart(self):
        self.index = 0
        self._timer = 0.0
        self._done = False
