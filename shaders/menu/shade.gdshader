shader_type canvas_item;
// The shadow of a fry, as long as what is left of it.
uniform float eaten = 0.0;
void fragment() { float x = UV.x * 1220.0; COLOR = vec4(COLOR.rgb, COLOR.a * (1.0 - smoothstep(-16.0, 16.0, x - 1152.0 + eaten) * step(0.5, eaten))); }
