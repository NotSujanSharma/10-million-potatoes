shader_type spatial;
// The clip: nickel plate that has seen years of thumbs. It mirrors the place, and close by the page and the board it is screwed to.
#include "res://shaders/table/clip.gdshaderinc"
uniform sampler2D plate_n : repeat_enable, filter_linear_mipmap_anisotropic;      // slopes; blue: how dull
uniform sampler2D page : source_color, repeat_disable, filter_linear;
uniform sampler2D light_lean : repeat_disable, filter_linear;                       // of page and tabs
uniform sampler2D light_hung : repeat_disable, filter_linear;
varying float hole;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; lp = VERTEX; ln = NORMAL; hole = UV2.x; }
void fragment() {
	vec3 t = texture(plate_n, UV * 0.85 + 0.2).rgb; vec3 smooth_n = normalize(ln); vec3 n = normalize(smooth_n + vec3(tilt(t.rg).x, 0.0, tilt(t.rg).y) * 0.22); NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz); NORMAL = normalize(NORMAL + VIEW * max(0.12 - dot(NORMAL, VIEW), 0.0));      // a rounded edge may not look away
	vec3 li = lit_by(COLOR) * 1.5; float ao = clamp(lum(li), 0.0, 1.0); float ok = 1.0 - step(0.5, hole); float rough = clamp(0.07 + 0.42 * t.b, 0.06, 0.6); vec3 bend = fwidth(smooth_n); rough = min(rough + 1.1 * length(bend), 0.75); vec3 rw = world(reflect(-VIEW, NORMAL), INV_VIEW_MATRIX);
	ALBEDO = mix(vec3(0.010, 0.008, 0.007), vec3(0.60, 0.605, 0.60) * (1.0 - 0.22 * smoothstep(0.45, 0.8, t.b)), ok); METALLIC = ok; ROUGHNESS = rough; SPECULAR = 0.5 * ok; EMISSION = vec3(0.0); AO = 1.0; AO_LIGHT_AFFECT = 0.0; v_sss = 0.0;
	IN_THE_YARD(1.0, 0.0)
	vec3 e = outdoors > 0.0 ? yard_seen(rw, rough) * vec3(1.06, 1.0, 0.93) : room(rw, 0.02 + rough * 0.22) * 2.1; vec3 lit = outdoors > 0.0 ? all_round(normalize(MODEL_MATRIX[1].xyz), wp) : mix(mix(shade * 1.6, vec3(1.0), 0.45) * 0.62, vec3(0.62), 0.3) * dim;
	// what lies in front of it: follow the ray down to the paper
	vec3 rl = normalize(transpose(mat3(MODEL_MATRIX)) * rw); float d = (lp.y - 0.040) / max(-rl.y, 0.001); vec2 hit = lp.xz + rl.xz * max(d, 0.0); vec2 uv = vec2(hit.x / LEAF.x + 0.5, (hit.y - LEAF_Z) / LEAF.y + 0.5); float down = smoothstep(0.0, 0.05 + rough * 0.3, -rl.y);
	vec2 in_page = smoothstep(vec2(0.5), vec2(0.49), abs(uv - 0.5)), in_board = smoothstep(vec2(0.5), vec2(0.49), abs(hit / BOARD)); vec2 pq = uv * vec2(1.0, SHEET.y / PRINT.y); vec3 near = mix(vec3(0.13, 0.066, 0.032), textureLod(page, pq, 0.0).rgb * vec3(0.98, 1.02, 1.18) * traced(light_lean, light_hung, pq), in_page.x * in_page.y);
	vec2 own = smoothstep(vec2(0.62, 0.20), vec2(0.54, 0.12), abs(hit - vec2(0.0, -0.84)));      // under the clip itself it sees its own metal, not the dark
	e = mix(e, mix(near * lit, mix(e, lit, 0.5) * 0.62, own.x * own.y), down * in_board.x * in_board.y * (1.0 - 0.7 * smoothstep(0.1, 0.8, length(bend))));
	RADIANCE = vec4(e * mix(0.30, 1.0, smoothstep(0.0, 0.8, ao)) * mix(0.0, 1.0, ok), 1.0); IRRADIANCE = vec4(0.0);
}
