shader_type spatial;
#include "res://shaders/outdoors.gdshaderinc"
// The rover that drives by on the Moon. The one sun and what the ground throws back light it; dust and wear are painted into its points
// (tools/moon_rover.py). Where something in the photograph stands nearer, it goes behind that.
uniform float rough = 0.5;
uniform float metal = 0.0;
uniform sampler2D front : repeat_disable, filter_nearest;     // 6 / distance of what stands on the ground
uniform mat4 eye_inv;
uniform vec4 window;
varying vec3 seen;
void vertex() { seen = (eye_inv * MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 p = seen.xy / -seen.z; vec2 at = vec2((p.x - window.x) / (window.y - window.x), (window.w - p.y) / (window.w - window.z));
	if (at.x > 0.0 && at.x < 1.0 && at.y > 0.0 && texture(front, at).r > 6.0 / max(-seen.z, 6.0) * 1.02) discard;
	ALBEDO = COLOR.rgb; ROUGHNESS = rough; METALLIC = metal; SPECULAR = 0.35;
	IN_THE_YARD(0.8, 0.0)
}
