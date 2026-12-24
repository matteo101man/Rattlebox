struct Quad {
    vec4 rect;
    vec4 uv;
    vec4 clip;
    uvec4 ink;
    vec4 shape;
};

layout(std430, binding = 3) readonly buffer Quads { Quad quads[]; };
layout(binding = 9) uniform sampler2D textures[7];

in Ui_ {
    vec2 local;
    vec2 uv;
    vec2 at;
    vec4 color;
    flat int quad;
} u;

layout(location = 0) out vec4 out_color;

void main() {
    Quad q = quads[u.quad];
    if (u.at.x < q.clip.x || u.at.y < q.clip.y || u.at.x >= q.clip.z || u.at.y >= q.clip.w) discard;
    vec4 color = u.color;
    switch (q.ink.w) {
        case 1u: color *= textureLod(textures[0], u.uv, 0.0); break;
        case 2u: color *= textureLod(textures[1], u.uv, 0.0); break;
        case 3u: color *= textureLod(textures[2], u.uv, 0.0); break;
        case 4u: color *= textureLod(textures[3], u.uv, 0.0); break;
        case 5u: color *= textureLod(textures[4], u.uv, 0.0); break;
        case 6u: color *= textureLod(textures[5], u.uv, 0.0); break;
        case 7u: color *= textureLod(textures[6], u.uv, 0.0); break;
    }
    vec2 half_size = 0.5 * q.rect.zw;
    float radius = min(q.shape.x, min(half_size.x, half_size.y));
    vec2 d = abs(u.local) - (half_size - radius);
    float distance = length(max(d, 0.0)) + min(max(d.x, d.y), 0.0) - radius;
    if (q.shape.y > 0.0) {
        float inside = clamp(0.5 - (distance + q.shape.y), 0.0, 1.0);
        color = mix(unpackUnorm4x8(q.ink.z), color, inside);
    }
    if (q.ink.w == 0u) color.a *= clamp(0.5 - distance, 0.0, 1.0);
    out_color = color;
}
