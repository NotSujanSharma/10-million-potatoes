// The tiers the machines stand on. `style` picks a construction that belongs to the place, in the order of Data.PLACES.
#ifdef YARD
#include "res://shaders/gloss.gdshaderinc"
#endif
uniform int style = 0;
uniform vec3 size = vec3(10.0, 1.0, 2.0);
uniform vec3 face : source_color = vec3(0.4);
uniform vec3 alt : source_color = vec3(0.3);
uniform vec3 top : source_color = vec3(0.7);
uniform vec3 lip : source_color = vec3(0.6);
uniform float lip_glow = 0.0;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
varying vec3 lp;
varying vec3 ln;
void vertex() { lp = VERTEX; ln = NORMAL; }
float line(float x, float w) { float d = abs(fract(x) - 0.5); float a = fwidth(x) * 1.2; return smoothstep(0.5 - w - a, 0.5 - w + a, d); }
void fragment() {
	vec3 n = texture(noise_tex, (abs(ln.y) > 0.5 ? lp.xz : lp.xy) * 0.4).rgb;
	float h = lp.y + size.y * 0.5;             // height above this tier's floor
	vec3 c; float rough = 0.5; float metal = 0.0; float glow = 0.0; float ao = 1.0;
	if (ln.y > 0.5) {                          // the walking surface
		c = top * (0.86 + 0.2 * n.r);
		if (style <= 1) { float g = texture(noise_tex, vec2(lp.x * 0.05, lp.z * 0.7)).r; c *= 0.8 + 0.3 * g; c *= 1.0 - 0.45 * line(lp.z * 3.2, 0.012); }
		else if (style == 2) { c *= 1.0 - 0.30 * max(line(lp.x * 0.95, 0.010), line(lp.z * 0.95, 0.010)); c = mix(c, vec3(0.40, 0.385, 0.365), smoothstep(0.42, 0.66, n.g) * 0.55); rough = 0.85; }
		else { c *= 1.0 - 0.35 * max(line(lp.x * 1.2, 0.008), line(lp.z * 1.2, 0.008)); rough = 0.3; }
		ao *= mix(0.62, 1.0, smoothstep(-size.z * 0.5, -size.z * 0.5 + 0.55, lp.z));   // shadow where the next tier rises
	} else {
		float v = h / max(size.y, 0.01);
		if (style == 0) { c = face * (0.92 + 0.12 * n.r); c *= 1.0 - 0.38 * line(lp.x * 4.6, 0.035); }
		else if (style == 1) { float row = floor(h * 4.2); float g = texture(noise_tex, vec2(lp.x * 0.05 + row * 0.37, h * 0.9)).r; c = mix(face, alt, fract(row * 0.43)) * (0.72 + 0.4 * g); c *= 1.0 - 0.6 * line(h * 4.2, 0.05); c *= 1.0 - 0.5 * line(lp.x * 0.42 + row * 0.31, 0.006); rough = 0.75; }
		else if (style == 2) {                // printed on the spot from moon dust, a bead at a time, between aluminium posts
			vec3 w = texture(noise_tex, vec2(lp.x * 0.11, h * 0.9)).rgb; float bead = h * 13.0 + (w.r - 0.5) * 0.5 + 0.06 * sin(lp.x * 9.0); float fade = smoothstep(0.9, 0.25, fwidth(bead)); float id = floor(bead);
			c = mix(face, alt, fract(id * 0.618) * 0.75) * (0.84 + 0.30 * texture(noise_tex, vec2(lp.x * 0.9 + id * 0.31, h * 2.0)).g); c *= mix(0.86, 0.62 + 0.38 * sqrt(max(sin(fract(bead) * PI), 0.0)), fade);
			c = mix(c, c * 0.72, smoothstep(0.55, 0.80, w.g)); rough = 0.95; float post = smoothstep(0.075, 0.065, abs(fract(lp.x / 2.42 + 0.5) - 0.5) * 2.42); if (post > 0.0) { c = mix(c, vec3(0.62, 0.62, 0.61) * (0.82 + 0.25 * n.r), post); rough = mix(rough, 0.42, post); metal = 0.55 * post; }
			c = mix(c, vec3(0.40, 0.385, 0.365), smoothstep(0.55, 0.0, h + 0.35 * (n.g - 0.5)) * 0.75);      // and dust has crept up the foot of it
		}
		else { float g = texture(noise_tex, lp.xy * 0.18 + n.rg * 0.25).g; c = mix(face, alt, smoothstep(0.62, 0.72, g) * 0.5); c *= 1.0 - 0.3 * line(lp.x * 0.4, 0.004); rough = 0.2; }
		ao *= mix(0.45, 1.0, smoothstep(0.0, 0.42, h));                         // contact shadow at the floor
		ao *= mix(1.0, 0.62, smoothstep(size.y - 0.22, size.y - 0.07, h));      // and under the lip
		if (h > size.y - 0.075) {
			c = lip * (0.92 + 0.14 * n.g); rough = 0.35; glow = lip_glow; metal = 0.0; ao = 1.0;
		}
	}
#ifndef YARD
	c *= ao;
#endif
	ALBEDO = c; ROUGHNESS = rough; METALLIC = metal; EMISSION = lip * glow;
#ifdef YARD
	v_sss = 0.0; IN_THE_YARD(ao, 1.0)
#endif
}
