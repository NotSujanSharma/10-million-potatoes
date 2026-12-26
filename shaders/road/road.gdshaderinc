// What shaders/road/road.gdshader and road_front.gdshader have in common.
uniform sampler2D lit : repeat_disable, filter_linear_mipmap;         // every lamp burning, no moon; alpha is 0 in the sky. (light / 2) ^ (1 / 2.6)
uniform sampler2D moon : repeat_disable, filter_linear_mipmap;
uniform sampler2D live : repeat_disable, filter_linear_mipmap;        // the neon alone, and in alpha the bulbs of the arrow alone
uniform sampler2D bulbs : repeat_disable, filter_linear_mipmap;       // the string lights alone
uniform sampler2D colour : source_color, repeat_disable, filter_linear_mipmap;      // what colour things are; alpha: 8 / distance of what stands up from the ground
uniform sampler2D depth : repeat_disable, filter_nearest;             // 1 / distance
uniform sampler2D wind : repeat_disable, filter_linear;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D body_a : repeat_disable, filter_linear_mipmap;      // the film of each car: the car, and what its headlights do
uniform sampler2D body_b : repeat_disable, filter_linear_mipmap;
uniform sampler2D beam_a : repeat_disable, filter_linear;
uniform sampler2D beam_b : repeat_disable, filter_linear;
uniform vec4 car[26];                                         // 13 for each car, see Roadside._drive()
uniform mat4 eye;
uniform mat4 eye_inv;
uniform vec4 window;                                          // left, right, bottom, top, in tangents
uniform vec3 burn = vec3(1.0);                                // how brightly the neon, the arrow and the strings burn
uniform float dim = 1.0;
uniform vec3 top : source_color = vec3(0.05, 0.06, 0.14);
uniform vec3 horizon : source_color = vec3(0.27, 0.19, 0.37);
uniform vec3 haze : source_color = vec3(0.29, 0.21, 0.41);
uniform float stars = 0.7;
#ifdef FRONT
uniform vec4 cut;                                             // the part of the picture the card covers: left, right, bottom, top
uniform float card = -18.0;                                   // where it stands (z)
uniform float behind = 29.7;                                  // how far away the stage is: what is nearer than that shows
#endif
varying vec3 wp;
varying vec3 gain;

