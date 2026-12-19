"""
sound.py
Tiny synthesized sound effects (no audio files needed). Everything is wrapped
so the game still runs silently when no audio device is available.
"""

import array
import math

import pygame


class Sfx:
    def __init__(self, volume=0.30):
        self.enabled = True
        self.volume = volume
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            init = pygame.mixer.get_init()
            if not init or init[1] != -16:      # only 16-bit signed is supported here
                return
            self.rate, _, self.channels = init
            self._build()
        except Exception:
            self.sounds = {}

    # notes: list of (start_freq, end_freq, seconds); freq 0 = silence
    def _synth(self, notes, wave="sine", vol=1.0):
        buf = array.array("h")
        phase = 0.0
        for f0, f1, dur in notes:
            n = int(self.rate * dur)
            for i in range(n):
                p = i / max(1, n)
                phase += (f0 + (f1 - f0) * p) / self.rate
                x = phase % 1.0
                if f0 == 0:
                    v = 0.0
                elif wave == "square":
                    v = 1.0 if x < 0.5 else -1.0
                elif wave == "saw":
                    v = 2.0 * x - 1.0
                else:
                    v = math.sin(math.tau * x)
                env = min(1.0, i / (0.004 * self.rate)) * (1.0 - p) ** 1.3
                sample = int(32767 * self.volume * vol * env * v)
                for _ in range(self.channels):
                    buf.append(sample)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _build(self):
        C5, E5, G5, C6, E6 = 523, 659, 784, 1047, 1319
        s = self.sounds
        s["click"] = self._synth([(900, 700, 0.05)], vol=0.8)
        s["add"] = self._synth([(480, 760, 0.08)], vol=0.9)
        s["correct"] = self._synth([(C5, C5, 0.08), (E5, E5, 0.08), (G5, G5, 0.08), (C6, C6, 0.18)], vol=0.9)
        s["close"] = self._synth([(E5, E5, 0.09), (G5, G5, 0.16)], vol=0.9)
        s["wrong"] = self._synth([(220, 110, 0.32)], wave="saw", vol=0.6)
        s["lose"] = self._synth([(330, 330, 0.10), (247, 247, 0.10), (165, 120, 0.28)], wave="square", vol=0.45)
        s["coin"] = self._synth([(1200, 1200, 0.04), (1600, 1600, 0.09)], wave="square", vol=0.35)
        s["buzz"] = self._synth([(140, 130, 0.12)], wave="saw", vol=0.45)
        s["levelup"] = self._synth([(C5, C5, 0.09), (E5, E5, 0.09), (G5, G5, 0.09), (C6, C6, 0.09), (E6, E6, 0.25)], vol=0.9)
        s["freeze"] = self._synth([(1500, 600, 0.35)], vol=0.7)
        s["gameover"] = self._synth([(392, 392, 0.15), (330, 330, 0.15), (262, 262, 0.15), (196, 150, 0.45)], wave="square", vol=0.45)

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def toggle(self):
        self.enabled = not self.enabled
        return self.enabled
