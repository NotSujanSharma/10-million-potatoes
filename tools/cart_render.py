"""Photographs the Fry Cart where it stands: in the whole yard, by the road (NIGHT=road.blend), on the Moon (MOON=moon.blend) or in heaven (HEAVEN=heaven.blend), from where the game looks.
So its enamel and steel mirror the real place, its wheels stand on the real ground, and grass and stones that are in front of them are in front of them. DEVICE=OPTIX (or CUDA, HIP, ONEAPI) renders on a graphics card.
blender -b yard.blend -P tools/cart_render.py -- art=/tmp/cart/art sims=/tmp/deepfryer out=/tmp/cart/yard/plate/ mode=plate      its corner: empty, and with its shadow and its light on the ground, wherever it rolls
... out=/tmp/cart/yard/layer/ mode=layer frames=0:432 [spp=64]      the film: the whole cart, with nothing behind it
... mode=all frames=0,280 [view=game|close|front|left|top|under|wide] [px=2343]      everything, for looking at.      Frames 0..WORK-1 are the round, LOOK follows it."""
import bpy, sys, os, math, time, json, numpy as np
os.environ["WHO"] = "cart"
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import cart_act as act, cart_set as cs, deepfryer_act as df, deepfryer_sim as sim, timmy_light as tl, timmy_render as tr
S = bpy.context.scene; PX = tr.PX; NIGHT, MOON, HEAVEN = bool(tl.NIGHT), bool(tl.MOON), bool(tl.HEAVEN)
# its corner of the picture: left and top in tangents, and how many dots at full size. There has to be room for its shadow, and by the road for its light
CORNER = (.020, .330, 1240, 760) if NIGHT else (.090, .310, 1560, 700) if MOON else (-.560, .300, 2360, 900) if HEAVEN else (.110, .330, 1360, 640)
SOLID = ("under", "slabs", "steps", "field", "lot", "road", "puddles", "ground_near", "floor", "floor_gold", "floor_onyx", "grout")
def stand():
    """The cart on the ground as it really is there: four wheels on it, however uneven. Returns where its own space is."""
    M = tl.place(); dg = bpy.context.evaluated_depsgraph_get(); P = []
    for x, y in ((act.AXLE, -act.TREAD), (act.AXLE, act.TREAD), (act.CAST, -.255), (act.CAST, .255)):
        w = M @ Vector((x, y, 0)); o = Vector((w.x, w.y, .9)); z = None
        for _ in range(400):
            ok, p, n, _i, ob, _m = S.ray_cast(dg, o, Vector((0, 0, -1)))
            if not ok: break
            if ob.name.split(".")[0] in SOLID: z = p.z; break
            o = p - Vector((0, 0, .0004))
        P.append((w.x, w.y, z if z is not None else 0.))
    P = np.array(P); c = P.mean(0); k = np.linalg.lstsq(np.c_[P[:, :2] - c[:2], np.ones(4)], P[:, 2], rcond=None)[0]; up = Vector((-k[0], -k[1], 1)).normalized(); turf = 0. if NIGHT or MOON or HEAVEN else .012      # wheels press the grass down, but not away
    q = Vector((0, 0, 1)).rotation_difference(up).to_matrix(); at = tl.AT; z = float(k[2] + k[0] * (at.x - c[0]) + k[1] * (at.y - c[1])) + turf - (.012 if MOON else 0.); print("STANDS", P[:, 2].round(3).tolist(), "tilt %.2f %.2f degrees, at" % (math.degrees(k[0]), math.degrees(k[1])), round(z, 4), flush=True)
    return Matrix.Translation((at.x, at.y, z)) @ q.to_4x4() @ Matrix.LocRotScale(None, Matrix.Rotation(tl.TURN, 3, "Z"), Vector((tl.BIG,) * 3))
