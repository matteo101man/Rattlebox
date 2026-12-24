// Half the size, with a 13-tap filter. The first step keeps only what is brighter than white.
layout(binding = 0) uniform sampler2D source;
in vec2 uv;
layout(location = 0) out vec4 out_color;

vec3 tap(vec2 offset) {
    vec3 c = textureLod(source, uv + offset / vec2(textureSize(source, 0)), 0.0).rgb;
#ifdef FIRST
    // Weigh by brightness, against single very bright pixels that would flicker, and take a soft knee.
    float m = max(c.r, max(c.g, c.b));
    float soft = clamp(m - 0.6, 0.0, 0.8);
    soft = soft * soft / 1.6;
    c *= max(soft, m - 1.0) / max(m, 1e-4);
    c /= 1.0 + 0.1 * max(c.r, max(c.g, c.b));
#endif
    return c;
}

void main() {
    vec3 sum = tap(vec2(0, 0)) * 0.125;
    sum += (tap(vec2(-2, -2)) + tap(vec2(2, -2)) + tap(vec2(-2, 2)) + tap(vec2(2, 2))) * 0.03125;
    sum += (tap(vec2(0, -2)) + tap(vec2(-2, 0)) + tap(vec2(2, 0)) + tap(vec2(0, 2))) * 0.0625;
    sum += (tap(vec2(-1, -1)) + tap(vec2(1, -1)) + tap(vec2(-1, 1)) + tap(vec2(1, 1))) * 0.125;
    out_color = vec4(sum, 1.0);
}
