struct Quad {
    vec4 rect;  // x, y, width, height
    vec4 uv;
    vec4 clip;  // left, top, right, bottom
    uvec4 ink;  // colour at the top, colour at the bottom, border colour, texture
    vec4 shape; // radius, border, rotation
};

layout(std430, binding = 3) readonly buffer Quads { Quad quads[]; };
layout(std140, binding = 0) uniform Ui { vec4 screen; }; // width, height

out Ui_ {
    vec2 local;
    vec2 uv;
    vec2 at;
    vec4 color;
    flat int quad;
} u;

const vec2 CORNERS[6] = vec2[](vec2(0, 0), vec2(1, 0), vec2(1, 1), vec2(0, 0), vec2(1, 1), vec2(0, 1));

void main() {
    int index = gl_VertexID / 6;
    Quad q = quads[index];
    vec2 c = CORNERS[gl_VertexID % 6];
    vec2 size = q.rect.zw;
    // A pixel of margin for soft edges, not for textured quads, whose texels would bleed.
    float margin = q.ink.w == 0u ? 1.0 : 0.0;
    vec2 local = (c - 0.5) * (size + 2.0 * margin);
    float s = sin(q.shape.z), k = cos(q.shape.z);
    vec2 turned = vec2(k * local.x - s * local.y, s * local.x + k * local.y);
    vec2 p = q.rect.xy + 0.5 * size + turned;
    u.local = local;
    u.uv = mix(q.uv.xy, q.uv.zw, c);
    u.at = p;
    u.color = mix(unpackUnorm4x8(q.ink.x), unpackUnorm4x8(q.ink.y), c.y);
    u.quad = index;
    gl_Position = vec4(p.x / screen.x * 2.0 - 1.0, 1.0 - p.y / screen.y * 2.0, 0.0, 1.0);
}
