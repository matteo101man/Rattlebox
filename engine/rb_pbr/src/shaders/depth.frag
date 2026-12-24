// Only for alpha-masked materials: the others have no fragment shader in depth passes.
void main() {
    float alpha = texture(base_map, v.uv).a * base_color.a;
    if (alpha < params.y) discard;
}
