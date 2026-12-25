shader_type spatial;
// The tent itself (src/world/tent.gd): a scalloped valance with a cream binding, cream canvas that glows with the sun on it, and poles.
// UV2 on the valance: how far along it, and how far below the eaves, in units.
render_mode cull_disabled;
#include "res://shaders/gloss.gdshaderinc"
uniform sampler2D weave : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform int part = 0;                      // 0 valance, 1 canvas, 2 pole
uniform float drop = 0.5;                  // how far the valance hangs down
uniform float scallop = 0.62;              // and how wide one of its tongues is
varying vec3 lp;

float hem(float x) { float u = fract(x / scallop) - 0.5; return drop - 0.17 + 0.17 * sqrt(max(1.0 - 4.0 * u * u, 0.0)); }
float billow(vec2 q) {                     // loose folds, wider further down, and a breath of wind
	float k = q.y / drop; return k * (0.050 * sin(q.x * 5.1 + 1.3 * sin(q.x * 0.9)) + 0.022 * sin(q.x * 11.7 + 2.0)) + k * k * (0.030 * sin(TIME * 0.9 + q.x * 0.8) + 0.012 * sin(TIME * 2.3 - q.x * 2.1));
}
void vertex() {
	lp = VERTEX;
	if (part == 0) {
		vec2 q = vec2(UV2.x, UV2.y * hem(UV2.x) / drop); float e = 0.02;
		VERTEX.y -= q.y - UV2.y; VERTEX.z += billow(q);
		NORMAL = normalize(vec3((billow(q - vec2(e, 0.0)) - billow(q + vec2(e, 0.0))) / (2.0 * e), (billow(q + vec2(0.0, e)) - billow(q)) / e, 1.0)); lp = vec3(q, 0.0);
	}
}
void fragment() {
	vec3 c; float thin = 0.0; vec2 q = part == 1 ? lp.xz + lp.yy * vec2(0.0, 0.7) : lp.xy; vec4 w = texture(weave, q * 1.9); vec3 n = texture(noise_tex, q * 0.23).rgb; ROUGHNESS = 0.92; SPECULAR = 0.15; v_sss = 0.25;
	if (part == 0) {
		float edge = hem(lp.x) - lp.y; float slope = length(vec2(dFdx(edge), dFdy(edge))) / max(length(vec2(dFdy(lp.y), dFdx(lp.y))), 1e-5); edge /= max(slope, 1.0); float a = fwidth(edge);
		c = vec3(0.036, 0.118, 0.085) * (0.84 + 0.30 * n.g); float bind = smoothstep(0.045 + a, 0.045 - a, edge); c = mix(c, vec3(0.62, 0.55, 0.42), bind);
		c *= 1.0 - 0.35 * smoothstep(0.012 + a, a, abs(edge - 0.050)) - 0.30 * smoothstep(0.012, 0.004, abs(lp.y - 0.06)); thin = 0.35;
	} else if (part == 1) { c = vec3(0.62, 0.55, 0.43) * (0.90 + 0.18 * n.g); float seam = abs(fract(lp.x / 1.24) - 0.5); c *= 1.0 - 0.35 * smoothstep(0.485, 0.495, seam); thin = 1.0; }
	else { float g = texture(noise_tex, vec2(lp.x * 3.0 + lp.z * 4.0, lp.y * 0.22)).b; c = vec3(0.40, 0.235, 0.115) * (0.62 + 0.62 * g); ROUGHNESS = 0.6; SPECULAR = 0.35; v_sss = 0.0; }
	if (part == 0) { vec2 f = lp.xy; c *= 1.0 + 9.0 * billow(f) - 0.30 * smoothstep(0.16, 0.0, lp.y); }      // the hollows of the folds, and below the roof, get less light
	c *= part == 2 ? 1.0 : 0.82 + 0.30 * w.b; ALBEDO = c;
	IN_THE_YARD(1.0, 0.0)
	vec3 out_ = all_round(-normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz), vec3(0.0)); EMISSION = c * thin * (0.45 * out_ + (part == 1 ? vec3(0.20, 0.16, 0.10) * outdoors : vec3(0.0)));     // light from the other side of the cloth
	v_sun = 0.0;
}
