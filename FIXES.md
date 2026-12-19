# Fixes & changes

## Background music
- `assets/Arcade Jazz Loop.mp3` (same file as the one you sent) plays on a loop from launch.
- Shipped `settings.json` had `"muted": true`, so the music never played -> now `false` (music volume 40%).
- **M key** was inverted (could never mute/unmute) -> fixed.
- Music was stopped forever when a game ended -> it now keeps looping; it ducks (gets quieter) while paused.
- Settings screen only toggled sound effects. It is now the full Settings menu (master / music / SFX
  volume, sound on/off, fullscreen, particles, screen shake, floating text, reset progress),
  reachable from the main menu **and the pause menu**.
- SFX volume slider now actually changes SFX volume.

## Game-breaking bugs
- `level_map.py` was truncated (no `draw()`): PLAY showed an empty game screen. Rebuilt the level map
  (worlds, path, locked/current/cleared nodes, stars, level popup, scrolling by wheel / arrows / drag).
- 0 hearts led to an unreachable "game over" screen; now goes to the LEVEL FAILED screen (retry / map).
- Shop purchases were lost when the next level started -> shop now reads/writes saved progress.
- After visiting the shop a level could never be completed again (stale "already completed" flag).
- Shop could be opened from the map but then advanced to a random level -> BACK / ESC returns where you came from.

## Other fixes
- Per-level difficulty from `levels.py` (customers, spawn rate, patience, burger size, ingredients, VIP
  chance) was calculated but ignored -> now used. "Serve N VIPs" levels were unwinnable at low levels.
- HUD bar showed an old score-per-level meter -> now shows the real level goal ("5/10 customers").
- Stars are based on hearts lost (extra shop hearts no longer give free 3-star clears).
- Chef stood in front of the 3rd customer -> moved.
- Level-complete panel's SHOP button hung outside the panel; star glyphs replaced by star sprites
  (the font has no star character on many systems).
- Particles / screen shake / floating text settings were ignored -> honoured. Fullscreen works (pygame.SCALED).
- Removed duplicate method definitions in `main.py` (`handle_event` x2, `draw_pause_overlay` x3, a broken
  `_gameplay_background` stub), duplicate imports, and dead endless-mode code.
- `load_progress()` tolerates partial/old `progress.json`; added `progress.json` to `.gitignore`.

## Layout + fullscreen (latest)
- Customers now line up in front of the kitchen counter and the chef stands at the right end of the counter
  (`SLOT_POSITIONS`, `CUSTOMER_FEET_Y`, `CHEF_KITCHEN_X` at the top of `main.py`).
- Fullscreen no longer blurs: dropped `pygame.SCALED`; fullscreen uses the real desktop resolution and the canvas is
  smooth-scaled + letterboxed, with mouse positions mapped back (`apply_display_mode`, `to_canvas`, `draw`).

## Chef behind the counter, customers in front
- Chef now works behind the counter (right end, by the prep station); the counter from the background is painted
  over his legs so he really stands behind it. Customers queue on the dining-room side, in front of the counter,
  and stay until served or out of patience. Tweak `SLOT_POSITIONS`, `CUSTOMER_FEET_Y`, `CHEF_*`, `COUNTER_RECT`
  in `main.py`, and `CUSTOMER_SCALE` / `CHEF_SCALE` (0.85) in `customer.py` / `chef.py`.

## Chef centred and facing the customer
- Chef stands in the middle of the counter and turns to face the customer being served (the targeted one).
  Customers stand to his left and right (3rd far left) so nobody hides him; see `SLOT_POSITIONS` in `main.py`.
