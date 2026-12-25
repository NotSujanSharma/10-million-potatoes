// Written by tools/yard_light.py: the light of the backyard. LEAVES: axes of the picture of the leaves, across the sun's rays; its middle and width.
const vec3 LEAVES_U = vec3(0.342020, 0.000000, 0.939693);
const vec3 LEAVES_V = vec3(0.552337, 0.809017, -0.201034);
const vec2 LEAVES_AT = vec2(4.300, 22.000);
// Soft light on a surface facing any way, as nine numbers per colour: by the counter, and further back where the queue stands.
const vec3 AT_COUNTER[9] = vec3[9](vec3(1.35903, 1.66966, 1.94384), vec3(0.35234, 0.37663, 0.46810), vec3(0.21004, 0.23926, 0.23404), vec3(0.03920, 0.10296, 0.19913), vec3(0.00157, 0.01155, 0.02962), vec3(0.04220, 0.03672, 0.02253), vec3(0.00219, -0.03047, -0.07256), vec3(0.00696, 0.00940, 0.01079), vec3(0.01565, 0.00052, -0.02892));
const vec3 AT_QUEUE[9] = vec3[9](vec3(1.12735, 1.47418, 1.93467), vec3(0.30240, 0.45167, 0.74032), vec3(0.18253, 0.22492, 0.23851), vec3(-0.03543, 0.00009, 0.06378), vec3(-0.03351, -0.02798, -0.01395), vec3(0.05062, 0.03412, -0.00077), vec3(-0.06796, -0.08747, -0.08306), vec3(-0.02193, -0.00691, 0.01886), vec3(-0.02404, -0.02504, -0.01943));
