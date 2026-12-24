// Shared by the potato, the cut painter and the peel, so all three agree on where the surface is and what grows there.
// The shape is a formula (src/world/spud_shape.gd has the same one), which is why no two potatoes are alike.
uniform vec3 axes = vec3(1.32, 0.92, 0.92);
uniform vec4 lobe[6];                      // xyz wave vector, w phase
uniform float amp[6];
uniform vec3 roll = vec3(1.0, 0.0, 1.0);   // turns the skin maps round the long axis; z = -1 swaps the ends

const float PAD = 4.0 / 512.0;
const float SKIN = 0.0062;                 // how deep the blade must go before flesh shows

float radius(vec3 d) {
	float l = 1.0;
	for (int i = 0; i < 6; i++) l += amp[i] * sin(dot(lobe[i].xyz, d) + lobe[i].w);
	return l / length(d / axes);
}
vec3 radius_slope(vec3 d) {                // slope of ln(radius) over the unit sphere
	float l = 1.0; vec3 g = vec3(0.0);
	for (int i = 0; i < 6; i++) { float a = dot(lobe[i].xyz, d) + lobe[i].w; l += amp[i] * sin(a); g += amp[i] * cos(a) * lobe[i].xyz; }
	vec3 m = d / (axes * axes); g = g / l - m / dot(d, m);
	return g - d * dot(g, d);
}
vec2 sgn(vec2 p) { return vec2(p.x < 0.0 ? -1.0 : 1.0, p.y < 0.0 ? -1.0 : 1.0); }
// Octahedral map: the whole surface in one square texture without the pinched poles of a globe map.
vec2 oct(vec3 d) {
	vec2 p = d.xz / (abs(d.x) + abs(d.y) + abs(d.z));
	if (d.y < 0.0) p = (1.0 - abs(p.yx)) * sgn(p);
	return p * (0.5 - PAD) + 0.5;
}
vec3 unoct(vec2 uv) {
	vec2 p = (uv - 0.5) / (0.5 - PAD);
	if (abs(p.x) > 1.0) p = vec2(sign(p.x) * 2.0 - p.x, -p.y);   // the border repeats what lies across the fold
	if (abs(p.y) > 1.0) p = vec2(-p.x, sign(p.y) * 2.0 - p.y);
	vec3 d = vec3(p.x, 1.0 - abs(p.x) - abs(p.y), p.y); float t = max(-d.y, 0.0);
	d.xz -= sgn(d.xz) * t; return normalize(d);
}
vec3 to_skin(vec3 d) { d = vec3(d.x, d.y * roll.x - d.z * roll.y, d.y * roll.y + d.z * roll.x); return d * vec3(roll.z, 1.0, roll.z); }
vec3 from_skin(vec3 d) { d *= vec3(roll.z, 1.0, roll.z); return vec3(d.x, d.y * roll.x + d.z * roll.y, -d.y * roll.y + d.z * roll.x); }
float height(float c) { return (c - 0.75) * (0.08 / 0.75); }
