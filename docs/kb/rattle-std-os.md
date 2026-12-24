# Rattle std and os: what a game engine can use, and how to get pixels, input and audio

Paths are relative to `rattle/` in the Rattle repository (`~/rb/rattle/rattle` after `tools/setup.sh`). **[read]** is the default.
**[probed]** = tried with `python3` inside Rattlebox (shows what the WSLg servers accept, not that Rattle
code does it). **[inferred]** = my conclusion, or protocol knowledge not in the repo. No Rattle code was
compiled. Companion: `rattle-language.md`.

**2026-12-23: X11 window, input, PutImage and the unix sockets are now built and run from pure Rattle. See
`lessons.md`. Rendering moved to OpenGL in a second process; section 15 below is superseded by ARCHITECTURE.**

## 0. Verdict: can a pure Rattle program (no FFI) be a game?

| Need | Possible? | Route |
|---|---|---|
| X11 window | Yes [inferred; server side probed] | `UnixStream` to `/tmp/.X11-unix/X0`, hand-written X11 protocol |
| 1280x720x4 at 60 Hz (221 MB/s) | Very likely [offscreen probed] | core `PutImage` through the socket, with BIG-REQUESTS |
| Keyboard, mouse | Yes [inferred] | X11 events on the same socket |
| Audio | Yes [inferred; AUTH probed] | PulseAudio native protocol to `/mnt/wslg/PulseServer`, samples inline |
| MIT-SHM, Wayland buffers, GPU | **No** | needs mmap and/or `SCM_RIGHTS` |
| Arbitrary syscalls | **No** in user code | only FFI or forking Rattle |

## 1. Where things live

`library/{core,alloc,std,os,access,heap,global,arena,bump}`; see each `README.md`.
`std` modules (`library/std/src/lib.rt`): `alloc any backtrace borrow boxed collections env error ffi fmt fs
io lang net object os panic path pin prelude process rc rt signal slice slot string sync task thread time
vec`, and re-exports of `core` (`f32`, `f64`, `simd`, ...). `std::os` has `fd`, `linux`, `unix`
(`library/std/src/os.rt`). There is no `mmap` module.

## 2. Files and IO

Sources: `library/std/src/{fs.rt,io.rt,os/}`, `library/std/README.md`.

| Item | Signature / notes |
|---|---|
| `std::fs::{read, read_to_string, write}` | as Rust |
| `std::fs::File` | `open`, `create`, `metadata`, `close`; `Read/Write/Seek`; `read_at`, `write_at`, `set_len`, `sync` |
| `std::fs::OpenOptions` | `read write append truncate create create_new open mode custom_flags`; refuses `O_ASYNC`, `O_DIRECT` |
| `std::io::read` | `fn read(file: u32, buffer: &mut [u8]) -> Result<usize, Errno>` (`io.rt`) |
| `std::io::write` | `fn write(file: u32, bytes: &[u8]) -> Result<usize, Errno>` |
| `std::io::write_all` | `fn write_all(file: u32, bytes: &[u8]) -> io::Result<()>` (IO-contract clauses) |
| `std::io` traits | `Read Write Seek BufRead BufReader BufWriter Cursor`, `stdin`, stdout |
| `std::os::fd` | `RawFd = i32`, `AsRawFd`, `IntoRawFd`, `FromRawFd` (unsafe), `AsFd`, `BorrowedFd`, `OwnedFd` |

- IO needs `#[unconfined]` (or IO contracts). Programs that open `/proc/self/mem` or devices get no guarantee
  (`tests/programs/README.md`).
- `std::fs::read` of an asset is the way to load data; there is no `include_bytes!`.

## 3. Time, sleeping, process

Sources: `std/src/time/{instant,system}.rt`, `thread/sleeping.rt`, `thread/parallelism.rt`, `env.rt`, `process.rt`.

