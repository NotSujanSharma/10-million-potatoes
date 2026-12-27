shader_type canvas_item;
// The red card the carton lies on, with a lamp to the upper left.
uniform vec2 size = vec2(1600.0, 900.0);
uniform sampler2D noise_tex : repeat_enable, filter_linear;
void fragment() {
	vec2 p = (UV * size - vec2(size.x * 0.56, size.y * 0.36)) / 900.0;
	float l = exp(-dot(p, p) * vec3(1.15).x);
	vec3 c = mix(vec3(0.575, 0.050, 0.047), vec3(0.835, 0.150, 0.115), l);
	float g = texture(noise_tex, UV * size / 310.0).r - 0.5;
	float h = fract(sin(dot(floor(FRAGCOORD.xy), vec2(12.9898, 78.233))) * 43758.5453) - 0.5;      // no bands in the gradient
	COLOR = vec4(c * (1.0 + 0.045 * g) + h / 160.0, 1.0);
}
