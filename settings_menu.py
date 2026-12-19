"""
settings_menu.py
Full settings screen: master / music / SFX volume, mute, fullscreen, particles,
screen shake, floating text and a two-click progress reset.
It edits the *shared* Settings object owned by Game, so changes apply immediately.
"""

import os

import pygame

from button import Button
from settings import Slider, ToggleButton


class SettingsMenu:
    def __init__(self, game):
        self.game = game
        self.settings = game.settings
        self.sw, self.sh = 960, 640      # fixed logical canvas
        font_sm, font_md, font_lg = game.font_sm, game.font_md, game.font_lg
        self.font_lg = font_lg
        self.font_xs = game.font_xs
        g = self.settings.get

        cx = self.sw // 2
        top = 160
        self.master_slider = Slider(cx - 200, top, 400, 30, "Master Volume", g("master_volume"), font=font_sm)
        self.music_slider = Slider(cx - 200, top + 55, 400, 30, "Music Volume", g("music_volume"), font=font_sm)
        self.sfx_slider = Slider(cx - 200, top + 110, 400, 30, "Sound Effects", g("sfx_volume"), font=font_sm)

        row = top + 165
        self.btn_sound = ToggleButton(cx - 200, row, 195, 38, "Sound", not g("muted"), font_sm)
        self.btn_fullscreen = ToggleButton(cx + 5, row, 195, 38, "Fullscreen", g("fullscreen"), font_sm)
        self.btn_particles = ToggleButton(cx - 200, row + 46, 195, 38, "Particles", g("particles"), font_sm)
        self.btn_shake = ToggleButton(cx + 5, row + 46, 195, 38, "Screen Shake", g("screen_shake"), font_sm)
        self.btn_text = ToggleButton(cx - 200, row + 92, 400, 38, "Floating Text", g("floating_text"), font_sm)

        self.btn_reset = Button(cx - 200, row + 140, 400, 38, "RESET PROGRESS", font=font_sm)
        self.reset_armed_at = -10000
        self.btn_back = Button(cx - 110, row + 190, 220, 46, "SAVE & BACK", font=font_md)

    # ------------------------------------------------------------------
    def _close(self):
        self.settings.save()
        self.game.sfx.play("click")
        self.game.state = self.game.return_state

    def handle_event(self, event):
        g = self.game
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._close()
            return

        sfx_was_dragging = self.sfx_slider.dragging
        if self.master_slider.handle_event(event):
            self.settings.set("master_volume", self.master_slider.val, save=False)
            g.update_volumes()
        elif self.music_slider.handle_event(event):
            self.settings.set("music_volume", self.music_slider.val, save=False)
            g.update_volumes()
        elif self.sfx_slider.handle_event(event):
            self.settings.set("sfx_volume", self.sfx_slider.val, save=False)
            g.update_volumes()
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.settings.save()
            if sfx_was_dragging:
                g.sfx.play("coin")              # let the player hear the new SFX level
        elif self.btn_sound.handle_event(event):
            g.set_audio_muted(not self.btn_sound.active)
        elif self.btn_fullscreen.handle_event(event):
            self.settings.set("fullscreen", self.btn_fullscreen.active)
            g.apply_display_mode()
        elif self.btn_particles.handle_event(event):
            self.settings.set("particles", self.btn_particles.active)
            g.apply_settings()
        elif self.btn_shake.handle_event(event):
            self.settings.set("screen_shake", self.btn_shake.active)
            g.apply_settings()
        elif self.btn_text.handle_event(event):
            self.settings.set("floating_text", self.btn_text.active)
            g.apply_settings()
        elif self.btn_reset.handle_event(event):
            now = pygame.time.get_ticks()
            if now - self.reset_armed_at < 3000:
                self._reset_progress()
                self.reset_armed_at = -10000
            else:
                self.reset_armed_at = now
                g.sfx.play("click")
        elif self.btn_back.handle_event(event):
            self._close()

    def _reset_progress(self):
        from level_map import CAMPAIGN_SAVE_FILE
        try:
            if os.path.exists(CAMPAIGN_SAVE_FILE):
                os.remove(CAMPAIGN_SAVE_FILE)
        except OSError:
            pass
        self.game.sfx.play("buzz")
        self.game.fx.banner("PROGRESS RESET!", (255, 100, 90), life=1.5)

    # ------------------------------------------------------------------
    def draw(self, surface):
        # keep the Sound toggle in sync when the M key was used
        self.btn_sound.active = not self.settings.get("muted")

        overlay = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        overlay.fill((15, 20, 30, 225))
        surface.blit(overlay, (0, 0))

        panel = pygame.Rect(self.sw // 2 - 260, 70, 520, 520)
        pygame.draw.rect(surface, (30, 38, 52), panel, border_radius=16)
        pygame.draw.rect(surface, (255, 215, 100), panel, width=3, border_radius=16)

        title = self.font_lg.render("SETTINGS", True, (255, 225, 110))
        surface.blit(title, (panel.centerx - title.get_width() // 2, panel.y + 18))

        self.master_slider.draw(surface)
        self.music_slider.draw(surface)
        self.sfx_slider.draw(surface)
        for b in (self.btn_sound, self.btn_fullscreen, self.btn_particles, self.btn_shake, self.btn_text):
            b.draw(surface)

        armed = pygame.time.get_ticks() - self.reset_armed_at < 3000
        self.btn_reset.label = "CLICK AGAIN TO CONFIRM RESET" if armed else "RESET PROGRESS"
        self.btn_reset.draw(surface)
        self.btn_back.draw(surface)
