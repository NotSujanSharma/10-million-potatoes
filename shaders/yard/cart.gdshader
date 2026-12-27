shader_type spatial;
// The Fry Cart, wherever it stands: a film of all of it, over the ground around it with its shadow and its light. The ground was photographed for every spot
// the cart rolls to when it gets a push; in between the two nearest are mixed. Laid out like shaders/yard/deepfryer.gdshader.
// src/world/fry_cart.gd says which frame; tools/cart.sh makes the pictures.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
uniform sampler2DArray station : source_color, repeat_disable, filter_linear_mipmap;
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
uniform float slide = 0.0;     // how far it has rolled: which of the grounds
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
vec4 land(vec2 u, float n) { vec4 b = texture(station, vec3(u, n)); return vec4(b.rgb * b.a, b.a); }
void fragment() {
	vec3 q = (eye_inv * vec4(wp, 1.0)).xyz; vec2 p = q.xy / -q.z;
	vec2 at = vec2((p.x - window.x) / (window.y - window.x), (window.w - p.y) / (window.w - window.z));
	vec4 s = land(at, floor(slide)); if (fract(slide) > 0.0) s = mix(s, land(at, ceil(slide)), fract(slide));
	vec2 u = (at - box.xy) / box.zw, dx = dFdx(u), dy = dFdy(u); vec4 b = shot(u, frame, dx, dy);
	if (fade > 0.0) b = mix(b, shot(u, other, dx, dy), fade);
	b *= step(0.0, min(min(u.x, u.y), min(1.0 - u.x, 1.0 - u.y)));
	ALBEDO = (b.rgb + s.rgb * (1.0 - b.a)) * 2.0 * dim * here;      // raw light, 0..2, like the yard
	ALPHA = (b.a + s.a * (1.0 - b.a)) * here;
}
