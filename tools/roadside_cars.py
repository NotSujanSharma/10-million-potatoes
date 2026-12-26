"""What drives along the road at night: a pickup and a delivery van of the fifties, and the film of them passing by.
blender -b road.blend -P tools/roadside_cars.py -- show=/tmp/car.png who=pickup s=60            a quick look
blender -b road.blend -P tools/roadside_cars.py -- film=/tmp/cars who=pickup way=1 part=0/2      the raw pictures, frame by frame
Every frame is three pictures: the car where it is, with the road below it (<n>_body), the car alone as a white shape, which also finds its
reflection and its shadow (<n>_mask), and what its headlights do to the place, small (<n>_light). plan() says where the car is in which frame."""
import sys, os, json, time; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, math, numpy as np
from mathutils import Vector, Matrix
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else {}
S = bpy.context.scene; ME = bpy.data.meshes
SCALE = 1.14; LANE = 1.88; PXB, PXL = 940., 280.
EYE = np.array([1.65, -9.75, 5.35]); PITCH = math.atan2(3.63, 9.75)

# ------------------------------------------------------------------ the road, as tools/roadside.py laid it
_v = np.empty(len(ME["road"].vertices) * 3, np.float32); ME["road"].vertices.foreach_get("co", _v); _v = _v.reshape(-1, 21, 3); MID = _v[:, 10].astype(float); LEN = np.r_[0, np.cumsum(np.linalg.norm(np.diff(MID, axis=0), axis=1))]
def road_at(s): return np.array([np.interp(s, LEN, MID[:, i]) for i in range(3)])
_n = int(np.argmax(MID[:, 0]))
def s_of(x): return float(np.interp(x, MID[:_n, 0], LEN[:_n]))      # before the road turns back
def pose(s, way):      # way 1: from the left and away into the hills, on our side; way -1: out of the hills and off to the left
    p, d = road_at(s), road_at(s + .8) - road_at(s - .8); d /= np.linalg.norm(d); r = np.array([d[1], -d[0], 0]); r /= np.linalg.norm(r); return p + r * LANE * (1 if way > 0 else -1) + (0, 0, .012), d * way
def tangents(P): q = np.atleast_2d(P) - EYE; f = q[:, 1] * math.cos(PITCH) - q[:, 2] * math.sin(PITCH); return np.stack([q[:, 0] / f, (q[:, 1] * math.sin(PITCH) + q[:, 2] * math.cos(PITCH)) / f, f], 1)
def plan(way):
    """Frames where the picture changes by about the same amount from one to the next."""
    s, out = s_of(-37.5), []
    while s < LEN[-1] - 6:
        p, d = pose(s, way); u, v, f = tangents(p)[0]; out.append(round(s, 3)); s += min(1.55 * max(1., (f / 21.) ** 1.15), 9.)
        if f > 235: break
    return out[::way]
TALL = dict(pickup=2.05, van=2.72)
def corners(s, way, L=5.6, W=2.2, H=TALL[A.get("who", "pickup")]):
    p, d = pose(s, way); r = np.cross(d, (0, 0, 1)); return np.array([p + d * a * L / 2 * SCALE + r * b * W / 2 * SCALE + np.array([0, 0, c * H * SCALE]) for a in (-1, 1) for b in (-1, 1) for c in (-.62, 1)])      # as far below the road as above: the reflection
def frame_of(s, way):
    t = tangents(corners(s, way)); m = .006 + .05 * (t[:, 0].max() - t[:, 0].min()); body = [t[:, 0].min() - m, t[:, 0].max() + m, t[:, 1].min(), t[:, 1].max() + m * .6]
    p, d = pose(s, way); c = tangents(p)[0]; reach = np.array([tangents(p + d * a + np.cross(d, (0, 0, 1)) * b)[0] for a, b in ((-8, 0), (4, -4), (4, 4), (17, -5), (17, 5), (32, -5), (32, 5))]); reach = reach[reach[:, 2] > 5]
    light = [max(reach[:, 0].min() - .05, -1.72), min(reach[:, 0].max() + .05, 1.72), max(min(reach[:, 1].min(), c[1]) - .05, -.24), min(reach[:, 1].max() + 90 / PXL / max(1., c[2] / 21.) + .02, .5)]
    return dict(s=s, at=[float(c[0]), float(c[1]), float(c[2])], place=[float(q) for q in p], ahead=[float(q) for q in d], body=[float(q) for q in body], light=[float(q) for q in light])