| Item | Signature |
|---|---|
| `std::time::Instant` | `now() -> Instant`, `elapsed(&self) -> Duration`, `duration_since(&self, Instant) -> Duration`, `checked_duration_since(..) -> Option<Duration>`, `+/- Duration`, `checked_*` |
| `std::time::SystemTime` | `now()`, `elapsed() -> Result<Duration, SystemTimeError>`, `duration_since` |
| `core::time::Duration` | full Rust API |
| `std::thread::sleep` | `fn sleep(duration: Duration)` (aborts on failure); `try_sleep` |
| `std::thread::available_parallelism` | `-> io::Result<NonZero<usize>>` |
| `std::env::args` | `fn args() -> Args` (`next()` may panic by contract); `Args::next_bytes -> Option<&'static [u8]>`; `try_args() -> Result<IntoIter<String>, FromUtf8Error>` |
| `std::env::var` | `var(name) -> Result<String, VarError>`; `var_bytes(name: &[u8]) -> Option<&'static [u8]>`. No setting variables |
| `std::process` | `exit(code: i32) -> !`, `id() -> u32`, `ExitCode`. **No `Command`: can't start processes** |
| `std::signal` | `Signals::new(&[Signal])`, `wait`, `close`; 7 signals; set up before any thread |

WSLg environment [probed]: `DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0`, `PULSE_SERVER=unix:/mnt/wslg/PulseServer`,
`XDG_RUNTIME_DIR=/run/user/0/`, 20 CPUs.

## 4. Sockets

Source: `library/std/src/os/unix/net.rt`, `std/src/io/messages.rt`, `std/README.md`.

- `std::os::unix::net::UnixStream`: `connect<P: AsPath>(path: P) -> io::Result<UnixStream>`, `connect_addr`,
  `pair`, `local_addr`, `peer_addr`, `shutdown`, `try_clone() -> io::Result<UnixStream>`,
  `set_nonblocking(&self, bool) -> io::Result<()>`, `set_read_timeout/set_write_timeout(Option<Duration>)`,
  `take_error`; `Read`/`Write` for `UnixStream` and `&UnixStream` (`read_exact`, `write_all`,
  `write_vectored`); `as_raw_fd()`.
- Also `UnixListener::{bind, accept, incoming}`, `UnixDatagram`, `std::net::{tcp, udp}`, DNS.
- `std::io::send_message(socket: u32, buffers: &[IoSlice], address: &[u8], flags: u32) -> Result<usize, Errno>`
  and `receive_message(socket, buffers: &mut [IoSliceMut], address: &mut [u8], ..)`: at most 1024 buffers,
  address at most 128 bytes, restricted flags, **no control data**.
- Socket use needs unconfined code. A socket writes by `sendto`.

### Can file descriptors be passed (SCM_RIGHTS)? **No.**

`logic/linux/calls/src/Calls.antt`, comment at `sendmsg`: "With no control data, these can't pass a
descriptor. Linux drops any that the peer sends." `std/src/io/messages.rt` takes no control buffer, and
`std::os::linux` has no `sendmsg`/`recvmsg` wrapper.

## 5. Shared memory, mmap, ioctl, poll

Sources: `std/src/os/linux.rt`, `logic/linux/calls/src/Calls.antt`.

`std::os::linux` = one thin wrapper per vetted syscall, returning `isize` (negative errno), all
`#[partial] #[unconfined]`; contracts only record which call was made. Flags and structs are raw integers and
little-endian byte buffers that you encode yourself.

```
memfd_create(string_1: &[u8] /*NUL-terminated*/, number_2: u32) -> isize
fcntl_add_seals(fd: u32, cmd: u32, seals: u32) -> isize
epoll_create1(flags: u32) -> isize
epoll_ctl_add(epfd: u32, fd: u32, events: u32, data: Option<&[u8]>) -> isize    (also _del, _mod)
epoll_wait(epfd: u32, events: &mut [u8], max: u32, timeout: u32) -> isize       (also epoll_pwait, _pwait2)
poll(fds: &mut [u8], nfds: u32, timeout_ms: u32) -> isize      requires 0 < nfds, len = nfds*8, unanswered
eventfd2(u32, u32), timerfd_create(u32, u32), timerfd_settime(u32, u32, Option<&[u8]>, &mut [u8]), pipe2(&mut [u8], u32)
socket(u32,u32,u32), connect(u32, Option<&[u8]>, u32), sendto(u32,&[u8],u32,Option<&[u8]>,u32), recvfrom(..)
read(fd: u32, &mut [u8]), write(fd: u32, &[u8]), openat(dirfd: u32, path: &[u8], flags: u32, mode: u32)
nanosleep(Option<&[u8]>, Option<&mut [u8]>), clock_nanosleep, clock_gettime(clock: u32, &mut [u8])
getrandom(&mut [u8], u32), sched_getaffinity(pid: u32, len: u32, &mut [u8]), exit_group(status: u8) -> !
```
(Names like `fd`, `flags` are mine; the source says `number_1`, `buffer_2`.) Others present: `lseek pread64
close(unsafe) dup stat fstat getdents64 inotify_* signalfd4 ppoll select pselect6 bind listen accept accept4
shutdown socketpair getsockname setsockopt_* getsockopt_*`.

