shader_type spatial;
// The tent itself (src/world/tent.gd). Its light is path-traced (tools/tent.py) and lies in two pictures: `soft`, from the sky, the yard and
// everything around, and `sunny`, the sun that comes straight through the cloth. The birches behind the player break up the second one.
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
#include "res://shaders/outdoors.gdshaderinc"
uniform sampler2D soft : source_color, repeat_disable, filter_linear_mipmap_anisotropic;       // half the light, as in day.webp
uniform sampler2D sunny : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D weave : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec2 size = vec2(0.0);             // of the cloth, in units; 0 for wood and rope
uniform float swing = 0.0;                 // how far the wind moves it
uniform int hangs = 0;                     // 0 the wall, 1 the valance, 2 the roof
varying vec3 at;
varying float lean;                        // how the wind turns the cloth to the light

float wave(vec2 q, float t) { return 0.6 * sin(q.x * 0.9 - t * 0.9 + 0.7 * sin(q.y * 0.8 + t * 0.31)) + 0.3 * sin(q.x * 2.3 - t * 1.7 + q.y * 1.1) + 0.1 * sin(q.x * 5.3 - t * 2.9); }
void vertex() {
	lean = 0.0;
	if (swing > 0.0) {
		vec2 q = UV * size; float gust = 0.55 + 0.45 * sin(TIME * 0.23 + q.x * 0.15) * sin(TIME * 0.37); float free = hangs == 1 ? UV.y * UV.y : hangs == 0 ? smoothstep(0.0, 0.10, UV.x) * UV.y : sin(UV.y * PI);
		float w = wave(q, TIME) * gust * free * swing; VERTEX += hangs == 0 ? vec3(w, 0.0, 0.0) : hangs == 1 ? vec3(0.0, 0.0, w) : vec3(0.0, w, 0.0); lean = (wave(q + vec2(0.10, 0.0), TIME) - wave(q, TIME)) * gust * free;
	}
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec3 l = texture(soft, UV).rgb * 2.0 * (1.0 + 0.10 * lean) + texture(sunny, UV).rgb * 2.0 * through_leaves(at, TIME) * (1.0 + 0.25 * lean);
	if (size.x > 0.0) l *= 0.80 + 0.40 * texture(weave, UV * size * 1.9).b;
	ALBEDO = l * outdoors;
}
