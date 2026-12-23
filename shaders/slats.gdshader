shader_type canvas_item;
render_mode blend_mul;
// Drawn over the painted shutter: slat relief, grime and lamplight multiply whatever is painted below.
uniform vec2 size = vec2(1600.0, 900.0);
uniform float slat = 40.0;
uniform sampler2D noise_tex : repeat_enable;
void fragment() {
	vec2 p = UV * size;
	float f = fract(p.y / slat);
	float relief = 0.62 + 0.42 * sin(clamp(f * 1.12, 0.0, 1.0) * 3.14159);
	relief *= 1.0 - 0.62 * smoothstep(0.90, 0.965, f) + 0.25 * smoothstep(0.975, 1.0, f);
	float row = floor(p.y / slat);
	float grime = texture(noise_tex, vec2(p.x / 900.0, p.y / 260.0 + row * 0.03)).r;
	float drip = texture(noise_tex, vec2(p.x / 130.0, p.y / 1900.0)).g;
	float fine = texture(noise_tex, p / 300.0).b;
	relief *= 0.80 + 0.22 * grime + 0.10 * drip + 0.05 * fine;
	float rail = smoothstep(0.0, 34.0, min(p.x, size.x - p.x));
	relief *= mix(0.35, 1.0, rail);
	float lampl = 1.12 - 0.62 * pow(length((UV - vec2(0.5, 0.30)) * vec2(1.0, 0.85)), 1.4) * 1.5;
	COLOR = vec4(vec3(relief * clamp(lampl, 0.25, 1.15)) * vec3(1.0, 0.98, 0.93), 1.0);
}
