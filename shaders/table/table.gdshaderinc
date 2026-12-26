// Shared by everything on the counter. tools/table.py bakes how much light reaches each spot, and the tint its neighbours give it, into COLOR.
#include "res://shaders/gloss.gdshaderinc"
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 shade : source_color = vec3(0.30, 0.22, 0.27);   // what the dark corners lean towards in this location
uniform float dim = 1.0;                   // the lights go down for the last potato
uniform float lifted = 0.0;                // 1: the clipboard does not lean on the fryer just now
varying vec3 wp;
// Baked light: how it is without the clipboard, and in alpha how much of that is left behind and beside it.
vec3 lit_by(vec4 c) { return c.rgb * mix(c.a, 1.0, lifted); }

// The kitchen as a shiny thing sees it: window with its bars, lamp, pale walls, the counter below.
vec3 room(vec3 r, float blur) {
	if (outdoors > 0.0) return yard_seen(r, blur);
	vec2 w = vec2(dot(r, normalize(vec3(0.80, -0.10, -0.42))), dot(r, normalize(vec3(-0.36, 0.52, -0.62)))); float f = step(0.0, dot(r, vec3(0.34, 0.80, 0.46)));
	vec2 e = smoothstep(vec2(0.32, 0.27) + blur, vec2(0.22, 0.18) - blur, abs(w)); vec2 bar = mix(vec2(1.0), smoothstep(0.008, 0.024, abs(w)), 1.0 - min(blur * 6.0, 1.0));
	float lamp = smoothstep(0.90 - blur, 0.98, dot(r, normalize(vec3(-0.62, 0.55, 0.56))));
	vec3 walls = mix(vec3(0.17, 0.20, 0.17), vec3(0.34, 0.37, 0.35), smoothstep(-0.05 - blur, 0.55, r.y)); vec3 below = mix(vec3(0.13, 0.15, 0.13), vec3(0.20, 0.22, 0.20), smoothstep(-1.0, 0.0, r.y));
	return (vec3(1.0, 0.95, 0.86) * e.x * e.y * bar.x * bar.y * f * 1.7 + vec3(1.0, 0.88, 0.70) * lamp * 0.9 + mix(below, walls, smoothstep(-0.03 - blur, 0.03 + blur, r.y))) * dim;
}
vec3 world(vec3 v, mat4 inv_view) { return (inv_view * vec4(v, 0.0)).xyz; }
// Tilts a normal by a slope read from a texture; needs no tangents. p is the view position.
vec3 bump(vec3 n, vec3 p, vec2 uv, vec2 s) {
	vec3 a = dFdx(p), b = dFdy(p); vec2 ua = dFdx(uv), ub = dFdy(uv); vec3 pb = cross(b, n), pa = cross(n, a); vec3 t = pb * ua.x + pa * ub.x, q = pb * ua.y + pa * ub.y;
	float m = inversesqrt(max(max(dot(t, t), dot(q, q)), 1e-20)) * sign(dot(cross(a, b), n)); return normalize(n - (t * s.x + q * s.y) * m);
}
vec2 tilt(vec2 rg) { return rg * 2.0 - 1.0; }
float lum(vec3 c) { return dot(c, vec3(0.30, 0.59, 0.11)); }
// light that reaches the spot -> x occlusion for the engine, and a tint for the colour
vec3 bounce(vec3 li, out float ao) { ao = clamp(lum(li), 0.0, 1.0); vec3 t = li / max(ao, 0.02); if (outdoors > 0.0) return mix(vec3(1.0), clamp(t, 0.4, 1.8), 0.75); return mix(vec3(1.0), clamp(t, 0.4, 1.8), 0.75) * mix(mix(shade * 1.6, vec3(1.0), 0.45), vec3(1.0), smoothstep(0.0, 0.75, ao)); }
