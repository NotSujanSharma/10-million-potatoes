shader_type spatial;
// A length of peel. The script moves a chain of nodes; this wraps skin on one side and flesh on the other round them,
// thick in the middle and running out to nothing at the edges, because that is the shape a flat blade takes off a round potato.
#include "res://shaders/spud.gdshaderinc"
#include "res://shaders/spud_skin.gdshaderinc"
uniform int count = 2;
uniform float tip = 0.0;                   // 1 = cut free, so the blade end tapers too
uniform vec4 np[64];                       // position, left edge -1..1
uniform vec4 nx[64];                       // direction across the strip, right edge -1..1
uniform vec4 nd[64];                       // where on the potato it came from, half width in potato units
uniform vec4 na[64];                       // direction across the strip on the potato, thickness
uniform float size = 0.74;
uniform float dry = 0.0;
varying vec3 v_from;
varying float v_side;
varying float v_edge;
varying vec3 v_across;
void vertex() {
	float k = clamp(VERTEX.y, 0.0, 1.0) * float(count - 1); int i = min(int(k), count - 2); float f = k - float(i);
	int a = max(i - 1, 0), z = min(i + 2, count - 1); vec3 p0 = np[a].xyz, p1 = np[i].xyz, p2 = np[i + 1].xyz, p3 = np[z].xyz;
	vec3 m1 = i > 0 ? (p2 - p0) * 0.5 : p2 - p1; vec3 m2 = i + 2 < count ? (p3 - p1) * 0.5 : p2 - p1; float f2 = f * f, f3 = f2 * f;
	vec3 p = p1 * (2.0 * f3 - 3.0 * f2 + 1.0) + m1 * (f3 - 2.0 * f2 + f) + p2 * (3.0 * f2 - 2.0 * f3) + m2 * (f3 - f2);
	vec3 t = p1 * (6.0 * f2 - 6.0 * f) + m1 * (3.0 * f2 - 4.0 * f + 1.0) + p2 * (6.0 * f - 6.0 * f2) + m2 * (3.0 * f2 - 2.0 * f) + vec3(1e-6);
	t = normalize(t); vec3 x = mix(nx[i].xyz, nx[i + 1].xyz, f); x = normalize(x - t * dot(x, t)); vec3 up = cross(x, t);
	vec4 from = mix(nd[i], nd[i + 1], f); vec4 ax = mix(na[i], na[i + 1], f);
	float end = smoothstep(0.0, 1.5, k + 0.25) * mix(1.0, smoothstep(0.0, 1.3, float(count - 1) - k + 0.12), tip);
	float ragged = 0.016 * sin(from.x * 31.0 + from.y * 17.0) + 0.012 * sin(from.z * 67.0 + from.x * 43.0);
	float lo = mix(np[i].w, np[i + 1].w, f) + ragged, hi = mix(nx[i].w, nx[i + 1].w, f) - ragged * 0.7; float mid = (lo + hi) * 0.5;
	float u = mix(mid, mix(lo, hi, VERTEX.x), end); float e = VERTEX.x * 2.0 - 1.0; float wide = from.w * size;
	float lens = (1.0 - e * e) * end; float thick = ax.w * size;
	v_side = VERTEX.z; v_edge = lens; v_across = normalize(ax.xyz) * u + vec3(0.35, 0.2, 0.5); v_from = from.xyz + normalize(ax.xyz) * u * from.w;
	VERTEX = p + x * u * wide + up * (lens * thick * (VERTEX.z - 0.25) - u * u * wide * (0.20 + 0.16 * dry));
	vec3 n = normalize(up + x * (u * 2.0 * (0.20 + 0.16 * dry) + e * thick / wide * VERTEX.z));
	NORMAL = VERTEX.z > 0.5 ? n : -n;
}
void fragment() {
	vec3 d = normalize(v_from); vec3 ds = to_skin(d); vec4 c = texture(skin_c, ds); float rough; vec3 s = skin_color(c, rough); float side = smoothstep(0.35, 0.65, v_side);
	float grain = texture(skin_c, normalize(v_across * vec3(9.0, 7.0, 8.0) + d * 0.35)).g;   // blade lines run the length of the strip
	vec3 f = pulp() * vec3(0.92, 0.84, 0.70) * (0.84 + 0.10 * c.a + 0.14 * grain); f = mix(mix(f, skin, 0.50), f, smoothstep(0.0, 0.50, v_edge)); vec3 emit = vec3(0.0); float metal = 0.0;
	if (mode == 1) { s = 0.55 + 0.45 * cos(TAU * (h3(floor(d * 9.0)) + TIME * 0.35 + vec3(0.0, 0.33, 0.67))); emit = s * 0.15 * side; rough = 0.2; }
	if (mode == 2) { emit = mix(flesh, skin, side) * 0.25; rough = 0.1; }
	if (mode == 3) { s = nebula(ds, TIME); emit = (s * 0.4 + vec3(0.92, 0.95, 1.0) * stars(d * radius(d), TIME)) * side; }
	if (mode == 4) { metal = 0.8 * side; rough = 0.28; emit = skin * 0.14 * side; }
	if (mode == 5) { emit = vec3(1.0, 0.25, 0.03) * c.g * 0.35 * side; }
	vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, NORMAL), 0.0)).xyz; float wet = (1.0 - side) * (1.0 - 0.75 * dry);
	ALBEDO = mix(f, s, side) * (1.0 - 0.10 * dry); ROUGHNESS = mix(mix(0.24, 0.5, dry), rough, side); METALLIC = metal; SPECULAR = mix(0.6, 0.3, side);
	EMISSION = emit + studio(r) * (0.11 * wet + 0.05 * waxy * side) + flesh * mix(vec3(1.0, 0.84, 0.62), skin, 0.22 + 0.5 * side) * (0.17 * (1.0 - side) + 0.08 * (1.0 - v_edge));   // peel is thin enough for light to come through
	v_sss = 1.0;
	if (outdoors > 0.0) { ALBEDO *= mix(0.72, 1.0, side); ROUGHNESS = max(ROUGHNESS, 0.46); SPECULAR *= mix(0.5, 1.0, side); }      // so thin that half the light goes through; damp, but no mirror for the whole sky
	IN_THE_YARD(0.85, 0.30)
}
