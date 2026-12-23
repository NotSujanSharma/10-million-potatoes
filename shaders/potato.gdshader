shader_type spatial;
// Skin/flesh blend driven by an equirectangular peel mask painted in object space.
uniform sampler2D mask : repeat_enable, filter_linear;
uniform vec3 skin : source_color = vec3(0.6, 0.42, 0.22);
uniform vec3 flesh : source_color = vec3(0.96, 0.87, 0.58);
uniform int mode = 0; // 1 disco, 2 crystal, 3 cosmic, 4 gold, 5 hot
uniform float heat = 0.0;
varying vec3 op;
float h3(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float ns(vec3 x) {
	vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y),
		mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z);
}
void vertex() { op = VERTEX; }
void fragment() {
	vec3 d = normalize(op);
	vec2 uv = vec2(atan(d.z, d.x) / TAU + 0.5, acos(clamp(d.y, -1.0, 1.0)) / PI);
	float n = ns(op * 9.0), fine = ns(op * 34.0), big = ns(op * 2.6);
	float m = textureLod(mask, uv, 0.0).r;
	float e = smoothstep(0.42, 0.56, m + (n - 0.5) * 0.16 * (1.0 - m));
	// skin
	vec3 s = skin * (0.78 + 0.32 * big + 0.22 * (fine - 0.5));
	s = mix(s, skin * 0.42, smoothstep(0.74, 0.86, fine) * 0.55);
	float eye = smoothstep(0.80, 0.93, ns(op * 3.3 + 7.0));
	s = mix(s, skin * 0.3, eye * 0.75);
	// flesh, with faint facets left by the blade
	vec3 f = flesh * (0.95 + 0.07 * n) * (0.97 + 0.03 * sin(uv.y * 90.0 + big * 6.0));
	float rough = mix(0.86, 0.36, e), metal = 0.0; vec3 emit = vec3(0.0);
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.5);
	if (mode == 1) { vec2 g = floor(uv * vec2(26.0, 13.0)); float k = h3(vec3(g, 1.0)); s = 0.55 + 0.45 * cos(TAU * (k + TIME * 0.35 + vec3(0.0, 0.33, 0.67))); metal = 0.55 * (1.0 - e); rough = mix(0.18, rough, e); emit = s * 0.35 * step(0.6, fract(k * 7.0 + TIME * 0.8)) * (1.0 - e); }
	if (mode == 2) { s = mix(skin, vec3(1.0), fres); emit = mix(skin, flesh, e) * (0.12 + fres * 0.8); rough = 0.08; }
	if (mode == 3) { float st = smoothstep(0.93, 0.97, h3(floor(op * 26.0))); s = mix(skin, vec3(0.45, 0.12, 0.6), ns(op * 2.0 + TIME * 0.15)); emit = (s * 0.5 + st * (0.6 + 0.4 * sin(TIME * 4.0 + op.x * 30.0))) * (1.0 - e) + flesh * 0.15 * e; }
	if (mode == 4) { metal = mix(0.85, 0.25, e); rough = mix(0.25, 0.3, e); emit = skin * (0.12 + 0.5 * fres) * (1.0 - e) + flesh * 0.12 * e; }
	if (mode == 5) { emit = vec3(1.0, 0.25, 0.03) * smoothstep(0.45, 0.75, big + heat * 0.4) * (0.35 + heat * 1.8) * (0.7 + 0.3 * sin(TIME * (5.0 + heat * 22.0))); }
	float rim = smoothstep(0.02, 0.35, e) * (1.0 - smoothstep(0.5, 0.98, e));
	ALBEDO = mix(s, f, e) * (1.0 - rim * 0.35);
	EMISSION = emit; ROUGHNESS = rough; METALLIC = metal; SPECULAR = mix(0.25, 0.6, e);
}
