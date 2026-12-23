shader_type canvas_item;
// Behind dialogs: the shop stays visible but falls out of focus.
uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform float amount : hint_range(0.0, 1.0) = 0.0;
void fragment() {
	vec3 c = textureLod(screen, SCREEN_UV, 3.2 * amount).rgb;
	float v = length((UV - 0.5) * vec2(1.1, 1.0));
	c = mix(c, c * vec3(0.46, 0.54, 0.51) * (1.1 - 0.7 * v), amount);
	COLOR = vec4(c, 1.0);
}
