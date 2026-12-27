shader_type spatial;
render_mode shadows_disabled;
// Hot oil in the two tanks. Calm it is a dark amber mirror; under a basket it seethes: every cell blows up a bubble, holds it and lets it pop.
#include "res://shaders/table/table.gdshaderinc"
uniform vec2 boil = vec2(0.0);              // how hard each tank fries
uniform vec2 hit = vec2(9.0);               // seconds since something went in
uniform vec3 middle = vec3(3.815, 4.725, 2.94);   // where the tanks are, left, right and how far back, set by fryer.gd
varying vec2 at;                            // 0..1 across the tank
varying flat int tank;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; tank = UV2.x > 0.5 ? 1 : 0; at = UV; }
vec3 h3(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yxz + 33.33); return fract((q.xxy + q.yzz) * q.zyx); }
// xy: slope of the dome, z: rim, w: cover
vec4 bubbles(vec2 p, float rate, float much) {
	vec2 c = floor(p); vec3 h = h3(c); float t = TIME * rate * (0.7 + 0.6 * h.x) + h.y * 7.0; vec3 g = h3(c + floor(t) * 17.0); float life = fract(t);
	float r = (0.16 + 0.30 * g.z) * min(1.0, life * 5.0) * step(life, 0.90); vec2 d = fract(p) - 0.5 - (g.xy - 0.5) * (0.9 - 1.8 * r); float l = length(d) / max(r, 0.02);
	float on = step(h.z, much) * smoothstep(1.0, 0.90, l); return vec4(d / max(r, 0.02) * on, smoothstep(0.62, 0.95, l) * on, on);
}
void fragment() {
	float b = tank == 0 ? boil.x : boil.y; float since = tank == 0 ? hit.x : hit.y; vec2 p = wp.xz; vec2 e = min(at, 1.0 - at); float mid = smoothstep(0.0, 0.30, min(e.x * 0.78, e.y * 0.98) * 2.2);
	float here = clamp(b * (0.35 + 0.9 * mid), 0.0, 1.3);
	vec2 flow = p + vec2(0.0, TIME * 0.03) + (texture(noise_tex, p * 0.6 + TIME * 0.05).rg - 0.5) * 0.10 * b;
	vec4 b1 = bubbles(flow * 9.0, 1.9, here * 0.75), b2 = bubbles(flow * 16.0 + 3.7, 2.6, here * 0.85), b3 = bubbles(flow * 29.0 + 9.1, 3.4, here * 0.95);
	vec4 bb = b1.w > 0.0 ? b1 : (b2.w > 0.0 ? b2 : b3);
	vec2 n1 = texture(noise_tex, p * 1.1 + vec2(TIME * 0.021, -TIME * 0.017)).rg - 0.5, n2 = texture(noise_tex, p * 2.7 - vec2(TIME * 0.13, TIME * 0.09)).rg - 0.5; vec2 s = n1 * 0.05 + n2 * (0.04 + 0.55 * b);
	vec2 c = (at - 0.5) * vec2(0.78, 0.98); float ring = length(c); s += normalize(c + 1e-4) * sin(ring * 46.0 - since * 20.0) * 0.30 * exp(-since * 2.6) * smoothstep(since * 1.1 + 0.05, since * 1.1 - 0.12, ring);
	s += bb.xy * 0.95 * bb.w; vec3 n = normalize(vec3(s.x, 1.0, s.y)); NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float froth = smoothstep(0.44, 0.78, texture(noise_tex, flow * 2.3 - TIME * 0.07).g + 0.36 * here - 0.16) * here;
	// looking down into it: the ray bends, meets a wall, the floor or a heating coil, and turns amber on the way
	vec3 v = refract(-world(VIEW, INV_VIEW_MATRIX), n, 0.68); vec3 o = vec3(p.x - (tank == 0 ? middle.x : middle.y), 0.0, p.y - middle.z); vec3 t3 = vec3((sign(v.x) * 0.385 - o.x) / v.x, -0.35 / v.y, (sign(v.z) * 0.485 - o.z) / v.z); float far = min(t3.x, min(t3.y, t3.z)); vec3 q = o + v * far;
	float bed = step(t3.y, far + 1e-4); vec3 seen = vec3(0.62, 0.64, 0.62) * (0.78 - 0.30 * smoothstep(-0.16, 0.0, q.y)); float coil = smoothstep(0.034, 0.020, abs(fract((q.x + 0.33) / 0.165) - 0.5) * 0.165) * smoothstep(0.42, 0.38, abs(q.z)); seen = mix(seen, vec3(0.10, 0.07, 0.055), coil * bed);
	vec3 deep = seen * exp(-far * vec3(0.50, 2.35, 12.0)) * 0.95 + vec3(0.110, 0.032, 0.001) * (1.0 - exp(-far * 3.0));
	deep = mix(deep, vec3(0.66, 0.37, 0.065), clamp(froth * 0.70 + bb.z * 0.50 + bb.w * 0.14, 0.0, 1.0)); deep = mix(deep, vec3(0.95, 0.79, 0.46), clamp(bb.z * 0.42 * here + froth * 0.18, 0.0, 1.0));
	vec3 r = world(reflect(-VIEW, NORMAL), INV_VIEW_MATRIX); float fr = 0.05 + 0.95 * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0); float rim = smoothstep(0.0, 0.07, min(e.x * 0.78, e.y * 0.98));
	float pane = outdoors > 0.0 ? 0.0 : smoothstep(0.10, 0.085, abs(r.x + 0.10)) * smoothstep(0.012, 0.022, abs(r.x + 0.10)) * smoothstep(0.60, 0.63, r.y) * smoothstep(0.80, 0.77, r.y);      // the window over the counter, standing in the oil
	ALBEDO = deep * mix(shade * 1.5, vec3(1.0), 0.7) * (0.55 + 0.45 * rim); ROUGHNESS = 0.07; SPECULAR = 0.22; EMISSION = (room(r, 0.02) * 1.5 + vec3(1.0, 0.95, 0.86) * pane * 1.6 * dim) * fr * rim + deep * 0.10 * dim; ALPHA = 1.0; AO = 0.6 + 0.4 * rim; v_sss = 0.4;
	IN_THE_YARD(0.6 + 0.4 * rim, 0.7)
	if (outdoors > 0.0) RADIANCE.rgb *= 0.0;
}
