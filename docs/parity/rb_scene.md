# rb_scene: Bevy parity

`done` means a test exercises it.

| Bevy feature | status | where | note |
|---|---|---|---|
| Save and load a scene as text | done | src/lib.rt | test a_scene_round_trips_through_text |
| Prefabs with inheritance and patches (as `.bsn`) | partial | src/lib.rt | own syntax; no nested prefabs with children, no expressions; test prefabs_and_patches_are_applied |
| Reflection-based components in scenes | partial | src/lib.rt | through rb_reflect; the game asks for each type |
| Asset handles in scenes, scene spawning into the ECS | missing | | the game spawns from `Scene::nodes` |
| Hierarchy in scenes | done | src/lib.rt | parents come first, so no cycles |
