shader_type canvas_item;
// Everything the big clipboard says is printed on the photograph of a sheet of paper: colour takes light away from the paper, the way ink does.
// Whatever is drawn in Paper.PAPER is bare paper again, so it can also cover something up.
uniform sampler2D photo : repeat_disable, filter_linear_mipmap;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec4 at = vec4(0.0, 0.0, 1.0, 1.0);       // where dot (0, 0) of the clipboard is, and how large a dot
uniform vec4 frame;                               // the photograph in dots: left and top edge, size
uniform vec4 sheet;                               // the page on it
const vec3 BLANK = vec3(0.918, 0.863, 0.741);
varying vec2 p;
void vertex() { p = ((MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy - at.xy) / at.zw; }
void fragment() {
	vec2 e = TEXTURE_PIXEL_SIZE; float a = COLOR.a; float slope = texture(TEXTURE, UV + e * 0.7).a - texture(TEXTURE, UV - e * 0.7).a;      // the edge of a letter, from the upper left to the lower right
	if (all(greaterThan(p, sheet.xy)) && all(lessThan(p, sheet.xy + sheet.zw))) {
		vec3 ink = pow(clamp(COLOR.rgb / BLANK, 0.0, 1.03), vec3(1.12)); float full = 1.0 - dot(min(ink, vec3(1.0)), vec3(0.30, 0.59, 0.11));
		float patchy = texture(noise_tex, p / 118.0).g * 0.45 + texture(noise_tex, p / 37.0).r * 0.35 + texture(noise_tex, p / 11.0).b * 0.20;
		ink = mix(ink, vec3(1.0), full * clamp(0.05 + 0.50 * (patchy - 0.42), 0.0, 0.26)); ink *= 1.0 - 0.10 * slope * full;
		COLOR = vec4(ink * textureLod(photo, (p - frame.xy) / frame.zw, 0.0).rgb, a);
	}
}
