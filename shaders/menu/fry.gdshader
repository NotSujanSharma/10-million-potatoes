shader_type canvas_item;
// A fry with a word burnt into it. `heat` is how much the word still glows, `eaten` how much is bitten off its right end.
uniform sampler2D word : repeat_disable, filter_linear_mipmap, hint_default_black;
uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform vec2 size = vec2(1100.0, 180.0);
uniform vec4 word_at = vec4(0.0, 0.0, 480.0, 100.0);
uniform float heat = 0.0;
uniform float eaten = 0.0;
uniform float bright = 1.0;
void fragment() {
	vec2 p = UV * size;
	vec4 c = texture(TEXTURE, UV);
	float n = texture(noise_tex, p / 95.0).r;
	float n2 = texture(noise_tex, p / 23.0 + 0.37).r;
	c.rgb *= bright;
	vec2 q = (p - word_at.xy) / word_at.zw;
	if (all(greaterThan(q, vec2(0.0))) && all(lessThan(q, vec2(1.0)))) {
		vec3 w = texture(word, q).rgb;
		vec2 e = vec2(1.6) / word_at.zw;
		float lit = texture(word, q - e).b - texture(word, q + e).b;      // the walls of the groove
		float ink = smoothstep(0.30, 0.62, w.r + 0.30 * (n2 - 0.5));
		float scorch = w.g * (0.72 + 0.5 * n);
		c.rgb *= mix(vec3(1.0), vec3(0.80, 0.56, 0.34), clamp(scorch, 0.0, 1.0) * 0.62);
		vec3 burnt = vec3(0.235, 0.082, 0.030) * (0.72 + 0.9 * dot(c.rgb, vec3(0.4)) * (0.6 + 0.8 * n2));
		c.rgb = mix(c.rgb, burnt, ink * 0.93);
		c.rgb += vec3(0.95, 0.70, 0.36) * max(lit, 0.0) * 0.34 - vec3(0.30) * max(-lit, 0.0) * (1.0 - ink);
		float ember = clamp(heat * 1.35 - 0.55 * n - 0.15 * n2, 0.0, 1.0);
		c.rgb += (vec3(0.98, 0.33, 0.05) * ink + vec3(0.55, 0.16, 0.01) * scorch * (1.0 - ink)) * ember * 0.85;
	}
	if (eaten > 0.0) {
		float y = (p.y - size.y * 0.5) / 34.0;
		float tooth = 9.0 * (1.0 - pow(abs(fract(y) * 2.0 - 1.0), 2.2)) + 5.0 * sin(y * 1.7 + eaten) - 10.0 * (1.0 - y * y * 0.12);
		float d = size.x - 8.0 - eaten - p.x + tooth + 3.0 * (n2 - 0.5);      // how far inside the bite
		float inside = 1.0 - smoothstep(20.0, 27.0, d + 7.0 * (n - 0.5));
		vec3 fluff = mix(vec3(0.985, 0.925, 0.70), vec3(0.93, 0.80, 0.47), smoothstep(0.35, 0.75, n2)) * (0.80 + 0.30 * n + 0.010 * d);
		c.rgb = mix(c.rgb, fluff, inside);
		c.a *= smoothstep(-0.8, 0.8, d);
	}
	COLOR = c;
}
