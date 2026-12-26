shader_type spatial;
// Tempered hardboard: wood ground up and pressed to a hard skin that shines a little.
#include "res://shaders/table/clip.gdshaderinc"
uniform sampler2D hard_c : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D hard_n : repeat_disable, filter_linear_mipmap_anisotropic;      // slopes; blue: how dull
uniform sampler2D light_lean : repeat_disable, filter_linear;
uniform sampler2D light_hung : repeat_disable, filter_linear;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; lp = VERTEX; ln = NORMAL; }
void fragment() {
	vec3 smooth_n = normalize(ln); float face = smoothstep(0.55, 0.85, smooth_n.y); vec3 c = texture(hard_c, UV).rgb; vec3 t = texture(hard_n, UV).rgb; vec3 li = mix(lit_by(COLOR) * 1.5, traced(light_lean, light_hung, lp.xz / BOARD + 0.5), face);
	c = mix(vec3(0.30, 0.185, 0.105) * (0.75 + 0.5 * t.b), c, smoothstep(0.10, 0.60, abs(smooth_n.y)));      // sawn sides are raw
	vec3 n = normalize(smooth_n + vec3(tilt(t.rg).x, 0.0, tilt(t.rg).y) * 0.45 * face); NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz); float ao = clamp(lum(li), 0.0, 1.0); float rough = mix(0.8, clamp(0.22 + 0.55 * t.b, 0.2, 0.9), face);
	vec3 r = world(reflect(-VIEW, NORMAL), INV_VIEW_MATRIX); float fr = 0.04 + 0.96 * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0);
	ALBEDO = c * li * mix(1.0, relief(n, smooth_n), 0.6 * face) * near_lamp(); ROUGHNESS = rough; SPECULAR = 0.5; EMISSION = room(r, 0.10 + rough * 0.45) * fr * 0.7 * (1.0 - rough * 0.6) * ao; AO = 1.0; AO_LIGHT_AFFECT = 0.0; v_sss = 0.0;
	IN_THE_YARD(1.0, 0.0)
	RADIANCE.rgb *= ao; if (outdoors <= 0.0) RADIANCE = vec4(0.0);
}
