shader_type spatial;
// The deep fryer on the paving, or on the gravel by the road: a photograph of it with its shadow, the light of its burners and of its lamp
// as pictures of their own, and the film of baskets, oil and steam laid over it. Laid out like shaders/yard/pan.gdshader.
// src/world/deep_fryer.gd says which frame; tools/deepfryer.sh makes the pictures.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
uniform sampler2D station : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D flame : source_color, repeat_disable, filter_linear_mipmap, hint_default_black;      // the burners, flickering
uniform sampler2D glow : source_color, repeat_disable, filter_linear_mipmap, hint_default_black;       // what the lamp throws on the ground at night
uniform sampler2DArray film : source_color, repeat_disable, filter_linear_mipmap;
uniform mat4 eye;
uniform mat4 eye_inv;
uniform vec4 window;           // the corner, in tangents: left, right, bottom, top
uniform vec4 box;              // the film's place in it, 0..1: left, top, width, height
uniform float card = -3.85;    // where the card stands (z)
uniform float split = 1.0;
uniform float frame = 0.0;
uniform float other = 0.0;     // and the frame it is fading from
uniform float fade = 0.0;
uniform float fire = 1.0;      // how bright the burners are just now
uniform float here = 1.0;      // 0 before anybody bought it
uniform float dim = 1.0;
varying vec3 wp;

void vertex() {
	vec2 t = vec2(mix(window.x, window.y, UV.x), mix(window.w, window.z, UV.y)); vec3 ray = mat3(eye) * vec3(t, -1.0), from = eye[3].xyz;
	float d = min(-from.y / min(ray.y, -0.01), (card - from.z) / ray.z);
	wp = from + ray * d * 0.985;                             // a touch in front of the place
	VERTEX = (inverse(MODEL_MATRIX) * vec4(wp, 1.0)).xyz;
}

vec4 shot(vec2 u, float f, vec2 dx, vec2 dy) { vec4 b = textureGrad(film, vec3(u, f), dx, dy); return vec4(b.rgb * b.a, b.a); }
void fragment() {
	vec3 q = (eye_inv * vec4(wp, 1.0)).xyz; vec2 p = q.xy / -q.z;
	vec2 at = vec2((p.x - window.x) / (window.y - window.x), (window.w - p.y) / (window.w - window.z));
	vec4 s = texture(station, at); vec3 back = s.rgb * s.a + texture(flame, at).rgb * fire + texture(glow, at).rgb;
	vec2 u = (at - box.xy) / box.zw, dx = dFdx(u), dy = dFdy(u); vec4 b = shot(u, frame, dx, dy);
	if (fade > 0.0) b = mix(b, shot(u, other, dx, dy), fade);
	b *= step(0.0, min(min(u.x, u.y), min(1.0 - u.x, 1.0 - u.y)));
	ALBEDO = (b.rgb + back * (1.0 - b.a)) * 2.0 * dim * here;      // raw light, 0..2, like the yard
	ALPHA = (b.a + s.a * (1.0 - b.a)) * here;
}
