"""Hangs the canvas of the tent over the counter: real cloth, let down from its lacing until it rests. One part at a time, so the three can run side by side.
blender -b --factory-startup -P tools/tent_sim.py -- part=wall|roof|valance out=/tmp/tent"""
import bpy, sys, os, numpy as np
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); PART, OUT = A["part"], A["out"]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tent_size import *
rng = np.random.default_rng(5)
def soft(n, m, k):            # smooth noise, to give the cloth somewhere to buckle
    a = rng.normal(size=(n, m)); f = np.fft.rfft2(a); y = np.fft.fftfreq(n)[:, None] * n; x = np.fft.rfftfreq(m)[None] * m
    a = np.fft.irfft2(f * np.exp(-((y / k[0]) ** 2 + (x / k[1]) ** 2)), (n, m)); return a / a.std()
if PART == "wall":            # u: from the front pole towards the player, v: from the eaves down
    nu, nv = 169, 97; u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); L = 8.4
    P = np.stack([LEFT + .03 * soft(nv, nu, (3, 26)), EAVES - .02 - v * (EAVES - .42), FRONT + .10 + u * L], -1); step = L / (nu - 1)
    pin = np.zeros((nv, nu)); pin[0, ::8] = 1; pin[0, -1] = 1; pin[::12, 0] = 1; pin[:, -1] = 1; grow, frames, mass, bend = .085, 48, .35, 1.6
elif PART == "roof":          # u: along the eaves, v: from the eaves up to the ridge
    nu, nv = 330, 64; u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); mid = (FRONT + BACK) / 2
    P = np.stack([LEFT + u * (RIGHT - LEFT), EAVES + .02 + v * (RIDGE - EAVES) + .006 * soft(nv, nu, (5, 40)), FRONT + v * (mid - FRONT)], -1); step = (RIGHT - LEFT) / (nu - 1)
    pin = np.zeros((nv, nu)); pin[0, ::8] = pin[-1] = 1; pin[:, 0] = pin[:, -1] = 1
    for x in RAFTERS: pin[:, int(round((x - LEFT) / (RIGHT - LEFT) * (nu - 1)))] = 1
    grow, frames, mass, bend = .022, 36, .35, 3.
else:                         # the valance; its lower edge is cut in tongues
    nu, nv = 1069, 15; u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); x = u * (RIGHT - LEFT); P = np.stack([LEFT + x, EAVES - v * hem(x), FRONT - .055 + .008 * soft(nv, nu, (2, 70)) * (.2 + v)], -1); step = (RIGHT - LEFT) / (nu - 1)
    pin = np.zeros((nv, nu)); pin[0, ::6] = 1; grow, frames, mass, bend = .045, 40, .12, .35
B = np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1).reshape(-1, 3); i = np.arange(nu * nv).reshape(nv, nu); F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
me = bpy.data.meshes.new(PART); me.from_pydata(B.tolist(), [], F.tolist()); o = bpy.data.objects.new(PART, me); S = bpy.context.scene; S.collection.objects.link(o)
g = o.vertex_groups.new(name="pin"); g.add(np.nonzero(pin.ravel())[0].tolist(), 1., "REPLACE")
c = o.modifiers.new("cloth", "CLOTH"); s = c.settings; s.vertex_group_mass = "pin"; s.quality = 6; s.mass = mass * step * step; s.shrink_min = -grow; s.tension_stiffness = s.compression_stiffness = 12; s.shear_stiffness = 4; s.bending_stiffness = bend * .1; s.air_damping = 2.; s.tension_damping = s.compression_damping = 8
c.collision_settings.use_collision = c.collision_settings.use_self_collision = False; c.point_cache.frame_start = 1; c.point_cache.frame_end = frames; S.frame_end = frames
for f in range(1, frames + 1): S.frame_set(f); d = bpy.context.evaluated_depsgraph_get(); d.update()
e = o.evaluated_get(d).to_mesh(); q = np.empty(nu * nv * 3, np.float32); e.vertices.foreach_get("co", q); q = q.reshape(nv, nu, 3); r = B.reshape(nv, nu, 3)
print("SIM", PART, "moved", np.abs(q - r).max((0, 1)).round(3), "finite", np.isfinite(q).all(), "lo", q.min((0, 1)).round(2), "hi", q.max((0, 1)).round(2))
np.save("%s/%s.npy" % (OUT, PART), q)
