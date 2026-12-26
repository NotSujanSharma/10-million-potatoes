shader_type spatial;
// The Tray Kid (src/world/tray_kid.gd): a film of him that goes where he goes, with how far away every dot of him is, so that cartons,
// customers and the belt pass in front of his arms and behind his back as they should. tools/kid.sh makes the pictures.
render_mode unshaded, blend_premul_alpha, depth_draw_always, cull_disabled, fog_disabled, shadows_disabled;
uniform sampler2DArray film : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2DArray far : repeat_disable, filter_linear;
uniform sampler2DArray film_b : source_color, repeat_disable, filter_linear_mipmap;      // the clip he is just leaving
uniform mat4 eye;                                   // where he was photographed from
uniform vec4 box;                                   // where the window is, in tangents: left, top, width, height
uniform vec4 box_b;
uniform float mid = 11.0;                           // how far away he is himself
uniform float span = 2.6;
uniform float frame = 0.0;
uniform float frame_b = 0.0;
uniform float fade = 0.0;
uniform float here = 1.0;
uniform float dim = 1.0;
uniform vec3 was;                                   // where he stood in the film, where he stands now, and how much bigger he is
uniform vec3 now;
uniform float grown = 1.0;
varying vec3 seen;                                  // from the lens of the film to this dot

void vertex() {
	vec2 a = min(box.xy * vec2(1.0, -1.0), box_b.xy * vec2(1.0, -1.0)), b = max((box.xy + box.zw * vec2(1.0, -1.0)) * vec2(1.0, -1.0), (box_b.xy + box_b.zw * vec2(1.0, -1.0)) * vec2(1.0, -1.0));
	if (fade <= 0.0) { a = box.xy * vec2(1.0, -1.0); b = a + box.zw; }
	
	// his picture stands upright on the ground where he does, and grows from there (tray_kid.gd, _grow)
	vec3 ray = vec3(mix(a, b, UV) * vec2(1.0, -1.0), -1.0), away = mat3(eye) * ray, o = was - eye[3].xyz, n = vec3(o.x, 0.0, o.z); float l = dot(o, n) / dot(away, n);
	seen = ray * l; VERTEX = (inverse(MODEL_MATRIX) * vec4(now + (away * l - o) * grown, 1.0)).xyz;
}
vec4 shot(sampler2DArray s, vec4 w, float f, vec2 t, vec2 dx, vec2 dy) {
	vec2 u = vec2(t.x - w.x, w.y - t.y) / w.zw; vec4 c = textureGrad(s, vec3(u, f), dx / w.zw, dy / w.zw);
	return vec4(c.rgb, 1.0) * c.a * step(0.0, min(min(u.x, u.y), min(1.0 - u.x, 1.0 - u.y)));
}
void fragment() {
	vec2 tan_ = seen.xy / -seen.z, dx = dFdx(tan_), dy = dFdy(tan_); vec4 c = shot(film, box, frame, tan_, dx, dy);
	if (fade > 0.0) c = mix(c, shot(film_b, box_b, frame_b, tan_, dx, dy), fade);
	if (c.a * here < 0.02) discard;
	vec2 u = clamp(vec2(tan_.x - box.x, box.y - tan_.y) / box.zw, 0.0, 1.0); float d = mid + (textureLod(far, vec3(u, frame), 0.0).r - 0.5) * span;
	vec4 at = PROJECTION_MATRIX * VIEW_MATRIX * vec4(now + ((eye * vec4(tan_ * d, -d, 1.0)).xyz - was) * grown, 1.0); DEPTH = at.z / at.w;
	ALBEDO = c.rgb * 2.0 * dim * here; ALPHA = c.a * here;          // raw light, 0..2, like the yard
}
