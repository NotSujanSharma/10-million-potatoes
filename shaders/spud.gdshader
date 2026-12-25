shader_type spatial;
// The potato in the player's hands: real relief, a real step where the skin has gone, wet flesh that dulls as it dries.
#include "res://shaders/spud.gdshaderinc"
#include "res://shaders/spud_skin.gdshaderinc"
uniform sampler2D cuts : repeat_disable, filter_linear;
uniform float now = 0.0;
uniform float bare = 0.0;                  // 1 = the last scraps of skin have come away
uniform float gleam = -1.0;                // a glint that runs over the finished potato, 0..1
varying vec3 v_dir;
varying vec3 v_slope;
varying float v_r;
void vertex() {
	vec3 d = normalize(tan(VERTEX * (PI / 4.0)));          // the mesh is a cube; this spreads its corners evenly over a ball
	float r = radius(d); vec4 c = textureLod(skin_c, to_skin(d), 0.0); float h = height(c.r); float cut = textureLod(cuts, oct(d), 0.0).r;
	h = cut > SKIN - min(h, 0.0) - bare * 0.2 ? -cut : h;
	v_dir = d; v_r = r; v_slope = radius_slope(d);
	VERTEX = d * (r + h); NORMAL = normalize(d - v_slope);
}
void fragment() {
	vec3 d = normalize(v_dir); vec3 ds = to_skin(d); vec4 c = texture(skin_c, ds); float h = height(c.r); float pit = max(-h, 0.0);
	// how far the blade went past the skin here; eyes sit deeper than one cut, so they stay behind as they do on a real potato
	const float STEP = 0.0095; vec3 t = normalize(cross(d, abs(d.x) < 0.8 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0))); vec3 b = cross(d, t);
	vec2 m = texture(cuts, oct(d)).rg; float mt = texture(cuts, oct(normalize(d + t * STEP))).r; float mb = texture(cuts, oct(normalize(d + b * STEP))).r;
	float past = m.r - SKIN - pit - (c.g - 0.4) * 0.0035 - c.b * 0.001 + bare * 0.2;
	float aa = clamp(fwidth(past), 0.0006, 0.006); float e = smoothstep(-aa * 0.6, aa * 0.6, past);
	vec3 g_skin = skin_slope(ds); vec3 g_flesh = -(t * (mt - m.r) + b * (mb - m.r)) / STEP + g_skin * 0.05;
	vec3 n = normalize(d - v_slope - mix(g_skin, g_flesh, e) / v_r);
	NORMAL = normalize((VIEW_MATRIX * vec4(MODEL_NORMAL_MATRIX * n, 0.0)).xyz);
	float rough; vec3 s = skin_color(c, rough);
	float wet = e * mix(0.30, 1.0, exp(-max(now - m.g, 0.0) * 0.55));
	// flesh: creamy, a little darker and tinted by the skin where the cut is shallow
	float thin = exp(-max(past, 0.0) / 0.0085) * (1.0 - bare);
	vec3 f = pulp() * vec3(0.84, 0.81, 0.72) * (0.955 + 0.07 * c.a) * (0.985 + 0.03 * c.g); f = mix(f, f * mix(vec3(1.0), skin / max(max(skin.r, skin.g), skin.b), 0.42) * 0.97, thin);
	f *= 1.0 - 0.30 * exp(-max(past, 0.0) / 0.0016) * (1.0 - bare);
	float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.5); float metal = 0.0; vec3 emit = vec3(0.0); float bs = 1.0 - e;
	if (mode == 1) { vec2 uv = vec2(atan(d.z, d.x) / TAU + 0.5, acos(clamp(d.y, -1.0, 1.0)) / PI); float k = h3(vec3(floor(uv * vec2(26.0, 13.0)), 1.0)); s = 0.55 + 0.45 * cos(TAU * (k + TIME * 0.35 + vec3(0.0, 0.33, 0.67))); metal = 0.55 * bs; rough = 0.18; emit = s * 0.35 * step(0.6, fract(k * 7.0 + TIME * 0.8)) * bs; }
	if (mode == 2) { s = mix(skin, vec3(1.0), fr); emit = mix(skin, flesh, e) * (0.12 + fr * 0.8); rough = 0.08; }
	if (mode == 3) { s = nebula(ds, TIME); emit = (s * 0.5 + vec3(0.92, 0.95, 1.0) * stars(d * v_r, TIME)) * bs + flesh * 0.15 * e; rough = 0.6; }
	if (mode == 4) { metal = mix(0.85, 0.25, e); rough = 0.25 + 0.15 * pit / 0.05; s = skin * mix(0.75, 1.1, c.a); emit = skin * (0.12 + 0.5 * fr) * bs + flesh * 0.12 * e; }
	if (mode == 5) { emit = vec3(1.0, 0.25, 0.03) * smoothstep(0.45, 0.75, 0.25 + 0.5 * c.g + heat * 0.4) * (0.35 + heat * 1.8) * (0.7 + 0.3 * sin(TIME * (5.0 + heat * 22.0))); }
	vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, NORMAL), 0.0)).xyz; float shine = mix(0.05 + 0.10 * waxy * (1.0 - net), 0.24, wet) * mix(1.0, 0.25, bs * (1.0 - waxy));
	emit += studio(r) * (shine + 0.5 * fr * max(wet, waxy * 0.5 * bs));
	emit += vec3(1.0, 0.97, 0.88) * 0.9 * exp(-pow((dot(NORMAL, normalize(vec3(1.0, 0.6, 0.0))) * 0.5 + 0.5 - gleam * 1.6 + 0.3) / 0.07, 2.0)) * step(0.0, gleam);
	ALBEDO = mix(s, f, e) * mix(1.0, 0.72, smoothstep(0.0, 0.03, pit) * bs);
	EMISSION = emit; METALLIC = metal; ROUGHNESS = mix(rough, mix(0.46, 0.20, wet), e); SPECULAR = mix(mix(0.25, 0.5, waxy), 0.6, e);
	v_sss = mix(0.12, 1.0, e);
	vec3 at = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz; vec3 up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	IN_THE_YARD(1.0 - 0.75 * smoothstep(0.35, -0.9, up.y) * smoothstep(1.6, 0.75, at.y), 1.0)      // the board under it is in its shadow
}
