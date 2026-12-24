#define PI 3.14159265359

layout(std140, binding = 0) uniform View {
    mat4 view_proj;
    vec4 eye;
};

layout(std140, binding = 1) uniform Frame {
    mat4 view;
    mat4 camera_view_proj;
    mat4 sun_view_proj;
    vec4 camera;         // xyz, time
    vec4 viewport;       // width, height, 1/width, 1/height
    vec4 proj_info;      // P00, P11, near, far
    vec4 sun_dir;        // towards the sun, 1 if there is one
    vec4 sun_color;      // irradiance, ssao strength
    vec4 ambient_sky;    // outdoor ambient from above, exposure
    vec4 ambient_ground; // outdoor ambient from below
    vec4 indoor_up;      // indoor ambient from above
    vec4 indoor_down;
    vec4 room_low;       // the box that counts as indoors
    vec4 room_high;
    vec4 fog;            // colour, density
    vec4 fog_shape;      // falloff with height, base height, start distance, most
    uvec4 counts;        // lights
};
