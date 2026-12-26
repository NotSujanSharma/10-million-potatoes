shader_type spatial;
// Sticks of potato, from cut to golden. INSTANCE_CUSTOM: x which of the eight crusts, y a shade of its own, z its rhythm in the oil.
#include "res://shaders/table/table.gdshaderinc"
uniform sampler2D crust_c : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D crust_n : repeat_enable, filter_linear_mipmap;
uniform vec3 raw : source_color = vec3(0.957, 0.867, 0.576);   // flesh of the potato they were cut from
uniform float done = 0.0;                  // 0 raw .. 1 golden
uniform float boil = 0.0;                  // bobbing in the oil
varying float own;
varying float crust;
void vertex() {
	crust = floor(INSTANCE_CUSTOM.x * 8.0) / 8.0; own = INSTANCE_CUSTOM.y; float t = TIME * (7.0 + 5.0 * INSTANCE_CUSTOM.z) + INSTANCE_CUSTOM.z * 40.0;
	VERTEX += boil * vec3(0.012 * sin(t * 0.7), 0.016 * sin(t) + 0.03 * VERTEX.x * sin(t * 1.3), 0.012 * cos(t * 0.9)); wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec2 uv = UV + vec2(0.0, crust); vec4 c = texture(crust_c, uv); vec3 t = texture(crust_n, uv).rgb; float ao; vec3 tint = bounce(lit_by(COLOR), ao);
	float k = smoothstep(0.0, 1.0, clamp(done * 1.5 - 0.5 * lum(c.rgb) * 1.4 + 0.10 * (own - 0.5), 0.0, 1.0)); vec3 kin = clamp(raw / vec3(0.90, 0.72, 0.29), vec3(0.05), vec3(1.6));
	vec3 pale = raw * (0.90 + 0.12 * t.b); vec3 gold = c.rgb * vec3(0.93, 0.77, 0.50) * mix(vec3(1.0), kin, 0.62) * (0.92 + 0.16 * own);
	NORMAL = bump(NORMAL, VERTEX, uv, tilt(t.rg) * mix(0.25, 0.9, k)); vec3 r = world(reflect(-VIEW, NORMAL), INV_VIEW_MATRIX); float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	ALBEDO = mix(pale, gold, k) * tint; ROUGHNESS = mix(0.30, c.a, k * 0.8); SPECULAR = 0.5; EMISSION = room(r, 0.14) * (0.06 + 0.24 * fr) * ao; AO = ao; AO_LIGHT_AFFECT = 0.45; v_sss = mix(0.8, 0.55, k);
	IN_THE_YARD(ao / open_to(world(NORMAL, INV_VIEW_MATRIX)), 0.0)
}
