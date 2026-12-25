shader_type sky;
uniform vec3 top : source_color = vec3(0.3, 0.6, 0.9);
uniform vec3 horizon : source_color = vec3(0.8, 0.9, 1.0);
uniform vec3 ground : source_color = vec3(0.4, 0.4, 0.4);
uniform float stars = 0.0;
uniform sampler2D pano : repeat_enable, filter_linear;      // a view all round, for what shines (the backyard has one)
uniform float real = 0.0;
float h(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
void sky() {
	float y = EYEDIR.y;
	vec3 c = y > 0.0 ? mix(horizon, top, pow(clamp(y * 1.7, 0.0, 1.0), 0.65)) : mix(horizon, ground, clamp(-y * 6.0, 0.0, 1.0));
	if (stars > 0.0) {
		vec3 q = EYEDIR * 130.0, g = floor(q); float k = h(g);
		float d = length(fract(q) - 0.5);
		c += stars * step(0.985, k) * smoothstep(0.34, 0.05, d) * (0.35 + 0.65 * fract(k * 971.0));
		c += stars * 0.10 * vec3(0.5, 0.2, 0.7) * smoothstep(0.5, 0.0, abs(y - 0.35 + 0.25 * EYEDIR.x));
	}
	if (real > 0.0) c = texture(pano, vec2(atan(EYEDIR.x, -EYEDIR.z) / TAU + 0.5, acos(clamp(y, -1.0, 1.0)) / PI)).rgb;
	COLOR = c;
}
