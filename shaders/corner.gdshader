shader_type canvas_item;
// The dark corner behind the money (Parts.Corner): like the corner of an old photograph, not a board. Nearly a quarter circle, deepest in
// the corner of the screen and gone long before its own edge, a little uneven and grainy so that it does not look drawn with a compass.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec2 size = vec2(600.0, 400.0);
uniform vec4 ink : source_color = vec4(0.030, 0.022, 0.014, 0.86);

void fragment() {
	vec2 p = UV * size;
	float cloud = texture(noise_tex, p / 900.0).r - 0.5, grain = texture(noise_tex, p / 130.0).r - 0.5;
	float r = pow(pow(UV.x, 2.5) + pow(UV.y, 2.5), 0.4) + cloud * 0.16 * smoothstep(0.2, 0.7, max(UV.x, UV.y));
	float a = 1.0 - smoothstep(0.36, 1.0, r);
	a *= 1.0 - smoothstep(0.90, 1.0, max(UV.x, UV.y));            // never a straight edge
	COLOR = vec4(ink.rgb, ink.a * clamp(a + grain * 0.10 * a * (1.0 - a) * 4.0, 0.0, 1.0));
}
