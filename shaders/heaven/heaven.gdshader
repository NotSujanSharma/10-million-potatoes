shader_type spatial;
// Heaven: a path-traced sea of clouds, and in front of it a path-traced terrace in two parts, what the sky gives and what the sun adds, so that
// everything that stands on it can throw a shadow. The clouds drift, near ones faster than far ones, and seethe a little; light
// slants down through the air, and mist creeps over the marble. tools/heaven.sh makes the pictures; the camera here is the one in world.gd.
render_mode ambient_light_disabled, specular_disabled, fog_disabled, cull_disabled;
uniform sampler2D clouds : repeat_disable, filter_linear_mipmap;      // (light / 3) ^ (1 / 2.4), like the next two
uniform sampler2D place : repeat_disable, filter_linear_mipmap;       // premultiplied; alpha is 0 where the clouds show
uniform sampler2D sun : repeat_disable, filter_linear_mipmap;
uniform sampler2D depth : repeat_disable, filter_nearest;             // 1 / distance
uniform sampler2D wind : repeat_disable, filter_linear;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform mat4 eye;
uniform mat4 eye_inv;
uniform vec4 window;                                                  // left, right, bottom, top, in tangents
uniform float dim = 1.0;
uniform float rows = 1.0;                                             // how many rows of machines stand on the terrace
const vec2 SUN = vec2(3.93, 2.32);                                    // where the sun is, in tangents: far outside, up on the right
const vec2 MID = vec2(0.8, 0.5);                                      // the middle of the terrace (x, z)
const vec2 STAGE = vec2(0.15, -19.9);                                 // World.HEAVEN_STAGE (x, z), and the round of marble it stands on, beyond the balustrade (tools/heaven.py, landing)
const vec2 LAND = vec2(0.15, -24.0);
varying vec3 wp;
varying vec3 gain;

vec3 light_of(vec3 c) { return pow(c, vec3(2.4)) * 3.0; }
void vertex() {
	vec2 tan_ = vec2(mix(window.x, window.y, UV.x), mix(window.w, window.z, UV.y));
	float d = 1.0 / max(texelFetch(depth, ivec2(round(UV * vec2(textureSize(depth, 0) - 1))), 0).r, 0.001);
	if (UV.x < 0.0005 || UV.x > 0.9995) tan_.x *= 1.6;                // very wide screens see past the edge: go on a little, mirrored
	if (UV.y < 0.0005) tan_.y = 1.9;                                  // and tall ones over the top, where there is only sky
	if (UV.y > 0.9995) { tan_.y = -0.80; vec3 ray = mat3(eye) * vec3(tan_, -1.0); d = -eye[3].y / min(ray.y, -0.01); }
	wp = (eye * vec4(tan_ * d, -d, 1.0)).xyz;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(wp, 1.0)).xyz; NORMAL = vec3(0.0, 1.0, 0.0);
}
vec2 spot(vec2 p) { return vec2((p.x - window.x) / (window.y - window.x), (window.w - p.y) / (window.w - window.z)); }
vec2 fold(vec2 at) {                                                // past the edges: mirrored; under the counter: more of the marble
	return vec2(1.0 - abs(1.0 - abs(at.x)), at.y > 1.0 ? 0.92 + abs(mod(at.y - 1.0, 0.16) - 0.08) : abs(at.y));
}

