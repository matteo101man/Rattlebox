# rb_asset parity

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| `Handle<T>`, `Assets<T>` | done | src/server.rt | generations; references counted by hand, not by dropping handles |
| `AssetEvent` | partial | src/server.rt | added, modified, removed, failed; no "loaded with dependencies" |
| `AssetServer::load` on background threads | done | src/server.rt | one thread a file |
| Load state | done | src/server.rt | |
| Dependency load state | partial | src/server.rt | `all_of` over states that the caller lists; a model carries its own images |
| Hot reload | done | src/server.rt | polls time and size when `reload_changed` is called |
| Asset sources: memory, embedded | done | src/server.rt | `insert_memory` with `include_bytes!` |
| Asset processors, meta files, custom loaders | partial | src/server.rt | a `Load` trait exists; the server has stores for models, images, sounds only |
| Screenshots | partial | src/files.rt | writes pixels to PNG; reading them back is the renderer's |
| Streaming audio | partial | src/files.rt | WAV only |
| glTF: GLB, meshes, two UV sets, tangents, sparse accessors, node matrices | done | src/model.rt, src/accessor.rt | triangle lists only; no .gltf |
| glTF: skins, node hierarchy | done | src/model.rt | |
| glTF: animation LINEAR, STEP, CUBICSPLINE | done | src/model.rt | STEP and splines stored as linear keys |
| glTF: morph targets | partial | src/scene.rt | loaded, and applied on the CPU by `morph`; not in `Model` or the renderer |
| glTF: cameras, punctual lights, extras | done | src/scene.rt | through `load_scene` |
| glTF: metallic-roughness, alpha modes, emissive strength | done | src/model.rt | samplers, texture transforms, other extensions ignored |
| Missing normals and tangents | partial | src/geometry.rt | angle-weighted as MikkTSpace, without its split at mirrored seams; no comparison with it |
| Scene spawning | partial | src/spawn.rt | instances, world transforms, subtrees; the ECS spawns them |
