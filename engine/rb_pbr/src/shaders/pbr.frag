// Metallic-roughness shading with the BRDF of Bevy (docs/kb/bevy-parity.md 3.13), baked indirect light,
// punctual lights with soft shadows, translucent paper and height fog.
layout(binding = 1) uniform sampler2D normal_map;
layout(binding = 2) uniform sampler2D orm_map;
layout(binding = 3) uniform sampler2D emissive_map;
layout(binding = 4) uniform sampler2D occlusion_map;
layout(binding = 5) uniform sampler2D light_map;
layout(binding = 6) uniform sampler2D ssao_map;
layout(binding = 7) uniform samplerCubeArrayShadow point_shadows;
layout(binding = 8) uniform sampler2DShadow sun_shadow;

struct Light {
    vec4 position_range;
    vec4 color_kind;   // intensity times colour, 1 for a spot
    vec4 dir_radius;   // spot direction, source radius
    vec4 params;       // spot scale, spot offset, shadow cube or -1, shadow near
};

layout(std430, binding = 2) readonly buffer Lights { Light lights[]; };

layout(location = 0) out vec4 out_color;

// A small rotation that differs from pixel to pixel, so that few shadow taps make soft edges.
float interleaved_noise(vec2 p) {
    return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715))));
}

const vec2 POISSON[12] = vec2[](
    vec2(-0.326, -0.406), vec2(-0.840, -0.074), vec2(-0.696, 0.457), vec2(-0.203, 0.621),
    vec2(0.962, -0.195), vec2(0.473, -0.480), vec2(0.519, 0.767), vec2(0.185, -0.893),
    vec2(0.507, 0.064), vec2(0.896, 0.412), vec2(-0.322, -0.933), vec2(-0.792, -0.598));

float point_shadow(Light l, vec3 p, vec3 n, float noise) {
    if (l.params.z < 0.0) return 1.0;
    float near = l.params.w;
    float far = l.position_range.w;
    vec3 from_light = p - l.position_range.xyz;
    float dist = length(from_light);
    // Move off the surface by about a texel of the cube face.
    vec3 q = from_light + n * (0.006 + dist * 0.006);
    vec3 dir = normalize(q);
    vec3 side = normalize(cross(dir, abs(dir.y) < 0.99 ? vec3(0, 1, 0) : vec3(1, 0, 0)));
    vec3 up = cross(side, dir);
    float spread = (0.006 + 0.010 * l.dir_radius.w / 0.07);
    float a = noise * 6.2831853;
    mat2 turn = mat2(cos(a), sin(a), -sin(a), cos(a));
    float sum = 0.0;
    float len = length(q);
    for (int i = 0; i < 12; i++) {
        vec2 o = turn * POISSON[i] * spread;
        vec3 s = q + (side * o.x + up * o.y) * len;
        vec3 m = abs(s);
        float z = max(m.x, max(m.y, m.z));
        float depth = far / (far - near) - far * near / ((far - near) * z);
        sum += texture(point_shadows, vec4(s, l.params.z), depth - 0.0004);
    }
    return sum / 12.0;
}

float sun_visibility(vec3 p, vec3 n, float noise) {
    vec4 clip = sun_view_proj * vec4(p + n * 0.025 + sun_dir.xyz * 0.02, 1.0);
    vec3 ndc = clip.xyz / clip.w;
    vec2 uv = ndc.xy * 0.5 + 0.5;
    if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0))) || ndc.z > 1.0) return 1.0;
    vec2 texel = 1.0 / vec2(textureSize(sun_shadow, 0));
    float a = noise * 6.2831853;
    mat2 turn = mat2(cos(a), sin(a), -sin(a), cos(a));
    float sum = 0.0;
    for (int i = 0; i < 12; i++) {
        sum += texture(sun_shadow, vec3(uv + turn * POISSON[i] * texel * 2.5, ndc.z - 0.0008));
    }
    return sum / 12.0;
}

vec2 f_ab(float roughness, float n_dot_v) {
    vec4 r = roughness * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
    float a004 = min(r.x * r.x, exp2(-9.28 * n_dot_v)) * r.x + r.y;
    return max(vec2(-1.04, 1.04) * a004 + r.zw, vec2(0.00005));
}

float schlick(float f0, float f90, float x) {
    return f0 + (f90 - f0) * pow(1.0 - x, 5.0);
}

struct Surface {
    vec3 p, n, v, r;
    vec3 diffuse, f0;
    float a, n_dot_v;
    vec2 fab;
};

