shader_type spatial;
render_mode cull_back;
// Linen: every yarn has its own thickness, the stripes are woven in rather than printed, and the hem is stitched down. UV is in units along and across the cloth.
#include "res://shaders/table/table.gdshaderinc"
uniform sampler2D weave : repeat_enable, filter_linear_mipmap_anisotropic;
const float YARN = 0.0125;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 q = UV / (YARN * 48.0); vec4 t = texture(weave, q); vec4 far = texture(weave, q * 0.37 + 0.2); vec2 m = min(UV, vec2(1.46, 2.84) - UV); float hem = min(m.x, m.y); float ao; vec3 tint = bounce(lit_by(COLOR), ao);
	float x = abs(UV.x - 0.73); x = (floor(x / YARN) + 0.5) * YARN; float st = step(abs(x - 0.52), 0.026) + step(abs(x - 0.435), 0.026) + step(abs(x - 0.478), 0.007);
	vec3 c = vec3(0.74, 0.69, 0.585) * (0.80 + 0.30 * t.b) * (0.92 + 0.14 * far.b); c = mix(c, vec3(0.42, 0.038, 0.026) * (0.62 + 0.75 * t.b), clamp(st, 0.0, 1.0) * mix(0.72, 1.0, t.b)); c *= mix(0.62, 1.0, t.a);
	float fold = smoothstep(0.036, 0.030, hem); float seam = smoothstep(0.004, 0.0015, abs(hem - 0.032)); float run = step(0.35, fract((m.x < m.y ? UV.y : UV.x) / 0.030)); float stitch = smoothstep(0.0035, 0.0018, abs(hem - 0.026)) * run; c *= 1.0 - 0.30 * seam; c = mix(c, vec3(0.93, 0.91, 0.86), stitch * 0.8);
	NORMAL = bump(NORMAL, VERTEX, q, tilt(t.rg) * 0.55 + (far.rg - 0.5) * 0.25); float fuzz = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	ALBEDO = c * tint * (1.0 + 0.03 * fold); ROUGHNESS = 0.96; SPECULAR = 0.12; EMISSION = c * fuzz * 0.10 * ao * dim; AO = ao; AO_LIGHT_AFFECT = 0.45; v_sss = 0.30;
	if (outdoors > 0.0) ALBEDO *= vec3(0.86, 0.81, 0.75);      // washed linen, not paper
	IN_THE_YARD(ao / open_to(world(NORMAL, INV_VIEW_MATRIX)), 0.0)
}
