"""Physics for the frying pan: the fries (Bullet), and the fire and the steam (Mantaflow). Both come with Blender.
blender -b --factory-startup -P tools/pan_sim.py -- stage=fries out=/tmp/pan      the fries fall into the pan, are tossed, are shaken
blender -b --factory-startup -P tools/pan_sim.py -- stage=fire out=/tmp/pan [res=128]      flames round the moving pan, steam off the oil; needs <out>/fries.npz (tools/pan_fit.py)"""
import bpy, sys, os, math, time, numpy as np
from mathutils import Matrix, Vector, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import pan_act as act
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); D = A["out"]; S = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(S.objects)]
def mesh(name, v, f): me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, q)) for q in v], [], f); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o
def lathe(name, prof, seg=72):
    p = np.array(prof, float); a = np.arange(seg) * 2 * math.pi / seg; v = np.stack([np.outer(p[:, 0], np.cos(a)), np.outer(p[:, 0], np.sin(a)), np.repeat(p[:, 1:2], seg, 1)], 2).reshape(-1, 3); n = len(p)
    return mesh(name, v, [(i * seg + j, i * seg + (j + 1) % seg, ((i + 1) % n) * seg + (j + 1) % seg, ((i + 1) % n) * seg + j) for i in range(n) for j in range(seg)])
def key(o, at, frames, smooth=False):
    o.rotation_mode = "QUATERNION"
    for f in frames: m = Matrix(at(f).tolist()); o.location = m.translation; o.rotation_quaternion = m.to_quaternion(); o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)

