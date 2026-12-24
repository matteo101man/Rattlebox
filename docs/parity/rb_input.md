# rb_input: parity with Bevy

"done" means a test in the crate covers it.

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| ButtonInput pressed / just pressed / released | done | state.rt |  |
| Mouse motion, wheel, cursor position | done | state.rt |  |
| Text input | done | text.rt | no IME |
| Gamepad | partial | gamepad.rt | evdev records, tested on recorded bytes; no device in WSL, nothing reads /dev/input |
| Touch | partial | touch.rt | the state and its test; no source of touch events |
| Gestures | missing | - | |
| (beyond Bevy) action map with rebinding, combat buffer, record and replay | done | actions.rt, buffer.rt, record.rt |  |
