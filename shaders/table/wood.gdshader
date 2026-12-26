shader_type spatial;
// The chopping board and the crate: planks sawn from simulated trees (tools/table_tex.py).
#include "res://shaders/table/table.gdshaderinc"
uniform sampler2D wood_c : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D wood_n : repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D light_tex : repeat_disable, filter_linear;
uniform float varnish = 0.0;               // the serving ledge has a coat of it
uniform bool slab = false;                 // the board: its light comes from a picture, its ends show end grain
uniform vec4 spud = vec4(0.0, 1.36, 4.0, 0.0);   // the potato in play darkens the board under it
uniform float juice = 0.0;                 // how much of the potato is peeled: that far the groove of the board is wet
uniform float wet = 0.0;                   // and whether it shows at all
uniform float ember = 0.0;                 // time left for a Speedy Peel, a rim round the hanging hole that burns down
varying vec3 wn;
// How far along the groove (tools/table_tex.py cuts it) a point lies, 0..1 from the far left corner round the front to the far right one; y: how deep inside it, 0..1
vec2 along(vec2 p) {
	const float r = 0.22; const float q = 0.3456; const vec2 s = vec2(1.14, 0.58); vec2 a = abs(p) - s; float d = length(max(a, 0.0)) - r + min(max(a.x, a.y), 0.0);
	float in_ = 1.0 - smoothstep(0.026, 0.048, abs(d)); float l;
	if (a.x > 0.0 && a.y > 0.0) {
		float t = atan(a.x, a.y);      // 0 where it points along z, a quarter turn where it points along x
		l = p.x < 0.0 ? (p.y < 0.0 ? t * r : q + 1.16 + (1.5708 - t) * r) : (p.y > 0.0 ? 2.0 * q + 1.16 + 2.28 + t * r : 3.0 * q + 2.32 + 2.28 + (1.5708 - t) * r);
	} else if (a.x > a.y) l = p.x < 0.0 ? q + p.y + s.y : 3.0 * q + 1.16 + 2.28 + s.y - p.y;
	else l = p.y > 0.0 ? 2.0 * q + 1.16 + p.x + s.x : 9.0;      // the far side is behind the potato
	return vec2(l / 5.98, in_);
}
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = NORMAL; }
void fragment() {
	vec2 uv = UV; vec3 li = lit_by(COLOR); vec3 a = abs(wn);
	if (slab) {
		float h = clamp((0.63 - wp.y) / 0.13, 0.02, 0.98);
		if (a.y < 0.62) uv = a.x > a.z ? vec2(0.002 + 0.496 * clamp((wp.z - 3.25) / 1.9, 0.0, 1.0), 0.927 + 0.071 * h) : vec2(0.502 + 0.496 * clamp((wp.x + 1.65) / 3.3, 0.0, 1.0), 0.927 + 0.071 * h);
		else { li = texture(light_tex, vec2((wp.x + 1.65) / 3.3, (wp.z - 3.25) / 1.9)).rgb; li *= li; }
	}
	vec4 c = texture(wood_c, uv); vec3 t = texture(wood_n, uv).rgb; float ao; vec3 tint = bounce(li, ao); ao *= t.b;
	if (slab) { vec3 d = spud.xyz - wp; float l2 = dot(d, d); ao *= 1.0 - 0.80 * clamp(spud.w * spud.w * max(dot(d, normalize(wn)), 0.0) / (l2 * sqrt(l2)), 0.0, 1.0); }
	vec3 low = vec3(0.0);
	if (slab && wet > 0.0 && wn.y > 0.6) {
		vec2 g = along(wp.xz - vec2(-0.14, 4.2)); float full = g.y * wet * (1.0 - smoothstep(juice - 0.012, juice + 0.004, g.x));
		c.rgb = mix(c.rgb, vec3(0.60, 0.215, 0.012), 0.90 * full); c.a = mix(c.a, 0.22, full); low = vec3(0.62, 0.21, 0.015) * 0.22 * full;
		vec2 h = wp.xz - vec2(1.44, 4.2); float l = length(h); float turn = fract(atan(h.x, -h.y) / 6.2832); float rim = smoothstep(0.100, 0.112, l) * (1.0 - smoothstep(0.128, 0.146, l)) * wet;
		float burn = rim * step(turn, ember); c.rgb = mix(c.rgb, c.rgb * vec3(0.42, 0.34, 0.28), rim * 0.75); low += vec3(0.85, 0.30, 0.03) * 0.60 * burn;
	}
	NORMAL = bump(NORMAL, VERTEX, uv, tilt(t.rg) * (slab ? 1.1 : 1.4));
	vec3 r = world(reflect(-VIEW, NORMAL), INV_VIEW_MATRIX); float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0); float oil = slab ? 0.045 : 0.06 * varnish;
	ALBEDO = c.rgb * tint; ROUGHNESS = slab ? c.a : mix(0.85, 0.30, varnish); SPECULAR = slab ? 0.38 : mix(0.18, 0.5, varnish); EMISSION = room(r, 0.35) * (oil * 0.6 + oil * 3.0 * fr) * ao + low; AO = ao; AO_LIGHT_AFFECT = 0.45; v_sss = 0.10;
	IN_THE_YARD(ao / open_to(world(NORMAL, INV_VIEW_MATRIX)), 0.0)
}
