shader_type spatial;
// Grandma's backyard: two path-traced photographs of the same place, one in the sun and one in the shade, laid over a relief of it.
// Where the game's own things keep the sun off, the second one shows, so their shadows fall on real stone and grass.
// tools/backyard.sh makes the pictures; the camera here is the one in world.gd.
render_mode ambient_light_disabled, specular_disabled, fog_disabled, cull_disabled;
#include "res://shaders/yard/tent.gdshaderinc"
uniform sampler2D day : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D shade : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D depth : repeat_disable, filter_nearest;     // 1 / distance
uniform sampler2D wind : repeat_disable, filter_linear;       // what moves, and how much
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform mat4 eye;                                             // where the photographs were taken from
uniform mat4 eye_inv;
uniform vec4 window;                                          // left, right, bottom, top, in tangents
uniform float breeze = 1.0;
uniform float dim = 1.0;
varying vec3 wp;
varying vec3 gain;

void vertex() {
	vec2 tan_ = vec2(mix(window.x, window.y, UV.x), mix(window.w, window.z, UV.y));
	float d = 1.0 / max(texelFetch(depth, ivec2(round(UV * vec2(textureSize(depth, 0) - 1))), 0).r, 0.001);
	if (UV.x < 0.0005 || UV.x > 0.9995) tan_.x *= 1.6;           // very wide screens see past the edge: go on a little, mirrored
	if (UV.y > 0.9995) { tan_.y = -0.80; vec3 ray = mat3(eye) * vec3(tan_, -1.0); d = -eye[3].y / min(ray.y, -0.01); }
	wp = (eye * vec4(tan_ * d, -d, 1.0)).xyz;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(wp, 1.0)).xyz;
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	vec3 q = (eye_inv * vec4(wp, 1.0)).xyz; vec2 p = q.xy / -q.z;
	vec2 at = vec2((p.x - window.x) / (window.y - window.x), (window.w - p.y) / (window.w - window.z));
	at = vec2(1.0 - abs(1.0 - abs(at.x)), 1.0 - abs(1.0 - at.y));
	float w = texture(wind, at).r * breeze;
	float gust = smoothstep(0.30, 0.75, texture(noise_tex, p * 0.45 + vec2(-TIME * 0.035, TIME * 0.006)).r);
	vec2 rustle = texture(noise_tex, p * 5.5 + vec2(TIME * 0.050, -TIME * 0.036)).rg - 0.5 + 0.6 * (texture(noise_tex, p * 13.0 - vec2(TIME * 0.09, TIME * 0.07)).gb - 0.5);
	at += (rustle * vec2(0.0011, 0.0022) * (0.25 + gust) + vec2(0.0005 * gust, 0.0) * sin(TIME * 0.9 + p.x * 5.0)) * w;
	vec3 lit = texture(day, at).rgb * 2.0, dark = min(texture(shade, at).rgb * 2.0, lit);      // raw light; the film comes after everything is drawn (tools/film.py)
	float cloud = smoothstep(0.42, 0.72, texture(noise_tex, wp.xz * 0.011 + vec2(-TIME * 0.0032, TIME * 0.0011)).g) * smoothstep(-4.0, -13.0, wp.z);     // a cloud's shadow crossing the lawn now and then
	gain = (lit - dark) * (1.0 - 0.38 * cloud) * past_tent(wp) * dim; ALBEDO = vec3(1.0); EMISSION = dark * dim; ROUGHNESS = 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}
void light() { if (LIGHT_IS_DIRECTIONAL) DIFFUSE_LIGHT += gain * ATTENUATION; }
