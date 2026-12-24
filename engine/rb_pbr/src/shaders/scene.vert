// Static and skinned meshes. Also the depth prepass and the shadow maps.
struct Instance {
    mat4 model;
    vec4 tint;
    uvec4 data; // first joint, flags
};

layout(std430, binding = 0) readonly buffer Instances { Instance instances[]; };

layout(location = 0) in vec3 in_position;
layout(location = 1) in vec3 in_normal;
layout(location = 2) in vec4 in_tangent;
layout(location = 3) in vec2 in_uv;
layout(location = 4) in vec2 in_uv2;
#ifdef SKINNED
layout(location = 5) in uvec4 in_joints;
layout(location = 6) in vec4 in_weights;
layout(std430, binding = 1) readonly buffer Joints { mat4 joints[]; };
#endif

out Varying {
    vec3 world;
    vec3 normal;
    vec4 tangent;
    vec2 uv;
    vec2 uv2;
    vec4 tint;
    flat uint hidden; // of each 16 pixels, how many a faded object leaves out
} v;

invariant gl_Position;

void main() {
    Instance inst = instances[gl_BaseInstance + gl_InstanceID];
    mat4 model = inst.model;
#ifdef SKINNED
    uint base = inst.data.x;
    mat4 skin = in_weights.x * joints[base + in_joints.x] + in_weights.y * joints[base + in_joints.y]
              + in_weights.z * joints[base + in_joints.z] + in_weights.w * joints[base + in_joints.w];
    model = model * skin;
#endif
    vec4 world = model * vec4(in_position, 1.0);
    mat3 linear = mat3(model);
    v.world = world.xyz;
    v.normal = linear * in_normal;
    v.tangent = vec4(linear * in_tangent.xyz, in_tangent.w);
    v.uv = in_uv;
    v.uv2 = in_uv2;
    v.tint = inst.tint;
    v.hidden = (inst.data.y >> 8) & 31u;
    gl_Position = view_proj * world;
}
