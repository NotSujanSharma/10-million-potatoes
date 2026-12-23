shader_type canvas_item;
// Dot-matrix ticker: one texel of the text strip per lamp.
uniform vec2 size = vec2(1100.0, 30.0);
uniform sampler2D strip : filter_nearest, repeat_disable;
uniform float strip_w = 1.0;
uniform float scroll = 0.0;
uniform float pitch = 3.0;
uniform vec3 lamp : source_color = vec3(1.0, 0.62, 0.16);
void fragment() {
	vec2 p = UV * size - vec2(0.0, (size.y - pitch * 8.0) * 0.5);
	vec2 cell = floor(p / pitch);
	vec2 q = fract(p / pitch) - 0.5;
	float dot_ = 1.0 - smoothstep(0.30, 0.50, length(q));
	float x = cell.x + floor(scroll);
	float on = (x >= 0.0 && x < strip_w && cell.y >= 0.0 && cell.y < 8.0) ? texelFetch(strip, ivec2(int(x), int(cell.y)), 0).r : 0.0;
	vec3 c = vec3(0.035, 0.040, 0.038);
	if (cell.y >= 0.0 && cell.y < 8.0) c += dot_ * mix(vec3(0.045, 0.04, 0.03), lamp, on);
	c += lamp * on * 0.10;
	COLOR = vec4(c, 1.0);
}
