# rb_audio: parity with Bevy

"done" means a test in the crate covers it.

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| Play, stop, loop, volume, speed | done | mixer.rt | `mixer_plays_and_ends_a_voice`; speed is pitch |
| Global volume, per-voice volume | done | mixer.rt | `loud_mix_stays_in_range`; four buses |
| Spatial audio | partial | spatial.rt | distance curves, equal-power pan, air low-pass, Doppler factor (test); no HRTF |
| Decode WAV assets | partial | clip.rt from_sound | through rb_data::Sound; no test here |
| Decode Ogg/MP3/FLAC | missing | - |  |
| Streaming voices | partial | stream.rt | fed by the mixer's owner, test on the stream alone; no Speaker command, no file reader |
| (beyond Bevy) ducking, low-pass, limiter, procedural effects and score | done | mixer.rt, synth.rt, music.rt | reverb and low-pass have no own test |
