shader_type spatial;
// Terrazzo, ground flat and polished: stone chips, the light the things standing on it leave, and their reflection.
#include "res://shaders/table/table.gdshaderinc"
uniform sampler2D stone : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D light_tex : repeat_disable, filter_linear;
uniform sampler2D bare_tex : repeat_disable, filter_linear;      // the same without the clipboard
uniform sampler2D mirror : repeat_disable, filter_linear_mipmap;   // the counter's things seen from below, taken once per location (table.gd)
uniform mat4 mirror_of;                     // where that camera saw a spot on the counter
uniform float mirrored = 0.0;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float slab = floor((wp.x + 10.0) / 5.0); vec2 q = mod(slab, 2.0) < 0.5 ? wp.xz : vec2(-wp.z, wp.x) + 1.7; vec4 s = texture(stone, q / 5.0);
	vec2 spot = vec2((wp.x + 5.2) / 13.4, (wp.z - 1.9) / 4.6); vec3 li = mix(texture(light_tex, spot).rgb, texture(bare_tex, spot).rgb, lifted); li *= li; float ao; vec3 c = s.rgb * bounce(li, ao);
	vec3 wear = texture(noise_tex, wp.xz * 0.21).rgb; float rough = clamp(s.a + 0.12 * (wear.g - 0.5) + 0.02, 0.05, 1.0);
	float fr = 0.05 + 0.95 * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0); vec2 wave = (texture(noise_tex, wp.xz * 0.9).rg - 0.5) * 0.004;
	vec4 e = mirror_of * vec4(wp, 1.0); vec2 at = e.xy / max(e.w, 0.01) * vec2(0.5, -0.5) + 0.5; vec4 m = textureLod(mirror, at + wave, 0.3 + rough * 4.0) * mirrored * step(max(abs(at.x - 0.5), abs(at.y - 0.5)), 0.499); float shine = clamp(fr * 5.0, 0.0, 0.6) * (1.15 - rough);
	ALBEDO = c * (1.0 - shine * m.a); EMISSION = m.rgb * m.rgb * shine * dim * 1.1; ROUGHNESS = rough; SPECULAR = 0.42 * mix(1.0, 0.55, mirrored); AO = ao; AO_LIGHT_AFFECT = 0.45; v_sss = 0.0;
	IN_THE_YARD(ao, 1.0)
	// Out here the stone has the patio for a neighbour: it was chosen for a dim kitchen and would outshine it.
	if (outdoors > 0.0) { ALBEDO *= vec3(0.74, 0.665, 0.60); EMISSION = pow(m.rgb, vec3(2.2)) * 1.5 * shine; RADIANCE.rgb *= 1.0 - m.a; }
}
