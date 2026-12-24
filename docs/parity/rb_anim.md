# rb_anim: parity

| Bevy feature | Status | Where | Note |
|---|---|---|---|
| AnimationClip sampling (linear TRS) | done | src/sample.rt | test; no step or cubic spline |
| Cross-fade transitions | done | src/animator.rt | test |
| Blend graph | partial | src/animator.rt, pose.rt | 1D/2D spaces, masked and additive layers; no general graph |
| Animation events | partial | src/sample.rt | single-clip states only |
| Root motion | partial | src/sample.rt | test; not in Bevy core |
| GPU skinning matrices | partial | src/pose.rt | palette only; shader is rb_pbr; test |
| Morph targets | missing |  |  |
| Two-bone IK, spring bones | done | src/ik.rt, spring.rt | tests; not in Bevy |
| Clips on another file's skeleton, by joint name | partial | src/bind.rt | examples/house_sim only |
