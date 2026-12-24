// Sparks, splinters, dust, decals, blade trails and patches (world text), from storage buffers.
struct Sprite {
    vec4 position_size;
    vec4 color;
    vec4 motion_kind; // velocity (decal: normal; trail: u, v), kind
};

layout(std430, binding = 3) readonly buffer Sprites { Sprite sprites[]; };

out Fx {
    vec4 color;
    vec2 uv;
    flat int kind;
} f;

const vec2 CORNERS[6] = vec2[](vec2(-1, -1), vec2(1, -1), vec2(1, 1), vec2(-1, -1), vec2(1, 1), vec2(-1, 1));

void main() {
#if defined(TRAIL) || defined(PATCH)
    Sprite s = sprites[gl_VertexID];
    f.color = s.color;
    f.uv = s.motion_kind.xy;
    f.kind = int(s.motion_kind.w + 0.5);
    gl_Position = view_proj * vec4(s.position_size.xyz, 1.0);
#else
    Sprite s = sprites[gl_VertexID / 6];
    vec2 c = CORNERS[gl_VertexID % 6];
    int kind = int(s.motion_kind.w + 0.5);
    vec3 p = s.position_size.xyz;
    float size = s.position_size.w;
    vec3 to_eye = normalize(camera.xyz - p);
    vec3 right = normalize(cross(vec3(0, 1, 0), to_eye));
    vec3 up = cross(to_eye, right);
    vec3 along = right * c.x * size + up * c.y * size;
    float speed = length(s.motion_kind.xyz);
    if (kind == 5) {
        // A decal lies on the surface with this normal.
        vec3 n = normalize(s.motion_kind.xyz);
        vec3 t = normalize(cross(n, abs(n.y) < 0.9 ? vec3(0, 1, 0) : vec3(1, 0, 0)));
        along = (t * c.x + cross(n, t) * c.y) * size + n * 0.004;
    } else if ((kind == 0 || kind == 1 || kind == 3) && speed > 0.05) {
        // Stretched along its way.
        vec3 dir = s.motion_kind.xyz / speed;
        vec3 side = normalize(cross(dir, to_eye));
        along = dir * c.x * (size + speed * 0.012) + side * c.y * size * (kind == 1 ? 0.35 : 1.0);
    }
    f.color = s.color;
    f.uv = c;
    f.kind = kind;
    gl_Position = view_proj * vec4(p + along, 1.0);
#endif
}