# ------------------------------------------------------------------ the cars. x to the right, y ahead, z up
def build(who):
    from yard_lib import Heap, Mat, unit, PI, link, rgb, plain, R
    col = bpy.data.collections.new("car"); S.collection.children.link(col); objs = []
    def put(h, name, mat, smooth=True, group=None):
        o = h.put(name, mat, smooth, col)
        if smooth: o.data.shade_auto_smooth(angle=math.radians(38)) if hasattr(o.data, "shade_auto_smooth") else None
        if group: o.lightgroup = group
        objs.append(o); return o
    def paint(name, c):
        m = Mat(name); p = m.obj(); dust = m.fit(m.math("ADD", m.n("SeparateXYZ", Vector=p).outputs[2], m.math("MULTIPLY", m.noise(p, 3., 5.), .5)), 1.05, .45, 0., .55); q = m.mix(c, "4a4036", dust); return m.done(m.pbr(q, m.math("ADD", .28, m.math("MULTIPLY", dust, .5)), Coat_Weight=m.math("SUBTRACT", 1., dust), Coat_Roughness=.05))
    c1, c2 = dict(pickup=("2f7f86", "e9e2cf"), van=("b3271f", "ece3cd"))[who]; P, P2 = paint("carpaint", c1), paint("carpaint2", c2); m = Mat("carchrome"); CH = m.done(m.pbr("d5d7d8", .12, Metallic=1.)); BLK = plain("carblack", "0b0b0c", .55); TY = plain("cartyre", "141415", .8); WW = plain("whitewall", "bdb8aa", .7)
    m = Mat("carglass"); GL = m.done(m.n("MixShader", i0=m.math("ADD", m.math("MULTIPLY", m.n("LayerWeight", Blend=.5).outputs[1], .75), .10, clamp=True), i1=m.n("BsdfTransparent", Color="3a4644").outputs[0], i2=m.n("BsdfGlossy", Color="ffffff", Roughness=.02).outputs[0]).outputs[0])
    def glow(name, c, k): m = Mat(name); p = m.n("LightPath"); m.done(m.n("Emission", Color=c, Strength=m.math("MULTIPLY", m.math("MAXIMUM", p.outputs["Is Camera Ray"], p.outputs["Is Glossy Ray"]), k)).outputs[0]); m.m.cycles.emission_sampling = "NONE"; return m.m
    def loft(h, rows, nu=28, x=0., cap=True):
        """Rows of (y, half width, bottom, top, squareness) along the car become a rounded skin."""
        rows = np.array(rows, float); t = np.linspace(0, len(rows) - 1, (len(rows) - 1) * 5 + 1); i = np.clip(t.astype(int), 0, len(rows) - 2); f = (t - i)[:, None]; f = f * f * (3 - 2 * f) * .5 + f * .5; r = rows[i] * (1 - f) + rows[i + 1] * f; a = np.linspace(0, 2 * PI, nu, endpoint=False); V = []
        for y, w, b, tp, n in r: c, s = np.cos(a), np.sin(a); e = 2 / n; V.append(np.stack([x + np.sign(c) * np.abs(c) ** e * w, np.full(nu, y), (b + tp) / 2 + np.sign(s) * np.abs(s) ** e * (tp - b) / 2], 1))
        V = np.concatenate(V); k = np.arange(nu); n = len(r); F = [np.concatenate([np.stack([j * nu + k, j * nu + (k + 1) % nu, (j + 1) * nu + (k + 1) % nu, (j + 1) * nu + k], 1)[:, ::-1] for j in range(n - 1)])]
        if cap: m_ = [V[:nu].mean(0), V[-nu:].mean(0)]; V = np.vstack([V, m_]); F.append(np.concatenate([np.stack([np.full(nu, n * nu), k, (k + 1) % nu], 1), np.stack([np.full(nu, n * nu + 1), (n - 1) * nu + (k + 1) % nu, (n - 1) * nu + k], 1)]))
        h.add(V, F)
    AX = (1.52, -1.30); WR = .37; TW = .74
    # nose, cab, wings
    b = Heap(); loft(b, [(2.42, .30, .62, 1.06, 2.6), (2.34, .46, .55, 1.17, 2.8), (2.10, .55, .52, 1.25, 3.), (1.5, .63, .50, 1.31, 3.2), (.92, .72, .48, 1.36, 3.4), (.70, .76, .46, 1.38, 3.6)]); loft(b, [(.86, .80, .42, 1.34, 5), (.74, .88, .40, 1.38, 5), (-.10, .90, .40, 1.40, 5), (-.52, .88, .42, 1.40, 5), (-.60, .80, .44, 1.36, 5)])
    for s in (-1, 1):
        loft(b, [(2.44, .10, .58, .80, 2.4), (2.36, .20, .50, .97, 2.4), (2.12, .25, .46, 1.04, 2.5), (1.7, .26, .52, 1.06, 2.5), (1.25, .25, .46, .98, 2.5), (.85, .20, .38, .78, 2.6), (.55, .12, .34, .55, 2.8)], 20, s * .70)
        b.box((.26, 1.55, .05), (s * .84, -.02, .37), bev=.02)
    put(b, "body", P); r = Heap(); loft(r, [(.40, .60, 1.72, 1.80, 3.4), (.28, .70, 1.66, 1.88, 3.6), (-.10, .74, 1.60, 1.92, 3.8), (-.42, .72, 1.62, 1.88, 3.8), (-.56, .62, 1.66, 1.78, 3.6)]); put(r, "roof", P2)
    pl = Heap()
    for s in (-1, 1): pl.tube([(s * .80, .68, 1.33), (s * .71, .36, 1.74)], .036, 8); pl.tube([(s * .83, -.50, 1.35), (s * .73, -.50, 1.72)], .055, 8); pl.tube([(s * .845, .10, 1.36), (s * .755, .06, 1.74)], .022, 8)
    put(pl, "pillars", P2); g = Heap(); g.add([(-.77, .66, 1.35), (.77, .66, 1.35), (.68, .35, 1.75), (-.68, .35, 1.75), (-.8, -.545, 1.36), (.8, -.545, 1.36), (.69, -.51, 1.74), (-.69, -.51, 1.74)] + [(s * k, y, z) for s in (-1, 1) for k, y, z in ((.825, .64, 1.35), (.825, -.48, 1.35), (.735, -.46, 1.74), (.72, .36, 1.74))], np.array([[0, 1, 2, 3], [5, 4, 7, 6], [8, 9, 10, 11], [13, 12, 15, 14]])); put(g, "glass", GL, False); q = Heap(); q.box((1.35, .5, .4), (0, -.28, 1.0), bev=.08); q.box((1.3, .16, .36), (0, -.42, 1.30), bev=.06); a = np.linspace(0, 2 * PI, 25); q.tube(np.stack([-.36 + .18 * np.cos(a), .30 - .06 * np.sin(a), 1.32 + .17 * np.sin(a)], 1), .013, 6, cap=False); q.box((1.45, .12, .16), (0, .58, 1.30), bev=.04); q.box((1.3, 4.3, .16), (0, 0, .42)); put(q, "inside", BLK)
    # bumpers, grille, trim
    c = Heap()
    for y, z in ((2.62, .50), (-2.52, .52)): t = np.linspace(-1, 1, 15); sgn = 1 if y > 0 else -1; c.tube(np.stack([t * .92, y - sgn * .16 * t ** 4, np.full(15, z)], 1), .062, 10); [c.box((.05, .16, .16), (s * .5, y - sgn * .06, z), bev=.02) for s in (-1, 1)]
    for i in range(5): z = .66 + i * .082; w = .37 + .03 * i; t = np.linspace(-1, 1, 9); c.tube(np.stack([t * w, 2.455 - .10 * t ** 2 - .012 * i, np.full(9, z)], 1), .017, 6)
    for s in (-1, 1): a = np.linspace(0, 2 * PI, 21); c.tube(np.stack([s * .70 + .115 * np.cos(a), np.full(21, 2.425), .82 + .115 * np.sin(a)], 1), .018, 6, cap=False); c.tube([(s * .91, .52, .98), (s * .95, .30, .98)], .013, 6); c.tube([(s * .86, .62, 1.32), (s * 1.02, .68, 1.45)], .010, 6); c.box((.14, .03, .16), (s * 1.05, .68, 1.50), bev=.012)
    c.tube([(0, 2.30, 1.19), (0, .92, 1.375)], .012, 6); put(c, "chrome", CH)
    if who == "pickup":
        d = Heap()
        for s in (-1, 1): d.box((.055, 1.82, .50), (s * .70, -1.56, .86), bev=.02); d.tube([(s * .70, -.66, 1.12), (s * .70, -2.47, 1.12)], .036, 10); loft(d, [(-.62, .10, .40, .62, 2.6), (-.85, .19, .44, .92, 2.5), (-1.3, .24, .50, 1.02, 2.5), (-1.8, .21, .44, .92, 2.5), (-2.15, .10, .40, .62, 2.6)], 20, s * .80)
        d.box((1.40, .05, .50), (0, -.66, .86), bev=.01); d.box((1.40, .055, .50), (0, -2.46, .86), bev=.02); d.box((1.15, .02, .26), (0, -2.495, .87), bev=.01); d.box((1.38, 1.8, .04), (0, -1.56, .66)); put(d, "bed", P); sk = Heap()
        for x, y, z, a in ((-.32, -1.0, .98, .2), (.33, -1.1, .97, 1.3), (-.30, -1.62, .97, 2.2), (.30, -1.72, .98, .7), (.02, -1.34, 1.24, 1.)): u_, v_ = 18, 10; sk.grid(lambda u, v: (x + np.cos(u * 2 * PI + a) * np.sin(v * PI) ** .7 * .33, y + np.sin(u * 2 * PI + a) * np.sin(v * PI) ** .7 * .25, z - np.sign(np.cos(v * PI)) * np.abs(np.cos(v * PI)) ** .8 * .20), u_, v_)
        m = Mat("sack"); put(sk, "sacks", m.done(m.pbr(m.mix("8d7650", "6c5638", m.noise(m.obj(), 6., 5.)), .95, m.bump(m.noise(m.obj(), 60., 3.), .012)))); lx, lz, by = .66, .72, -2.50
    else:
        d = Heap(); d.box((1.86, 2.62, 1.92), (0, -1.36, 1.56), bev=.10); d.box((1.7, 2.7, .12), (0, -1.34, .56)); put(d, "box", P2, False); e = Heap(); e.box((1.875, 2.635, .16), (0, -1.36, .98), bev=.08); e.box((1.875, 2.635, .05), (0, -1.36, 2.36), bev=.02); [loft(e, [(-.75, .10, .40, .62, 2.6), (-.9, .16, .42, .84, 2.5), (-1.3, .19, .48, .92, 2.5), (-1.7, .16, .42, .84, 2.5), (-1.9, .10, .40, .62, 2.6)], 20, s * .82) for s in (-1, 1)]; put(e, "band", P); h = Heap(); [h.box((.03, .02, 1.6), (x, -2.68, 1.55)) for x in (-.82, 0, .82)]; h.box((.05, .05, .2), (.1, -2.70, 1.4), bev=.01); put(h, "doors", CH, False)
        f = bpy.data.fonts.load(os.path.join(HERE, "..", "fonts", "texgyrebonum-bolditalic.otf")); from_ = plain("lettering", c1, .4)
        for s in (-1, 1):
            for tx, sz, z in (("Fresh Spuds", .40, 1.84), ("DAY & NIGHT", .20, 1.42)): k = bpy.data.curves.new("t", "FONT"); k.body = tx; k.font = f; k.size = sz; k.align_x = k.align_y = "CENTER"; k.extrude = .002; o = bpy.data.objects.new("letters", k); col.objects.link(o); k.materials.append(from_); o.location = (s * .938, -1.36, z); o.rotation_euler = (PI / 2, 0, s * PI / 2); objs.append(o)
        ml = Heap(); [ml.box((.07, .05, .04), (x, y, 2.545), bev=.01) for x in (-.8, -.27, .27, .8) for y in (-.09, )]; [ml.box((.03, .06, .04), (s * .945, y, 2.40), bev=.008) for s in (-1, 1) for y in (-.25, -1.36, -2.5)]; put(ml, "markers", glow("amber", "ff8a1f", 2.6), False, "car"); mr = Heap(); [mr.box((.07, .03, .04), (x, -2.69, 2.42), bev=.01) for x in (-.27, 0, .27)]; put(mr, "markersred", glow("redmark", "ff1a10", 2.4), False, "car"); lx, lz, by = .78, .72, -2.70
    # wheels at speed: nothing on them that would show the turning
    w, ww, hc = Heap(), Heap(), Heap(); turn = np.array([[0, 0, 1.], [0, 1, 0], [-1., 0, 0]])
    for y in AX:
        for s in (-1, 1):
            for h, prof in ((w, [(.20, -.10), (.33, -.11), (.365, -.07), (WR, 0), (.365, .07), (.33, .11), (.20, .10)]), (ww, [(.225, .104), (.30, .1165), (.302, .112)]), (hc, [(0, .115), (.07, .118), (.11, .100), (.16, .098), (.20, .112), (.222, .108), (.222, .06)])): h.xf = (turn * np.array([[s], [1], [1]]), (s * TW, y, WR)); h.lathe(prof, k=36)
    put(w, "tyres_", TY); put(ww, "white", WW); put(hc, "caps", CH)
    # lamps
    l = Heap(); [l.grid(lambda u, v, s=s: (s * .70 + np.cos(u * 2 * PI) * v * .10, 2.425 + .035 * (1 - v ** 2), .82 + np.sin(u * 2 * PI) * v * .10), 21, 6) for s in (-1, 1)]; put(l, "headlamps", glow("head", "ffe6b0", 26.), True, "car"); t = Heap(); [t.lathe([(0, .02), (.045, .015), (.055, 0), (.05, -.01)], k=16) for _ in ()]; [t.box((.11, .03, .09), (s * lx, by - .02, lz), bev=.012) for s in (-1, 1)]; put(t, "taillamps", glow("tail", "ff1208", 5.), False, "car")
    root = bpy.data.objects.new("car", None); col.objects.link(root); lights = []
    for o in objs: o.parent = root
    def lamp(kind, at, aim, e, c, **k):
        L = bpy.data.lights.new("carlamp", kind); L.energy = e; L.color = rgb(c); [setattr(L, a, b) for a, b in k.items()]; o = bpy.data.objects.new("carlamp", L); col.objects.link(o); o.parent = root; o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); o.lightgroup = "car"; o.visible_glossy = False; o.visible_camera = False; lights.append(o)
    for s in (-1, 1): lamp("SPOT", (s * .70, 2.50, .82), (s * .70 + .3, 20, -.05), 7200, "ffe2a8", spot_size=math.radians(34), spot_blend=.75, shadow_soft_size=.07); lamp("SPOT", (s * .70, 2.50, .82), (s * .8, 9, -.3), 900, "ffe2a8", spot_size=math.radians(110), spot_blend=1., shadow_soft_size=.07); lamp("AREA", (s * lx, by - .06, lz), (s * lx, -9, .3), 16, "ff1a0c", size=.12)
    root.scale = (SCALE,) * 3; return root, objs, lights
