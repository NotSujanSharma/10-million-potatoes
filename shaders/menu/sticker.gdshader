shader_type canvas_item;
// A round sticker. `fold` lifts it from the lower right: 0 is stuck down, 2 is off.
uniform vec4 paper : source_color = vec4(1.0, 0.95, 0.86, 1.0);
uniform vec4 ink : source_color = vec4(0.77, 0.13, 0.10, 1.0);
uniform float fold = 0.0;
uniform float room = 2.0;      // the picture is this much larger than the disc, for what is folded over
uniform vec2 dir = vec2(0.42, 0.9075);
float disc(vec2 p, float soft) { return 1.0 - smoothstep(1.0 - soft, 1.0 + soft, length(p)); }
void fragment() {
	vec2 p = (UV - 0.5) * 2.16 * room;
	float px = fwidth(p.x);
	float a = dot(p, dir);
	float f = 1.0 - fold;
	float under = 0.34 * (1.0 - smoothstep(0.93, 1.08, length(p - vec2(0.015, 0.035)))) * step(a, f + 0.03);      // its shadow on the carton
	vec4 c = vec4(0.10, 0.01, 0.01, under * (1.0 - smoothstep(f - 0.05, f + 0.03, a)));
	float on = disc(p, px) * (1.0 - smoothstep(f - px, f + px, a));
	vec3 face = mix(paper.rgb, ink.rgb, texture(TEXTURE, clamp(p * 0.5 + 0.5, 0.0, 1.0)).r) * (1.035 - 0.09 * dot(p, vec2(0.5, 0.7)));
	float rise = f - a;      // how far behind the fold
	face *= 1.0 - 0.30 * exp(-max(rise, 0.0) * 9.0) * step(0.002, fold);
	c = mix(c, vec4(face, 1.0), on);
	if (fold > 0.002 && rise > 0.0) {
		vec2 m = p + 2.0 * rise * dir;      // what lies here after folding
		float sh = 1.0 - smoothstep(0.90, 1.14, length(m - dir * 0.05 - vec2(0.0, -0.03)));
		c.rgb *= 1.0 - 0.38 * sh * on;
		float lap = disc(m, px);
		float bend = clamp(rise / 0.20, 0.0, 1.0);
		vec3 back = vec3(0.96, 0.935, 0.89) * mix(0.70, 1.02, smoothstep(0.0, 0.55, bend)) * mix(1.0, 0.93, smoothstep(0.55, 1.0, bend));
		c = mix(c, vec4(back, 1.0), lap);
	}
	COLOR = c;
}
