shader_type spatial;
// The sheets on the clipboard. What the game prints on the top one comes as a picture; it glows a little, so that it can be read at night.
#include "res://shaders/table/table.gdshaderinc"
uniform sampler2D page : source_color, repeat_disable, filter_linear;
uniform bool printed = false;
uniform float glow = 0.30;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 c = vec3(0.80, 0.69, 0.49);
	if (printed) {                         // the print is much finer than the screen: 25 looks at it for every dot
		vec2 dx = dFdx(UV), dy = dFdy(UV); c = vec3(0.0); for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++) c += texture(page, UV + dx * float(i) * 0.19 + dy * float(j) * 0.19).rgb; c /= 25.0;
	}
	vec3 grain = texture(noise_tex, UV * vec2(3.0, 2.0)).rgb; c *= 0.97 + 0.06 * grain.g; float ao; vec3 tint = bounce(lit_by(COLOR), ao); if (!FRONT_FACING) NORMAL = -NORMAL;
	NORMAL = bump(NORMAL, VERTEX, UV * vec2(3.0, 2.0), (grain.rg - 0.5) * 0.05);
	ALBEDO = c * tint * vec3(0.50, 0.47, 0.42); ROUGHNESS = 0.92; SPECULAR = 0.18; EMISSION = c * vec3(1.0, 0.93, 0.78) * glow * mix(ao, 1.0, 0.35) * dim; AO = ao; AO_LIGHT_AFFECT = 0.55; v_sss = 0.0;
	IN_THE_YARD(ao / open_to(world(NORMAL, INV_VIEW_MATRIX)), 1.0)
}
