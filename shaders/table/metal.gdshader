shader_type spatial;
// Steel, brass, nails. UV2.x = 1 marks the holes in the salt shaker's cap.
#include "res://shaders/table/table.gdshaderinc"
uniform vec3 tone : source_color = vec3(0.76, 0.77, 0.77);
uniform float worn = 0.3;                  // 0 chrome, 1 dull and stained
uniform bool drawn = false;                // brushed along x
uniform float sheet = 0.0;                 // large flat sheets: smeared reflections, streaks, fingermarks
uniform bool knurl = false;                // the grip round the lid
varying float hole;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; hole = UV2.x; }
void fragment() {
	vec3 a = texture(noise_tex, drawn ? vec2(wp.x * 0.35, wp.y * 6.0 + wp.z * 6.0) : wp.xz * 3.0 + wp.y).rgb; float ao; vec3 tint = bounce(lit_by(COLOR), ao); float rough = clamp(0.10 + 0.45 * worn + 0.16 * (a.g - 0.4), 0.05, 1.0);
	NORMAL = bump(NORMAL, VERTEX, wp.xz * 3.0, (a.rg - 0.5) * (0.03 + 0.12 * worn)); if (knurl) { float ring = smoothstep(0.826, 0.832, wp.y) * smoothstep(0.872, 0.866, wp.y); NORMAL = normalize(NORMAL + normalize(cross(NORMAL, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz)) * sin(UV.x * TAU * 56.0) * 0.45 * ring); }
	vec3 r = world(reflect(-VIEW, NORMAL), INV_VIEW_MATRIX); vec3 c = tone * mix(1.0, 0.72 + 0.42 * a.b, worn);
	float smear = 1.0; if (sheet > 0.0) {
		vec3 n = world(NORMAL, INV_VIEW_MATRIX); float up = abs(n.y); vec2 q = up > 0.6 ? wp.xz : (abs(n.x) > abs(n.z) ? wp.zy : wp.xy); vec3 far = texture(noise_tex, vec2(q.x * 0.10, q.y * 0.5) + 0.3).rgb; float hair = texture(noise_tex, vec2(q.x * 0.22, q.y * 11.0)).b; float hair2 = texture(noise_tex, vec2(q.x * 0.5 + 0.4, q.y * 23.0)).g;
		float hand = smoothstep(0.55, 0.80, texture(noise_tex, q * 0.62 + 0.15).g) * smoothstep(0.35, 0.65, texture(noise_tex, q * 4.0).r);
		float low = up > 0.6 ? 1.0 : mix(0.52, 1.16, smoothstep(0.55, 1.42, wp.y)) + 0.30 * exp(-pow((wp.y - 0.98) / 0.10, 2.0)) * (0.6 + 0.8 * far.g);      // counter below, room above, and the bright edge of the window between
		smear = low * (0.70 + 0.34 * hair + 0.26 * hair2) * (0.80 + 0.40 * far.r); smear = mix(1.0, smear, sheet); rough = clamp(rough + 0.10 * (hair - 0.4) + 0.16 * hand, 0.10, 0.6); c *= 1.0 - 0.13 * hand;
	}
	float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0); float ok = 1.0 - step(0.5, hole);
	ALBEDO = mix(vec3(0.015), c * tint, ok); METALLIC = 1.0 * ok; ROUGHNESS = rough; SPECULAR = 0.5 * ok; vec3 e = room(r, 0.03 + rough * 0.25 + 0.10 * sheet) * 2.2 * smear; if (knurl) e = mix(e, e * smoothstep(-0.55, 0.62, r.y) * 1.25, 0.8); RADIANCE = vec4(e * smoothstep(0.0, 0.6, ao), 1.0); IRRADIANCE = vec4(0.0); EMISSION = room(r, 0.03 + rough * 0.25) * fr * 0.3 * ok; AO = ao; AO_LIGHT_AFFECT = 0.5; v_sss = 0.0;
	IN_THE_YARD(ao / open_to(world(NORMAL, INV_VIEW_MATRIX)), 0.0)
	if (outdoors > 0.0) { RADIANCE.rgb *= mix(1.0, smear, 0.5) * vec3(1.36, 1.17, 0.98); IRRADIANCE = vec4(0.0); }
}
