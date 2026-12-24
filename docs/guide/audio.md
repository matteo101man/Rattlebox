# Audio

`rb_audio` mixes; `rb_audio_device` puts a mixer on a thread; `rb_platform::audio` talks to PulseAudio
(on WSLg the socket `/mnt/wslg/PulseServer`). The author of this code cannot hear: every claim about sound
below comes from numbers, spectrograms and the sound server's own state.

## Use

```rust
let mut bank = Bank::new();
let fx = effects::make(&mut bank);          // 26 sounds, all synthesized in code
let score = music::compose(&mut bank);
let mut mixer = Mixer::new(bank);
mixer.score = score;
let mut speaker = Speaker::start(mixer);
speaker.send(Command::Score(true, 0.3));    // calm, with a little of the battle layer
let mut hit = Play::new(fx.parry, Bus::Sfx);
hit.pan = -0.3;
hit.reverb = 0.15;
hit.ducks = 0.35;                           // lowers music and ambience for a moment
let voice = speaker.play(hit);
```

- Format: 48 kHz stereo `f32`, mixed in blocks of 64 frames, 96 voices at most.
- Buses: `Music`, `Sfx`, `Ambient`, `Ui`. `Master` and `Muffle` (a low-pass) act on everything but `Ui`.
- Positions: `spatial::place(listener, emitter, reference, rolloff)` gives gain, pan and cutoff; put them
  into a `Play` or send `Command::Move`.
- Loading files: `Clip::from_sound` takes an `rb_data::Sound` and resamples it.
- The output is always inside [-1, 1]: proved (`docs/evidence/rb_audio.md`).

## Latency

The stream asks for 2048 frames of buffer and 512 per request (about 43 ms and 11 ms). The server reported
a total sink time of 41 to 81 ms on the WSLg RDP sink. With a buffer of 30 ms there were 4 underflows while
the machine had a load average near 18; with the present buffer there were none in the later runs. A monitor
record stream that is open and not read makes the reported latency grow (about 780 ms was seen).

## Tools

```sh
sound_board window            # buttons for every sound, sliders for the mix
sound_board picture FILE.png  # the same screen without a window
sound_board write DIR         # every effect, 40 s of score and a test scene as WAV
sound_board play              # plays all; with SOUND_BOARD_CAPTURE set, reads the sink's monitor back
```

## What was measured (2026-12-23)

- The sine spike: the server sent "stream started", 0 underflows, and the monitor held a 440 Hz tone
  (884 rising crossings in 2 s) at peak 0.200.
- `sound_board play` with capture: each one-shot sound arrived non-silent, peaks 0.13 to 0.71.
- The WAV files: no clipped samples; effect RMS -14 to -28 dB; score about -30 dB calm and -23 dB battle.
- Spectrograms looked as intended (inharmonic partials in the clash, chirps in the insects, and so on).

Whether it sounds good is for a person with ears to say.

## The sound director (`rb_duel_audio`)

```
let mut bank = Bank::new();
let mut library = Library::new(&mut bank);
load_folder("assets_private/sounds", &mut bank, &mut library);   // optional; never committed
let mut mixer = Mixer::new(bank);                                 // add music::compose's score as usual
let mut director = Director::new(library, seed);
director.update(frame, &events, &mut commands);                   // every frame; send the commands to the speaker
```

`Kind` mirrors `rb_duel::SceneKind`; the game copies `kind`, `who`, `point` and says whether a broken thing is paper.
It also says what floor is under each fighter. A user's folder holds `NAME.wav` files with the names in
`library::NAMES`. Hear a scripted duel without the game: `sound_board duel DIR [USER_SOUNDS]`.

## Distance, Doppler, streams

`spatial::attenuation(Curve, distance, reference, rolloff)` gives inverse, linear or inverse-square falloff and
`spatial::doppler` a pitch factor; neither is applied by itself. `mixer.streams.push(Stream::new(gain))` adds a voice
that the owner of the mixer feeds in pieces; there is no command for it, so with `Speaker` it is not reachable yet.
