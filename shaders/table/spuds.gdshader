shader_type spatial;
// The potatoes in the crate and the pared ones in the bowl. Same skin as the one in your hands: every one knows how it lies (spuds.gdshaderinc), so its eyes and net sit right.
#include "res://shaders/spud.gdshaderinc"
#include "res://shaders/spud_skin.gdshaderinc"
#include "res://shaders/table/spuds.gdshaderinc"
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 shade : source_color = vec3(0.30, 0.22, 0.27);
uniform float dim = 1.0;
uniform bool pared = false;
varying vec3 v_p;
varying vec3 v_n;
varying flat int v_id;
vec3 turn(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
void vertex() { v_p = VERTEX; v_n = NORMAL; v_id = int(UV2.x); }
void fragment() {
	int id = clamp(v_id, 0, SPUDS - 1); vec4 q = LIE[id]; vec4 qi = vec4(-q.xyz, q.w); vec3 d = normalize(turn(qi, v_p - REST[id])); float k = h3(vec3(float(id) * 1.7 + 0.3)); float k2 = fract(k * 57.3); float a = k * TAU; vec2 cs = vec2(cos(a), sin(a)); float s = k2 < 0.5 ? -1.0 : 1.0;
	vec3 ds = vec3(d.x, d.y * cs.x - d.z * cs.y, d.y * cs.y + d.z * cs.x) * vec3(s, 1.0, s); vec4 c = texture(skin_c, ds); float h = height(c.r); float pit = max(-h, 0.0);
	vec3 g = skin_slope(ds) * vec3(s, 1.0, s); g = turn(q, vec3(g.x, g.y * cs.x + g.z * cs.y, -g.y * cs.y + g.z * cs.x));
	float rough; vec3 col = skin_color(c, rough); vec3 n = normalize(v_n); float ao = clamp(dot(COLOR.rgb, vec3(0.30, 0.59, 0.11)), 0.0, 1.0); vec3 t = mix(vec3(1.0), clamp(COLOR.rgb / max(ao, 0.02), 0.4, 1.8), 0.75) * mix(mix(shade * 1.6, vec3(1.0), 0.45), vec3(1.0), smoothstep(0.0, 0.75, ao)); float wet = 0.0; vec3 emit = vec3(0.0);
	if (pared) {
		vec2 along = vec2(d.x * 1.3, atan(d.z, d.y)); float line = texture(noise_tex, vec2(along.x * 0.35 + k, along.y * 1.9)).b; vec3 blot = texture(noise_tex, along * 0.33 + k2).rgb;
		float left = smoothstep(0.018, 0.026, pit) * step(0.70, fract(k * 13.0 + floor(d.x * 2.0) * 0.37 + floor(d.y * 1.5) * 0.61)); float thin = smoothstep(0.62, 0.78, blot.r) * 0.25;   // an eye here and there went unnoticed
		vec3 f = pulp() * vec3(0.86, 0.82, 0.71) * (0.91 + 0.13 * line + 0.05 * blot.g) * mix(0.93, 1.05, k2); f = mix(f, f * vec3(0.96, 0.88, 0.70), thin); f = mix(f, f * vec3(0.90, 0.80, 0.66), smoothstep(0.6, 0.9, blot.b) * 0.35); col = mix(f, mix(f * vec3(0.72, 0.52, 0.34), col * 0.8, smoothstep(0.024, 0.045, pit)), left);
		wet = (1.0 - left) * (0.55 + 0.45 * smoothstep(0.35, 0.65, blot.g)); rough = mix(0.8, mix(0.42, 0.20, wet), 1.0 - left); n = normalize(n - g * (0.05 + left * 0.8) + vec3(0.0, line - 0.5, 0.5 - line) * 0.07); v_sss = 0.55 * (1.0 - left);
	} else { n = normalize(n - g * 1.05); col *= mix(0.86, 1.12, k) * mix(vec3(1.04, 0.98, 0.92), vec3(0.98, 1.0, 1.0), k2); col *= mix(1.0, 0.66, smoothstep(0.0, 0.03, pit)); v_sss = 0.10; }
	NORMAL = normalize((VIEW_MATRIX * vec4(MODEL_NORMAL_MATRIX * n, 0.0)).xyz); vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, NORMAL), 0.0)).xyz; float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.5);
	ALBEDO = col * t; EMISSION = studio(r) * wet * (0.20 + 0.45 * fr) * dim * smoothstep(0.15, 0.7, ao); ROUGHNESS = rough; SPECULAR = pared ? 0.55 : 0.25; AO = ao; AO_LIGHT_AFFECT = 0.45;
	if (outdoors > 0.0) ALBEDO = col * mix(vec3(1.0), clamp(COLOR.rgb / max(ao, 0.02), 0.4, 1.8), 0.75);
	IN_THE_YARD(ao / open_to(n), 1.0)
}