- **ioctl**: only `ioctl_tcgets` (36 bytes), `ioctl_tiocgwinsz` (8), `ioctl_fionread`, `ioctl_tiocoutq`,
  `ioctl_fionbio`, `ioctl_ficlone`. No generic `ioctl`, so no DRM, ALSA or evdev ioctls.
- **poll/epoll**: present, raw. pollfd = `{fd: i32, events: i16, revents: i16}` [inferred: Linux ABI]. I found
  no safe std poller.
- **mmap**: not wrapped. `Calls.antt` `left_out` lists `mmap`, `munmap`, `mprotect`, `mremap`, `brk`,
  `futex`, `clone`, `fork`, `execve`, and `shmget/shmat/shmdt/shmctl` ("Another process could write shared
  memory, and MIR has no such pages"). The runtime itself maps pages for the allocator.
- **memfd**: can be created and used as a file (`write`, `pread`), but can't be mapped or passed to another
  process, so it is no shared memory. `/dev/shm` files likewise can't be mapped. **No shared memory.**

## 6. Raw syscalls: is there any way?

- `asm fn` cannot: it "only computes on its arguments"; its reference body may not reach a syscall, thread,
  atomic, static or indirect call (`logic/assembly/README.md`). No `asm!`, no `core::arch`.
- `#[system_call = "name"]` and `#[intrinsic]` declarations are rejected outside library crates
  (`compiler/resolve/src/headers/function.rt`, `Error::OnlyInLibrary`). A crate is a library by the
  `--library-crates` flag (`compiler/cli/src/arguments.rt`) or by being in `//library` (`bazel/proofs.bzl`).
- [inferred] A hand-run `rattle build --unproved --library-crates ...,mycrate` might accept your own syscall
  declarations. Untested hack; a proved build is still bound by the logic's `vetted` list.
- The supported escape is FFI (`extern "C"` with `cc_deps`): conditional verdict, contracts become axioms,
  no theorem for the executable (`compiler/backend/abi/ffi/README.md`). That breaks "no FFI".

## 7. Math on f32 / f64

Sources: `library/core/src/num/floats.rt`, `num.rt`, `num/elementary/narrow.rt`, `library/core/README.md`.

| Group | `f32` (all `fn name(self) -> f32` unless noted) |
|---|---|
| cheap, one intrinsic or so | `sqrt abs floor ceil round trunc min max copysign mul_add(a,b) recip to_degrees to_radians to_bits from_bits is_nan is_finite` |
| elementary | `exp exp2 exp_m1 ln log2 log10 ln_1p sin cos tan asin acos atan sinh cosh tanh asinh acosh atanh cbrt` |
| two-argument | `atan2(x) hypot(x) powf(y) log(base)`; `sin_cos() -> (f32, f32)`; `powi` |
| nearest | `atan2_nearest hypot_nearest` |

- None of these has a precondition in plain Rattle (they may return NaN). `signum`, `total_cmp`,
  `rem_euclid` are in `num/float_values.rt`.
- `f64` has the same families (`num/elementary/power.rt`, `log.rt`, and `third_party/llvm-libc/...`), plus
  `_nearest` variants of `exp exp_m1 ln ln_1p tanh atanh asin acos atan atan2 cbrt hypot` (some slow path up
  to 1 ms). Plain `f64::sqrt` requires a non-NaN result.
- Accuracy: proved, within 1 part in 2^56 (f64) / 2^52 (f32) of nearest, not always correctly rounded.
- **Speed: not measured.** Scalar `f32` elementary functions are computed in `f64` with a clear-case test and
  a fallback (`narrow.rt`), in software, portably proved; expect them to be slower than a game-grade
  approximation [inferred]. SIMD: `exp exp2 ln log2 log10 sin cos` on `f32x4+` usually beat a scalar loop at O3
  (may lose in dev builds; huge angles past 5e10, subnormals and extreme exponents go one by one), and
  `*_faithful` variants (also `tanh`, `powf`) take about half the time on f32. `std::simd::Elementary` adds
  `powf cbrt hypot exp_m1 ln_1p tan atan2`, inverse and hyperbolic (f32x8 beats a loop; f64 lanes go one by
  one). For hot paths, write your own polynomial on `f32x8`. [last sentence inferred]

## 8. SIMD widths

`core/src/simd/aliases.rt`: `u8x1..u8x64`, `u16x*`, `u32x*`, `u64x*`, `usize`, `i8..i64`, `f32x1..f32x64`
(powers of 2 up to 64 lanes). Actual vector width depends on the rule's `processor`
(`examples/ray_tracer/processor.bzl`: `x86-64-v4+...`; `fallback`, `baseline` in `bazel/rules.bzl`).
Details in `rattle-language.md` section 7.

## 9. Threads

`std::thread::{spawn, spawn_with_stack, spawn_detached, scope, join, Builder, park, park_timeout, sleep,
yield_now, current, available_parallelism}` (`std/src/thread.rt`). Alternative for count:
`os::linux::sched_getaffinity`. `std::sync`: `Mutex RwLock Condvar Barrier Arc Once OnceLock LazyLock`,
atomics. No `mpsc` in plain Rattle (dialect only). See `rattle-language.md` section 8.

## 10. Allocation

Sources: `library/heap/README.md`, `library/arena/README.md`, `library/bump/README.md`, `std/README.md`.

- Default global allocator is `library/heap`: per-thread heaps (mimalloc-like), any thread may free, big freed
  blocks stay resident, huge pages for segments. It maps pages through the runtime.
- `//library/bump`: global bump allocator, free is a no-op. `//library/arena`: `Arena::new_in(size, Global)`,
  `reset()`, lock-free allocate; `arena::local::Arena` for one thread. Good for per-frame memory.
- `global_allocator!` sets one. `Vec` and `Box` take an allocator (`new_in`, `try_new_in`); `String`, maps,
  `Rc`, `Arc` don't. Fallible `try_*` methods exist. `vec![0u8; n]` and `Vec::zeroed` get zero pages.

## 11. Collections and hashing

Source: `library/std/src/collections.rt`, `std/README.md`, `tests/dialect/README.md`.

`std::collections::{HashMap<K: Hash, V, S = FoldState>, HashSet, BTreeMap, BTreeSet, BinaryHeap, LinkedList,
VecDeque}` with the usual methods (`new with_capacity with_hasher get get_mut remove contains_key
get_disjoint_mut retain drain reserve iter`). `HashMap::new()` has a **fixed seed** (deterministic;
`RandomState` for hostile keys). `Vec` is in `std::vec` / prelude; `std::slot::{Slot, Slots}`.

## 12. Formatting

`format!`, `write!`, `writeln!`; `println!`/`eprintln!` need `#[unconfined]`; stdout is line-buffered only
under an unconfined `main` with no clause. Float digit output has no real contract (`{}`), so nothing is
proved about printed floats (`std/README.md`, `docs/GUIDE.md`). Outside unconfined crates `panic!` has no
message.

## 13. Opening a window: X11 from pure Rattle

### What the server accepts [probed, Rattlebox `:0`]

- `/tmp/.X11-unix/X0` accepts a setup with **no authorization**.
- Vendor "Microsoft Corporation"; max request 65535 units (262,140 bytes); little-endian image order;
  keycodes 8..255; root 1920x1080 depth 24; depth 24 uses 32 bits per pixel, pad 32.
- Extensions: BIG-REQUESTS (opcode 133, max 4,194,303 units, about 16 MB), MIT-SHM, XInputExtension,
  Present, XKEYBOARD, RANDR. **DRI3 absent.**
- `PutImage` of 1280x720x4 ZPixmap into an off-screen pixmap: 120 frames at **1.43 ms/frame (2585 MB/s)**,
  from Python. Not measured: an on-screen window, WSLg compositing/RDP forwarding, or a Rattle client.

### Route [inferred; opcodes and layouts are X11 protocol knowledge, not from the repo]

1. `UnixStream::connect("/tmp/.X11-unix/X0")` (parse `DISPLAY` with `std::env::var_bytes`).
2. Send 12 bytes: `'l', 0, major=11, minor=0, auth_name_len=0, auth_data_len=0, pad`. `read_exact` 8 bytes,
   then `4 * length` more. Take `resource-id-base/mask`, root window, root visual.
3. `CreateWindow`(1) with event mask KeyPress|KeyRelease|ButtonPress|ButtonRelease|PointerMotion|
   StructureNotify; `InternAtom`(16) + `ChangeProperty`(18) for `WM_DELETE_WINDOW`; `MapWindow`(8);
   `CreateGC`(55).
4. `QueryExtension`(98) "BIG-REQUESTS", then its Enable request. A big request has length field 0 followed by
   a u32 length.
5. Each frame: `PutImage`(72), format 2 (ZPixmap), depth 24, bytes **B, G, R, unused** per pixel, 3,686,400
   bytes. Write header then pixels with two `write_all`s (or `write_vectored`). Without BIG-REQUESTS, send
   bands of at most 51 rows each.
6. Pace with `Instant` + `thread::sleep`. There is no vsync without the Present extension; do a
   `GetInputFocus` round trip now and then as back-pressure.
7. Events are 32-byte packets: 2/3 key, 4/5 button, 6 motion, 22 configure, 33 client message (close).
   Errors are packets with first byte 0; replies start with 1 and may be longer. Map keycodes with
   `GetKeyboardMapping`(101). Read them on a second thread using `try_clone()`, or `set_nonblocking(true)`,
   or `os::linux::poll` on `as_raw_fd()`. Don't let unread events back up while writing large frames.

Cost: one user-to-kernel copy per frame each way. 221 MB/s is under a tenth of the probed rate, so 60 Hz is
plausible; verify early with a real window. The functions involved are `#[unconfined] #[partial]`; nothing
about the protocol gets proved unless you write contracts over your byte encoders.

### What does not work

- **MIT-SHM**: `ShmAttach` needs SysV shm (excluded) or `ShmAttachFd` needs `SCM_RIGHTS` (impossible), and
  there is no `mmap`.
- **Wayland** (`/mnt/wslg/runtime-dir/wayland-0`): `wl_shm` buffers need `SCM_RIGHTS` + `mmap`.
- **GPU** (`/dev/dxg`, `/dev/dri/*` exist): needs ioctls and mmap. So rendering is CPU-only (SIMD + threads).
- **/dev/fb0**: absent. evdev ioctls: none; use X events.

## 14. Audio: PulseAudio native protocol

[probed]: `/mnt/wslg/PulseServer` (socket) accepts `AUTH` (command 8, version 32) with an arbitrary 256-byte
cookie, without the SHM flag, and replies success with protocol version 35, no SHM/memfd flags.

Framing [probed]: 20-byte big-endian descriptor `{length, channel, offset_hi, offset_lo, flags}`; control
packets use channel `0xFFFFFFFF` and a tagstruct (`'L'` + u32, `'x'` + u32 length + bytes, ...).

Route [inferred, not tested beyond AUTH]: `UnixStream::connect` -> `AUTH` -> `SET_CLIENT_NAME`(9) ->
`CREATE_PLAYBACK_STREAM`(3) with sample spec s16le or float32le, 2 ch, 48000 Hz and a small target buffer ->
server sends `REQUEST`(61) with a byte count -> reply with memblock frames (same 20-byte descriptor,
`channel` = stream index, payload = PCM). Run it on its own thread. The `CREATE_PLAYBACK_STREAM` field list
depends on the negotiated version: take it from PulseAudio's source; advertising an older version (e.g. 13)
should shorten it. Sample data goes inline, so no shared memory or FD passing is needed.

Fallback [inferred, unverified]: write raw PCM to stdout and let the shell pipe it to `pacat`/`aplay` if
installed. A Rattle program can't spawn it itself.

## 15. Recommended platform layer [inferred]

- One crate `platform` (`#[unconfined]` plain `.rt`; the dialect is forbidden): `x11.rs`, `pulse.rs`, clock. It owns sockets
  and exposes `present(&[u32])`, `poll_events() -> Vec<Event>`, `audio_queue(&[i16])`.
- `u32` pixel `0x00RRGGBB` little-endian is exactly B,G,R,X; write as bytes with `to_le_bytes` or SIMD.
- Engine crates stay plain and proved, with no IO, taking `&[Event]` and filling `&mut [u32]`.
- First milestone to de-risk: unproved O3 build that opens a window and measures frame time.
