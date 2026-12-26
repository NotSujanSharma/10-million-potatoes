// The tent over the player's place in the backyard keeps the sun off everything below it. It is worked out along the sun's rays rather
// than read from the shadow map, so it is there at every graphics quality. Same measures as tools/tent_size.py and tools/yard_light.py.
const vec4 TENT = vec4(-6.8, 11.0, 1.6, 5.95);                // left wall, right end, front, eaves; the back is behind the player
const vec3 SUN_GOES = vec3(0.760227, -0.587785, -0.276700);   // as in tools/backyard.py

// How much of the sun reaches p past the tent: 0 under it, 1 out in the yard.
float past_tent(vec3 p) {
	float t = max((TENT.z - p.z) / -SUN_GOES.z, 0.0); vec3 q = p - SUN_GOES * t; float soft = 0.02 + 0.010 * t;     // where the ray that ends here came through the open front
	return 1.0 - smoothstep(TENT.w + soft, TENT.w - soft, q.y) * smoothstep(TENT.x - soft, TENT.x + soft, q.x);
}