void fragment() {
	vec3 q = (eye_inv * vec4(wp, 1.0)).xyz; vec2 p = q.xy / -q.z; vec3 ray = normalize(mat3(eye) * vec3(p, -1.0)); vec2 at = fold(spot(p));
	// how near the clouds are that show here: the sea lies some four hundred metres down, the towers behind it stand ten kilometres away
	float near = clamp(max(-ray.y, 0.0) / 0.30, 0.0, 1.0); float pace = 0.10 + 0.90 * near;
	vec2 drift = vec2(-0.034 * sin(TIME * 0.0190) , 0.0) * pace;      // so slow that nobody sees it turn round
	vec2 roll = texture(noise_tex, p * vec2(0.55, 0.85) + vec2(TIME * 0.0034, -TIME * 0.0021)).rg + 0.55 * texture(noise_tex, p * vec2(1.7, 2.3) + vec2(-TIME * 0.0052, TIME * 0.0043)).gb + 0.25 * texture(noise_tex, p * vec2(4.9, 6.1) + vec2(TIME * 0.0090, TIME * 0.0070)).rb - 0.90;
	vec3 c = light_of(texture(clouds, fold(spot(p - drift + roll * vec2(0.0095, 0.0075) * (0.12 + 0.88 * near)))).rgb);
	// the shadow of something high up crosses the sea now and then
	vec2 deck = ray.xz / max(-ray.y, 0.035); float shade = smoothstep(0.42, 0.74, texture(noise_tex, deck * 0.045 + vec2(TIME * 0.0022, TIME * 0.0007)).g); c *= 1.0 - 0.17 * shade * smoothstep(0.07, 0.24, -ray.y);
	// the terrace
	float w = texture(wind, at).r, gust = smoothstep(0.30, 0.75, texture(noise_tex, p * 0.45 + vec2(-TIME * 0.030, TIME * 0.005)).r);
	vec2 rustle = texture(noise_tex, p * 5.5 + vec2(TIME * 0.050, -TIME * 0.036)).rg - 0.5 + 0.6 * (texture(noise_tex, p * 13.0 - vec2(TIME * 0.09, TIME * 0.07)).gb - 0.5);
	vec2 on = at + (rustle * vec2(0.0009, 0.0018) * (0.25 + gust) + vec2(0.0004 * gust, 0.0) * sin(TIME * 0.9 + p.x * 5.0)) * w;
	vec4 a = texture(place, on); vec3 sky = light_of(a.rgb), bright = light_of(texture(sun, on).rgb);
	// the machines keep the sky off the marble at their feet
	// where the ray meets the marble, or the balustrade round it: worked out exactly, because the relief is too coarse for that
	vec3 from = eye[3].xyz; vec2 o = from.xz - MID; float flat_ = dot(ray.xz, ray.xz), b = dot(o, ray.xz); float wall = (-b + sqrt(max(b * b - flat_ * (dot(o, o) - 169.0), 0.0))) / flat_;
	vec3 ground = from + ray * (ray.y < 0.0 ? min(wall, -from.y / ray.y) : wall); vec3 over = from + ray * (-from.y / min(ray.y, -0.001)); bool land = ray.y < 0.0 && over.z < -18.0 && distance(over.xz, LAND) < 9.5 && wp.z < -15.0; if (land) ground = over;      // not what stands in front of it: the roses on the balustrade
	float floor_ = exp(-max(land ? wp.y : ground.y, 0.0) * 5.0) * a.a, near_by = 0.0;
	for (int r = 0; r < 4; r++) { if (float(r) >= rows) break; float tall = 0.8 + 1.15 * float(r); vec2 d = max(abs(ground.xz - STAGE - vec2(0.0, -0.9 - float(r) * 2.15)) - vec2(4.85 + 0.8 * float(r), 1.075), 0.0); near_by = max(near_by, 0.62 / (1.0 + dot(d, d) * 5.0 / (tall * tall))); }
	sky *= 1.0 - near_by * floor_;
	// mist that comes over the balustrade and thins out towards the middle
	float rim = land ? smoothstep(6.0, 9.4, distance(ground.xz, LAND)) : smoothstep(7.0, 13.4, length(ground.xz - MID)); vec2 g = ground.xz * 0.055; float m = texture(noise_tex, g + vec2(-TIME * 0.0062, TIME * 0.0020)).r * 0.62 + texture(noise_tex, g * 2.9 + vec2(-TIME * 0.0150, -TIME * 0.0040)).g * 0.38; m = smoothstep(0.43, 0.72, m) * rim * 0.50 * floor_;
	sky = mix(sky, vec3(0.62, 0.60, 0.62), m); bright = mix(bright, vec3(0.80, 0.68, 0.50), m);
	c = c * (1.0 - a.a) + sky;
	// light that slants through the air, in broad shafts that come and go
	vec2 to = SUN - p; float turn = atan(to.y, to.x), away = length(to); float shaft = texture(noise_tex, vec2(turn * 1.3 + TIME * 0.0011, TIME * 0.0024)).r * 0.6 + texture(noise_tex, vec2(turn * 3.1 - TIME * 0.0017, 0.4 + TIME * 0.0031)).g * 0.4;
	shaft = smoothstep(0.40, 0.76, shaft) * smoothstep(5.9, 3.0, away) * smoothstep(-0.10, 0.32, p.y); float open = mix(1.0, 0.12, a.a * smoothstep(95.0, 45.0, -q.z));
	c += vec3(1.0, 0.80, 0.52) * (0.030 * smoothstep(5.6, 3.0, away) + 0.17 * shaft) * open;
	gain = bright * dim; ALBEDO = vec3(1.0); EMISSION = c * dim; ROUGHNESS = 1.0; LIGHT_VERTEX = (VIEW_MATRIX * vec4(ground, 1.0)).xyz; NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}
void light() { if (LIGHT_IS_DIRECTIONAL) DIFFUSE_LIGHT += gain * ATTENUATION; }