def fries():
    SUB = 10; S.render.fps = int(act.FPS) * SUB; bpy.ops.rigidbody.world_add(); w = S.rigidbody_world; w.collection = bpy.data.collections.new("rb"); w.substeps_per_frame = 5; w.solver_iterations = 40; r = np.random.default_rng(21)
    I = [tuple(q) for q in act.INNER]; e = .0005
    pan = lathe("pan", [(e, I[0][1])] + I[1:] + [(.430, .200), (.560, .62), (.62, .62), (.62, -.05), (e, -.05)]); w.collection.objects.link(pan); pan.rigid_body.type = "PASSIVE"; pan.rigid_body.collision_shape = "MESH"; pan.rigid_body.mesh_source = "BASE"; pan.rigid_body.kinematic = True; pan.rigid_body.friction = .22; pan.rigid_body.restitution = .05; pan.rigid_body.use_margin = True; pan.rigid_body.collision_margin = .001
    L = r.uniform(*act.LONG_, act.FRIES); T = np.stack([r.uniform(.92, 1.10, act.FRIES), r.uniform(.88, 1.08, act.FRIES)], 1) * act.THICK; box = []
    for i in range(act.FRIES):
        x, y, z = L[i] / 2, T[i, 0] / 2, T[i, 1] / 2; v = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; o = mesh("f%03d" % i, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); w.collection.objects.link(o); b = o.rigid_body; b.type = "ACTIVE"; b.collision_shape = "BOX"; b.mass = .03; b.friction = .42; b.restitution = .08; b.linear_damping = .03; b.angular_damping = .12; b.use_margin = True; b.collision_margin = .0005; b.use_deactivation = False; o.rotation_mode = "QUATERNION"; box.append(o)
    cache = w.point_cache; cache.frame_start = 1; cache.frame_end = 3000
    def run(start, track, n, every):      # start: poses; track(frame) the pan; returns poses every so often
        for o, (p, q) in zip(box, start): o.location = p; o.rotation_quaternion = q
        pan.animation_data_clear(); key(pan, track, range(1, n + 2)); bpy.context.view_layer.update(); S.frame_set(1); out = []; dg = bpy.context.evaluated_depsgraph_get()
        for f in range(1, n + 2):
            S.frame_set(f)
            if (f - 1) % every == 0:
                dg = bpy.context.evaluated_depsgraph_get(); q = []
                for o in box: m = o.evaluated_get(dg).matrix_world; q.append([*m.translation, *m.to_quaternion()])
                out.append(q)
        return np.array(out)
    drop = []
    for i in range(act.FRIES): a, k = i * 2.399, .235 * math.sqrt((i % 23 + .5) / 23); drop.append(((k * math.cos(a), k * math.sin(a), act.SEAT + .10 + (i // 5) * .030), tuple(Quaternion((0, 0, 1), r.uniform(0, 6.28)) @ Quaternion((0, 1, 0), r.normal(0, .15)))))
    t = time.time(); rest = act.pan("look", 0.); settle = run(drop, lambda f: rest @ np.block([[act.turn([0, 0, 1], .10 * math.sin(f / 9.) * max(0, 1 - f / 420)), np.zeros((3, 1))], [np.zeros((1, 3)), np.ones((1, 1))]]), 760, 760)[-1]; print("settled %.0f s" % (time.time() - t), "height", settle[:, 2].max() - act.SEAT, "reach", np.hypot(*settle[:, :2].T).max(), flush=True)
    begin = [(q[:3], q[3:]) for q in settle]; toss = run(begin, lambda f: act.pan("look", (f - 1) / SUB), 62 * SUB, SUB); wag = run(begin, lambda f: act.pan("work", act.SHAKE + (f - 1) / SUB), 34 * SUB, SUB)
    print("tossed: highest %.2f, furthest %.2f, in the end %.2f; %d out" % (toss[..., 2].max() - act.SEAT, np.hypot(toss[..., 0], toss[..., 1]).max(), np.hypot(*toss[-1, :, :2].T).max(), (toss[-1, :, 2] < act.SEAT).sum()), "median height by frame", np.median(toss[:, :, 2] - act.SEAT, 1)[::3].round(3), "%.0f s" % (time.time() - t), flush=True)
    np.savez(D + "/fries_raw.npz", rest=settle, toss=toss, wag=wag, size=np.c_[L, T])

WARM = 50                      # frames of burning before the toss; then the toss, then the round: one long fire
def fire():
    import shutil
    res = int(A.get("res", 98)); last = int(A.get("last", WARM + act.LOOK + act.WORK)); cache = D + "/" + A.get("to", "gas"); shutil.rmtree(cache, True); os.makedirs(cache); S.render.fps = int(act.FPS); S.frame_start = 1; S.frame_end = last; r = np.random.default_rng(6); every = range(1, last + 1)
    def at(f): k = f - 1 - WARM; return np.array(act.pan("look", max(k, 0.)) if k < act.LOOK else act.pan("work", k - act.LOOK))
    bpy.ops.mesh.primitive_cube_add(size=1); d = bpy.context.object; d.name = "domain"; lo, hi = np.array((-.64, -.60, .04)), np.array((.68, .60, 1.34)); d.location = (lo + hi) / 2; d.scale = hi - lo; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); d.modifiers.new("fluid", "FLUID"); d.modifiers["fluid"].fluid_type = "DOMAIN"; q = d.modifiers["fluid"].domain_settings
    q.domain_type = "GAS"; q.resolution_max = res; q.use_adaptive_domain = False; q.alpha = .9; q.beta = 2.6; q.vorticity = .18; q.burning_rate = float(A.get('burn', .62)); q.flame_smoke = .02; q.flame_vorticity = .95; q.flame_max_temp = 2.6; q.flame_ignition = 1.3; q.use_dissolve_smoke = True; q.dissolve_speed = 46; q.use_dissolve_smoke_log = True; q.cfl_condition = 3.; q.timesteps_min = 2; q.timesteps_max = 5; q.time_scale = float(A.get('time', 1.5))
    for side in ("front", "back", "left", "right", "top"): setattr(q, "use_collision_border_" + side, False)
    q.use_collision_border_bottom = True; q.cache_directory = cache; q.cache_type = "ALL"; q.cache_data_format = "OPENVDB"; q.cache_frame_start = 1; q.cache_frame_end = last; q.openvdb_cache_compress_type = "BLOSC"; q.openvdb_data_depth = "16"
    def flow(o, kind, **k):
        o.modifiers.new("fluid", "FLUID"); o.modifiers["fluid"].fluid_type = "FLOW"; w = o.modifiers["fluid"].flow_settings; w.flow_type = kind; w.flow_behavior = "INFLOW"; w.surface_distance = .6; w.volume_density = 1.; [setattr(w, a, v) for a, v in k.items()]; return w
    def wall(o): o.modifiers.new("fluid", "FLUID"); o.modifiers["fluid"].fluid_type = "EFFECTOR"; e = o.modifiers["fluid"].effector_settings; e.effector_type = "COLLISION"; e.surface_distance = .3; e.use_plane_init = False
    # the fire: tongues along the inner ends of the logs, each with a will of its own; oil that spills in the toss makes it leap
    for i in range(8):
        a, k = i * 2.399 + .4, .215 * math.sqrt((i + .3) / 8); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(k * math.cos(a), k * math.sin(a), .135 + .03 * r.random())); o = bpy.context.object; o.scale = (r.uniform(.030, .050), r.uniform(.030, .050), .024); w = flow(o, "FIRE", density=0., temperature=1.6, use_initial_velocity=True, velocity_coord=(0, 0, .6)); ph = r.uniform(0, 6.28, 4); sp = r.uniform(.5, 1.6, 4)
        for f in range(1, last + 1, 3): k = f - 1 - WARM; leap = float(act.ease(k, 9, 14) * act.ease(k, 38, 20)); w.fuel_amount = max(0., 1.15 + .55 * sum(math.sin(f / act.FPS * 6.28 * s_ + p) for s_, p in zip(sp, ph)) / 2 + 1.9 * leap); w.keyframe_insert("fuel_amount", frame=f)
    pan = lathe("pan", [(.0005, 0.), (.300, 0.), (.345, .045), (.398, .118), (.375, .130), (.350, .096), (.315, .062), (.0005, .062)]); wall(pan); key(pan, at, every)
    ring = lathe("ring", [(.36, .0), (.50, .0), (.47, .17), (.40, .17)]); wall(ring)
    # steam in wisps, wherever the oil happens to boil
    for i in range(16):
        a, k = i * 2.399, .27 * math.sqrt((i + .5) / 16); b, fc = (np.array(q) for q in (([(.034 * math.cos(t), .034 * math.sin(t), z) for z in (0, .012) for t in np.arange(8) * math.pi / 4]), 0)); o = mesh("wisp", b, [tuple(range(8))[::-1], tuple(range(8, 16))] + [(j, (j + 1) % 8, (j + 1) % 8 + 8, j + 8) for j in range(8)]); off = np.eye(4); off[:3, 3] = (k * math.cos(a), k * math.sin(a), .082); w = flow(o, "SMOKE", temperature=.9, use_initial_velocity=True, velocity_coord=(0, 0, .25)); key(o, lambda f: at(f) @ off, every); ph = r.uniform(0, 6.28, 3); sp = r.uniform(.15, .9, 3)
        for f in range(1, last + 1, 3): k_ = f - 1 - WARM; w.density = max(0., .20 + .62 * sum(math.sin(f / act.FPS * 6.28 * s_ + p) for s_, p in zip(sp, ph)) / 1.5 + 1.1 * float(act.ease(k_, 8, 14) * act.ease(k_, 44, 22))); w.keyframe_insert("density", frame=f)
    bpy.ops.object.effector_add(type="WIND", location=(-2, .4, .6), rotation=(0, math.pi / 2, -.25)); bpy.context.object.field.strength = .30; bpy.ops.object.effector_add(type="TURBULENCE", location=(0, 0, .7)); f = bpy.context.object.field; f.strength = .55; f.size = .42; f.flow = 0.
    bpy.context.view_layer.update(); S.frame_set(1); bpy.context.view_layer.objects.active = d; [o.select_set(o is d) for o in S.objects]; t = time.time()
    with bpy.context.temp_override(object=d, active_object=d, selected_objects=[d]): print("bake", bpy.ops.fluid.bake_all(), "%.0f s" % (time.time() - t))
    fs = sorted(os.listdir(cache + "/data")); print(len(fs), "frames", fs[:2], fs[-1:], sum(os.path.getsize(cache + "/data/" + f) for f in fs) // 1024 ** 2, "MB")
{"fries": fries, "fire": fire}[A["stage"]]()
