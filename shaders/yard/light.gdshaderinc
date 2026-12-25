// Written by tools/yard_light.py: the light of the backyard. LEAVES: axes of the picture of the leaves, across the sun's rays; its middle and width.
const vec3 LEAVES_U = vec3(0.342020, 0.000000, 0.939693);
const vec3 LEAVES_V = vec3(0.552337, 0.809017, -0.201034);
const vec2 LEAVES_AT = vec2(4.300, 22.000);
// Soft light on a surface facing any way, as nine numbers per colour: by the counter, and further back where the queue stands.
const vec3 AT_COUNTER[9] = vec3[9](vec3(1.21630, 1.74753, 2.44610), vec3(0.10959, 0.23945, 0.57428), vec3(0.07590, 0.15190, 0.24670), vec3(0.03461, 0.06310, 0.11343), vec3(-0.03545, -0.03722, -0.03148), vec3(0.03889, 0.05116, 0.06468), vec3(-0.04829, -0.05136, -0.02253), vec3(-0.00758, -0.00742, -0.00761), vec3(0.00614, 0.00711, 0.00339));
const vec3 AT_QUEUE[9] = vec3[9](vec3(1.31106, 1.72056, 2.31248), vec3(0.12226, 0.36176, 0.81068), vec3(0.20662, 0.31083, 0.43444), vec3(-0.08468, -0.09167, -0.09506), vec3(-0.05015, -0.05953, -0.06937), vec3(0.01331, 0.02637, 0.05115), vec3(-0.05828, -0.08237, -0.07651), vec3(-0.03725, -0.03818, -0.03764), vec3(0.01212, 0.00271, -0.00729));
