shader_type spatial;
// Enamelled steel: glass fused over metal, so it is glossy, never quite flat, and chips to black iron where it gets knocked.
#include "res://shaders/table/table.gdshaderinc"
uniform vec3 white : source_color = vec3(0.90, 0.88, 0.82);
uniform vec3 band : source_color = vec3(0.075, 0.145, 0.27);
varying float part;                        // 0 outside, 0.5 inside, 1 rim
varying float high;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; part = UV2.x; high = UV2.y; }
void fragment() {
	vec2 q = vec2(UV.x * 9.0, UV.y * 2.6); vec3 a = texture(noise_tex, q * 0.55).rgb; vec3 b = texture(noise_tex, q * 2.3 + 0.4).rgb; float ao; vec3 tint = bounce(lit_by(COLOR), ao);
	float edge = smoothstep(0.62, 0.86, part) + smoothstep(0.034, 0.026, high) * step(part, 0.3); float run = (a.r - 0.5) * 0.10; edge = clamp(max(edge, smoothstep(0.38, 0.40, high + run * 0.10) * step(0.45, part)), 0.0, 1.0);
	vec3 c = mix(white * (0.96 + 0.06 * a.g), band * (0.85 + 0.3 * b.r), edge);
	float knock = smoothstep(0.735, 0.77, a.b * 0.72 + b.g * 0.28 + 0.035 * smoothstep(0.7, 1.0, part) - 0.05 * (1.0 - edge)); float ring = smoothstep(0.700, 0.735, a.b * 0.72 + b.g * 0.28 + 0.035 * smoothstep(0.7, 1.0, part) - 0.05 * (1.0 - edge)) - knock;
	float speck = smoothstep(0.80, 0.84, texture(noise_tex, q * 6.0).g) * (1.0 - edge); c = mix(c, vec3(0.12, 0.12, 0.13), speck * 0.7);
	c = mix(c, vec3(0.045, 0.036, 0.032) + vec3(0.10, 0.035, 0.01) * b.b, knock); c = mix(c, vec3(0.42, 0.40, 0.38), ring * 0.5);
	NORMAL = bump(NORMAL, VERTEX, q, vec2(a.r - 0.5, a.g - 0.5) * 0.10 + (b.rg - 0.5) * 0.02 + vec2(ring) * 0.2);
	vec3 r = world(reflect(-VIEW, NORMAL), INV_VIEW_MATRIX); float fr = 0.045 + 0.955 * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0);
	ALBEDO = c * tint; ROUGHNESS = mix(0.13, 0.75, knock); SPECULAR = 0.5; EMISSION = room(r, 0.02) * fr * 1.25 * (1.0 - knock) * smoothstep(0.05, 0.6, ao); AO = ao; AO_LIGHT_AFFECT = 0.4; v_sss = 0.05;
	IN_THE_YARD(ao / open_to(world(NORMAL, INV_VIEW_MATRIX)), 0.0)
}
