# rb_duel_ui

The game's screens. Bevy has no counterpart: it is game code. What it uses of the toolkit is in rb_ui.md.

| Screen or behaviour | state | where | note |
|---|---|---|---|
| Title, over any background or a painted night | done | src/screens.rt, src/backdrop.rt | picture test: docs/evidence/ui/title.png |
| Settings, key rebinding | done | src/front.rt | test keyboard_walks_the_menus_and_rebinds; "blood", "vsync" and "fullscreen" are only values here, the game applies them |
| Loading with progress | done | src/screens.rt | |
| Pause, victory, defeat, screen changes | done | src/model.rt | tests screens_follow_commands, escape_pauses_and_returns |
| HUD: health with delayed drain, posture, rounds, fading hints | done | src/screens.rt | callouts and the lock are drawn in the world by the game; fed by a plain struct; no adapter from rb_duel here |
| Clicking with a real mouse | partial | src/front.rt | positions are scaled to the design size; not tried by hand |
