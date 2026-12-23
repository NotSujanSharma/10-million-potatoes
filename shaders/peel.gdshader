shader_type spatial;
render_mode cull_disabled;
uniform vec3 skin : source_color = vec3(0.6, 0.42, 0.22);
uniform vec3 flesh : source_color = vec3(0.96, 0.87, 0.58);
void fragment() {
	float edge = smoothstep(0.0, 0.12, UV.x) * smoothstep(1.0, 0.88, UV.x);
	ALBEDO = FRONT_FACING ? skin * (0.8 + 0.2 * sin(UV.y * 40.0) * sin(UV.x * 17.0)) : flesh * (0.88 + 0.12 * edge);
	ROUGHNESS = FRONT_FACING ? 0.85 : 0.45;
}
