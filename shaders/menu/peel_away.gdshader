shader_type canvas_item;
// The picture of the menu, peeled off the game like a potato: three strokes, there and back and there.
uniform vec2 size = vec2(1600.0, 900.0);
uniform float t = 0.0;       // 0 to 3
uniform float lean = -0.07;
uniform sampler2D noise_tex : repeat_enable, filter_linear;
const float OUT = 150.0;
float wob(float x, float id) { return 7.0 * sin(x * 0.0135 + id * 2.1) + 4.0 * sin(x * 0.041 + id * 4.0) + 1.6 * sin(x * 0.13 + id); }
float front(float k, float l) { return mix(-l, l, clamp(t - k, 0.0, 1.0)); }
void fragment() {
	vec2 p = UV * size - size * 0.5;
	float cs = cos(lean), sn = sin(lean);
	vec2 q = vec2(p.x * cs + p.y * sn, -p.x * sn + p.y * cs);
	float l = 0.5 * (size.x * cs + size.y * abs(sn)) + OUT;
	float h = 0.5 * (size.y * cs + size.x * abs(sn)) + 6.0;
	float bh = 2.0 * h / 3.0;
	float id = clamp(floor((q.y + h) / bh + 0.5), 0.0, 3.0);
	float e = q.y + h - id * bh + wob(q.x, id);      // distance from the nearest seam
	float k = clamp(e > 0.0 ? id : id - 1.0, 0.0, 2.0);
	float other = clamp(e > 0.0 ? id - 1.0 : id, 0.0, 2.0);
	float way = mod(k, 2.0) < 0.5 ? 1.0 : -1.0;
	float way2 = mod(other, 2.0) < 0.5 ? 1.0 : -1.0;
	float d = q.x * way - front(k, l);
	float d2 = q.x * way2 - front(other, l);
	float n = texture(noise_tex, q / 260.0).r;
	float r = 34.0 + 34.0 * clamp(t - k, 0.0, 1.0) + 6.0 * sin(q.y * 0.03 + k);
	vec4 c;
	if (d > 0.0) {
		c = vec4(texture(TEXTURE, UV).rgb, 1.0);
		c.rgb *= 1.0 - 0.55 * exp(-max(d - r, 0.0) / 30.0) * step(0.001, t - k);
		if (d2 < 0.0 && other != k) c.rgb = mix(c.rgb, vec3(0.985, 0.90, 0.62), 1.0 - smoothstep(3.0, 5.0, abs(e)));      // the cut edge
	} else {
		float sh = 0.50 * exp(min(d + r, 0.0) / 34.0);
		if (d2 > 0.0 && other != k) sh = max(sh, 0.42 * exp(-abs(e) / 13.0));
		c = vec4(0.05, 0.0, 0.0, sh);
	}
	float s = d / r;
	if (abs(s) < 1.0 && t > k && t - k < 1.0) {      // the strip rolling up: potato on the outside, a little of the red at its rim
		float z = sqrt(1.0 - s * s);
		float grain = texture(noise_tex, vec2(asin(s) * 0.16 + t, q.y / 330.0)).r;
		vec3 flesh = vec3(0.975, 0.870, 0.560) * (0.90 + 0.20 * grain);
		vec3 roll = flesh * (0.46 + 0.62 * z - 0.16 * s * way);
		float turn = abs(s - 0.62 + 0.05 * n);
		roll = mix(roll, vec3(0.62, 0.09, 0.07), (1.0 - smoothstep(0.02, 0.05, turn)) * 0.85);
		c = mix(c, vec4(roll, 1.0), smoothstep(1.0, 0.965, abs(s)));
	}
	COLOR = c;
}
