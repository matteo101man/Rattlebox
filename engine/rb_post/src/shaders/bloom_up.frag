// The level below, blurred, to be added to this one.
layout(binding = 0) uniform sampler2D source;
in vec2 uv;
layout(location = 0) out vec4 out_color;

void main() {
    vec2 t = 1.0 / vec2(textureSize(source, 0));
    vec3 sum = textureLod(source, uv, 0.0).rgb * 4.0;
    sum += (textureLod(source, uv + vec2(t.x, 0), 0.0).rgb + textureLod(source, uv - vec2(t.x, 0), 0.0).rgb
          + textureLod(source, uv + vec2(0, t.y), 0.0).rgb + textureLod(source, uv - vec2(0, t.y), 0.0).rgb) * 2.0;
    sum += textureLod(source, uv + t, 0.0).rgb + textureLod(source, uv - t, 0.0).rgb
         + textureLod(source, uv + vec2(t.x, -t.y), 0.0).rgb + textureLod(source, uv + vec2(-t.x, t.y), 0.0).rgb;
    out_color = vec4(sum / 16.0 * 0.8, 1.0);
}