def spot(M, p): e = (Vector((1.65, 0, 1.72)) - tr.EYE).to_track_quat("-Z", "Y").to_matrix().transposed() @ (M @ Vector(p) - tr.EYE); return e.x / -e.z, e.y / -e.z
def box(M):                                     # what the film has to hold
    U0, V1, W, H = CORNER; R = act.REACH + .08; p = [spot(M, (act.POLE[0] + R * math.cos(a), act.POLE[1] + R * math.sin(a), z)) for a in np.linspace(0, 2 * math.pi, 24) for z in (act.RIM + .02, act.RIM - .17)] + [spot(M, q) for q in ((act.POLE[0] - .05, act.POLE[1], act.APEX + .15), (act.LONG / 2 + .43, -.30, .97), (act.LONG / 2 + .43, .30, .97), (-act.LONG / 2 - .17, act.DEEP / -2, 1.2), (act.AXLE - .29, -act.TREAD - .07, -.03), (act.AXLE + .3, -act.TREAD - .08, -.03), (act.CAST + .28, -.36, -.03), (act.AXLE - .29, act.TREAD, -.01))]
    q = np.array(p); lo, hi = q.min(0), q.max(0); x0, x1, y0, y1 = int((lo[0] - U0) * PX) - 6, int((hi[0] - U0) * PX) + 6, int((V1 - hi[1]) * PX) - 6, int((V1 - lo[1]) * PX) + 6; x1 += -(x1 - x0) % 4; y1 += -(y1 - y0) % 4; return x0, y0, x1, y1
