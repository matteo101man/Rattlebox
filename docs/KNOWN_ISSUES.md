# Known issues

## Rendering (`rb_gpu`, `rb_gl`, `rb_gpu_host`, `rb_color`, `rb_render`, `rb_pbr`, `rb_post`), 2026-12-23

- **COPY MODE.** WSLg starts without its shared memory if a distribution starts again while the WSL virtual machine
  still runs empty (about a minute after the last distribution stopped). `/mnt/wslg/weston.log` then shows
  `rdp_allocate_shared_memory` with "Input/output error", the window title shows "COPY MODE", and Windows shows
  only 11 to 29 new frames a second. Test on WSL 2.1.5: 2 of 2 such starts failed; 7 of 7 starts after
  `wsl --shutdown` and 2 of 2 after the machine stopped by itself were good. `rattlebox.bat` corrects it with
  `tools/wslg_check.ps1`, but not if another distribution runs. The first failure had perhaps a different cause.
- **Torn reads on the Windows side**: 2 to 4 in 597, although the X window itself is never torn.
- **One frame of extra delay** from showing a frame while the next is made (`--at-once` removes it). Input
  delay end to end was not measured.
- **Frame spikes of 60 to 100 ms** in some runs, also when a door first breaks. Cause not found.
- `gpu.vsync` does nothing.
- A resize by the window manager, and `house_viewer`'s `free` mode by hand, were never tried. The `resize`
  command itself was (view 16 of `shots`).
- `rb_gl` and `rb_gpu_host` have no unit tests; the host's verdict is conditional on 87 axioms. The presenter
  is checked only by `tools/test_visible.sh`, which needs a display and is not part of `bazel test`.
- The presenter connects to the local X socket of `DISPLAY` `:0`, `:1` or `:2`, without authentication.
- Not built: light shafts, SMAA, TAA, cascaded sun shadows, levels of detail, occlusion culling, reflection
  probes, compressed textures (about 515 MB are sent at load). The README pictures were not taken from the
  window.
- Fading and the nearest-filter UI textures pass validation but were never looked at in a picture.

## Gameplay and the game (`rb_combat`, `rb_duel`, `rb_duel_ui`, `examples/samurai_duel`), 2026-12-23

- **Camera**: not every surface of the house has a collider (seen at the alcove). The camera keeps to the house's
  camera boxes but never nearer than 2 m for that, so in a tight corner it can still pass into a wall or panel.
  Posts near the camera are not faded; only doors and breakable things are cut away. Looked at only in the
  scripted pictures of one seed, which do not cover every room.
- A round's start needs free floor at chest height; in round one of some seeds the pair may stand by the alcove.
- Fighters spend more ticks in the garden than before the new round starts (`house_sim`); not looked into.
- The mouse with the pointer captured was not tested: the test run leaves the pointer free and counts its
  movements instead. Sound was not listened to. The private character set was not rerun after this round.
- `test_input.sh` needs the desktop to itself for a few seconds at a time: another window that takes the focus
  pauses the game. The script resumes it in most places, not all.
- The settings file is read and written for the keys, sound, look speed, rival, quality, blood and full screen.
  Quality is applied to textures only at the next start. The window size is not saved (`--size`).
- Not made: the GIF for the README, foot IK, spring bones. `--film DIR` exists and was not run.
- `duel_sim` was not rerun after the change to the step away.
