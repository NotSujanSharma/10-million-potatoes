"""Physics for the deep fryer: the fries come to rest in their baskets (Bullet), and the steam (Mantaflow). Both come with Blender.
blender -b --factory-startup -P tools/deepfryer_sim.py -- stage=fries out=/tmp/deepfryer
blender -b --factory-startup -P tools/deepfryer_sim.py -- stage=steam out=/tmp/deepfryer [res=128]"""
import bpy, sys, os, math, time, numpy as np
from mathutils import Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import deepfryer_act as act
S = bpy.context.scene
def mesh(name, v, f): me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, q)) for q in v], [], f); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o
CUBE = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
def cube(name, x, y, z): return mesh(name, [(a, b, c) for a in x for b in y for c in z], CUBE)
def fries():
    SUB = 10; S.render.fps = int(act.FPS) * SUB; bpy.ops.rigidbody.world_add(); w = S.rigidbody_world; w.collection = bpy.data.collections.new("rb"); w.substeps_per_frame = 5; w.solver_iterations = 40; W, L_, H = act.BASKET; w.point_cache.frame_start = 1; w.point_cache.frame_end = 900; box = {}
    for side in (0, 1):
        r = np.random.default_rng(21 + side * 5); X = side * 2.; t = .05; x, y = W / 2 - .009, L_ / 2 - .009
        for i, (a, b, c) in enumerate((((-x - t, x + t), (-y - t, y + t), (-t, .003)), ((-x - t, -x), (-y - t, y + t), (-t, .5)), ((x, x + t), (-y - t, y + t), (-t, .5)), ((-x, x), (-y - t, -y), (-t, .5)), ((-x, x), (y, y + t), (-t, .5)))): o = cube("wall", (a[0] + X, a[1] + X), b, c); w.collection.objects.link(o); o.rigid_body.type = "PASSIVE"; o.rigid_body.collision_shape = "CONVEX_HULL"; o.rigid_body.friction = .30; o.rigid_body.use_margin = True; o.rigid_body.collision_margin = .001
        n = act.FRIES[side]; L = r.uniform(*act.LONG_, n); T = np.stack([r.uniform(.90, 1.10, n), r.uniform(.86, 1.08, n)], 1) * act.THICK; q = []
        for i in range(n):
            o = cube("f", *((-d / 2, d / 2) for d in (L[i], *T[i]))); w.collection.objects.link(o); b = o.rigid_body; b.type = "ACTIVE"; b.collision_shape = "BOX"; b.mass = .02; b.friction = .55; b.restitution = .05; b.linear_damping = .05; b.angular_damping = .15; b.use_margin = True; b.collision_margin = .0004; b.use_deactivation = False; o.rotation_mode = "QUATERNION"; k = .30 * math.sqrt((i % 9 + .5) / 9); a = i * 2.399; o.location = (X + k * W * math.cos(a), k * L_ * math.sin(a), .05 + (i // 3) * .021); o.rotation_quaternion = Quaternion((0, 0, 1), r.uniform(0, 6.28)) @ Quaternion((0, 1, 0), r.normal(0, .5)); q.append(o)
        box[side] = (q, np.c_[L, T], X)
    t0 = time.time()
    for f in range(1, 900): S.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    for side, (q, size, X) in box.items():
        m = np.array([np.array(o.evaluated_get(dg).matrix_world) for o in q]); m[:, 0, 3] -= X; ok = (m[:, 2, 3] > 0) & (m[:, 2, 3] < act.BASKET[2] + .05); print("settled side %d: %d of %d, highest %.3f, median %.3f, %.0f s" % (side, ok.sum(), len(q), m[ok, 2, 3].max(), np.median(m[ok, 2, 3]), time.time() - t0)); np.savez(D + "/fries_%d.npz" % side, rest=m[ok], size=size[ok])
WARM = 60                      # frames of frying before LOOK; then LOOK, then the round: one long cloud
LO, HI = np.array((-.62, -.52, .80)), np.array((1.02, .56, 2.36))      # where the steam may be
def steam():
    import shutil
    res = int(A.get("res", 128)); last = WARM + act.LOOK + act.WORK; cache = D + "/gas"; shutil.rmtree(cache, True); os.makedirs(cache); S.render.fps = int(act.FPS); S.frame_start = 1; S.frame_end = last; r = np.random.default_rng(6)
    def clock(f): k = f - 1 - WARM; return ("look", k) if 0 <= k < act.LOOK else ("work", k - act.LOOK if k >= 0 else act.WORK + k)
    d = cube("domain", *zip(LO, HI)); d.modifiers.new("fluid", "FLUID"); d.modifiers["fluid"].fluid_type = "DOMAIN"; q = d.modifiers["fluid"].domain_settings
    q.domain_type = "GAS"; q.resolution_max = res; q.use_adaptive_domain = False; q.alpha = .5; q.beta = 1.5; q.vorticity = .12; q.use_dissolve_smoke = True; q.dissolve_speed = 60; q.use_dissolve_smoke_log = True; q.cfl_condition = 3.; q.timesteps_min = 1; q.timesteps_max = 4; q.time_scale = 1.
    for side in ("front", "back", "left", "right", "top", "bottom"): setattr(q, "use_collision_border_" + side, False)
    q.cache_directory = cache; q.cache_type = "ALL"; q.cache_data_format = "OPENVDB"; q.cache_frame_start = 1; q.cache_frame_end = last; q.openvdb_cache_compress_type = "BLOSC"; q.openvdb_data_depth = "16"
    def flow(o, up): o.modifiers.new("fluid", "FLUID"); o.modifiers["fluid"].fluid_type = "FLOW"; w = o.modifiers["fluid"].flow_settings; w.flow_type = "SMOKE"; w.flow_behavior = "INFLOW"; w.surface_distance = .5; w.temperature = 1.; w.use_initial_velocity = True; w.velocity_coord = (0, 0, up); return w
    for side in (0, 1):        # puffs all over each vat, each with a will of its own
        for i in range(9):
            x = act.VAT[side] + (i % 3 - 1) * .092; y = act.BY + (i // 3 - 1) * .118; o = cube("puff", (x - .034, x + .034), (y - .042, y + .042), (act.OIL + .010, act.OIL + .040)); w = flow(o, .35); ph = r.uniform(0, 6.28, 3); sp = r.uniform(.25, 1.3, 3)
            for f in range(1, last + 1, 2): c, k = clock(f); b = act.boil(side, c, k); g = .55 + .75 * sum(math.sin(f / act.FPS * 6.28 * s_ + p) for s_, p in zip(sp, ph)) / 1.7; w.density = max(0., b * g * (1. if b < .85 else 2.0)); w.keyframe_insert("density", frame=f)
    o = cube("hot", (act.VAT[1] - .10, act.VAT[1] + .10), (-.13, .12), (.08, .11)); w = flow(o, .10); w.temperature = .5      # what hangs steams as well, most of all when it has just come up
    for f in range(1, last + 1): c, k = clock(f); o.location.z = act.DOWN + act.pose(1, c, k)[0]; o.keyframe_insert("location", frame=f); w.density = (.16 + (1.1 * float(act.ease(k, 112, 122) * act.ease(k, 168, 130)) if c == "look" else 0.)) * (1 - act.deep(1, c, k)); w.keyframe_insert("density", frame=f)
    def wall(o): o.modifiers.new("fluid", "FLUID"); o.modifiers["fluid"].fluid_type = "EFFECTOR"; e = o.modifiers["fluid"].effector_settings; e.effector_type = "COLLISION"; e.surface_distance = .3
    wall(cube("riser", (-.40, .40), (act.BACK - .06, act.BACK + .05), (.70, act.TOP + .02)))
    bpy.ops.object.effector_add(type="WIND", location=(-2, .2, 1.2), rotation=(0, math.pi / 2, .12)); bpy.context.object.field.strength = .34; bpy.ops.object.effector_add(type="TURBULENCE", location=(.1, 0, 1.4)); f = bpy.context.object.field; f.strength = .62; f.size = .34; f.flow = 0.
    bpy.context.view_layer.update(); S.frame_set(1); bpy.context.view_layer.objects.active = d; [o.select_set(o is d) for o in S.objects]; t = time.time()
    with bpy.context.temp_override(object=d, active_object=d, selected_objects=[d]): print("bake", bpy.ops.fluid.bake_all(), "%.0f s" % (time.time() - t))
    fs = sorted(os.listdir(cache + "/data")); print(len(fs), "frames", fs[:1], fs[-1:], sum(os.path.getsize(cache + "/data/" + f) for f in fs) // 1024 ** 2, "MB")
if __name__ == "__main__" and "deepfryer_sim" in " ".join(sys.argv): A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); D = A["out"]; [bpy.data.objects.remove(o) for o in list(S.objects)]; {"fries": fries, "steam": steam}[A["stage"]]()
