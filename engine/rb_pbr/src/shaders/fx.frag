// Output is premultiplied: an alpha of 0 adds light.
in Fx {
    vec4 color;
    vec2 uv;
    flat int kind;
} f;

#ifdef PATCH
layout(binding = 0) uniform sampler2D letters;
#endif

layout(location = 0) out vec4 out_color;

// Splinters, dust, blood and stains don't glow: their colour is what they reflect of the room's dim light.
const float ROOM = 0.35;

void main() {
#ifdef PATCH
    // Text and plain areas in the world: 6 takes its shape from the letters, 7 is whole.
    float shape = f.color.a * (f.kind == 6 ? texture(letters, f.uv).a : 1.0);
    out_color = vec4(f.color.rgb * shape, shape);
    return;
#endif
    float r = length(f.uv);
    if (f.kind == 0) {
        // Spark: adds light.
        float a = max(1.0 - r * r, 0.0);
        out_color = vec4(f.color.rgb * a * a * f.color.a, 0.0);
    } else if (f.kind == 1) {
        // Splinter: a lit sliver.
        float a = step(abs(f.uv.y), 1.0 - abs(f.uv.x)) * f.color.a;
        out_color = vec4(f.color.rgb * ROOM * a, a);
    } else if (f.kind == 4) {
        // Blade trail: u along the sweep from the oldest, v from the hilt to the tip.
        float a = f.uv.x * f.uv.x * smoothstep(0.0, 0.7, f.uv.y) * f.color.a;
        float edge = smoothstep(0.82, 0.98, f.uv.y) * (1.0 - smoothstep(0.98, 1.0, f.uv.y));
        out_color = vec4(f.color.rgb * a * (0.12 + 0.9 * edge), a * 0.05);
    } else {
        // Dust and decals: a soft ragged spot. Blood in the air: a round drop.
        float ragged = f.kind == 3 ? 0.9 : 0.85 + 0.15 * sin(atan(f.uv.y, f.uv.x) * 7.0 + f.color.r * 40.0);
        float a = (1.0 - smoothstep(f.kind == 2 ? 0.1 : 0.55, ragged, r)) * f.color.a;
        out_color = vec4(f.color.rgb * ROOM * a, a);
    }
}
