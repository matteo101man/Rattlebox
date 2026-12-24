#define F_UNLIT 1u
#define F_TRANSLUCENT 2u
#define F_LIGHTMAP 4u
#define F_MASK 8u
#define F_NORMAL_MAP 16u
#define F_ORM 32u
#define F_EMISSIVE_MAP 64u
#define F_OCCLUSION_MAP 128u

layout(std140, binding = 2) uniform Material {
    vec4 base_color;
    vec4 emissive;   // rgb, metallic
    vec4 params;     // roughness, alpha cutoff, transmission, reflectance
    uvec4 flags;
};

layout(binding = 0) uniform sampler2D base_map;

in Varying {
    vec3 world;
    vec3 normal;
    vec4 tangent;
    vec2 uv;
    vec2 uv2;
    vec4 tint;
    flat uint hidden;
} v;