#ifdef FRONT
#define CAR_FAR behind
#else
#define CAR_FAR 1e6
#endif
vec3 light_of(vec3 c) { return pow(c, vec3(2.6)) * 2.0; }
void vertex() {
#ifdef FRONT
	vec3 way = mat3(eye) * vec3(mix(cut.x, cut.y, UV.x), mix(cut.w, cut.z, UV.y), -1.0); wp = eye[3].xyz + way * ((card - eye[3].z) / way.z);
#else
	vec2 tan_ = vec2(mix(window.x, window.y, UV.x), mix(window.w, window.z, UV.y));
	float d = 1.0 / max(texelFetch(depth, ivec2(round(UV * vec2(textureSize(depth, 0) - 1))), 0).r, 0.001);
	if (UV.x < 0.0005 || UV.x > 0.9995) tan_.x *= 1.6;           // very wide screens see past the edge: go on a little, mirrored
	if (UV.y < 0.0005) tan_.y = 1.9;                              // and tall ones over the top, where there is only sky
	if (UV.y > 0.9995) { tan_.y = -0.80; vec3 ray = mat3(eye) * vec3(tan_, -1.0); d = -eye[3].y / min(ray.y, -0.01); }
	wp = (eye * vec4(tan_ * d, -d, 1.0)).xyz;
#endif
	VERTEX = (inverse(MODEL_MATRIX) * vec4(wp, 1.0)).xyz; NORMAL = vec3(0.0, 1.0, 0.0);
}
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec3 heaven(vec3 r, vec2 p, float px) {
	float y = r.y; float az = r.x / max(-r.z, 0.05) + 0.34;
	vec3 c = mix(horizon, top, pow(clamp(y * 1.7, 0.0, 1.0), 0.65)); float city = exp(-14.0 * az * az); c = mix(c, vec3(0.195, 0.060, 0.150), 0.42 * city * exp(-9.0 * max(y, 0.0)));
	vec2 q = r.xz / (max(y, 0.0) + 0.09); float t = TIME * 0.0016;       // thin clouds on a flat ceiling, lit from below by the city
	float n = texture(noise_tex, q * 0.021 + vec2(t, 0.3 * t)).r * 0.55 + texture(noise_tex, q * 0.055 + vec2(1.7 * t, 0.0)).g * 0.30 + texture(noise_tex, q * 0.14 + vec2(2.3 * t, 0.4 * t)).b * 0.15; float veil = smoothstep(0.44, 0.66, n) * smoothstep(-0.01, 0.10, y);
	if (stars > 0.0) for (int k = 0; k < 2; k++) {                       // a few bright ones, many faint ones
		float g = k == 0 ? 0.052 : 0.021; vec2 cell = floor(p / g), at = vec2(hash(cell + 7.0), hash(cell + 31.0)) * 0.7 + 0.15; float m = hash(cell + 3.7 + float(k)); float d = length((fract(p / g) - at) * g) / px;
		float twinkle = 0.80 + 0.35 * sin(TIME * (1.6 + 3.0 * m) + m * 40.0) * smoothstep(0.5, 0.05, y); float b = (k == 0 ? 1.5 : 0.42) * pow(fract(m * 57.0), 3.0) * step(0.35, m);
		c += stars * mix(vec3(0.75, 0.82, 1.0), vec3(1.0, 0.86, 0.70), fract(m * 13.0)) * b * twinkle * exp(-d * d * 0.9) * smoothstep(0.0, 0.10, y) * (1.0 - 0.85 * veil);
	}
	return mix(c, vec3(0.082, 0.042, 0.115) + vec3(0.12, 0.045, 0.06) * city, 0.55 * veil);
}
// Whether something stands in front of a car that far away.
float front(vec2 p, float far, float from, float to, float blur) { float near = 8.0 / (far * 0.88 - 0.8); return smoothstep(near * from, near * to, textureLod(colour, vec2((p.x - window.x) / (window.y - window.x), (window.w - p.y) / (window.w - window.z)), blur).a); }
// One car, as it is between two frames of its film: both are bent to where it is now. What hid it in one of them is taken from the other.
// Premultiplied, so that its lamps glow. o: where its numbers start.
vec4 body(sampler2D film, int o, vec2 p) {
	vec4 now = car[o], s = vec4(0.0); float n = 0.0, hidden = front(p, now.z, 0.85, 1.0, 0.0), turn = smoothstep(0.2, 0.8, now.w);
	for (int k = 0; k < 2; k++) { vec4 c = car[o + 1 + k], w = car[o + 3 + k], r = car[o + 5 + k], d = car[o + 12]; vec2 e = p - now.xy, q = vec2(dot(c.xy, e), dot(c.zw, e)) + (k == 0 ? d.xy : d.zw); vec2 u = vec2((q.x - w.x) / (w.y - w.x), (w.w - q.y) / (w.w - w.z)); float f = (k == 0 ? 1.0 - turn : turn) * (1.0 - 0.98 * front(q, now.z, 0.25, 0.6, 1.5)) + 0.0001; n += f; if (all(greaterThan(u, vec2(0.0))) && all(lessThan(u, vec2(1.0)))) { vec4 b = textureLod(film, r.xy + u * r.zw, 0.0); s += vec4(light_of(b.rgb), b.a) * f; } }
	return s / n * (1.0 - hidden);
}
vec3 beam(sampler2D film, int o, vec2 p) {
	vec3 s = vec3(0.0); float f = car[o + 7].x;
	for (int k = 0; k < 2; k++) { vec4 w = car[o + 8 + k], r = car[o + 10 + k]; vec2 u = vec2((p.x - w.x) / (w.y - w.x), (w.w - p.y) / (w.w - w.z)); vec2 e = min(u, 1.0 - u); if (min(e.x, e.y) > 0.0) s += light_of(textureLod(film, r.xy + u * r.zw, 0.0).rgb) * (k == 0 ? 1.0 - f : f) * smoothstep(0.0, 0.06, min(e.x, e.y)); }
	return s;
}
void fragment() {
	vec3 q = (eye_inv * vec4(wp, 1.0)).xyz; vec2 p = q.xy / -q.z; vec3 ray = normalize(mat3(eye) * vec3(p, -1.0)); float px = max(length(dFdy(p)), 0.0007);
	vec2 at = vec2((p.x - window.x) / (window.y - window.x), (window.w - p.y) / (window.w - window.z)); float under = max(at.y - 1.0, 0.0); at = vec2(1.0 - abs(1.0 - abs(at.x)), min(at.y, 1.0 - 0.10 * (1.0 - exp(-under * 9.0))));      // tall windows see under the counter: gravel that gets lost in the dark
	float w = texture(wind, at).r, gust = smoothstep(0.30, 0.75, texture(noise_tex, p * 0.45 + vec2(-TIME * 0.030, TIME * 0.005)).r);
	vec2 rustle = texture(noise_tex, p * 5.5 + vec2(TIME * 0.050, -TIME * 0.036)).rg - 0.5 + 0.6 * (texture(noise_tex, p * 13.0 - vec2(TIME * 0.09, TIME * 0.07)).gb - 0.5);
	vec2 on = at + (rustle * vec2(0.0011, 0.0022) * (0.25 + gust) + vec2(0.0005 * gust, 0.0) * sin(TIME * 0.9 + p.x * 5.0)) * w;
	vec4 a = texture(lit, on); vec3 c = light_of(a.rgb); vec4 v = texture(live, on);
	// lamps that burn less than they should
	c = max(c - (1.0 - burn.x) * light_of(v.rgb) - (1.0 - burn.y) * vec3(1.0, 0.56, 0.20) * light_of(v.aaa) - (1.0 - burn.z) * vec3(1.0, 0.52, 0.20) * light_of(texture(bulbs, on).rrr), 0.0);
	vec2 city = (p - vec2(-0.335, 0.395)) / vec2(0.16, 0.05); c *= 1.0 + 0.7 * exp(-dot(city, city) * 1.5) * (texture(noise_tex, p * 7.0 + vec2(TIME * 0.021, TIME * 0.013)).g - 0.5);        // the city shimmers in the night air
	vec3 night = light_of(texture(moon, on).rgb);
	if (car[0].z > 0.0) c += beam(beam_a, 0, p) * 8.0 * (texture(colour, at).rgb + 0.03);
	if (car[13].z > 0.0) c += beam(beam_b, 13, p) * 8.0 * (texture(colour, at).rgb + 0.03);
	// mist lies over the fields and takes the light of whatever lamp is near
	float far = -q.z; float lie = exp(-max(wp.y, 0.0) * 0.55) * smoothstep(20.0, 60.0, far) * a.a; if (lie > 0.004) {
		float m = texture(noise_tex, wp.xz * vec2(0.011, 0.019) + vec2(TIME * 0.0040, 0.0)).r * 0.6 + texture(noise_tex, wp.xz * vec2(0.034, 0.052) + vec2(TIME * 0.0085, TIME * 0.002)).g * 0.4; m = smoothstep(0.38, 0.68, m) * lie * 0.42;
		c = mix(c, light_of(textureLod(lit, at, 6.0).rgb) * 0.8 + haze * 0.38, m); night *= 1.0 - m; }
	c += heaven(ray, p, px) * (1.0 - a.a);                     // the picture is premultiplied, so that lamps glow into the sky
	float hides = 0.0;
	if (car[0].z > 0.0) { vec4 b = body(body_a, 0, p); hides = b.a * float(car[0].z < CAR_FAR); c = c * (1.0 - b.a) + b.rgb; night *= 1.0 - b.a; }
	if (car[13].z > 0.0) { vec4 b = body(body_b, 13, p); hides = max(hides, b.a * float(car[13].z < CAR_FAR)); c = c * (1.0 - b.a) + b.rgb; night *= 1.0 - b.a; }
#ifdef FRONT
	float near = 8.0 / behind; ALPHA = max(hides, smoothstep(near * 1.02, near * 1.08, textureLod(colour, at, 0.0).a));
#endif
	float lost = exp(-under * 7.0); c *= lost; night *= lost;
	gain = night * dim; ALBEDO = vec3(1.0); EMISSION = c * dim; ROUGHNESS = 1.0; NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}
void light() { if (LIGHT_IS_DIRECTIONAL) DIFFUSE_LIGHT += gain * ATTENUATION; }
