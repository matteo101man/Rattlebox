# rb_codec: evidence (2026-12-23)

## Build with proofs and tests

`bash tools/wsl.sh tools/agent_build.sh asset test //rb_codec:rb_codec_test //rb_asset:rb_asset_test </dev/null`

    //rb_asset:rb_asset_test                                                 PASSED
    //rb_codec:rb_codec_test                                                 PASSED

The test rule is `o3 = True`. Tests: CRC and zlib known answers, a zlib round trip, PNGs of 13 colour type/depth
kinds with all five filters (made with Python's zlib), PNG write/read, JSON and WAV cases, a stereo Ogg Vorbis
file against ffmpeg's output, and mutated-input tests of PNG (CRCs repaired), zlib, JSON, WAV and Vorbis (page
CRCs repaired). Added later: baseline and progressive JPEG against libjpeg's output (Pillow), damaged JPEG, an
Adam7 PNG, and Radiance HDR (flat, old and new run length).

## Contracts

- crate is `#![never_panics]`: no decoder panics on any input (memory exhaustion can still abort).
- `zlib::inflate_exact`: `Ok out` gives `length out = len` and `twin.decode stream = Some out` (the reference
  decoder of `rattle/examples/zlib`).
- `zlib::deflate`: `Ok out` gives `twin.decode out = Some data`.
- `png::decode`, `png::decode16`: `Ok png` gives `length pixels = width * height * 4`.
- `jpeg::decode`: `Ok image` gives `length pixels = width * height * 4`.
- `hdr::decode`: `Ok image` gives `length pixels = width * height * 3`.
- `wav::layout`: `Ok layout` gives 1 to 8 channels.
- `wav::decode`, `vorbis::decode`: `Ok sound` gives 1 to 8 channels.

Not proved: that PNG, JSON, WAV or Vorbis output is the correct reading of the file (tests only).

## Mutations refused

Each made in a private copy, then `bazel build`; every one exited 1.

=== rb_asset/src/validate.rt: '    below(&m.indices, m.vertices.len())' -> '    true'
bazel exit 1
error: `validate-mesh` has goals that its tactic doesn't prove
    goal returns, line 49 : ⟦result ≡ true → specs.MeshOk m.now materials⟧ where m = args.m, materials = args.materials, result = after-if.value
error: `validate-mesh` has goals that its tactic doesn't prove
    goal returns, line 49 : ⟦result ≡ true → specs.MeshOk m.now materials⟧ where m = args.m, materials = args.materials, result = after-if.value
=== rb_asset/src/validate.rt: 'fits(items[k].parent, k)' -> 'fits(items[k].parent, items.len())'
bazel exit 1
error: `validate-nodes` has goals that its tactic doesn't prove
    goal loop-k-preserved, line 69 : validate-nodes.loop-k { this-call = this-call; args = args; items = args.items; meshes = args.meshes; skins = args.skins; k = k.result; k-initial = 0; target = target; }
error: `validate-nodes` has goals that its tactic doesn't prove
    goal loop-k-preserved, line 69 : validate-nodes.loop-k { this-call = this-call; args = args; items = args.items; meshes = args.meshes; skins = args.skins; k = k.result; k-initial = 0; target = target; }
=== rb_asset/src/validate.rt: 'if items[k].node as usize >= nodes {' -> 'if items[k].node as usize > nodes {'
bazel exit 1
error: `validate-tracks` has goals that its tactic doesn't prove
    goal loop-k-preserved, line 115 : validate-tracks.loop-k { this-call = this-call; args = args; items = args.items; nodes = args.nodes; k = k.result; k-initial = 0; target = target; }
error: `validate-tracks` has goals that its tactic doesn't prove
    goal loop-k-preserved, line 115 : validate-tracks.loop-k { this-call = this-call; args = args; items = args.items; nodes = args.nodes; k = k.result; k-initial = 0; target = target; }
=== rb_codec/src/png.rt: 'let Some(size) = area.checked_mul(4) else' -> 'let Some(size) = area.checked_mul(3) else'
bazel exit 1
error: `png-decode` has goals that its tactic doesn't prove
    goal returns-clause-sized, line 438 : ⟦(png : _) → result ≡ Ok png → length png.pixels ≡ png.width * png.height * 4⟧ where result = result-Result-make-Ok png-Png-Value Error-Value { width = in_ok-raw.fiel
error: `png-decode` has goals that its tactic doesn't prove
    goal returns-clause-sized, line 438 : ⟦(png : _) → result ≡ Ok png → length png.pixels ≡ png.width * png.height * 4⟧ where result = result-Result-make-Ok png-Png-Value Error-Value { width = in_ok-raw.fiel
=== rb_codec/src/zlib.rt: '            if n != len {
                return Err(Error::Invalid);
            }' -> ''
bazel exit 1
error: `zlib-inflate_exact` has goals that its tactic doesn't prove
    goal returns-clause-sized, line 28 : ⟦(out : _) → result ≡ Ok out → length out ≡ len⟧ where len = args.len, result = match-decompress.value
error: `zlib-inflate_exact` has goals that its tactic doesn't prove
    goal returns-clause-sized, line 28 : ⟦(out : _) → result ≡ Ok out → length out ≡ len⟧ where len = args.len, result = match-decompress.value

Added with JPEG, HDR and the WAV layout, the same way (private copy, `bazel build //rb_codec`, each exit 1):

=== rb_codec/src/wav.rt: the channel check of `layout` -> 'if false {'
error: `wav-layout` has goals that its tactic doesn't prove
    goal returns-then-eq-clause-channels, line 123
=== rb_codec/src/hdr.rt: 'if pixels.len() != size {' -> 'if false {'
error: `hdr-decode` has goals that its tactic doesn't prove
    goal returns-clause-sized, line 201
=== rb_codec/src/jpeg/pixels.rt: 'if Some(pixels.len()) != ' -> 'if false && Some(pixels.len()) != '
error: `jpeg-pixels-assemble` has goals that its tactic doesn't prove
    goal returns-clause-sized, line 217

## Vorbis against ffmpeg (RMS and largest difference in 16-bit steps)

Run once with `rb_inspect --sound FILE OUT`; the 9 private files (mono 44.1 kHz) and synthetic mono, stereo and
3-channel files. Largest difference 2 everywhere (this crate scales by 32767, ffmpeg by 32768). ffmpeg does not
always cut the stream at its final granule position; this decoder does. Three channels come out in Vorbis order
(L, C, R). Decode time of the private files: 3 to 8 ms each.
