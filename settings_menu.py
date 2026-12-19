import pygame
import os

from settings import Settings, ToggleButton, Slider
from button import Button

class SettingsMenu:
    def __init__(self, screen_width, screen_height, font_sm, font_md, font_lg):
        self.sw = screen_width
        self.sh = screen_height
        self.font_sm = font_sm
        self.font_md = font_md
        self.font_lg = font_lg
        self.settings = Settings()

        cx = self.sw // 2
        cy = self.sh // 2

        # Controls setup
        self.master_slider = Slider(cx - 200, cy - 160, 400, 30, "Master Volume", self.settings.get("master_volume"), font=self.font_sm)
        self.music_slider = Slider(cx - 200, cy - 105, 400, 30, "Music Volume", self.settings.get("music_volume"), font=self.font_sm)
        self.sfx_slider = Slider(cx - 200, cy - 50, 400, 30, "Sound Effects", self.settings.get("sfx_volume"), font=self.font_sm)

        self.btn_mute = ToggleButton(cx - 200, cy + 5, 185, 38, "Mute Audio", self.settings.get("muted"), self.font_sm)
        self.btn_fullscreen = ToggleButton(cx + 15, cy + 5, 185, 38, "Fullscreen", self.settings.get("fullscreen"), self.font_sm)
        self.btn_particles = ToggleButton(cx - 200, cy + 50, 185, 38, "Particles", self.settings.get("particles"), self.font_sm)
        self.btn_shake = ToggleButton(cx + 15, cy + 50, 185, 38, "Screen Shake", self.settings.get("screen_shake"), self.font_sm)

        self.btn_reset_progress = Button(cx - 200, cy + 98, 400, 38, "RESET PROGRESS (Click twice)", font=self.font_sm)
        self.reset_confirm_timer = 0.0

        self.btn_back = Button(cx - 110, cy + 148, 220, 46, "SAVE & BACK", font=self.font_md)


    def handle_event(self, event, main_game_instance):
        if self.master_slider.handle_event(event):
            self.settings.set("master_volume", self.master_slider.val)
            main_game_instance.update_volumes()
        elif self.music_slider.handle_event(event):
            self.settings.set("music_volume", self.music_slider.val)
            main_game_instance.update_volumes()
        elif self.sfx_slider.handle_event(event):
            self.settings.set("sfx_volume", self.sfx_slider.val)
            main_game_instance.update_volumes()
        elif self.btn_mute.handle_event(event):
            self.settings.set("muted", self.btn_mute.active)
            main_game_instance.set_audio_muted(self.btn_mute.active)
        elif self.btn_fullscreen.handle_event(event):
            # Switch only the physical display. The game keeps rendering to
            # its fixed 960x640 logical canvas, which main.py scales to the
            # actual monitor resolution every frame.
            requested_fullscreen = self.btn_fullscreen.active
            try:
                if requested_fullscreen:
                    new_display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                else:
                    new_display = pygame.display.set_mode((self.sw, self.sh), 0)
                main_game_instance.display = new_display
                self.settings.set("fullscreen", requested_fullscreen)
            except pygame.error as error:
                print(f"Unable to change display mode: {error}")
                try:
                    main_game_instance.display = pygame.display.set_mode((self.sw, self.sh), 0)
                except pygame.error as fallback_error:
                    print(f"Unable to restore windowed display: {fallback_error}")
                self.btn_fullscreen.active = False
                self.settings.set("fullscreen", False)
        elif self.btn_particles.handle_event(event):
            self.settings.set("particles", self.btn_particles.active)
        elif self.btn_shake.handle_event(event):
            self.settings.set("screen_shake", self.btn_shake.active)
        elif self.btn_reset_progress.handle_event(event):
            now = pygame.time.get_ticks()
            if now - self.reset_confirm_timer < 3000:
                # Confirm reset
                try:
                    prog_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "progress.json")
                    if os.path.exists(prog_path):
                        os.remove(prog_path)
                except Exception:
                    pass
                main_game_instance.sfx.play("buzz")
                main_game_instance.fx.banner("PROGRESS RESET!", (255, 100, 90), life=1.5)
                # Re-init level select
                from level_map import LevelMap
                main_game_instance.level_map = LevelMap(main_game_instance.sw if hasattr(main_game_instance, 'sw') else 960, 640, main_game_instance.font_sm, main_game_instance.font_md, main_game_instance.font_lg, main_game_instance.assets)
                self.reset_confirm_timer = 0.0
            else:
                self.reset_confirm_timer = now
                main_game_instance.sfx.play("click")
        elif self.btn_back.handle_event(event):

            # Return to previous state (menu or paused)
            main_game_instance.state = main_game_instance.return_state

    def draw(self, surface):
        # Dim overlay
        overlay = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        overlay.fill((15, 20, 30, 230))
        surface.blit(overlay, (0, 0))

        # Panel box
        pw, ph = 520, 480
        px = (self.sw - pw) // 2
        py = (self.sh - ph) // 2
        panel_rect = pygame.Rect(px, py, pw, ph)
        pygame.draw.rect(surface, (30, 38, 52), panel_rect, border_radius=16)
        pygame.draw.rect(surface, (255, 215, 100), panel_rect, width=3, border_radius=16)

        # Title
        title = self.font_lg.render("GAME SETTINGS", True, (255, 225, 110))
        surface.blit(title, (px + pw // 2 - title.get_width() // 2, py + 25))

        # Controls
        self.master_slider.draw(surface)
        self.music_slider.draw(surface)
        self.sfx_slider.draw(surface)

        self.btn_mute.draw(surface)
        self.btn_fullscreen.draw(surface)
        self.btn_particles.draw(surface)
        self.btn_shake.draw(surface)
        self.btn_reset_progress.draw(surface)

        if pygame.time.get_ticks() - self.reset_confirm_timer < 3000 and self.reset_confirm_timer > 0:
            warn = self.font_xs.render("Click AGAIN to confirm progress reset!", True, (255, 100, 90))
            surface.blit(warn, (px + pw // 2 - warn.get_width() // 2, py + ph - 75))

        self.btn_back.draw(surface)