def put_at(root, s, way):
    p, d = pose(s, way); r = np.cross(d, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, d); root.matrix_world = Matrix([[r[i] * SCALE, d[i] * SCALE, u[i] * SCALE, p[i]] for i in range(3)] + [[0, 0, 0, 1]])

def window(w, px):
    r, cam = S.render, S.camera.data; u0, u1, v0, v1 = w; nx, ny = max(8, round((u1 - u0) * px)), max(8, round((v1 - v0) * px)); v1 = v0 + ny / nx * (u1 - u0); cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36; cam.lens = 36 / (u1 - u0); cam.shift_x = (u0 + u1) / 2 / (u1 - u0); cam.shift_y = (v0 + v1) / 2 / (u1 - u0); r.resolution_x, r.resolution_y, r.resolution_percentage = nx, ny, 100; return [u0, u1, v0, v1]

if __name__ == "__main__":
    if not any(g.name == "car" for g in S.view_layers[0].lightgroups): S.view_layers[0].lightgroups.add(name="car")
    way = int(A.get("way", 1)); root, objs, lights = build(A.get("who", "pickup")); r = S.render; c = S.cycles; import roadside_device; roadside_device.use(S, A.get("threads")); c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.sample_clamp_indirect = 3; c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = .3; c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.3; c.denoiser = "OPENIMAGEDENOISE"; f = r.image_settings
    S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"
    if "show" in A:
        t = time.time(); s = s_of(float(A.get("x", -6))) if "s" not in A else float(A["s"]); put_at(root, s, way); w = frame_of(s, way)["body"]; window(w, float(A.get("px", 2400))); c.samples = 40; c.use_denoising = True; f.file_format = "PNG"
        S.view_settings.exposure = float(A.get("ev", 2.)); r.filepath = A["show"]; bpy.ops.render.render(write_still=True); print("SHOWN %dx%d %.0fs" % (r.resolution_x, r.resolution_y, time.time() - t), len(plan(way)), "frames")
    if "film" in A:
        # the lamps burn as brightly as tools/roadside_grade.py makes them, so that one picture is enough
        import re; MIX = eval(re.search(r"MIX = (dict\(.*?\))", open(os.path.join(HERE, "roadside_grade.py")).read()).group(1)); T, who, what = A["film"], A.get("who", "pickup"), A["what"]; os.makedirs(T, exist_ok=True); r.use_persistent_data = True; S.view_layers[0].use_pass_z = True
        for o in S.objects:
            if o.type == "LIGHT" and o.lightgroup in MIX: o.data.energy *= MIX[o.lightgroup] if o.data.users == 1 else 1.
        next(n for n in S.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = MIX["sky"]
        P = [frame_of(s, way) for s in plan(way)]; mine = {m for o in objs for m in o.data.materials}; json.dump(dict(frames=P, dots=list(S["dots"]), globes=list(S["globes"])), open("%s/%s.json" % (T, who), "w"))
        if what != "body":      # nothing shines but the car
            for o in S.objects:
                if o.type == "LIGHT" and (o not in lights or what == "mask"): o.hide_render = True
            for l in list(S.world.node_tree.links): S.world.node_tree.links.remove(l)
            for m in bpy.data.materials:
                if m in mine or not m.use_nodes: continue
                for l in list(m.node_tree.links):
                    if l.from_node.type == "EMISSION": m.node_tree.links.remove(l)
        if what == "mask":
            m = bpy.data.materials.new("white"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = t.nodes.new("ShaderNodeEmission"); t.links.new(e.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
            for o in objs:
                for i in range(len(o.data.materials)): o.data.materials[i] = m
        c.samples = dict(body=32, mask=16, beam=48)[what]; c.use_denoising = True; c.denoising_prefilter = "FAST"
        try: f.media_type = "MULTI_LAYER_IMAGE"
        except Exception: pass
        f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"; f.exr_codec = "ZIP"; todo = list(range(0, len(P), 2 if what == "beam" else 1)); t0 = time.time(); n = 0
        if what == "beam" and todo[-1] != len(P) - 1: todo.append(len(P) - 1)
        if "k" in A: todo = [int(A["k"])]
        for k in todo:
            out = "%s/%s_%s_%03d.exr" % (T, who, what, k)
            if os.path.exists(out) or time.time() - t0 > float(A.get("time", 1e9)): continue
            put_at(root, P[k]["s"], way); window(P[k]["light" if what == "beam" else "body"], PXL if what == "beam" else PXB * (1. if abs(P[k]["at"][0]) < 1.1 else .55)); r.filepath = T + "/part_%s_%s.exr" % (who, what); bpy.ops.render.render(write_still=True); os.rename(T + "/part_%s_%s.exr" % (who, what), out); n += 1
        print("FILMED", who, what, n, "of", len(todo), "%.0fs" % (time.time() - t0))
