shader_type canvas_item;
// Grooved menu board: the surface every fixed panel is made of.
uniform vec2 size = vec2(400.0, 900.0);
uniform vec3 base : source_color = vec3(0.09, 0.2, 0.18);
uniform float groove = 1.0;
uniform vec4 edge = vec4(0.0);   // steel trim width per side: left, top, right, bottom
uniform sampler2D noise_tex : repeat_enable;
void fragment() {
	vec2 p = UV * size;
	vec3 c = base * (1.10 - 0.22 * UV.y);
	float g = fract(p.y / 8.0);
	c *= 1.0 - groove * (0.16 * smoothstep(0.80, 0.90, g) - 0.07 * smoothstep(0.0, 0.10, g) * (1.0 - smoothstep(0.10, 0.28, g)));
	c *= 0.94 + 0.10 * texture(noise_tex, p / 190.0).g;
	float d = min(min(edge.x > 0.0 ? p.x : 1e4, edge.y > 0.0 ? p.y : 1e4), min(edge.z > 0.0 ? size.x - p.x : 1e4, edge.w > 0.0 ? size.y - p.y : 1e4));
	float w = max(max(edge.x, edge.y), max(edge.z, edge.w));
	if (w > 0.0) {
		vec3 steel = vec3(0.60, 0.65, 0.63) * (0.75 + 0.45 * texture(noise_tex, p * vec2(0.004, 0.004) + vec2(p.x + p.y) * 0.002).b);
		steel *= mix(1.25, 0.62, smoothstep(0.0, w, d));
		c = mix(steel, c * mix(0.55, 1.0, smoothstep(w, w + 10.0, d)), smoothstep(w - 0.5, w + 0.5, d));
	}
	COLOR = vec4(c, 1.0);
}
