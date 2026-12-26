shader_type spatial;
// The sheets on the clipboard, its tabs of card and the strip of masking tape. What the game prints comes as a picture, and is ink here:
// it takes the light of the paper it soaked into, is a little ragged and uneven, and sits in a slight dent.
#include "res://shaders/table/clip.gdshaderinc"
uniform sampler2D page : source_color, repeat_disable, filter_linear;
uniform sampler2D sheet_c : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D sheet_n : repeat_enable, filter_linear_mipmap_anisotropic;      // slopes; blue: frying oil
uniform sampler2D light_lean : repeat_disable, filter_linear;
uniform sampler2D light_hung : repeat_disable, filter_linear;
uniform bool printed = false;
uniform float glow = 0.26;                 // so that it can be read at night
const vec3 BLANK = vec3(0.823, 0.716, 0.509);      // Paper.PAPER in src/ui/paper.gd: no ink
varying float copy;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; lp = VERTEX; ln = NORMAL; copy = UV2.x; }
float dark(vec2 uv) { return 1.0 - clamp(lum(texture(page, uv).rgb / BLANK), 0.0, 1.0); }
float wrinkle(vec2 at) { return textureLod(noise_tex, vec2(at.x / 520.0, at.y / 9000.0), 0.0).r + 0.6 * textureLod(noise_tex, vec2(at.x / 260.0, at.y / 4200.0 + 0.3), 0.0).g - 0.8; }
void fragment() {
	vec3 smooth_n = normalize(ln) * (FRONT_FACING ? 1.0 : -1.0); vec3 stock = vec3(0.92, 0.81, 0.62); vec3 ink = vec3(1.0); vec2 slant = vec2(0.0); float rough = 0.88; float shine = 0.18; vec3 li; vec3 c; vec3 t;
	if (printed) {
		vec2 at = UV * PRINT; bool side = at.y > 717.0; bool tape = side && at.x > 645.0; vec2 dx = dFdx(UV), dy = dFdy(UV); li = traced(light_lean, light_hung, UV);
		vec2 uv = side ? at / SHEET * 0.8 + vec2(0.17, 0.35) : at / SHEET; c = texture(sheet_c, uv).rgb; t = texture(sheet_n, uv).rgb; slant = tilt(t.rg) * (side ? 0.5 : 1.0);
		// ink creeps along the fibres. The print is much finer than the screen: 25 looks at it for every dot
		vec2 creep = (texture(noise_tex, at / 46.0).rg + texture(noise_tex, at / 19.0).gb - 1.0) * 2.2 / PRINT; vec3 p = vec3(0.0); for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++) p += texture(page, UV + creep + dx * float(i) * 0.19 + dy * float(j) * 0.19).rgb;
		ink = pow(clamp(p / 25.0 / BLANK, 0.0, 1.12), vec3(1.28)); vec2 ex = max(abs(dx) + abs(dy), 1.6 / PRINT); float e = dark(UV + creep + vec2(ex.x, 0.0)), w = dark(UV + creep - vec2(ex.x, 0.0)), s = dark(UV + creep + vec2(0.0, ex.y)), n = dark(UV + creep - vec2(0.0, ex.y));
		float full = 1.0 - clamp(lum(ink), 0.0, 1.0); float patchy = texture(noise_tex, at / 210.0).g * 0.6 + texture(noise_tex, at / 58.0).r * 0.4 + tilt(t.rg).x * 0.8;
		ink = mix(ink, vec3(1.0), full * clamp(0.015 + 0.34 * (patchy - 0.42), 0.0, 0.15)); ink *= 1.0 - 0.05 * clamp((e + w + s + n) * 0.25 - full * 0.5, 0.0, 1.0);      // thinner here and there, and a breath of it beside every line
		slant += vec2(e - w, s - n) * (side ? 0.05 : 0.10); rough -= 0.22 * full; shine += 0.10 * full;
		if (tape) {                          // crêpe paper: fine wrinkles across, a bit of the board showing through, a dull gloss
			float wr = wrinkle(at); slant += vec2(clamp((wr - wrinkle(at + vec2(5.0, 0.0))) * 0.55, -0.25, 0.25), 0.0);
			stock = vec3(0.84, 0.70, 0.44) * (1.0 + 0.16 * wr); rough = 0.55; shine = 0.35;
		} else if (side) { stock = vec3(0.90, 0.76, 0.50); rough = 0.72; }
		else { rough = mix(rough, 0.42, t.b); shine = mix(shine, 0.42, t.b); }
		slant *= smoothstep(0.0, 0.5, smooth_n.y);
	} else {
		c = texture(sheet_c, UV).rgb; li = lit_by(COLOR) * 1.5; if (copy > 1.5) stock = vec3(0.86, 0.56, 0.50); else if (copy > 0.5) stock = vec3(0.88, 0.74, 0.36);
		c *= 0.93;
	}
	vec3 n = normalize(smooth_n + vec3(slant.x, 0.0, slant.y) * 0.9); float r = mix(1.0, relief(n, smooth_n), 0.85) * near_lamp(); NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz);
	float ao = clamp(lum(li), 0.0, 1.0); vec3 l = li * r * mix(mix(shade * 1.6, vec3(1.0), 0.55), vec3(1.0), max(smoothstep(0.0, 0.75, ao), outdoors)); c *= stock * ink;
	ALBEDO = c * l * mix(0.54, 0.62, outdoors); ROUGHNESS = rough; SPECULAR = shine; EMISSION = c * l * vec3(1.0, 0.94, 0.82) * glow * dim; AO = 1.0; AO_LIGHT_AFFECT = 0.0; v_sss = 0.0;
	IN_THE_YARD(1.0, 0.75)
}
