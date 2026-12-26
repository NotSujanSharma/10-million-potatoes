shader_type spatial;
// The stage with the machines stands across the road, so whatever the photograph shows on this side of it has to come once more, in front:
// the cars that pass, the street lamp, the tall grass. A card between the road and the stage, see-through where nothing is nearer.
render_mode ambient_light_disabled, specular_disabled, fog_disabled, cull_disabled, blend_mix, depth_draw_never, shadows_disabled;
#define FRONT
#include "res://shaders/road/road.gdshaderinc"
