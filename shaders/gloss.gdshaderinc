// How wet, polished and juicy things catch the light. Shared by the potato, its peel and everything on the counter.
#include "res://shaders/outdoors.gdshaderinc"
varying float v_sss;                       // how far light bleeds under the surface

// A window and a lamp to mirror in wet and polished things; the sky alone is too even to make anything look wet.
vec3 studio(vec3 r) {
	if (outdoors > 0.0) return vec3(0.0);     // the real thing is there: see outdoors.gdshaderinc
	vec2 w = vec2(dot(r, normalize(vec3(0.80, -0.10, -0.42))), dot(r, normalize(vec3(-0.36, 0.52, -0.62)))); float f = step(0.0, dot(r, vec3(0.34, 0.80, 0.46)));
	vec2 e = smoothstep(vec2(0.42, 0.36), vec2(0.10, 0.08), abs(w));
	float lamp = smoothstep(0.90, 0.97, dot(r, normalize(vec3(-0.62, 0.55, 0.56))));
	return vec3(1.0, 0.95, 0.86) * e.x * e.y * f + vec3(1.0, 0.90, 0.74) * lamp * 0.45;
}
void light() {
	float sun = LIGHT_IS_DIRECTIONAL ? ATTENUATION * v_sun : ATTENUATION;
	float nl = dot(NORMAL, LIGHT); vec3 h = normalize(VIEW + LIGHT); float nv = max(dot(NORMAL, VIEW), 1e-3); float nh = max(dot(NORMAL, h), 0.0); float vh = max(dot(VIEW, h), 0.0);
	vec3 wrap = clamp((vec3(nl) + v_sss * vec3(0.62, 0.42, 0.24)) / (1.0 + v_sss * vec3(0.62, 0.42, 0.24)), 0.0, 1.0);   // red light travels furthest through flesh
	DIFFUSE_LIGHT += wrap * sun * LIGHT_COLOR / PI;
	float a = max(ROUGHNESS * ROUGHNESS, 0.012); float a2 = a * a; float dn = nh * nh * (a2 - 1.0) + 1.0; float k = a * 0.5; float nlc = max(nl, 0.0);
	vec3 f0 = mix(vec3(0.04), ALBEDO, METALLIC); vec3 fr = f0 + (1.0 - f0) * pow(1.0 - vh, 5.0);
	SPECULAR_LIGHT += fr * min(a2 / (PI * dn * dn), 60.0) * 0.25 / ((nlc * (1.0 - k) + k) * (nv * (1.0 - k) + k)) * nlc * sun * LIGHT_COLOR * SPECULAR_AMOUNT;
}
