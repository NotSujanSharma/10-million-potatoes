shader_type spatial;
// Salt: white, matt from afar, grains of their own tilt up close, and here and there one faces the light. In brown, the soil that fell off the crate.
#include "res://shaders/table/table.gdshaderinc"
uniform vec3 tone : source_color = vec3(0.965, 0.96, 0.95);
uniform float glint = 1.0;
vec3 rnd(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float px = length(fwidth(wp)); vec3 g = rnd(floor(wp * 210.0) + 40.0); float near = smoothstep(0.006, 0.002, px);   // grains melt together with distance instead of flickering
	float ao; vec3 tint = bounce(lit_by(COLOR), ao); NORMAL = normalize(NORMAL + (g - 0.5) * 0.75 * near);
	ALBEDO = tone * (1.0 + (g.x - 0.6) * 0.16 * near) * tint; ROUGHNESS = mix(0.8, 0.45, glint); SPECULAR = 0.5 * glint; EMISSION = vec3(1.0, 0.97, 0.90) * step(0.965, g.z) * 0.35 * near * glint * ao * dim; AO = ao; AO_LIGHT_AFFECT = 0.35; v_sss = 0.7 * glint;
	IN_THE_YARD(ao / open_to(world(NORMAL, INV_VIEW_MATRIX)), 1.0)
}
