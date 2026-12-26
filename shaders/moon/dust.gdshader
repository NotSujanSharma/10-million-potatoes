shader_type spatial;
// Dust from under the rover's wheels. Each grain is lit by the sun or it is not: inside a shadow it is as dark as the ground there.
render_mode ambient_light_disabled, specular_disabled, fog_disabled, depth_draw_never, blend_mix;
#include "res://shaders/moon/light.gdshaderinc"
uniform sampler2D puff : repeat_disable, filter_linear_mipmap;
void vertex() {
	float a = INSTANCE_CUSTOM.x, s = length(MODEL_MATRIX[0].xyz); VERTEX = vec3(mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * VERTEX.xy * s, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}
void fragment() { ALBEDO = COLOR.rgb; ALPHA = COLOR.a * texture(puff, UV).a; EMISSION = COLOR.rgb * MOON_QUEUE[0] * 0.28; }
void light() { if (LIGHT_IS_DIRECTIONAL) DIFFUSE_LIGHT += LIGHT_COLOR / PI * ATTENUATION * 0.5; }
