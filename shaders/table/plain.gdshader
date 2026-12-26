shader_type spatial;
// Bakelite, paint and the enamel badge on the fryer and the ledge. UV2.x picks the paint: 0 black, 1 white, 2 red, 3 bottle green, 4 the badge.
#include "res://shaders/table/table.gdshaderinc"
uniform sampler2D badge : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
const vec3 PAINT[4] = vec3[4](vec3(0.018, 0.018, 0.020), vec3(0.78, 0.77, 0.72), vec3(0.42, 0.030, 0.016), vec3(0.030, 0.125, 0.092));
varying flat int kind;
varying vec3 lp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; lp = VERTEX; kind = int(UV2.x + 0.5); }
void fragment() {
	vec3 a = texture(noise_tex, vec2(lp.x + lp.z, lp.y) * 1.7).rgb; float ao; vec3 tint = bounce(lit_by(COLOR), ao); vec3 c; float rough = 0.30 + 0.10 * a.g;
	if (kind == 4) { c = texture(badge, UV).rgb; rough = 0.16; }
	else { c = PAINT[kind] * (0.88 + 0.22 * a.r); if (kind == 3) { rough = 0.40 + 0.14 * a.g; NORMAL = bump(NORMAL, VERTEX, vec2(lp.x * 9.0, lp.y * 0.5), (texture(noise_tex, vec2(lp.x * 9.0, lp.y * 0.5)).rg - 0.5) * 0.06); } }
	vec3 r = world(reflect(-VIEW, NORMAL), INV_VIEW_MATRIX); float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0);
	ALBEDO = c * tint; ROUGHNESS = rough; SPECULAR = 0.5; EMISSION = room(r, 0.04 + rough * 0.4) * (0.045 + 0.7 * fr) * ao; AO = ao; AO_LIGHT_AFFECT = 0.45; v_sss = 0.0;
	IN_THE_YARD(ao / open_to(world(NORMAL, INV_VIEW_MATRIX)), 0.0)
}
