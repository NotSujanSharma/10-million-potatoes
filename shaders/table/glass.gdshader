shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back;
// Pressed glass, drawn over the salt inside it. The far wall is a second pass (table.gd). Thick where you look along it, so its outline and flutes go dark and bright.
#include "res://shaders/table/table.gdshaderinc"
uniform bool far_wall = false;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL; float face = clamp(dot(n, VIEW), 0.0, 1.0); float fr = 0.04 + 0.96 * pow(1.0 - face, 4.0); vec3 r = world(reflect(-VIEW, n), INV_VIEW_MATRIX); vec3 thru = world(refract(-VIEW, n, 0.72), INV_VIEW_MATRIX);
	float foot = smoothstep(0.075, 0.02, wp.y - 0.5); float thick = max(smoothstep(0.72, 0.16, face), foot * 0.55); vec3 body = mix(vec3(0.62, 0.72, 0.68), vec3(0.13, 0.19, 0.17), thick); float k = far_wall ? 0.5 : 1.0;
	ALBEDO = body * 0.35; EMISSION = (room(r, 0.015) * (fr * 2.6 + 0.22) + room(thru, 0.02) * thick * 0.30) * k; ROUGHNESS = 0.05; SPECULAR = 0.6; ALPHA = clamp(0.12 + 0.55 * thick + fr * 0.6, 0.0, 0.92) * k; v_sss = 0.0;
	IN_THE_YARD(1.0, 0.7)
	if (outdoors > 0.0) RADIANCE.rgb *= 0.0;
}
