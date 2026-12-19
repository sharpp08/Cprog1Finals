"""
sound.py
Tiny synthesized sound effects and background music management. Everything is wrapped
so the game still runs silently when no audio device or audio file is available.
"""

import array
import math
import os

import pygame


MUSIC_FILES = ("Arcade Jazz Loop.mp3", "Arcade_Jazz_Loop.mp3")
ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def _ensure_mixer():
    """Initialise the mixer if needed. Returns False when no audio device exists."""
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        return pygame.mixer.get_init() is not None
    except pygame.error:
        return False


class Music:
    """Looping background music (assets/Arcade Jazz Loop.mp3).

    Mute / volume changes never stop the stream - they only change its volume - so
    un-muting resumes the loop seamlessly. If the audio device or file is missing the
    game simply runs silently.
    """

    DUCK_FACTOR = 0.4          # volume multiplier while ducked (e.g. paused)

    def __init__(self, volume=0.4):
        self.enabled = True
        self.user_volume = max(0.0, min(1.0, volume))
        self.ducked = False
        self.loaded = False
        self._stopping = False
        self._warned = False
        self.path = self._find_track()

    @staticmethod
    def _find_track():
        for name in MUSIC_FILES:
            path = os.path.join(ASSETS_DIR, name)
            if os.path.exists(path):
                return path
        return os.path.join(ASSETS_DIR, MUSIC_FILES[0])

    def start(self):
        """Start the loop (no-op when muted or already playing)."""
        if not self.enabled or not _ensure_mixer():
            return
        try:
            if not self.loaded:
                if not os.path.exists(self.path):
                    if not self._warned:
                        print(f"[Music] background track not found: {self.path}")
                        self._warned = True
                    return
                pygame.mixer.music.load(self.path)
                self.loaded = True
            if self._stopping:                  # a fade-out is still running: cut it
                pygame.mixer.music.stop()
                self._stopping = False
            self.apply_volume()
            if not pygame.mixer.music.get_busy():
                pygame.mixer.music.play(loops=-1, fade_ms=1000)
        except pygame.error as exc:
            if not self._warned:
                print(f"[Music] could not start background music: {exc}")
                self._warned = True

    def stop(self, fade_ms=800):
        try:
            if pygame.mixer.get_init():
                self._stopping = True
                pygame.mixer.music.fadeout(fade_ms)
        except pygame.error:
            pass

    def set_volume(self, v):
        self.user_volume = max(0.0, min(1.0, v))
        self.apply_volume()

    def set_enabled(self, flag):
        self.enabled = bool(flag)
        if self.enabled:
            self.start()
        self.apply_volume()

    def duck(self):
        if not self.ducked:
            self.ducked = True
            self.apply_volume()

    def unduck(self):
        if self.ducked:
            self.ducked = False
            self.apply_volume()

    def apply_volume(self):
        try:
            if not pygame.mixer.get_init():
                return
            vol = 0.0 if not self.enabled else self.user_volume * (self.DUCK_FACTOR if self.ducked else 1.0)
            pygame.mixer.music.set_volume(vol)
        except pygame.error:
            pass


class Sfx:
    def __init__(self, volume=0.30):
        self.enabled = True
        self.volume = volume          # baked-in loudness of the synthesized sounds
        self.level = 1.0              # user volume (0..1), applied when a sound is played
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

    def set_volume(self, v):
        """User SFX volume (0..1). Sounds are synthesized once, so scale them per-Sound."""
        self.level = max(0.0, min(1.0, v))
        for snd in self.sounds.values():
            snd.set_volume(self.level)

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def toggle(self):
        self.enabled = not self.enabled
        return self.enabled

