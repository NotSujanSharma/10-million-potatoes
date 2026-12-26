shader_type spatial;
// Nobody sees this: a coarse figure of the Tray Kid that casts his shadow. Its points are in a picture, a row for every moment of the film.
render_mode unshaded, cull_disabled;
uniform sampler2D moves : filter_nearest, repeat_disable;
uniform int row = 0;
uniform vec3 was;                                   // where he stood in the film, where he stands now, and how much bigger he is
uniform vec3 now;
uniform float grown = 1.0;
void vertex() { VERTEX = (inverse(MODEL_MATRIX) * vec4(now + (texelFetch(moves, ivec2(int(UV.x + 0.5), row), 0).xyz - was) * grown, 1.0)).xyz; }
void fragment() { ALBEDO = vec3(0.0); }
