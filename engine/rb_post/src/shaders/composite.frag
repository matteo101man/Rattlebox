// Exposure, bloom, tonemap, grading table, vignette and dither.
layout(binding = 0) uniform sampler2D scene;
layout(binding = 1) uniform sampler2D bloom;
layout(binding = 2) uniform sampler2D grade;

layout(std140, binding = 0) uniform Post {
    vec4 post; // exposure, bloom strength, vignette, tonemapper (0 ACES, 1 AgX)
    vec4 smoothing; // FXAA on
};

in vec2 uv;
layout(location = 0) out vec4 out_color;

// Stephen Hill's fit of the ACES reference and output transforms.
vec3 aces(vec3 c) {
    const mat3 into = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777);
    const mat3 back = mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602);
    c = into * c;
    vec3 a = c * (c + 0.0245786) - 0.000090537;
    vec3 b = c * (0.983729 * c + 0.4329510) + 0.238081;
    return clamp(back * (a / b), 0.0, 1.0);
}

// Troy Sobotka's AgX as a polynomial fit, with a punchier look.
vec3 agx(vec3 c) {
    const mat3 inset = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051,
                            0.0784335999999992, 0.878468636469772, 0.0784336,
                            0.0792237451477643, 0.0791661274605434, 0.879142973793104);
    const mat3 outset = mat3(1.19687900512017, -0.0528968517574562, -0.0529716355144438,
                             -0.0980208811401368, 1.15190312990417, -0.0980434501171241,
                             -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
    c = inset * c;
    c = clamp((log2(max(c, vec3(1e-10))) + 12.47393) / 16.5, 0.0, 1.0);
    vec3 x2 = c * c, x4 = x2 * x2;
    c = 15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + 0.4298 * x2 + 0.1191 * c - 0.00232;
    float luma = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = pow(max(c, vec3(0.0)), vec3(1.25));
    c = luma + 1.3 * (c - luma);
    c = outset * c;
    // The curve ends in display space.
    return clamp(c, 0.0, 1.0);
}

vec3 to_srgb(vec3 c) {
    return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
}

vec3 graded(vec3 c) {
    float b = c.b * 31.0;
    float low = floor(b);
    float high = min(low + 1.0, 31.0);
    vec2 at = vec2((c.r * 31.0 + 0.5) / 1024.0, (c.g * 31.0 + 0.5) / 32.0);
    vec3 a = textureLod(grade, at + vec2(low / 32.0, 0.0), 0.0).rgb;
    vec3 z = textureLod(grade, at + vec2(high / 32.0, 0.0), 0.0).rgb;
    return mix(a, z, b - low);
}

// Brightness after exposure, squeezed into 0..1 so that edges against a lamp count like any other.
float shown(vec3 c) {
    float l = dot(c, vec3(0.2126, 0.7152, 0.0722)) * post.x;
    return sqrt(l / (1.0 + l));
}

// FXAA (after Timothy Lottes): blur along the edge that the four corners show.
vec3 smoothed() {
    vec2 texel = 1.0 / vec2(textureSize(scene, 0));
    vec3 m = textureLod(scene, uv, 0.0).rgb;
    float lm = shown(m);
    float nw = shown(textureLod(scene, uv + vec2(-0.5, -0.5) * texel, 0.0).rgb);
    float ne = shown(textureLod(scene, uv + vec2(0.5, -0.5) * texel, 0.0).rgb);
    float sw = shown(textureLod(scene, uv + vec2(-0.5, 0.5) * texel, 0.0).rgb);
    float se = shown(textureLod(scene, uv + vec2(0.5, 0.5) * texel, 0.0).rgb);
    float low = min(lm, min(min(nw, ne), min(sw, se)));
    float high = max(lm, max(max(nw, ne), max(sw, se)));
    if (high - low < max(0.04, high * 0.125)) return m;
    vec2 dir = vec2((sw + se) - (nw + ne), (nw + sw) - (ne + se));
    float reduce = max((nw + ne + sw + se) * 0.03125, 1.0 / 128.0);
    dir = clamp(dir / (min(abs(dir.x), abs(dir.y)) + reduce), -8.0, 8.0) * texel;
    vec3 a = 0.5 * (textureLod(scene, uv - dir / 6.0, 0.0).rgb + textureLod(scene, uv + dir / 6.0, 0.0).rgb);
    vec3 b = a * 0.5 + 0.25 * (textureLod(scene, uv - dir * 0.5, 0.0).rgb + textureLod(scene, uv + dir * 0.5, 0.0).rgb);
    float lb = shown(b);
    return lb < low || lb > high ? a : b;
}

void main() {
    vec3 c = smoothing.x > 0.5 ? smoothed() : textureLod(scene, uv, 0.0).rgb;
    c += textureLod(bloom, uv, 0.0).rgb * post.y;
    c *= post.x;
    vec2 off = uv - 0.5;
    c *= 1.0 - post.z * smoothstep(0.25, 0.9, length(off * vec2(1.1, 1.0)));
    // The exposure is set for ACES; AgX takes two thirds of it to sit as deep.
    c = post.w < 0.5 ? to_srgb(aces(c)) : agx(c * 0.65);
    c = graded(c);
    float noise = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
    out_color = vec4(c + (noise - 0.5) / 255.0, 1.0);
}
