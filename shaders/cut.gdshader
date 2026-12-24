shader_type canvas_item;
// Each pass adds this frame's blade strokes to the cut map: R how deep the flesh is cut, G when it was cut.
// The map is never cleared while a potato is on the board; strokes keep whichever cut is deeper, and that is what leaves flat facets with ridges between them.
render_mode blend_disabled, unshaded;
#include "res://shaders/spud.gdshaderinc"
uniform sampler2D prev : hint_screen_texture, filter_nearest, repeat_disable;
uniform int count = 0;
uniform bool wipe = false;
uniform float now = 0.0;
uniform vec4 sa[24];                       // start xyz, half width
uniform vec4 sb[24];                       // end xyz, half width
uniform vec4 sn[24];                       // surface normal, depth
uniform vec4 fa[24];                       // the way the blade faces at the start, length of the stroke so far
uniform vec4 fb[24];                       // the same at the end; the next piece starts from it, so the edges of a curving stroke run on smoothly
float n1(float x) { float i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(fract(sin(i * 12.9898) * 43758.5453), fract(sin((i + 1.0) * 12.9898) * 43758.5453), f); }
void fragment() {
	vec2 old = wipe ? vec2(0.0) : texture(prev, SCREEN_UV).rg;
	vec3 d = unoct(UV); vec3 p = d * radius(d);
	for (int i = 0; i < count; i++) {
		vec3 n = sn[i].xyz; vec3 q = p - sa[i].xyz;
		if (dot(q, n) < -0.55) continue;   // the far side of the potato
		float f0 = dot(q, fa[i].xyz), f1 = dot(p - sb[i].xyz, fb[i].xyz);   // ahead of the edge where it started, and where it ended
		float t = f0 <= 0.0 ? 0.0 : (f1 >= 0.0 ? 1.0 : f0 / (f0 - f1));
		float lat = dot(p - mix(sa[i].xyz, sb[i].xyz, t), normalize(cross(mix(fa[i].xyz, fb[i].xyz, t), n)));
		float w = mix(sa[i].w, sb[i].w, t);
		float over = f0 < 0.0 ? -f0 / (0.34 * w) : max(0.0, f1) / 0.08;
		float r2 = lat * lat / (w * w) + over * over;
		if (r2 >= 1.0) continue;
		float deep = sn[i].w * (1.0 - pow(r2, clamp(w * w / 0.13, 1.0, 3.0)));
		// a hand-held blade is never perfect: fine lines along the stroke and a faint chatter across it
		deep *= 1.0 + 0.040 * (n1(lat * 38.0 + 7.0) - 0.5) + 0.020 * (n1(lat * 104.0) - 0.5) + 0.004 * sin((mix(fa[i].w, fb[i].w, t) + 0.03 * n1(lat * 9.0)) * 61.0);
		if (deep > old.x) old = vec2(deep, deep > old.x + 0.0015 ? now : old.y);
	}
	COLOR = vec4(old, 0.0, 1.0);
}
