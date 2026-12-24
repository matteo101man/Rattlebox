# rb_platform: parity with Bevy

"done" means a test in the crate covers it.

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| Window: create, present, close request | partial | x11.rt | seen live; no unit test against a server |
| Resize, fullscreen, window icon | partial | x11.rt | seen live with `ui_gallery check` on WSLg |
| Cursor grab and relative motion | partial | x11.rt capture_pointer | seen live with synthetic events |
| Keyboard, text, repeat filter, wheel, focus | partial | x11.rt | seen live with synthetic events; no IME, no keyboard layouts past two columns |
| Multiple windows, monitors, DPI scale | missing | - |  |
| Gamepads, touch | missing | - | rb_input decodes a pad's records, the platform opens no device |
| Audio output device | partial | audio.rt, pulse.rt | PulseAudio protocol; tagstruct encoding tested, the stream was run live |
| Cursor icons | partial | x11.rt set_cursor_shape | four shapes, seen live without errors, not looked at |
| Clipboard | partial | x11.rt | UTF-8 under 4 KiB, no incremental transfers; live test between two windows of `ui_gallery check` |
