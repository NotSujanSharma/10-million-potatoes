// The light of the backyard on everything the game itself puts there. `outdoors` is 1 in the first location (less when the lights go
// down for the last potato) and 0 everywhere else, where none of this applies. The numbers and pictures come from tools/yard_light.py.
// The Moon is outdoors as well: there `on_moon` is 1, no leaves and no tent are in the way, and tools/moon_light.py measured the light.
#include "res://shaders/yard/light.gdshaderinc"
#include "res://shaders/yard/tent.gdshaderinc"
#include "res://shaders/moon/light.gdshaderinc"
global uniform float outdoors;
global uniform float on_moon;
global uniform sampler2D yard_view : repeat_enable, filter_linear_mipmap;
global uniform sampler2D yard_leaves : repeat_disable, filter_linear;
varying float v_sun;                       // how much of the sun the tent and the leaves let through here

// soft light from all sides on a surface that faces n, standing at p
vec3 all_round(vec3 n, vec3 p) {
	float b[9] = float[9](0.282095, 0.488603 * n.y, 0.488603 * n.z, 0.488603 * n.x, 1.092548 * n.x * n.y, 1.092548 * n.y * n.z, 0.315392 * (3.0 * n.y * n.y - 1.0), 1.092548 * n.x * n.z, 0.546274 * (n.x * n.x - n.z * n.z));
	float back = smoothstep(2.6, 0.8, p.z); vec3 l = vec3(0.0); for (int i = 0; i < 9; i++) l += (on_moon > 0.5 ? mix(MOON_COUNTER[i], MOON_QUEUE[i], back) : mix(AT_COUNTER[i], AT_QUEUE[i], back)) * b[i];
	return max(l, vec3(0.0)) * outdoors;
}
// the yard as a shiny thing sees it
vec3 yard_seen(vec3 r, float rough) { return textureLod(yard_view, vec2(atan(r.x, -r.z) / TAU + 0.5, acos(clamp(r.y, -1.0, 1.0)) / PI), sqrt(clamp(rough, 0.0, 1.0)) * 8.5 - 0.6).rgb * outdoors; }
// sun through the birches behind the player; a breath of wind moves them
float through_leaves(vec3 p, float t) {
	vec2 q = vec2(dot(p, LEAVES_U), LEAVES_AT.x - dot(p, LEAVES_V)); vec2 sway = vec2(sin(t * 0.71) + 0.6 * sin(t * 1.63 + 1.0), 0.5 * sin(t * 1.13 + 2.0)) * 0.030 + 0.012 * sin(q.yx * 5.0 + t * vec2(1.9, 2.3));
	float a = texture(yard_leaves, (q + sway) / LEAVES_AT.y + 0.5).r; return a * a;
}
// How much light a spot on the open counter would get anyway, by the way it faces: the baked light counts that in, and so does all_round().
float open_to(vec3 n) { return 0.5 + 0.5 * n.y + (0.5 - 0.5 * n.y) * 0.45; }

// Last line of a fragment(): swaps the location's made-up light for the yard's. `li`: how much light reaches the spot, `keep`: how much of its own glow stays.
#define IN_THE_YARD(li, keep) v_sun = 1.0; if (outdoors > 0.0) { \
	vec3 yn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz); vec3 yp = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz; vec3 yr = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, NORMAL), 0.0)).xyz; float yo = clamp(li, 0.0, 1.0); \
	IRRADIANCE = vec4(all_round(yn, yp), 1.0); RADIANCE = vec4(yard_seen(yr, ROUGHNESS) * smoothstep(0.0, 0.75, yo), 1.0); EMISSION *= keep; AO = yo; AO_LIGHT_AFFECT = 0.12; v_sun = on_moon > 0.5 ? 1.0 : through_leaves(yp, TIME) * past_tent(yp); }
