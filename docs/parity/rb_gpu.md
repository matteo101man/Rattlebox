# rb_gpu parity

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| Render device and resources (wgpu) | partial | rb_gpu, rb_gpu_host | own protocol over OpenGL 4.6; no compute |
| Validation of resource use | partial | rb_gpu/src/validate.rt | liveness and ranges proved and tested; far less than wgpu checks |
| GPU timers | partial | rb_gpu_host --sync-timers | timestamps are constant on this driver |
| Presentation to a window | partial | rb_gpu_host/src/present.rt, screen.rt | whole frames at an even rate, checked by tools/test_visible.sh; X11 only, through the CPU |
| Present modes (vsync) | missing | | the protocol takes the word and it does nothing |
| Screenshot | partial | Gpu::present_and_capture | run by house_viewer; no test |