// One light from direction `l` for diffuse and `ls` for specular. `spec` scales the specular lobe,
// `ad` is the roughness of its distribution.
vec3 brdf(Surface s, vec3 l, vec3 ls, float ad, float spec) {
    float n_dot_l = clamp(dot(s.n, l), 0.0, 1.0);
    float l_dot_h = clamp(dot(l, normalize(l + s.v)), 0.0, 1.0);
    float f90d = 0.5 + 2.0 * s.a * l_dot_h * l_dot_h;
    float fd = schlick(1.0, f90d, n_dot_l) * schlick(1.0, f90d, s.n_dot_v) / PI;

    vec3 h = normalize(ls + s.v);
    float n_dot_ls = clamp(dot(s.n, ls), 0.0, 1.0);
    float n_dot_h = clamp(dot(s.n, h), 0.0, 1.0);
    float l_dot_hs = clamp(dot(ls, h), 0.0, 1.0);
    float k = ad / (1.0 - n_dot_h * n_dot_h + (n_dot_h * ad) * (n_dot_h * ad));
    float d = k * k / PI;
    float a2 = ad * ad;
    float lambda_v = n_dot_ls * sqrt((s.n_dot_v - a2 * s.n_dot_v) * s.n_dot_v + a2);
    float lambda_l = s.n_dot_v * sqrt((n_dot_ls - a2 * n_dot_ls) * n_dot_ls + a2);
    float vis = 0.5 / max(lambda_v + lambda_l, 1e-5);
    float f90 = clamp(dot(s.f0, vec3(50.0 * 0.33)), 0.0, 1.0);
    vec3 f = s.f0 + (vec3(f90) - s.f0) * pow(1.0 - l_dot_hs, 5.0);
    vec3 fr = d * vis * f * spec * (1.0 + s.f0 * (1.0 / (s.fab.x + s.fab.y) - 1.0));
    return (s.diffuse * fd + fr) * n_dot_l;
}

// A 4x4 ordered dither: true for `v.hidden` of each 16 pixels.
bool left_out() {
    const uint ORDER[16] = uint[](0u, 8u, 2u, 10u, 12u, 4u, 14u, 6u, 3u, 11u, 1u, 9u, 15u, 7u, 13u, 5u);
    uvec2 p = uvec2(gl_FragCoord.xy) & 3u;
    return ORDER[p.y * 4u + p.x] < v.hidden;
}

