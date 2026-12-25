shader_type spatial;
#include "res://shaders/outdoors.gdshaderinc"
// The peeler: brushed steel frame, honed swivel blade, lacquered handle. Occlusion comes baked in UV.y (tools/lib.py).
uniform int part = 0;                      // 0 frame, 1 blade, 2 handle
uniform float widen = 0.0;                 // upgrades make a wider blade, not a fatter one: only the middle grows
uniform float juice = 0.0;                 // starch film left by recent cuts
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
varying vec3 lp;
varying vec3 ln;
void vertex() { lp = VERTEX; ln = NORMAL; if (part < 2) VERTEX.x += sign(VERTEX.x) * widen * smoothstep(0.02, 0.26, abs(VERTEX.x)); }
vec3 room(vec3 r, float blur) {
	vec2 w = vec2(dot(r, normalize(vec3(0.80, -0.10, -0.42))), dot(r, normalize(vec3(-0.36, 0.52, -0.62)))); float f = step(0.0, dot(r, vec3(0.34, 0.80, 0.46)));
	vec2 e = smoothstep(vec2(0.32, 0.27) + blur, vec2(0.22, 0.18) - blur, abs(w)); vec2 bar = mix(vec2(1.0), smoothstep(0.008, 0.024, abs(w)), 1.0 - min(blur * 6.0, 1.0));
	float lamp = smoothstep(0.90 - blur, 0.98, dot(r, normalize(vec3(-0.62, 0.55, 0.56)))); float line = smoothstep(0.10 + blur, 0.0, abs(r.y + 0.06));
	return vec3(1.0, 0.95, 0.86) * e.x * e.y * bar.x * bar.y * f * 1.5 + vec3(1.0, 0.88, 0.70) * lamp * 0.8 + vec3(0.55, 0.60, 0.60) * smoothstep(-0.1, 0.9, r.y) * 0.22 - vec3(0.10) * line;
}
void fragment() {
	float ao = clamp(1.0 - UV.y, 0.0, 1.0); vec3 a = abs(ln); vec2 q = a.y > a.x && a.y > a.z ? lp.xz : (a.x > a.z ? lp.zy : lp.xy);
	vec3 smear = texture(noise_tex, q * 1.7).rgb; vec3 c; float rough; float metal = 1.0; float coat; float blur;
	if (part == 2) {
		c = COLOR.rgb * (0.94 + 0.08 * smear.r); rough = 0.24 + 0.16 * smear.g; metal = 0.0; coat = 0.10; blur = 0.03 + 0.05 * smear.g;
		float wear = smoothstep(0.62, 0.74, texture(noise_tex, vec2(q.x * 0.9, q.y * 5.0)).b) * 0.10; c = mix(c, c * 1.5 + 0.02, wear);
	} else {
		float grain = part == 1 ? texture(noise_tex, vec2(lp.x * 7.0, lp.z * 0.35)).b : texture(noise_tex, vec2(q.x * 0.9, q.y * 6.0)).b;
		c = vec3(0.70, 0.72, 0.73) * (0.86 + 0.22 * grain); rough = 0.26 + 0.14 * grain; coat = 0.62; blur = 0.05 + 0.05 * grain;
		if (part == 1) { float hone = smoothstep(0.066, 0.074, abs(lp.z)); c = mix(c, vec3(0.93, 0.95, 0.97), hone); rough = mix(rough - 0.06, 0.14, hone); blur *= 1.0 - 0.6 * hone; }
		float film = juice * smoothstep(0.30, 0.90, smear.r) * smoothstep(0.24, 0.02, lp.y); c = mix(c, vec3(0.93, 0.90, 0.78), film * 0.38); rough = mix(rough, 0.32, film); metal = 1.0 - 0.5 * film;
		NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(MODEL_NORMAL_MATRIX * vec3(0.0, 0.0, (grain - 0.5) * 0.05), 0.0)).xyz);
	}
	float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0); vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, NORMAL), 0.0)).xyz;
	ALBEDO = c * mix(0.42, 1.0, ao); ROUGHNESS = rough; METALLIC = metal; SPECULAR = 0.55 * ao;
	EMISSION = max(room(r, blur), vec3(0.0)) * (coat + (1.0 - coat) * fr) * mix(vec3(1.0), c, metal) * ao * ao;
	IN_THE_YARD(ao, 0.0)
	if (outdoors > 0.0) { float leaf = max(v_sun, 0.06); AO = leaf; AO_LIGHT_AFFECT = 1.0; IRRADIANCE.rgb *= ao / leaf; }
}
