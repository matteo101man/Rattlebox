// Occlusion from the depth prepass, at half resolution.
layout(binding = 0) uniform sampler2D depth_map;
layout(location = 0) out vec4 out_color;

float view_z(float d) {
    float near = proj_info.z, far = proj_info.w;
    return -near * far / (far - d * (far - near));
}

vec3 view_position(vec2 uv) {
    float z = view_z(textureLod(depth_map, uv, 0.0).r);
    vec2 ndc = uv * 2.0 - 1.0;
    return vec3(ndc * -z / proj_info.xy, z);
}

void main() {
    vec2 texel = viewport.zw;
    vec2 uv = gl_FragCoord.xy * 2.0 * texel;
    float d = textureLod(depth_map, uv, 0.0).r;
    if (d >= 1.0) {
        out_color = vec4(1.0);
        return;
    }
    vec3 p = view_position(uv);
    vec3 right = view_position(uv + vec2(texel.x, 0.0)) - p;
    vec3 left = p - view_position(uv - vec2(texel.x, 0.0));
    vec3 up = view_position(uv + vec2(0.0, texel.y)) - p;
    vec3 down = p - view_position(uv - vec2(0.0, texel.y));
    vec3 ddx = abs(right.z) < abs(left.z) ? right : left;
    vec3 ddy = abs(up.z) < abs(down.z) ? up : down;
    vec3 n = normalize(cross(ddx, ddy));

    float radius = 0.55;
    float noise = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
    float screen = radius * proj_info.y * 0.5 / -p.z;
    float occlusion = 0.0;
    const int COUNT = 16;
    for (int i = 0; i < COUNT; i++) {
        float t = (float(i) + 0.5) / float(COUNT);
        float angle = 6.2831853 * (float(i) * 0.618034 + noise);
        vec2 offset = vec2(cos(angle) * proj_info.x / proj_info.y, sin(angle)) * screen * sqrt(t);
        vec3 q = view_position(uv + offset) - p;
        float len2 = dot(q, q);
        float facing = max(dot(q, n) - 0.012, 0.0) / sqrt(len2 + 1e-4);
        occlusion += facing * max(1.0 - len2 / (radius * radius), 0.0);
    }
    float ao = clamp(1.0 - 2.4 * occlusion / float(COUNT), 0.0, 1.0);
    out_color = vec4(ao);
}