void main() {
    if (v.hidden != 0u && left_out()) discard;
    vec4 base = base_color * v.tint;
    base *= texture(base_map, v.uv);
    uint flag = flags.x;
    if ((flag & F_MASK) != 0u) {
        // Sharpen the mask so that alpha-to-coverage keeps the leaves' area at a distance.
        base.a = clamp((base.a - params.y) / max(fwidth(base.a), 1e-4) + 0.5, 0.0, 1.0);
        if (base.a <= 0.0) discard;
    }

    vec3 emission = emissive.rgb;
    if ((flag & F_EMISSIVE_MAP) != 0u) emission *= texture(emissive_map, v.uv).rgb;

    if ((flag & F_UNLIT) != 0u) {
        out_color = vec4(base.rgb + emission, base.a);
        return;
    }

    vec3 geometric = normalize(v.normal);
    if (!gl_FrontFacing) geometric = -geometric;
    vec3 n = geometric;
    if ((flag & F_NORMAL_MAP) != 0u && dot(v.tangent.xyz, v.tangent.xyz) > 0.0) {
        vec3 t = normalize(v.tangent.xyz - n * dot(n, v.tangent.xyz));
        vec3 b = cross(n, t) * v.tangent.w * (gl_FrontFacing ? 1.0 : -1.0);
        vec3 m = texture(normal_map, v.uv).xyz * 2.0 - 1.0;
        n = normalize(t * m.x + b * m.y + n * m.z);
    }

    float metallic = emissive.a;
    float perceptual = params.x;
    float occlusion = 1.0;
    if ((flag & F_ORM) != 0u) {
        vec3 orm = texture(orm_map, v.uv).rgb;
        perceptual *= orm.g;
        metallic *= orm.b;
    }
    if ((flag & F_OCCLUSION_MAP) != 0u) occlusion = texture(occlusion_map, v.uv).r;

    // Widen the highlight where the normal changes within a pixel, against sparkle.
    vec3 dnx = dFdx(n), dny = dFdy(n);
    float variance = min(0.25 * (dot(dnx, dnx) + dot(dny, dny)), 0.18);
    perceptual = clamp(sqrt(perceptual * perceptual + variance), 0.089, 1.0);

    Surface s;
    s.p = v.world;
    s.n = n;
    s.v = normalize(camera.xyz - v.world);
    s.r = reflect(-s.v, n);
    s.n_dot_v = clamp(dot(n, s.v), 0.0001, 1.0);
    s.a = perceptual * perceptual;
    float reflectance = params.w;
    s.f0 = mix(vec3(0.16 * reflectance * reflectance), base.rgb, metallic);
    s.diffuse = base.rgb * (1.0 - metallic);
    s.fab = f_ab(perceptual, s.n_dot_v);

    float noise = interleaved_noise(gl_FragCoord.xy);
    float ao = texture(ssao_map, gl_FragCoord.xy * viewport.zw).r;
    ao = mix(1.0, ao, sun_color.a) * occlusion;

    bool translucent = (flag & F_TRANSLUCENT) != 0u;
    vec3 direct = vec3(0.0);
    vec3 through = vec3(0.0);

    for (uint i = 0u; i < counts.x; i++) {
        Light light = lights[i];
        vec3 to = light.position_range.xyz - v.world;
        float d2 = dot(to, to);
        float range = light.position_range.w;
        float window = clamp(1.0 - (d2 * d2) / (range * range * range * range), 0.0, 1.0);
        if (window <= 0.0) continue;
        float attenuation = window * window / max(d2, 0.04);
        vec3 l = to * inversesqrt(max(d2, 1e-8));
        if (light.color_kind.w > 0.5) {
            float cone = clamp(dot(-light.dir_radius.xyz, l) * light.params.x + light.params.y, 0.0, 1.0);
            attenuation *= cone * cone;
            if (cone <= 0.0) continue;
        }
        float facing = dot(n, l);
        if (facing > 0.0) {
            float shadow = point_shadow(light, v.world, geometric, noise);
            if (shadow <= 0.0) continue;
            // Sphere light: the highlight comes from the point of the source nearest the mirrored ray.
            float radius = light.dir_radius.w;
            float dist = sqrt(d2);
            vec3 center_to_ray = dot(to, s.r) * s.r - to;
            vec3 closest = to + center_to_ray * clamp(radius / max(length(center_to_ray), 1e-5), 0.0, 1.0);
            vec3 ls = normalize(closest);
            float wide = clamp(s.a + radius / (2.0 * dist), 0.0, 1.0);
            float scale = (s.a / wide) * (s.a / wide);
            if (radius > 0.0) {
                float n_dot_l = max(facing, 0.0);
                scale *= clamp(n_dot_l / max(n_dot_l + radius * radius / d2, 1e-4), 0.0, 1.0);
            }
            float ad = mix(s.a, wide, smoothstep(0.0, 0.5, s.a));
            direct += brdf(s, l, ls, ad, scale) * light.color_kind.rgb * attenuation * shadow;
        } else if (translucent) {
            // Light from behind the paper: look for shadow just on the lamp's side of it.
            float shadow = point_shadow(light, v.world + l * 0.07, -geometric, noise);
            through += light.color_kind.rgb * attenuation * shadow * (-facing);
        }
    }

    if (sun_dir.w > 0.5) {
        float facing = dot(n, sun_dir.xyz);
        if (facing > 0.0) {
            float shadow = sun_visibility(v.world, geometric, noise);
            direct += brdf(s, sun_dir.xyz, sun_dir.xyz, s.a, 1.0) * sun_color.rgb * shadow;
        } else if (translucent) {
            float shadow = sun_visibility(v.world + sun_dir.xyz * 0.07, -geometric, noise);
            through += sun_color.rgb * shadow * (-facing);
        }
    }

    bool indoors = all(greaterThan(v.world, room_low.xyz)) && all(lessThan(v.world, room_high.xyz));
    vec3 above = indoors ? indoor_up.rgb : ambient_sky.rgb;
    vec3 below = indoors ? indoor_down.rgb : ambient_ground.rgb;

    vec3 indirect;
    vec3 around = mix(below, above, n.y * 0.5 + 0.5);
    if ((flag & F_LIGHTMAP) != 0u) {
        // assets/house/house.json: L = pow(texel, 2.2) * 4.
        vec3 baked = pow(texture(light_map, v.uv2).rgb, vec3(2.2)) * 4.0;
        indirect = base.rgb * (1.0 - metallic) * baked * ao;
        around = baked;
    } else {
        indirect = s.diffuse * around * ao;
    }
    // A cheap stand-in for reflections of the room: what is in the mirrored direction, blurred.
    vec3 mirrored = (flag & F_LIGHTMAP) != 0u ? around : mix(below, above, smoothstep(-0.4, 0.7, s.r.y)) * 2.0;
    vec2 env = f_ab(perceptual, s.n_dot_v);
    indirect += (s.f0 * env.x + env.y) * mirrored * ao;

    vec3 color = direct * mix(1.0, ao, 0.35) + indirect + emission;
    if (translucent) color += base.rgb * params.z * through / PI;

    // Haze that thickens towards the ground.
    float dist = length(v.world - camera.xyz);
    float height = 0.5 * (v.world.y + camera.y) - fog_shape.y;
    float amount = 1.0 - exp(-max(dist - fog_shape.z, 0.0) * fog.a * exp(-max(height, 0.0) * fog_shape.x));
    color = mix(color, fog.rgb, min(amount, fog_shape.w));

    out_color = vec4(color, base.a);
}
