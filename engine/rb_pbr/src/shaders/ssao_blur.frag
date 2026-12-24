// Smooths the noise of the occlusion without crossing depth edges.
layout(binding = 0) uniform sampler2D ao_map;
layout(binding = 1) uniform sampler2D depth_map;
layout(location = 0) out vec4 out_color;

float view_z(float d) {
    float near = proj_info.z, far = proj_info.w;
    return -near * far / (far - d * (far - near));
}

void main() {
    vec2 size = vec2(textureSize(ao_map, 0));
    vec2 uv = gl_FragCoord.xy / size;
    float center = view_z(textureLod(depth_map, uv, 0.0).r);
    float sum = 0.0, weight = 0.0;
    for (int y = -2; y < 2; y++) {
        for (int x = -2; x < 2; x++) {
            vec2 at = uv + (vec2(x, y) + 0.5) / size;
            float z = view_z(textureLod(depth_map, at, 0.0).r);
            float w = max(1.0 - abs(z - center) / (0.02 * -center + 0.05), 0.02);
            sum += textureLod(ao_map, at, 0.0).r * w;
            weight += w;
        }
    }
    out_color = vec4(sum / weight);
}
