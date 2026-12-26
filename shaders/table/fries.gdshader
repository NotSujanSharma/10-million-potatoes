shader_type spatial;
// Fries: a blistered crust, dark along the corners and tips, with oil on it and light coming through.
#include "res://shaders/table/table.gdshaderinc"
uniform sampler2D crust_c : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D crust_n : repeat_enable, filter_linear_mipmap;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec4 c = texture(crust_c, UV); vec3 t = texture(crust_n, UV).rgb; float ao; vec3 tint = bounce(lit_by(COLOR), ao); NORMAL = bump(NORMAL, VERTEX, UV, tilt(t.rg) * 0.9);
	vec3 r = world(reflect(-VIEW, NORMAL), INV_VIEW_MATRIX); float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0); float salt = smoothstep(0.80, 0.95, c.b);
	ALBEDO = c.rgb * mix(vec3(0.98, 0.93, 0.84), vec3(1.0), salt) * tint; ROUGHNESS = mix(c.a, 0.25, salt); SPECULAR = 0.5; EMISSION = room(r, 0.18) * (0.05 + 0.22 * fr) * ao * dim; AO = ao * t.b; AO_LIGHT_AFFECT = 0.45; v_sss = 0.55;
	IN_THE_YARD(ao / open_to(world(NORMAL, INV_VIEW_MATRIX)), 0.0)
}
