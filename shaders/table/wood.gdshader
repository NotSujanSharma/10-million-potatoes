shader_type spatial;
// The chopping board and the crate: planks sawn from simulated trees (tools/table_tex.py).
#include "res://shaders/table/table.gdshaderinc"
uniform sampler2D wood_c : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D wood_n : repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D light_tex : repeat_disable, filter_linear;
uniform float varnish = 0.0;               // the serving ledge has a coat of it
uniform bool slab = false;                 // the board: its light comes from a picture, its ends show end grain
uniform vec4 spud = vec4(0.0, 1.36, 4.0, 0.0);   // the potato in play darkens the board under it
varying vec3 wn;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = NORMAL; }
void fragment() {
	vec2 uv = UV; vec3 li = COLOR.rgb; vec3 a = abs(wn);
	if (slab) {
		float h = clamp((0.63 - wp.y) / 0.13, 0.02, 0.98);
		if (a.y < 0.62) uv = a.x > a.z ? vec2(0.002 + 0.496 * clamp((wp.z - 3.25) / 1.9, 0.0, 1.0), 0.927 + 0.071 * h) : vec2(0.502 + 0.496 * clamp((wp.x + 1.65) / 3.3, 0.0, 1.0), 0.927 + 0.071 * h);
		else { li = texture(light_tex, vec2((wp.x + 1.65) / 3.3, (wp.z - 3.25) / 1.9)).rgb; li *= li; }
	}
	vec4 c = texture(wood_c, uv); vec3 t = texture(wood_n, uv).rgb; float ao; vec3 tint = bounce(li, ao); ao *= t.b;
	if (slab) { vec3 d = spud.xyz - wp; float l2 = dot(d, d); ao *= 1.0 - 0.80 * clamp(spud.w * spud.w * max(dot(d, normalize(wn)), 0.0) / (l2 * sqrt(l2)), 0.0, 1.0); }
	NORMAL = bump(NORMAL, VERTEX, uv, tilt(t.rg) * (slab ? 1.1 : 1.4));
	vec3 r = world(reflect(-VIEW, NORMAL), INV_VIEW_MATRIX); float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0); float oil = slab ? 0.045 : 0.06 * varnish;
	ALBEDO = c.rgb * tint; ROUGHNESS = slab ? c.a : mix(0.85, 0.30, varnish); SPECULAR = slab ? 0.38 : mix(0.18, 0.5, varnish); EMISSION = room(r, 0.35) * (oil * 0.6 + oil * 3.0 * fr) * ao; AO = ao; AO_LIGHT_AFFECT = 0.45; v_sss = 0.10;
	IN_THE_YARD(ao / open_to(world(NORMAL, INV_VIEW_MATRIX)), 0.0)
}
