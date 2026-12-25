// What the skin looks like. Used on the potato and on the outside of the peel, so a freckle keeps its place when it comes off.
#include "res://shaders/gloss.gdshaderinc"
uniform samplerCube skin_n : filter_linear_mipmap, repeat_disable;
uniform samplerCube skin_c : filter_linear_mipmap, repeat_disable;
uniform vec3 skin : source_color = vec3(0.6, 0.42, 0.22);
uniform vec3 flesh : source_color = vec3(0.96, 0.87, 0.58);
uniform float net = 1.0;                   // russet netting: 1 rough and corky, 0 smooth
uniform float spots = 0.4;                 // how strongly the lenticels show
uniform float waxy = 0.0;                  // shine of the bare skin
uniform int mode = 0;                      // 1 disco, 2 crystal, 3 cosmic, 4 gold, 5 hot
uniform float heat = 0.0;

// Flesh under a white sky needs more colour of its own than by a warm lamp, or it turns to chalk.
vec3 pulp() { return outdoors > 0.0 ? pow(flesh, vec3(1.0, 1.25, 1.55)) * 0.90 : flesh; }
float h3(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
// Cosmic: slow clouds, and stars that twinkle each in its own time. ds: skin direction, p: point on the potato
vec3 nebula(vec3 ds, float t) {
	float q = t * 0.05; return mix(skin, vec3(0.45, 0.12, 0.6), 0.75 * smoothstep(0.42, 0.95, texture(skin_c, vec3(ds.x, ds.y * cos(q) - ds.z * sin(q), ds.y * sin(q) + ds.z * cos(q))).a));
}
float stars(vec3 p, float t) {
	float sum = 0.0;
	for (int l = 0; l < 2; l++) {   // a few bright ones over a dust of small ones
		vec3 g = p * (l == 0 ? 9.0 : 21.0) + float(l) * 3.7; vec3 i = floor(g); float k = h3(i + 0.5); vec3 c = 0.34 + 0.32 * vec3(h3(i + 17.3), h3(i + 31.7), h3(i + 47.1));
		float r = max(0.0, 1.0 - distance(fract(g), c) / 0.34); sum += step(0.62, k) * (pow(r, 6.0) * 2.2 + 0.25 * r * r) * (0.6 + 0.4 * sin(t * (2.0 + 3.0 * k) + k * 211.0)) * (l == 0 ? 1.0 : 0.7);
	}
	return sum;
}
// slope of the skin relief in potato space
vec3 skin_slope(vec3 ds) {
	vec4 s = texture(skin_n, ds) - 0.5; vec3 t = normalize(cross(vec3(1.0, 0.0, 0.0), ds) + vec3(0.0, 1e-5, 0.0)); vec3 b = cross(ds, t);
	vec2 q = s.xy * 2.0 + s.zw * 2.5 * (0.12 + 0.88 * net);
	return from_skin(t * q.x + b * q.y);
}
vec3 skin_color(vec4 c, out float rough) {
	float pit = clamp(-height(c.r) / 0.034, 0.0, 1.0);
	float grey = dot(skin, vec3(0.3, 0.55, 0.15));
	vec3 plate = mix(skin, grey * vec3(1.22, 1.02, 0.80), 0.34) * 1.30; vec3 crack = skin * vec3(0.50, 0.44, 0.40);
	vec3 rough_skin = mix(crack, plate, smoothstep(0.05, 0.80, c.g));
	vec3 thin_skin = skin * (0.93 + 0.14 * c.g);
	vec3 s = mix(thin_skin, rough_skin, net) * mix(0.70, 1.14, c.a);
	s = mix(s, mix(skin, vec3(grey), 0.35) * mix(1.55, 0.52, net), c.b * spots);
	s = mix(s, skin * mix(vec3(0.42, 0.34, 0.30), vec3(0.30, 0.25, 0.22), net), pow(pit, 1.2) * 0.85);
	if (outdoors > 0.0) s *= 1.2;            // the colours were chosen by lamplight
	rough = mix(mix(0.62, 0.34, waxy), 0.92, max(net, pit)) - 0.10 * c.g * net;
	return s;
}
