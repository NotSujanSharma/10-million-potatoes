shader_type spatial;
// Mare Frittatis: two path-traced photographs of the same place, with the sun and without what it reaches directly, laid over a relief.
// Where the game's own things keep the sun off, the second one shows, and up here that is nearly black. tools/moon.sh makes the pictures.
// The sky is made here: no air, so no haze and no twinkling, and the Earth hangs in it, lit by the same sun, and turns.
render_mode ambient_light_disabled, specular_disabled, fog_disabled, cull_disabled;
uniform sampler2D day : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D shade : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D blink : source_color, repeat_disable, filter_linear_mipmap;                // the beacons; alpha is 0 in the sky
uniform sampler2D depth : repeat_disable, filter_nearest;     // 1 / distance
uniform sampler2D earth : source_color, repeat_enable, filter_linear_mipmap_anisotropic;      // alpha: clouds
uniform mat4 eye;                                             // where the photographs were taken from
uniform mat4 eye_inv;
uniform vec4 window;                                          // left, right, bottom, top, in tangents
uniform vec3 to_sun;                                          // seen from the camera
uniform vec3 globe = vec3(0.655, 0.425, 0.046);               // where the Earth stands and how big it is, in tangents: in the clear sky between the dish and the menu's sign
uniform float beacon = 1.0;
uniform float dim = 1.0;
varying vec3 wp;
varying vec3 gain;

void vertex() {
	vec2 tan_ = vec2(mix(window.x, window.y, UV.x), mix(window.w, window.z, UV.y));
	float d = 1.0 / max(texelFetch(depth, ivec2(round(UV * vec2(textureSize(depth, 0) - 1))), 0).r, 0.001);
	if (UV.x < 0.0005 || UV.x > 0.9995) tan_.x *= 1.6;           // very wide screens see past the edge: go on a little, mirrored
	if (UV.y < 0.0005) tan_.y = 1.9;
	if (UV.y > 0.9995) { tan_.y = -2.20; vec3 ray = mat3(eye) * vec3(tan_, -1.0); d = -eye[3].y / min(ray.y, -0.01); }
	wp = (eye * vec4(tan_ * d, -d, 1.0)).xyz;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(wp, 1.0)).xyz; NORMAL = vec3(0.0, 1.0, 0.0);
}
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec3 heaven(vec2 p, float px) {
	vec3 c = vec3(0.0); vec2 q = (p - globe.xy) / globe.z; float r = length(q), soft = px / globe.z;
	if (r > 1.0 + 2.0 * soft) for (int k = 0; k < 2; k++) {      // with the sun out only the brightest stars are left, and they stand still
		float g = k == 0 ? 0.085 : 0.034; vec2 cell = floor(p / g), at = vec2(hash(cell + 7.0), hash(cell + 31.0)) * 0.7 + 0.15; float m = hash(cell + 3.7 + float(k)), d = length((fract(p / g) - at) * g) / px;
		c += mix(vec3(0.72, 0.82, 1.0), vec3(1.0, 0.85, 0.70), fract(m * 13.0)) * (k == 0 ? 0.55 : 0.16) * pow(fract(m * 57.0), 2.0) * step(0.45, m) * exp(-d * d * 1.1);
	}
	float disc = smoothstep(1.0 + soft, 1.0 - soft, r); vec2 s2 = normalize(to_sun.xy); float side = dot(q / max(r, 0.001), s2);
	if (disc > 0.0) {
		vec3 n = vec3(q, sqrt(max(1.0 - r * r, 0.0))); float sun = dot(n, to_sun);
		vec3 a = vec3(n.x * 0.917 + n.y * 0.399, n.y * 0.917 - n.x * 0.399, n.z);      // the axis leans
		vec2 uv = vec2(atan(a.x, a.z) / TAU + 0.56 - TIME * 0.0008, 0.5 - asin(clamp(a.y, -1.0, 1.0)) / PI); float lod = log2(max(px / globe.z * 2048.0 / TAU, 1.0));
		vec4 t = textureLod(earth, uv, lod); float cloud = smoothstep(0.10, 0.85, textureLod(earth, uv + vec2(TIME * 0.0001, 0.0), lod).a); float sea = smoothstep(0.02, 0.10, t.b - t.r * 0.9);
		vec3 land = pow(t.rgb, vec3(0.92)) * 1.25; float glint = pow(max(dot(reflect(-to_sun, n), vec3(0.0, 0.0, 1.0)), 0.0), 26.0) * sea;
		float lit = smoothstep(-0.06, 0.22, sun) * max(sun + 0.10, 0.0); float rim = pow(1.0 - n.z, 2.2);
		vec3 day_ = mix(land + vec3(1.0, 0.9, 0.7) * glint * 0.5, vec3(0.88), cloud) + vec3(0.10, 0.22, 0.48) * (0.16 + 0.95 * rim);
		c = mix(c, day_ * lit * 1.75 + vec3(0.30, 0.10, 0.03) * exp(-pow(sun * 11.0, 2.0)) * 0.10, disc);
	}
	c += vec3(0.16, 0.38, 0.95) * exp(-max(r - 1.0, 0.0) * 26.0) * (1.0 - disc) * smoothstep(-0.25, 0.75, side) * 0.75;       // its air, a blue line on the side of the sun
	return c;
}
void fragment() {
	vec3 q = (eye_inv * vec4(wp, 1.0)).xyz; vec2 p = q.xy / -q.z; float px = max(length(dFdy(p)), 0.0004);
	vec2 at = vec2((p.x - window.x) / (window.y - window.x), (window.w - p.y) / (window.w - window.z)); float under = smoothstep(1.03, 1.0, at.y);      // nearer than the picture goes is the stall's own shadow
	at.x = 1.0 - abs(1.0 - abs(at.x)); at.y = max(1.0 - abs(1.0 - at.y), at.y > 1.0 ? 0.9 : 0.0);
	bool above = p.y > window.w; vec4 b = above ? vec4(0.0) : texture(blink, at); vec3 lit = above ? vec3(0.0) : texture(day, at, -0.6).rgb * 2.0, dark = min((above ? vec3(0.0) : texture(shade, at, -0.6).rgb) * 2.0, lit);
	dark *= mix(0.25, 1.0, under); gain = (lit - dark) * dim * under; dark += b.rgb * 2.0 * beacon;
	if (b.a < 0.996) dark += heaven(p, px) * (1.0 - b.a);
	ALBEDO = vec3(1.0); EMISSION = dark * dim; ROUGHNESS = 1.0; NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}
void light() { if (LIGHT_IS_DIRECTIONAL) DIFFUSE_LIGHT += gain * ATTENUATION; }
