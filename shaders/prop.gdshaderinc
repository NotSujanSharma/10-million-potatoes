// Every model in the game. Blender bakes plain colours into COLOR, the material class into UV.x and occlusion into UV.y
// (see tools/lib.py), so one shader can give each part its own surface: enamel, wood grain, cloth, food, earth, skin.
#ifdef YARD
#include "res://shaders/gloss.gdshaderinc"
#endif
uniform vec4 tint : source_color = vec4(1.0);
uniform float metal = 0.0;
uniform float glow = 0.0;
uniform float depth_fade = 0.0;            // backdrops sink towards the haze colour with distance
uniform vec3 shade : source_color = vec3(0.30, 0.22, 0.27);
uniform vec3 rim_color : source_color = vec3(1.0, 0.93, 0.8);
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
varying vec3 lp;
varying vec3 ln;
varying vec3 wn;
void vertex() { lp = VERTEX; ln = NORMAL; wn = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz; }
vec2 plane(vec3 p, vec3 n) { vec3 a = abs(n); return a.y > a.x && a.y > a.z ? p.xz : (a.x > a.z ? p.zy : p.xy); }
void fragment() {
	int k = int(UV.x + 0.5);
	float ao = clamp(1.0 - UV.y, 0.0, 1.0);
	vec3 c = COLOR.rgb * tint.rgb;
	vec2 q = plane(lp, ln);
	vec3 n = texture(noise_tex, q * 0.31).rgb;
	float rough = 0.42;
	float spec = 0.5;
	if (metal > 0.0) {
		float brush = texture(noise_tex, vec2(q.x * 0.15, q.y * 2.3)).b;
		c *= 0.86 + 0.24 * brush; rough = 0.30 + 0.22 * brush;
	} else if (k >= 1 && k <= 3) {            // wood: long streaks along the grain, a few darker rings
		vec3 g = k == 1 ? lp.xyz : (k == 2 ? lp.zxy : lp.yxz);
		float ring = texture(noise_tex, vec2(g.x * 0.055, (g.y + g.z) * 0.62)).r;
		float fine = texture(noise_tex, vec2(g.x * 0.16, (g.y - g.z) * 3.1)).g;
		c *= mix(0.74, 1.12, smoothstep(0.12, 0.85, ring)) * mix(0.90, 1.06, fine);
		c = mix(c, c * vec3(1.05, 0.96, 0.86), ring); rough = 0.52 + 0.2 * fine; spec = 0.35;
	} else if (k == 4) {                       // cloth
		float w = texture(noise_tex, q * 5.0).b; c *= 0.88 + 0.2 * w; rough = 0.95; spec = 0.1;
	} else if (k == 5) {                       // food
		c *= 0.86 + 0.24 * n.g; c = mix(c, c * vec3(1.06, 0.93, 0.78), n.r * 0.6); rough = 0.55;
	} else if (k == 6) {                       // ground
		float far = texture(noise_tex, q * 0.045).r; c *= 0.80 + 0.22 * far + 0.18 * n.g; rough = 0.95; spec = 0.1;
	} else if (k == 8) {                       // terrazzo: stone chips in three sizes
		vec2 r1 = vec2(q.x * 0.80 - q.y * 0.60, q.x * 0.60 + q.y * 0.80); vec2 r2 = vec2(q.x * 0.28 + q.y * 0.96, -q.x * 0.96 + q.y * 0.28);
		float w = texture(noise_tex, q * 0.13).r * 0.10 - 0.05;   // slow drift in density hides the tiling
		float a = texture(noise_tex, r1 * 2.7).g + w; float b = texture(noise_tex, r2 * 2.9 + 0.37).b - w; float d = texture(noise_tex, r2 * 3.4 + 0.71).g - w;
		c *= 0.94 + 0.10 * n.r;
		c = mix(c, vec3(0.36, 0.40, 0.37), smoothstep(0.64, 0.68, a) * 0.6);
		c = mix(c, vec3(0.86, 0.85, 0.78), smoothstep(0.64, 0.68, d) * 0.55);
		c = mix(c, vec3(0.55, 0.30, 0.18), smoothstep(0.74, 0.77, b) * 0.6);
		rough = 0.24; spec = 0.45;
	} else if (k == 9) {                       // hair, fur, straw: strands
		float s = texture(noise_tex, vec2(q.x * 2.3 + q.y * 0.4, q.y * 0.30)).b; float s2 = texture(noise_tex, vec2(q.x * 5.1, q.y * 0.7 + 0.3)).g; c *= 0.70 + 0.34 * s + 0.24 * s2; rough = 0.52 + 0.2 * s; spec = 0.35;
	} else if (k == 10) {                      // flannel shirt
		vec2 g = abs(fract(q * 5.5) - 0.5), f = fwidth(q * 5.5); vec2 b = smoothstep(vec2(0.24) - f, vec2(0.24) + f, g); vec2 l = smoothstep(vec2(0.045) + f, vec2(0.045), g) * 0.7;
		c *= mix(1.0, 0.42, (b.x + b.y) * 0.5); c = mix(c, vec3(0.80, 0.70, 0.52), max(l.x, l.y) * 0.5); c *= 0.9 + 0.2 * texture(noise_tex, q * 5.0).b; rough = 0.95; spec = 0.1;
	} else if (k == 11) {                      // knitted wool
		float r = q.x * 34.0, fade = smoothstep(1.2, 0.4, fwidth(r)); c *= 0.92 + 0.16 * sin(r * 6.283) * fade + 0.10 * (texture(noise_tex, q * 6.0).b - 0.5); rough = 0.95; spec = 0.1;
	} else if (k == 7) {
		rough = 0.6; c *= 0.96 + 0.06 * n.r;
	} else {
		c *= 0.93 + 0.11 * n.r; rough = 0.34 + 0.22 * n.g;
	}
#ifndef YARD
	c *= mix(shade, vec3(1.0), smoothstep(0.0, 1.0, ao));
	c *= 0.90 + 0.14 * clamp(wn.y, -1.0, 1.0);
#endif
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.5) * ao;
	ALBEDO = c;
	METALLIC = metal;
	ROUGHNESS = rough;
	SPECULAR = spec * ao;
	EMISSION = COLOR.rgb * tint.rgb * glow + rim_color * rim * 0.10 * (0.35 + c);
#ifdef YARD
	EMISSION = COLOR.rgb * tint.rgb * glow; v_sss = k == 7 ? 0.30 : (k == 5 ? 0.45 : (k == 4 || k == 11 || k == 9 ? 0.20 : 0.05));
	IN_THE_YARD(ao, 1.0)
#endif
}
