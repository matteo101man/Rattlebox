# rb_duel_audio

Game code (Bevy has no counterpart).

| Behaviour | state | where | note |
|---|---|---|---|
| Events to effects with variation, distance, side, room | done | src/director.rt | test a_fight_makes_the_right_commands |
| Footsteps by floor, by stride | done | src/director.rt | the game says which floor is underfoot |
| Wind, insects, far bell | done | src/director.rt | |
| Music: calm, tension, battle, victory, defeat | done | src/director.rt | calm to battle is the score's two layers; the endings are koto and flute notes |
| Hush and low-pass on the final blow | done | src/director.rt | |
| A user's own sound folder with fallbacks | done | src/library.rt | run by hand, see evidence |
| Adapter from rb_duel | missing | | rb_duel did not build when this was written; Kind mirrors SceneKind |