def vapour(k):                                  # the steam over the vat on the right in the deep fryer's cloud; under the umbrella it thins out
    m = bpy.data.materials.new("gas"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; a = N("ShaderNodeAttribute"); a.attribute_name = "density"; sp = N("ShaderNodeSeparateXYZ"); L(N("ShaderNodeTexCoord").outputs["Object"], sp.inputs[0])
    def ramp(v, x0, x1): r = N("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs[1].default_value, r.inputs[2].default_value = x0, x1; L(v, r.inputs[0]); return r.outputs[0]
    def mul(x, y):
        n = N("ShaderNodeMath"); n.operation = "MULTIPLY"
        for i, v in enumerate((x, y)): L(v, n.inputs[i]) if hasattr(v, "node") else setattr(n.inputs[i], "default_value", v)
        return n.outputs[0]
    q = N("ShaderNodeMath"); q.operation = "SUBTRACT"; L(a.outputs["Fac"], q.inputs[0]); q.inputs[1].default_value = .008; z = N("ShaderNodeMath"); z.operation = "MAXIMUM"; L(q.outputs[0], z.inputs[0]); z.inputs[1].default_value = 0.; x, y, h = sp.outputs; o = N("ShaderNodeVectorMath"); o.inputs[1].default_value = sim.LO; L(sp.inputs[0].links[0].from_socket, o.inputs[0]); L(o.outputs[0], sp.inputs[0])      # the cloud is measured from its corner
    v = N("ShaderNodeVolumeScatter"); v.inputs["Color"].default_value = (.985, .985, .985, 1); v.inputs["Anisotropy"].default_value = .35; L(mul(mul(z.outputs[0], mul(mul(ramp(h, 1.92, 1.42), ramp(x, .95, .50)), ramp(x, -.02, .06))), k), v.inputs["Density"]); L(v.outputs[0], N("ShaderNodeOutputMaterial").inputs["Volume"]); return m
class Film:
    def __init__(s, A):
        s.M = stand(); s.c = cs.Cart(A["art"], A["sims"], NIGHT, MOON); c = s.c; s.sims = A["sims"]; s.fog = vapour(float(A.get("steam", 13.))); s.vol = None; e = lambda n, up=None, m=None: s.empty(n, up, m); s.root = e("root"); s.root.matrix_world = s.M; s.e = {"still": s.root}; s.rest = {}
        def hang(name, up, m=np.eye(4)): s.e[name] = e(name, s.e.get(up, s.root)); s.rest[name] = np.asarray(m, float)
        at = lambda *p: act.mat(at=p); hang("body", "root"); hang("canopy", "body", at(act.POLE[0], act.POLE[1], 0)); hang("rack", "body", at(act.WARM[0], act.WARM[1], 0)); hang("pin", "body", at(*c.spin)); hang("bell", "body", at(*c.hang)); hang("clapper", "bell"); hang("well", "body", act.well())
        for i, y in enumerate((-1, 1)): hang("wheel%d" % i, "body", at(act.AXLE, y * act.TREAD, act.BIGR)); hang("caster%d" % i, "body", at(act.CAST, y * .255, 0)); hang("small%d" % i, "caster%d" % i, at(-.026, 0, act.SMALL))
        for i, p in enumerate(c.bulbs): hang("bulb%d" % i, "canopy", at(*p))
        for o in [q for k in c.spare for q in k.o]: o.hide_render = True
        for g, os_ in c.g.items():
            for o in os_: m = o.matrix_world.copy(); o.parent = s.e[g]; o.matrix_parent_inverse = Matrix(); o.matrix_basis = m
        s.loose = c.basket.all; s.fluid = [c.oil.o, c.oil.foam.o, c.drops.o]
        for o in s.loose + s.fluid: o.parent = s.e["well"]; o.matrix_parent_inverse = Matrix(); o.rotation_mode = "QUATERNION"
        s.all = [o for g in c.g.values() for o in g] + s.loose + s.fluid; k = float(A.get("heat", 2.2 if not NIGHT else 2.6)); c.heat.data.energy = k
        c.power = float(A.get("bulb", c.power))
        bpy.context.view_layer.update()
    def empty(s, n, up=None, m=None): o = bpy.data.objects.new("cart_" + n, None); S.collection.objects.link(o); o.parent = up; o.rotation_mode = "QUATERNION"; return o
    def moves(s, clip, k):                       # every joint, on a frame that may be a broken number
        T = act.turn; Y, X, Z = [0, 1, 0], [1, 0, 0], [0, 0, 1]; r = act.mat; w = -act.wheel(clip, k); d = {"body": act.body(clip, k), "canopy": r(T(X, 0) if 0 else np.eye(3)), "rack": r(T(Z, act.rack(clip, k))), "pin": r(T(Y, act.pinwheel(clip, k))), "bell": r(T(Y, act.bell(clip, k))), "clapper": r(T(Y, act.clapper(clip, k)), about=(0, 0, -.014)), "well": np.eye(4)}
        c = act.canopy(clip, k); P = np.eye(4); P[:3, 3] = [act.POLE[0], act.POLE[1], 0]; d["canopy"] = np.linalg.inv(P) @ c @ P
        for i in (0, 1): d["wheel%d" % i] = r(T(Y, -w)); a, b = act.caster(i, clip, k); d["caster%d" % i] = r(T(Z, a)); d["small%d" % i] = r(T(Y, b))
        for i in range(len(s.c.bulbs)): a, b = act.bulb(i, clip, k); d["bulb%d" % i] = r(T(X, a) @ T(Y, b))
        return d
    def pose(s, o, m, f):
        l, q, sc = Matrix(np.asarray(m).tolist()).decompose(); o.location, o.scale = l, sc; q = -q if o.rotation_quaternion.dot(q) < 0 else q; o.rotation_quaternion = q; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
    def show(s, clip, k, gas=True):
        c = s.c; fc, fk = act.fry(clip, k) if clip == "work" or k >= act.LEAD else ("work", k); S.frame_set(100); c.blow(clip, k); c.shine(clip, k); c.oil.show(fc, fk); c.drops.show(fc, fk)
        for f, e in ((99, -1.), (100, 0.), (101, 1.)):       # the shutter is open for a moment
            for n, m in s.moves(clip, k + e).items(): s.pose(s.e[n], s.rest[n] @ m, f)
            for o, m in zip(s.loose, c.basket.at(fc, fk + e)): s.pose(o, m, f)
        if s.vol: d = s.vol.data; bpy.data.objects.remove(s.vol); bpy.data.volumes.remove(d); s.vol = None
        path = s.sims + "/gas/data/fluid_data_%04d.vdb" % (1 + sim.WARM + df.LOOK + act.when(clip, k))
        if gas and os.path.exists(path): v = bpy.data.volumes.new("gas"); v.filepath = path; v.grids.load(); v.materials.append(s.fog); v.render.space = "OBJECT"; s.vol = bpy.data.objects.new("gas", v); S.collection.objects.link(s.vol); s.vol.matrix_world = s.M @ Matrix(act.well().tolist()) @ Matrix.Translation(Vector(sim.LO.tolist()))
def clip_of(n): return ("work", n) if n < act.WORK else ("look", n - act.WORK)
VIEWS = {"close": ((-.9, -3.1, 1.75), (0, 0, .98), 36), "front": ((0, -4.2, 1.35), (0, 0, .98), 30), "left": ((-3.2, -2.4, 1.5), (0, 0, .95), 34), "top": ((-.35, -1.75, 1.60), (.02, 0, 1.02), 42), "under": ((-1.2, -2.0, .50), (0, 0, .35), 44), "wide": ((-2.2, -5.5, 2.4), (.3, 0, .8), 44), "panel": ((-.3, -2.2, .95), (0, 0, .66), 36)}
def run():
    A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); mode = A.get("mode", "all"); t0 = time.time(); U0, V1, W, H = CORNER; win = (U0, U0 + W / PX, V1 - H / PX, V1); px = float(A.get("px", PX)); spp = int(A.get("spp", 64)); out = A["out"]; yard = [o for o in S.objects]
    tl.balance(S); S.render.film_transparent = False; k = Film(A); x0, y0, x1, y1 = box(k.M); print("AT box", x0, y0, x1 - x0, y1 - y0, "window", [round(v, 4) for v in win], "feet", [round(v, 3) for v in spot(k.M, (0, act.DEEP / -2, 0))], flush=True); print("STAND", [round(v, 5) for r in k.M for v in r], flush=True)
    if mode == "layer": open(out + "at.txt", "w").write(json.dumps({"corner": CORNER, "box": (x0, y0, x1 - x0, y1 - y0), "stand": [round(v, 6) for r in k.M for v in r]}))
    def finish(): S.cycles.max_bounces = 10; S.cycles.glossy_bounces = 5; S.cycles.transmission_bounces = 4; S.cycles.transparent_max_bounces = 16; S.cycles.volume_bounces = 1; S.cycles.diffuse_bounces = 3; S.cycles.volume_max_steps = 256; S.render.use_persistent_data = True
    if mode == "plate":
        tr.aim(S, win); tr.film(S, spp, px, win, .005); finish(); S.cycles.denoising_prefilter = "ACCURATE"; k.show("work", 0, gas=False); ground = k.c.g["still"]
        for name in A.get("only", "empty," + ",".join("plate%d" % i for i in range(len(act.SLIDES)))).split(","):      # its shadow, wherever it rolls
            if os.path.exists(out + name + ".exr"): continue
            if name != "empty": v = act.SLIDES[int(name[-1])]; act.roll = lambda clip, k: v; k.show("work", 0, gas=False)
            [setattr(o, "hide_render", name == "empty") for o in k.all]; [setattr(o, "visible_camera", o in ground) for o in k.all]; t1 = time.time(); tl.exr(S, out + name + ".exr", True); bpy.ops.render.render(write_still=True); print("picture %s in %.0f s" % (name, time.time() - t1), flush=True)
        return
    if A.get("blur") != "all": [setattr(o.cycles, "use_motion_blur", False) for o in yard]      # what stands still need not be asked
    S.render.use_motion_blur = A.get("blur") != "none"; S.render.motion_blur_shutter = .30
    if mode == "layer":
        w = (U0 + x0 / PX, U0 + x1 / PX, V1 - y1 / PX, V1 - y0 / PX); tr.aim(S, w); tr.film(S, spp, px, w, float(A.get("noise", .012))); S.render.film_transparent = True; [setattr(o, "is_holdout", True) for o in yard if o.type != "LIGHT"]; [setattr(o, "visible_camera", False) for o in k.c.g["still"]]
    elif A.get("view", "game") == "game": tr.aim(S, win); tr.film(S, spp, px, win)
    elif A["view"] == "film": w = (U0 + x0 / PX, U0 + x1 / PX, V1 - y1 / PX, V1 - y0 / PX); tr.aim(S, w); tr.film(S, spp, px, w)
    else: e, t, fov = VIEWS[A["view"]]; cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); S.collection.objects.link(co); S.camera = co; e, t = k.M @ Vector(e), k.M @ Vector(t); co.location = e; co.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler(); cam.angle = math.radians(fov); cam.clip_end = 9000; tr.film(S, spp, px, (0, 1, 0, float(A.get("tall", 1.))))
    finish(); a, _, b = A["frames"].partition(":"); todo = range(int(a), int(b)) if b else [int(q) for q in a.split(",")]
    for n in todo[::int(A.get("step", 1))]:
        if b and os.path.exists(out + "%03d.exr" % n): continue            # so that it can be stopped and started again
        t1 = time.time(); k.show(*clip_of(n), gas=A.get("gas") != "none"); t2 = time.time()
        if mode == "layer": tl.exr(S, out + "part%s.exr" % a); S.render.image_settings.color_mode = "RGBA"; bpy.ops.render.render(write_still=True); os.replace(out + "part%s.exr" % a, out + "%03d.exr" % n)
        else: S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = 0. if NIGHT else .6; f = S.render.image_settings; f.media_type = "IMAGE"; f.file_format = "PNG"; S.render.filepath = out + "%s%03d.png" % (A.get("name", ""), n); bpy.ops.render.render(write_still=True)
        print("picture %d in %.1f s, %.1f of it posing (%.0f s in all)" % (n, time.time() - t1, t2 - t1, time.time() - t0), flush=True)
if __name__ == "__main__" and "cart_render" in " ".join(sys.argv): run()
