shader_type spatial;
// The roadside at night: a path-traced photograph laid over a relief of the place, taken apart by lamp, so that the neon can flicker,
// the moon can throw the shadows of whatever stands in front, and cars can pass. The sky, the mist and the wind are made here.
// tools/roadside.sh makes the pictures; the camera here is the one in world.gd. It is developed by the same film as everything else.
render_mode ambient_light_disabled, specular_disabled, fog_disabled, cull_disabled;
#include "res://shaders/road/road.gdshaderinc"
