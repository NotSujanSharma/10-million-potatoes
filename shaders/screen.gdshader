shader_type spatial;
// The picture on the television at the back (src/world/tv.gd): a little dim and pale, so that it stays in the background.
render_mode unshaded, fog_disabled, shadows_disabled;
uniform sampler2D pic : source_color, filter_linear, repeat_disable;
uniform float power = 0.80;
uniform float colour = 0.85;
void fragment() {
	vec2 a = dFdx(UV) * 0.25, b = dFdy(UV) * 0.25;      // the picture is larger than it appears, so take four looks at it
	vec3 c = 0.25 * (texture(pic, UV + a + b).rgb + texture(pic, UV + a - b).rgb + texture(pic, UV - a + b).rgb + texture(pic, UV - a - b).rgb);
	c = mix(vec3(dot(c, vec3(0.30, 0.59, 0.11))), c, colour);
	c += vec3(0.012) * smoothstep(0.0, 0.9, UV.x * 0.6 + 1.0 - UV.y);      // light on the glass
	ALBEDO = c * power;
}
