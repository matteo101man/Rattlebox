# Platforms

Rattlebox needs Linux on x86-64 with AVX2. It was built and run on one machine only.

## Tested

| Item | Value |
|---|---|
| Host | Windows 10, WSL2 with WSLg |
| Linux | Ubuntu 24.04 |
| GPU | NVIDIA GeForce RTX 3090, through Mesa 25.2.8 (d3d12), OpenGL 4.6 |
| Display | the X11 server of WSLg |
| Sound | the PulseAudio server of WSLg |

## Windows with WSLg

| Part | State |
|---|---|
| build and tests with proofs | run |
| window, keyboard | run |
| mouse | not tested by hand |
| GPU drawing | run on the RTX 3090 |
| sound | the client connects to the WSLg server. See `docs/guide/audio.md` |
| gamepad | does not work: WSL has no `/dev/input` device for a pad |
| GPU of AMD or Intel | not tested. Set `MESA_D3D12_DEFAULT_ADAPTER_NAME` to a part of the adapter name |
| Windows 11 | not tested |

`rattlebox.bat` needs a distribution with the name `Rattlebox` and the user `root`.
The other scripts read `RB_DISTRO` and `RB_HOME`.

## Native Linux with a GPU driver

**Nothing on native Linux was tested.** `tools/setup.sh` was run only in WSL.

| Part | What the source shows |
|---|---|
| build and tests | should work: they use no part of WSL |
| window | `rb_platform` speaks the X11 protocol on a local unix socket, displays `:0` to `:3`. It sends no authorization data. A server that needs a cookie will refuse it |
| Wayland | only through XWayland |
| GPU drawing | `rb_gpu_host` uses GLX and OpenGL 4.6 of the system. It needs a driver that gives OpenGL 4.6 |
| sound | **will not work**: the path `/mnt/wslg/PulseServer` is in `engine/rb_platform/src/pulse.rt` |
| gamepad | `rb_input` reads `/dev/input/event*` records; not tested with a device |
| `rattlebox.sh` | expects the workspaces of the user `root`, so a normal user must change it |

`tools/run_game.sh` sets the WSL graphics variables only if `/usr/lib/wsl/lib` exists.

## Other systems

Windows without WSL, macOS and ARM are not supported.
