shader_type spatial;
// Cousin Timmy in his corner of the backyard, or Grandma in hers: a photograph of the corner without them, and a film of them laid over it.
// Both were taken from where the camera stands and are laid out like the yard itself (shaders/yard.gdshader): flat ground, and a card
// standing where they sit. src/world/sitter.gd says which frame; tools/timmy.sh and tools/grandma.sh make the pictures.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
uniform sampler2D station : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2DArray film : source_color, repeat_disable, filter_linear_mipmap;
uniform mat4 eye;
uniform mat4 eye_inv;
uniform vec4 window;           // the corner, in tangents: left, right, bottom, top
uniform vec4 box;              // the film's place in it, 0..1: left, top, width, height
uniform float card = -4.2;     // where the card stands (z)
uniform float split = 1.0;     // right of this (0..1) there is no card, only ground: people walk there
uniform float frame = 0.0;
uniform float other = 0.0;     // and the frame it is fading from
uniform float fade = 0.0;
uniform float here = 1.0;      // 0 before anybody hired him
uniform float dim = 1.0;
varying vec3 wp;

void vertex() {
	int col = int(UV.x * 3.0 + 0.5);                         // four columns of corners: the left edge, twice where the card ends, the right edge
	float x = col == 0 ? 0.0 : col == 1 ? split : col == 2 ? min(split + 0.0004, 1.0) : 1.0, back = col < 2 ? card : -200.0;
	vec2 t = vec2(mix(window.x, window.y, x), mix(window.w, window.z, UV.y)); vec3 ray = mat3(eye) * vec3(t, -1.0), from = eye[3].xyz;
	float d = min(-from.y / min(ray.y, -0.01), (back - from.z) / ray.z);
	wp = from + ray * d * 0.985;                             // a touch in front of the yard
	VERTEX = (inverse(MODEL_MATRIX) * vec4(wp, 1.0)).xyz;
}

void fragment() {
	vec3 q = (eye_inv * vec4(wp, 1.0)).xyz; vec2 p = q.xy / -q.z;
	vec2 at = vec2((p.x - window.x) / (window.y - window.x), (window.w - p.y) / (window.w - window.z));
	vec4 s = texture(station, at);
	vec2 u = (at - box.xy) / box.zw; vec2 dx = dFdx(u), dy = dFdy(u); vec4 b = textureGrad(film, vec3(u, frame), dx, dy);
	if (fade > 0.0) { vec4 o = textureGrad(film, vec3(u, other), dx, dy); float a = mix(b.a, o.a, fade); b = vec4(mix(b.rgb * b.a, o.rgb * o.a, fade) / max(a, 0.001), a); }
	b.a *= step(0.0, min(min(u.x, u.y), min(1.0 - u.x, 1.0 - u.y)));
	float a = b.a + s.a * (1.0 - b.a);
	ALBEDO = (b.rgb * b.a + s.rgb * s.a * (1.0 - b.a)) / max(a, 0.001) * 2.0 * dim;      // raw light, 0..2, like the yard
	ALPHA = a * here;
}
