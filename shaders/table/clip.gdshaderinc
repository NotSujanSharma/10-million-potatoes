// What paper, board and steel of the clipboard share. They lie flat in their own space, y up; lp and ln are place and normal there.
// tools/clipboard.py traced their light twice, as it leans on the fryer and as it hangs: 1 is a bare sheet without anything near it.
#include "res://shaders/table/table.gdshaderinc"
uniform vec3 lamp_lean;                    // where most of that light came from
uniform vec3 lamp_hung;
varying vec3 lp;
varying vec3 ln;
const vec2 PRINT = vec2(1242.0, 870.0);    // the picture the game prints, in dots: the page, and below it tabs and tape
const vec2 SHEET = vec2(1242.0, 713.0);
const vec2 LEAF = vec2(2.96, 1.70);
const vec2 BOARD = vec2(3.20, 1.98);
const float LEAF_Z = 0.085;
vec3 traced(sampler2D lean, sampler2D hung, vec2 uv) { vec3 l = mix(texture(lean, uv).rgb, texture(hung, uv).rgb, lifted); return pow(l * l * 1.5, vec3(1.25)); }
vec3 lamp() { return normalize(mix(lamp_lean, lamp_hung, lifted)); }
// how much more or less of the lamp a small dent catches than the smooth surface round it
float relief(vec3 n, vec3 smooth_n) { vec3 l = lamp(); return clamp(dot(n, l) / max(dot(smooth_n, l), 0.25), 0.0, 2.0); }
// nearer to the lamp, brighter
float near_lamp() { return 1.0 + 0.055 * dot(lp.xz, normalize(lamp().xz)); }
