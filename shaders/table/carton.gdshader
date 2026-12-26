shader_type spatial;
render_mode cull_back;
// Printed card. UV2.x: 0 outside, 1 inside, 2 the cut edge. UV.x is negative on the sides, which carry no print.
#include "res://shaders/table/table.gdshaderinc"
uniform sampler2D print_c : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
varying float side;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; side = UV2.x; }
void fragment() {
	vec3 fib = texture(noise_tex, vec2(wp.x + wp.z, wp.y) * 1.9).rgb; vec4 c = texture(print_c, vec2(UV.x < 0.0 ? 0.055 : UV.x, UV.y)); float ao; vec3 tint = bounce(lit_by(COLOR), ao);
	if (side > 0.5) { c.rgb = vec3(0.80, 0.70, 0.53) * (0.92 + 0.14 * fib.r); c.rgb = mix(c.rgb, c.rgb * vec3(0.72, 0.58, 0.38), smoothstep(0.45, 0.75, fib.g)); c.a = 0.7; }
	if (side > 1.5) { c.rgb = vec3(0.88, 0.82, 0.70); }
	NORMAL = bump(NORMAL, VERTEX, wp.xy * 1.9, (fib.rg - 0.5) * 0.10); vec3 r = world(reflect(-VIEW, NORMAL), INV_VIEW_MATRIX); float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	ALBEDO = c.rgb * tint; ROUGHNESS = c.a; SPECULAR = 0.35; EMISSION = room(r, 0.30) * (0.018 + 0.10 * fr) * ao; AO = ao; AO_LIGHT_AFFECT = 0.45; v_sss = 0.15;
	IN_THE_YARD(ao / open_to(world(NORMAL, INV_VIEW_MATRIX)), 0.0)
}
