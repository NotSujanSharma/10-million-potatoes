"""Models everything on the counter into models/table.glb, and traces how light bounces between it into vertex colours and shaders/table/light_*.png (square roots, so the dark end keeps its steps).
usage: blender -b --factory-startup -t 6 -P tools/table.py [-- quick]      (quick = coarse light, for trying things)
Coordinates below are Godot's (y up), in units from the middle of the counter top at (0, 0.5, 0); one unit is roughly ten centimetres.
Potatoes are dropped into the bowl and the crate by the physics engine and the towel is settled by the cloth solver, so they lie the way things lie."""
import bpy, bmesh, hashlib, inspect, math, os, pickle, random, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion, Matrix
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); QUICK = "quick" in sys.argv; PI = math.pi; T0 = time.time()
B = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], np.float64)                         # Godot -> Blender
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def say(*a): print("TABLE %5.1fs" % (time.time() - T0), *a, flush=True)
def rot(axis, a): return np.array(Matrix.Rotation(a, 3, Vector(axis)))
def smooth_noise(p, seed, f=1.):   # cheap band-limited 3D noise
    r = np.random.default_rng(seed); k = unit(r.standard_normal((18, 3))) * r.uniform(.6, 1.5, (18, 1)) * f; return np.sin(p @ k.T * 2 * PI + r.uniform(0, 6.28, 18)).sum(1) / 4.2

def settled(name, fn, *a, uses=()):
    """what the solvers arrive at takes most of the time: with TABLE_CACHE=<folder> it is kept until its code or input changes"""
    d = os.environ.get("TABLE_CACHE"); src = "".join(inspect.getsource(f) for f in (fn, *uses)); k = hashlib.md5(pickle.dumps((src, QUICK, a))).hexdigest()[:12]; f = d and os.path.join(d, "table_%s_%s.pkl" % (name, k))
    if f and os.path.exists(f): say(name, "from cache"); return pickle.load(open(f, "rb"))
    out = fn(*a)
    if f: pickle.dump(out, open(f, "wb"))
    return out

class Mesh:
    """collects pieces: positions, quads or triangles, uv, uv2 (free data)"""
    def __init__(s): s.v, s.f, s.uv, s.uv2, s.n = [], [], [], [], 0
    def add(s, v, f, uv=None, uv2=None, solid=False):
        v = np.asarray(v, float)
        if solid and sum(float(np.dot(v[q[0]] - v[0], np.cross(v[q[i]] - v[0], v[q[i + 1]] - v[0]))) for q in f for i in range(1, len(q) - 1)) < 0: f = [tuple(q)[::-1] for q in f]
        s.v.append(v); s.f += [tuple(int(i) + s.n for i in q) for q in f]; s.uv.append(np.zeros((len(v), 2)) if uv is None else np.asarray(uv, float)); s.uv2.append(np.zeros((len(v), 2)) if uv2 is None else np.broadcast_to(np.asarray(uv2, float), (len(v), 2))); s.n += len(v); return s
    def build(s, name, col, sharp=None):
        V = np.concatenate(s.v); UV = np.concatenate(s.uv); U2 = np.concatenate(s.uv2); me = bpy.data.meshes.new(name); me.from_pydata((V @ B.T).tolist(), [], s.f); me.update()
        # normals: averaged over every corner that shares a position, so texture seams never show
        nf = len(me.polygons); fn = np.empty(nf * 3); me.polygons.foreach_get("normal", fn); ar = np.empty(nf); me.polygons.foreach_get("area", ar); fn = fn.reshape(-1, 3) * ar[:, None]; lv = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", lv); tot = np.empty(nf, int); me.polygons.foreach_get("loop_total", tot); lf = np.repeat(np.arange(nf), tot)
        _, key = np.unique(np.round(V, 5), axis=0, return_inverse=True); key = key.ravel(); acc = np.zeros((key.max() + 1, 3)); np.add.at(acc, key[lv], fn[lf]); N = unit(acc[key])
        for l, a in (("UVMap", UV * [1, -1] + [0, 1]), ("UV2", U2 * [1, -1] + [0, 1])):      # the exporter flips v, so flip it first
            me.uv_layers.new(name=l).data.foreach_set("uv", a[lv].astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth", [True] * nf)
        if sharp is None: me.normals_split_custom_set_from_vertices(N.tolist())
        else:                                                                         # keep edges sharper than this many degrees
            un = unit(fn); L = N[lv]; dot = (L * un[lf]).sum(1); L = np.where((dot < math.cos(math.radians(sharp)))[:, None], un[lf], L); me.normals_split_custom_set(L.tolist())
        o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = 0; me.materials.append(m); say(name, len(V), "verts", nf, "faces"); return o
def grid(nu, nv, close=False):   # quads over an nu x nv sheet of vertices, row by row
    f = []
    for j in range(nv - 1):
        for i in range(nu if close else nu - 1): a = j * nu + i; b = j * nu + (i + 1) % nu; f.append((a, b, b + nu, a + nu))
    return f
def lathe(prof, seg, c=(0, 0, 0), wob=None, flute=None):   # prof (radius, height) from the bottom up on the outside; u round, v along
    P = np.array(prof, float); t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); t /= t[-1]; a = np.arange(seg + 1) / seg * 2 * PI; R = np.repeat(P[:, :1], seg + 1, 1)
    if flute is not None: R = R * flute(a[None], t[:, None])
    V = np.stack([R * np.cos(a), np.repeat(P[:, 1:], seg + 1, 1), -R * np.sin(a)], -1).reshape(-1, 3) + np.array(c); return V, grid(seg + 1, len(P)), np.stack([np.tile(a / (2 * PI), len(P)), np.repeat(t, seg + 1)], 1)
def curve(P, n):
    P = [np.array(p, float) for p in P]; P = [2 * P[0] - P[1], *P, 2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n): f = k / n; out.append(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return out + [P[-2]]
def beam(L, W, H, bev, cuts=1, warp=None):   # a long bevelled bar along x: uv.x along it, uv.y round the four sides (0..1 is the wide front)
    b = bev; prof = [(-H / 2 + b, W / 2), (H / 2 - b, W / 2), (H / 2, W / 2 - b), (H / 2, -W / 2 + b), (H / 2 - b, -W / 2), (-H / 2 + b, -W / 2), (-H / 2, -W / 2 + b), (-H / 2, W / 2 - b)]
    m = len(prof); xs = np.concatenate([[-L / 2, -L / 2 + b], np.linspace(-L / 2, L / 2, cuts + 1)[1:-1], [L / 2 - b, L / 2]]); V, UV = [], []
    for x in xs:
        k = 1 - (b / min(W, H) * 2 if abs(abs(x) - L / 2) < 1e-6 else 0)
        for q in prof + prof[:1]: V.append((x, q[0] * k, q[1] * k))                                # y up (H is the height of the face), z out
    v = [0, 1, 1.02, 1.12, 1.14, .14, .12, .02, 0]; V = np.array(V); f = grid(m + 1, len(xs)); UV = np.stack([np.repeat(xs / L + .5, m + 1), np.tile([1 - (abs(p[0] + H / 2) / H) for p in prof + prof[:1]], len(xs))], 1)
    f += [tuple(range(m))[::-1], tuple(range((len(xs) - 1) * (m + 1), (len(xs) - 1) * (m + 1) + m))]; f = [tuple(q) for q in f]
    if warp is not None: V = V + warp(V)
    return V, f, UV

# ------------------------------------------------------------------ potatoes
def ico(n): bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=n, radius=1); v = np.array([x.co[:] for x in bm.verts]); f = [tuple(x.index for x in q.verts) for q in bm.faces]; bm.free(); return v, f
def tuber(d, size, seed):   # the same idea as src/world/spud_shape.gd: an ellipsoid with waves pressed into it
    r = np.random.default_rng(seed); ax = np.array([1.34, .96, .92]) * r.uniform(.92, 1.08, 3); l = np.ones(len(d))
    for k, a in zip((1.5, 1.9, 2.9, 3.4, 5.2), (.10, .075, .04, .03, .0125)): q = unit(r.standard_normal(3)) * k; l = l + a * r.uniform(.6, 1.1) * np.sin(d @ q + r.uniform(0, 6.28))
    return size * l / np.linalg.norm(d / ax, axis=1)
def pared(d, r, seed):       # flat strokes of a peeler down the length, a few short ones over the ends
    g = np.random.default_rng(seed); n = int(g.integers(9, 12)); ph = np.cumsum(g.uniform(.7, 1.3, n)); ph = ph / ph[-1] * 2 * PI + g.uniform(0, 6); th = np.arctan2(d[:, 2], d[:, 1]); tw = g.normal(0, .22, n); m = np.full(len(d), 9.)
    for i in range(n): a = (th - ph[i] - tw[i] * d[:, 0] + PI) % (2 * PI) - PI; m = np.minimum(m, np.where(np.abs(a) < 1.2, (1 - g.uniform(0, .025)) / np.cos(np.clip(a, -1.2, 1.2)), 9.))
    m = 1 + (np.minimum(m, 1.09) - 1.02) * sm(1., .72, np.abs(d[:, 0])); r = r * m * .955
    for _ in range(7): c = unit(np.array([g.choice([-1, 1]) * g.uniform(.75, 1), g.normal(0, .45), g.normal(0, .45)])); k = d @ c; R = np.interp(1., [0, 1], [0, 1]) * r[np.argmax(k)] * g.uniform(.95, .985); r = np.where(k > .5, np.minimum(r, R / np.maximum(k, .5)), r)
    return r
def drop(shells, guides, spawn, frames, size, seed0, peeled):
    """let potatoes fall into a container; returns [(centre, rotation, radius per direction)]"""
    sc = bpy.context.scene; bpy.ops.object.select_all(action="DESELECT")
    if sc.rigidbody_world is None: bpy.ops.rigidbody.world_add()
    w = sc.rigidbody_world; w.enabled = True; w.substeps_per_frame = 40; w.solver_iterations = 60; w.point_cache.frame_start = 1; w.point_cache.frame_end = frames; sc.frame_start = 1; sc.frame_end = frames; made = []; d, f = ico(3); rnd = random.Random(seed0)
    def body(o, kind, shape):
        bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.rigidbody.object_add(); o.rigid_body.type = kind; o.rigid_body.collision_shape = shape; o.rigid_body.friction = .75; o.rigid_body.restitution = .02; o.rigid_body.use_margin = True; o.rigid_body.collision_margin = .001; o.select_set(False)
        if kind == "ACTIVE": o.rigid_body.mass = 1; o.rigid_body.linear_damping = .15; o.rigid_body.angular_damping = .45
    for s in shells: me = bpy.data.meshes.new("shell"); me.from_pydata((s[0] @ B.T).tolist(), [], s[1]); o = bpy.data.objects.new("shell", me); bpy.context.collection.objects.link(o); body(o, "PASSIVE", "MESH"); made.append(o)
    for s in guides:                                                                  # walls of air while they pour in; lifted off half way, so nothing ends up leaning on them
        me = bpy.data.meshes.new("guide"); me.from_pydata((s[0] @ B.T).tolist(), [], s[1]); o = bpy.data.objects.new("guide", me); bpy.context.collection.objects.link(o); body(o, "PASSIVE", "MESH"); o.rigid_body.kinematic = True; o.rigid_body.friction = 0; made.append(o)
        o.keyframe_insert("location", frame=int(frames * .55)); o.location.z = 9; o.keyframe_insert("location", frame=int(frames * .75))
    spuds = []
    for i, p in enumerate(spawn):
        sz = size * rnd.uniform(.86, 1.14); r = tuber(d, sz, seed0 + i); r = pared(d, r, seed0 + i) if peeled else r; me = bpy.data.meshes.new("s"); me.from_pydata((d * r[:, None] @ B.T).tolist(), [], f); o = bpy.data.objects.new("s", me); bpy.context.collection.objects.link(o); o.location = Vector(B @ np.array(p)); o.rotation_euler = (rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), rnd.uniform(0, 6.28)); body(o, "ACTIVE", "CONVEX_HULL"); made.append(o); spuds.append((o, sz, seed0 + i))
    for k in range(1, frames + 1): sc.frame_set(k)
    out = []; dg = bpy.context.evaluated_depsgraph_get()
    for o, sz, sd in spuds:
        M = np.array(o.evaluated_get(dg).matrix_world); c = B.T @ M[:3, 3]; R = B.T @ M[:3, :3] @ B
        out.append((c, R, sz, sd))
    for o in made: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.rigidbody.world_remove(); return out
def heap(mesh, items, peeled, level, first):
    d, f = ico(level); rows = []
    for i, (c, R, sz, sd) in enumerate(items):
        r = tuber(d, sz, sd); r = pared(d, r, sd) if peeled else r; mesh.add((d * r[:, None]) @ R.T + c, f, None, (first + i + .5, 0)); q = Matrix(R.tolist()).to_quaternion(); rows.append((c, (q.x, q.y, q.z, q.w)))
    return rows

# ------------------------------------------------------------------ the things themselves
BOWL = np.array([-2.62, 0, 3.75]); CRATE = np.array([-3.93, 0, 3.02]); TURN = .075; SALT = np.array([1.62, 0, 2.70]); TOWEL = np.array([6.31, 0, 4.24])
def bowl():
    inn = curve([(.0, .062), (.20, .064), (.335, .085), (.45, .16), (.545, .27), (.600, .385)], 7); rim = [(.612 + .024 * math.cos(a), .398 + .024 * math.sin(a)) for a in np.linspace(PI * .98, -PI * .62, 14)]; out = curve([(.606, .365), (.565, .268), (.470, .152), (.372, .066), (.352, .040), (.352, .006), (.335, .0), (.322, .010), (.318, .045), (.0, .048)], 5)
    V, F, UV = lathe((inn + rim + out)[::-1], 96, BOWL); a = UV[:, 0] * 2 * PI; k = sm(.2, .4, V[:, 1]); V[:, 0] += .004 * np.cos(2 * a + 1) * k; V[:, 1] += .0025 * np.cos(3 * a) * k; prof = np.array((inn + rim + out)[::-1]); part = np.repeat([1. if len(out) <= i < len(out) + len(rim) else (.5 if i >= len(out) + len(rim) else 0.) for i in range(len(prof))], 97)
    m = Mesh().add(V, F, UV, np.stack([part, V[:, 1]], 1)); shell = lathe(curve([(.0, .06), (.33, .08), (.45, .155), (.545, .265), (.61, .41)], 4)[::1], 48, BOWL); return m, (shell[0], [q[::-1] for q in shell[1]])
def crate():
    W, D, H = 1.36, .96, .60; m = Mesh(); shell = []; r = random.Random(4); R = rot((0, 1, 0), TURN); row = [0]
    def put(V, F, UV, turn, at, k=None):
        k = row[0] % 15 if k is None else k; row[0] += 1; P = V @ turn.T + np.array(at); u = UV.copy(); u[:, 0] = np.clip(u[:, 0], .003, .997); u[:, 1] = (k + .04 + .92 * np.clip(u[:, 1], 0, 1)) / 16; m.add(P @ R.T + CRATE, F, u, (k, 0), True)
    face = {"f": (rot((0, 1, 0), 0), (0, 0, D / 2)), "b": (rot((0, 1, 0), PI), (0, 0, -D / 2)), "l": (rot((0, 1, 0), -PI / 2), (-W / 2, 0, 0)), "r": (rot((0, 1, 0), PI / 2), (W / 2, 0, 0))}; nails = Mesh()
    for name, (turn, at) in face.items():
        L = W + .035 if name in "fb" else D - .035
        for j, y in enumerate((.115, .315, .515)):
            h = .150 + r.uniform(-.008, .010); sd = r.randrange(999); V, F, UV = beam(L + r.uniform(-.02, .012), .034, h, .006, 14, lambda P, s=sd: np.stack([P[:, 0] * 0, .006 * np.sin(P[:, 0] * 1.7 + s), .007 * np.sin(P[:, 0] * 2.3 + s * 2)], 1) + .0022 * np.stack([smooth_noise(P, s + q, 6.) for q in range(3)], 1)); tilt = rot((0, 0, 1), r.uniform(-.008, .008)); put(V @ tilt.T, F, UV, turn, np.array(at) + [0, y + r.uniform(-.006, .006), 0], 15 if name == "f" and j == 1 else None)
            for sx in (-1, 1):
                for dy in (-.028, .030): p = np.array([sx * (L / 2 - (.062 if name in "fb" else .045)), y + dy + r.uniform(-.008, .008), .0185]); nv, nf, nu = lathe([(0, .0035), (.006, .003), (.0095, 0.)][::-1], 10); nails.add((nv @ rot((1, 0, 0), PI / 2).T + p) @ turn.T @ R.T + np.array(at) @ R.T + CRATE, nf, nu)
    for sx in (-1, 1):
        for sz in (-1, 1): V, F, UV = beam(H + .02, .075, .075, .007, 4); put(V, F, UV, rot((0, 0, 1), PI / 2), (sx * (W / 2 - .058), H / 2 + .012, sz * (D / 2 - .058)))
    for i in range(5): V, F, UV = beam(W - .05, .03, .165, .005, 2); put(V, F, UV, rot((1, 0, 0), -PI / 2), (0, .035, (i - 2) * .182))
    for c, s in (((0, .3, D / 2), (W, .66, .05)), ((0, .3, -D / 2), (W, .66, .05)), ((W / 2, .3, 0), (.05, .66, D)), ((-W / 2, .3, 0), (.05, .66, D)), ((0, .035, 0), (W, .04, D))):
        q = np.array([[a, b, e] for a in (-.5, .5) for b in (-.5, .5) for e in (-.5, .5)]) * s + c; shell.append((q @ R.T + CRATE, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]))
    return m, nails, shell
def carton(m, fries, at, w, h, n, seed, turn, seg=96, rows=18, fine=(15, 16)):
    """scoop-fronted box: a rounded rectangle that widens upwards, cut low in front and high behind; then a fan of fries pushed apart until they fit"""
    at = np.array(at); R = rot((0, 1, 0), turn); d = w * .52; a = np.arange(seg + 1) / seg; r = np.random.default_rng(seed); box = h * .62
    def ringpt(s, k, inset=0.):   # s 0..1 round the box starting at the front left corner
        ww, dd = (w * lerp(.86, 1.26, k) / 2 - inset), (d * lerp(.78, 1.26, k) / 2 - inset); c = .035; per = [2 * ww, 2 * dd, 2 * ww, 2 * dd]; cum = np.cumsum([0, .34, .16, .34, .16]); i = np.clip(np.searchsorted(cum, s, "right") - 1, 0, 3); f = (s - cum[i]) / np.array([.34, .16, .34, .16])[i]; e = (f - .5) * 2; bul = (1 - e ** 2) * .014 * (.3 + k)
        x = np.select([i == 0, i == 1, i == 2], [e * ww, ww + bul * .4 - .02 * (1 - e ** 2) * k, -e * ww], -ww - bul * .4 + .02 * (1 - e ** 2) * k); z = np.select([i == 0, i == 1, i == 2], [dd + bul, -e * dd, -dd - bul], e * dd)
        q = np.maximum(np.abs(x) / ww, np.abs(z) / dd); cor = np.minimum(np.abs(x) / ww, np.abs(z) / dd); k2 = 1 - .05 * sm(.80, 1, cor); return x * k2, z * k2, i, f
    lerp = lambda p, q, t: p + (q - p) * t
    _, _, i, f = ringpt(a, 1.); e = (f - .5) * 2; top = np.select([i == 0, i == 2], [box * (1.02 - .26 * np.cos(np.clip(e, -1, 1) * PI / 2) ** 1.3), box * (1.02 + .34 * np.cos(np.clip(e, -1, 1) * PI / 2) ** .9)], box * 1.02)
    for side, inset in ((0, 0.), (1, .0055)):
        V, UV = [], []
        for j in range(rows):
            t = j / (rows - 1); y = top * t; k = y / box; x, z, _, _ = ringpt(a, k, inset); V.append(np.stack([x, y + (.004 if side else 0), z], 1)); UV.append(np.stack([np.where((i == 0) | (i == 2), f, -1.), k * .72], 1))
        V = np.concatenate(V); F = grid(seg + 1, rows); m.add(V @ R.T + at, F if side == 0 else [q[::-1] for q in F], np.concatenate(UV), (side, 0))
        if side: cap = np.concatenate([V0[-(seg + 1):], V[-(seg + 1):]]); m.add(cap @ R.T + at, grid(seg + 1, 2), None, (2, 0)); fl = V[:seg + 1]; m.add(np.concatenate([fl + [0, .01, 0], [[0, .01, 0]]]) @ R.T + at, [(q, q + 1, seg + 1) for q in range(seg)], None, (1, 0))
        else: V0 = V
    # fries: relax their footprints at two heights so neighbours touch without passing through each other
    th = w * .098; ncol = int(round(math.sqrt(n * 2.1))); P = np.array([[(c + .5 + r.uniform(-.3, .3)) / ncol - .5, (q + .5 + r.uniform(-.3, .3)) / math.ceil(n / ncol) - .5] for q in range(math.ceil(n / ncol)) for c in range(ncol)])[:n]; lo = P * [w * .80, d * .72]; hi = P * [w * 1.30, d * 1.25] + r.normal(0, .035, (n, 2)) * w
    for _ in range(160):
        for q, (lx, lz) in ((lo, (w * .37, d * .27)), (hi, (w * .64, d * .56))):
            D = q[:, None] - q[None]; L = np.linalg.norm(D, axis=2) + np.eye(n); push = np.clip(th * 1.10 - L, 0, None) * .5; q += (D / L[..., None] * push[..., None]).sum(1) * .6; q[:] = np.clip(q, [-lx, -lz], [lx, lz])
    def fit(V):   # below the rim the card holds them in
        q = (V - at) @ R; k = np.clip(q[:, 1] / box, 0, 1.3); over = np.clip(q[:, 1] - box * .74, 0, None) * 1.5; X = w * (.86 + .40 * k) / 2 - .012 + np.clip(q[:, 1] - box, 0, None) * 1.5; Z = d * (.78 + .48 * k) / 2 - .012; q[:, 0] = np.clip(q[:, 0], -X, X); q[:, 2] = np.clip(q[:, 2], -Z - np.clip(q[:, 1] - box * 1.3, 0, None), Z + over); return q @ R.T + at
    back = P[:, 1]; L = h * (r.uniform(.60, .98, n) - .16 * (back > .1) + .06 * (back < -.2)); L[r.choice(n, 3, False)] *= 1.13
    for q in range(n): a0 = np.array([lo[q, 0], .06 * h, lo[q, 1]]); dirn = unit(np.array([hi[q, 0] - lo[q, 0], h * .74, hi[q, 1] - lo[q, 1]])); fry(fries, (a0 @ R.T) + at, dirn @ R.T, L[q], th * r.uniform(.84, 1.10), int(r.integers(0, 8)), r, fit, *fine)
def fry(m, a, dirn, L, th, row, r, fit=None, ns=15, nr=16):
    ang = (np.arange(nr + 1) / nr) * 2 * PI + PI / 4; sq = np.stack([np.cos(ang), np.sin(ang)], 1); pw = 8.; sq = sq / (np.abs(sq) ** pw).sum(1, keepdims=True) ** (1 / pw); wd = np.array([1, r.uniform(.84, 1.12)]) * th / 2; roll = r.uniform(0, 6.28); t0 = unit(np.cross(dirn, [.3, .2, 1.])); t1 = np.cross(dirn, t0); bend = r.normal(0, .034) * L; tw = r.normal(0, .25); V, UV = [], []; ds = r.integers(1 << 30)
    ts = np.concatenate([[0, .012], np.linspace(.04, .96, ns - 4), [.988, 1]])
    for t in ts:
        k = (1 - .22 * (t < .001 or t > .999)) * (1 - .10 * abs(2 * t - 1) ** 3); an = roll + tw * t; e0, e1 = t0 * math.cos(an) + t1 * math.sin(an), -t0 * math.sin(an) + t1 * math.cos(an); c = a + dirn * L * t + (t0 * math.cos(roll) + t1 * math.sin(roll)) * bend * 4 * t * (1 - t); V.append(c + (sq[:, :1] * wd[0] * e0 + sq[:, 1:] * wd[1] * e1) * k); UV.append(np.stack([np.full(nr + 1, .004 + .992 * t), (row + np.arange(nr + 1) / nr) / 8], 1))
    V = np.concatenate(V); mid = np.repeat(a + dirn * L * ts[:, None], nr + 1, 0); o = unit(V - mid); lump = smooth_noise(V, int(ds) % 99991, 5.) * .0022 + smooth_noise(V, int(ds) % 88811, 14.) * .0011; V = V + o * lump[:, None]; V = fit(V) if fit else V; F = grid(nr + 1, ns); n = nr + 1; UV = np.concatenate(UV); b0 = len(V)
    for k, turn in ((0, -1), (ns - 1, 1)): V = np.concatenate([V, V[k * n:k * n + nr]]); UV = np.concatenate([UV, np.stack([.10 + .018 * sq[:nr, 0], (row + .625 + .10 * sq[:nr, 1]) / 8], 1)]); F.append(tuple(range(b0, b0 + nr))[::turn]); b0 += nr
    m.add(V, F, UV, (row, 0), True)
def shaker():
    c = SALT; pan = lambda a, t: 1 - .045 * (np.abs(((a / (2 * PI) * 10) % 1) - .5) * 2) ** 2 * 0 + (np.cos(PI / 10) / np.cos(((a + PI / 10) % (2 * PI / 10)) - PI / 10) - 1) * sm(.10, .20, t) * sm(.93, .80, t)
    g = Mesh().add(*lathe(curve([(.0, .0), (.120, .0), (.138, .008), (.142, .028)], 4)[:-1] + curve([(.142, .028), (.139, .09), (.126, .20), (.113, .285), (.104, .322), (.100, .345)], 5), 100, c, None, pan))
    s = Mesh().add(*lathe(curve([(.0, .024), (.108, .024), (.131, .030), (.1355, .050)], 3)[:-1] + curve([(.1355, .050), (.131, .12), (.1235, .185)], 4) + [(.1215, .1875), (.10, .189), (.06, .191), (0, .192)], 48, c)); V = s.v[0]; top = sm(.15, .186, V[:, 1] - c[1]); V[:, 1] += top * ((V[:, 0] - c[0]) * .20 + .004 * smooth_noise(V, 3, 7.))
    l = Mesh().add(*lathe([(.100, .318), (.119, .318), (.1215, .322), (.1215, .336), (.118, .340), (.118, .344), (.1215, .348), (.1215, .372), (.119, .378)] + curve([(.119, .378), (.114, .392), (.104, .418), (.080, .442), (.045, .456), (.0, .460)], 5), 60, c), (0, 0))
    for i in range(9): a = i * 2 * PI / 8 + .2; q = (0, 0) if i == 8 else (.052 * math.cos(a), .052 * math.sin(a)); rr = math.hypot(*q); y = .460 - 1.35 * rr * rr + .0012; nx = unit(np.array([q[0] * 2.7, 1, q[1] * 2.7])); t = unit(np.cross(nx, [0, 0, 1.])); b = np.cross(t, nx); an = np.arange(13) / 12 * 2 * PI; disc = np.stack([np.cos(an), np.sin(an)], 1) * .0085; P = np.array([q[0], y, q[1]]) + disc[:, :1] * t + disc[:, 1:] * b + c; l.add(np.concatenate([P, [P[:-1].mean(0)]]), [(k, k + 1, 13) for k in range(12)], None, (1, 0))
    return g, s, l
def settle_towel(W, D, r, ns, nt):
    """a linen tea towel folded in three, let go and settled by the cloth solver"""
    S = 3 * D - .10; s = np.linspace(0, S, ns); g = np.random.default_rng(6); P = []
    for x in s:                                                                       # S-fold: bottom layer runs away from you, middle comes back, top runs away again
        seg, y0 = (0, .012), 0
        a, b = D - .02, D * 2 - .06
        if x < a: z, y = D / 2 - x, .014
        elif x < a + PI * r: q = (x - a) / r; z, y = D / 2 - a - r * math.sin(q), .014 + r * (1 - math.cos(q))
        elif x < b + PI * r: z, y = D / 2 - a + (x - a - PI * r), .014 + 2 * r
        elif x < b + 2 * PI * r: q = (x - b - PI * r) / r; z0 = D / 2 - a + (b - a); z, y = z0 + r * math.sin(q), .014 + 2 * r + r * (1 - math.cos(q))
        else: z, y = D / 2 - a + (b - a) - (x - b - 2 * PI * r), .014 + 4 * r
        P.append((z, y))
    P = np.array(P); t = np.linspace(-W / 2, W / 2, nt); lay = np.repeat(P[:, 1], nt) / .12; skew = np.interp(s, [0, D, 2 * D, 3 * D], [.012, -.010, .016, -.022]); V = np.stack([np.tile(t, ns) + np.repeat(skew, nt) + .012 * lay * np.sin(np.repeat(P[:, 0], nt) * 2.), np.repeat(P[:, 1], nt), np.repeat(P[:, 0], nt) + .015 * np.tile(t, ns) * lay], 1); V[:, 1] += .007 * smooth_noise(V * [1, 0, 1], 5, 1.6) * lay + .002
    me = bpy.data.meshes.new("cloth"); me.from_pydata((V @ B.T).tolist(), [], grid(nt, ns)); o = bpy.data.objects.new("cloth", me); bpy.context.collection.objects.link(o); pl = bpy.data.meshes.new("floor"); pl.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)]); po = bpy.data.objects.new("floor", pl); bpy.context.collection.objects.link(po); bpy.context.view_layer.objects.active = po; po.modifiers.new("c", "COLLISION"); po.collision.thickness_outer = .006; po.collision.cloth_friction = 40
    md = o.modifiers.new("cloth", "CLOTH"); c = md.settings; c.quality = 10; c.mass = .25; c.tension_stiffness = 25; c.compression_stiffness = 25; c.shear_stiffness = 8; c.bending_stiffness = .35; c.air_damping = 2.5; c.shrink_min = -.030; k = md.collision_settings; k.use_self_collision = True; k.self_distance_min = .010; k.distance_min = .006; k.collision_quality = 5; k.self_friction = 15
    n = 20; md.point_cache.frame_start = 1; md.point_cache.frame_end = n; sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = n
    for q in range(1, n + 1): sc.frame_set(q)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); co = np.empty(len(e.data.vertices) * 3); e.data.vertices.foreach_get("co", co); X = co.reshape(-1, 3) @ B; bpy.data.objects.remove(o, do_unlink=True); bpy.data.objects.remove(po, do_unlink=True); say("towel height %.3f..%.3f, spread %s" % (X[:, 1].min(), X[:, 1].max(), np.ptp(X, 0).round(2)))
    return X, s
def finer(X, ax):
    X = np.moveaxis(X, ax, 0); P = np.concatenate([2 * X[:1] - X[1:2], X, 2 * X[-1:] - X[-2:-1]]); out = np.empty((2 * len(X) - 1, *X.shape[1:])); out[::2] = X; out[1::2] = (9 * (P[1:-2] + P[2:-1]) - P[:-3] - P[3:]) / 16; return np.moveaxis(out, 0, ax)
def towel():
    W, D, r = 1.46, .98, .030; ns, nt = 84, 40; X, s = settled("towel", settle_towel, W, D, r, ns, nt)      # finer cloth than this crumples itself: its threads sit closer than the distance it keeps
    X = np.concatenate([X, np.repeat(s, nt)[:, None]], 1).reshape(ns, nt, 4)
    for ax in (0, 1): X = finer(X, ax)
    ns, nt = X.shape[:2]; X = X.reshape(-1, 4); s = X[::nt, 3]; X = X[:, :3].copy()
    x, z = X[:, 0], X[:, 2]; up = np.clip(X[:, 1] / X[:, 1].max(), 0, 1); wx, wz = x + .05 * smooth_noise(np.stack([x, x * 0, z], 1), 2, 1.1), z + .05 * smooth_noise(np.stack([x, x * 0, z], 1), 4, 1.1)
    ruck = sum(a * np.exp(-((wx * math.cos(t) + wz * math.sin(t) - o) / w) ** 2) * sm(l0, l0 + .30, -wx * math.sin(t) + wz * math.cos(t)) for a, t, o, w, l0 in ((.066, .35, .10, .060, -.45), (.050, .62, -.24, .050, -.20), (.044, -.30, .42, .055, -.55), (.036, 1.25, .22, .045, -.30), (.050, .10, -.52, .065, -.60), (.030, .85, .02, .040, .0)))
    crease = .010 * np.exp(-np.abs(wx) / .022) + .007 * np.exp(-np.abs(wx - .36) / .02) - .006 * np.exp(-np.abs(wx + .37) / .02); soft = .024 * (smooth_noise(np.stack([x, x * 0, z], 1), 9, 1.3) + .6) + .004 * smooth_noise(np.stack([x, x * 0, z], 1), 19, 5.)
    X[:, 1] += (ruck + crease + soft) * up ** 1.2 * (.35 + .65 * sm(-.49, -.30, z)) + .05 * up ** 2 * np.clip((x - .42) / .30, 0, 1) ** 2 * np.clip((z - .15) / .33, 0, 1) ** 2      # and one corner that will not lie down
    n1, n2 = (smooth_noise(np.stack([x, x * 0, z], 1), q, .9) for q in (31, 32)); X[:, 0] += .014 * n1; X[:, 2] += .014 * n2
    F = np.array(grid(nt, ns)); fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 3]] - X[F[:, 0]]); N = np.zeros_like(X); [np.add.at(N, F[:, i], fn) for i in range(4)]; N = unit(N); UV = np.stack([np.tile(np.linspace(0, W, nt), ns), np.repeat(s, nt)], 1); m = Mesh(); R = rot((0, 1, 0), -.07); h = .0045; tr = lambda q: q @ R.T + TOWEL; tag = lambda v: np.stack([np.full(len(v), v), np.zeros(len(v))], 1) if False else (v, 0)
    m.add(tr(X + N * h), F, UV, (0, 0)); m.add(tr(X - N * h), F[:, ::-1], UV, (0, 0)); ring = np.concatenate([np.arange(nt), np.arange(1, ns) * nt + nt - 1, (ns - 1) * nt + np.arange(nt - 2, -1, -1), np.arange(ns - 2, -1, -1) * nt]); E = np.concatenate([tr(X + N * h)[ring], tr(X - N * h)[ring]]); m.add(E, grid(len(ring), 2), np.concatenate([UV[ring]] * 2), (1, 0)); return m
def board():
    L, D, H, b = 3.3, 1.9, .13, .030; hole, hr = (1.44, 0.), .095; m = Mesh(); sg = 48                                         # rounded slab with a real hanging hole
    def outline(off, n=10):
        c = .11; P = []
        for sx, sz, a0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
            for i in range(n + 1): a = (a0 + i / n) * PI / 2; P.append((sx * (L / 2 - c) + (c - off) * math.cos(a), sz * (D / 2 - c) + (c - off) * math.sin(a)))
        return np.array(P)
    n = 44; prof = [(b * (1 - math.sin(a)), H - b * (1 - math.cos(a)) if False else H - b + b * math.cos(a)) for a in np.linspace(0, PI / 2, 5)] + [(0, .016), (.012, .0)]; top = lambda P: np.stack([P[:, 0] / L + .5, (P[:, 1] / D + .5) * 1184 / 1280], 1); rings = [outline(o) for o, _ in prof]
    V = np.concatenate([np.stack([q[:, 0], np.full(n, y), q[:, 1]], 1) for q, (_, y) in zip(rings, prof)]); m.add(V + [0, 0, 4.2], grid(n, len(prof), True), np.concatenate([top(q) for q in rings]), (0, 0))
    a = np.arange(sg) / sg * 2 * PI; hs = [((hr + .016 * (1 - math.sin(t))), H - .016 + .016 * math.cos(t)) for t in np.linspace(0, PI / 2, 4)] + [(hr, .0)]; HV = np.concatenate([np.stack([hole[0] + r * np.cos(a), np.full(sg, y), hole[1] + r * np.sin(a)], 1) for r, y in hs]); m.add(HV + [0, 0, 4.2], [f[::-1] for f in grid(sg, len(hs), True)], top(HV[:, [0, 2]]), (0, 0))
    bm = bmesh.new(); o = [bm.verts.new((*p, 0)) for p in rings[0]]; i = [bm.verts.new((hole[0] + hs[0][0] * math.cos(t), hole[1] + hs[0][0] * math.sin(t), 0)) for t in a]; ed = [bm.edges.new((q[k], q[(k + 1) % len(q)])) for q in (o, i) for k in range(len(q))]; bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=ed); bm.verts.index_update(); P = np.array([v.co[:2] for v in bm.verts]); F = []
    for f in bm.faces: q = [v.index for v in f.verts]; A, C, E = P[q[0]], P[q[1]], P[q[2]]; F.append(tuple(q) if (C - A)[0] * (E - A)[1] - (C - A)[1] * (E - A)[0] < 0 else tuple(q[::-1]))
    bm.free(); m.add(np.stack([P[:, 0], np.full(len(P), H), P[:, 1] + 4.2], 1), F, top(P), (0, 0)); return m
def counter():
    m = Mesh(); X = np.linspace(-10, 10, 5); m.add([(x, 0, z) for z in (2.03, 6.5) for x in X], [f[::-1] for f in grid(5, 2)], None)
    t = Mesh(); prof = [(2.045, .0), (2.040, .006), (2.018, .010), (2.012, .006), (2.004, .006), (1.998, .010), (1.984, .010), (1.978, .006), (1.970, .006), (1.962, .009), (1.945, .004), (1.934, -.012), (1.932, -.06), (1.936, -.17), (1.95, -.19)]; t.add([(x, y, z) for x in (-10, 10) for z, y in prof], [f for f in grid(len(prof), 2)], [(x, i / 14) for x in (0, 1) for i in range(15)])
    q = Mesh(); [q.add([(x + s * .011, y, z) for s, y in ((-1, .0004), (-.8, .0016), (.8, .0016), (1, .0004)) for z in np.linspace(2.045, 6.5, 40)], [(i * 40 + j, i * 40 + j + 1, i * 40 + j + 41, i * 40 + j + 40) for i in range(3) for j in range(39)]) for x in (-5., 0., 5.)]; return m, t, q
def grains():
    """salt that missed: thick by the shaker, thinning out"""
    m = Mesh(); r = np.random.default_rng(12); cube = np.array([[a, b, c] for a in (-.5, .5) for b in (0, 1) for c in (-.5, .5)]); F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for i in range(260): p = SALT + np.array([.10 + r.normal(0, .13), 0, .24 + r.normal(0, .09)]); s = r.uniform(.004, .0085); V = cube * s * r.uniform(.8, 1.2, 3); m.add(V @ rot((0, 1, 0), r.uniform(0, 6)).T + p, F, None, None, True)
    return m

def soil():
    """dry earth knocked off the potatoes, round the foot of the crate"""
    m = Mesh(); r = np.random.default_rng(15); d, f = ico(1); R = rot((0, 1, 0), TURN)
    for i in range(150): a = r.uniform(-.75, .75); p = np.array([a, 0, .50 + r.gamma(1.4, .055)]) if i < 105 else np.array([.70 + r.gamma(1.4, .05), 0, r.uniform(-.5, .5)]); s = .0035 + r.gamma(1.6, .0030); V = d * s * r.uniform(.7, 1.3, (len(d), 1)) * [1.2, .75, 1.]; m.add(V @ rot((0, 1, 0), r.uniform(0, 6)).T + p @ R.T + CRATE + [0, s * .6, 0], f, None, None, True)
    return m

# ------------------------------------------------------------------ light
CLIP = ("hardboard", "clip", "sheets", "page", "labels"); NEAR = ("steel", "plain", "bell", "ledge", "oil", "towel", "salt", "lid", "grains")
def bake(objs, sheet):
    """white sky from everywhere, coloured surfaces: what is left is how much light reaches a spot, and what tint its neighbours give it.
    The clipboard can be taken away and hung up. So whatever stands near it is measured without it; alpha says how much of that light is left when it leans there. Its own light is traced by tools/clipboard.py."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 24 if QUICK else 72; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 4; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1.; sc.render.bake.use_pass_direct = True; sc.render.bake.use_pass_indirect = True; sc.render.bake.use_pass_color = False; sc.render.bake.margin = 4
    def light(o):
        ca = o.data.color_attributes.get("Col") or o.data.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); o.data.color_attributes.active_color = ca; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type="DIFFUSE", target="VERTEX_COLORS")
        me = o.data; n = len(me.loops); c = np.empty(n * 4, np.float32); ca.data.foreach_get("color", c); c = c.reshape(-1, 4); v = np.empty(n, int); me.loops.foreach_get("vertex_index", v); k = np.empty(n * 3, np.float32); me.corner_normals.foreach_get("vector", k); k = np.round(k.reshape(-1, 3) * 6).astype(int)
        _, i = np.unique(np.concatenate([v[:, None], k], 1), axis=0, return_inverse=True); i = i.ravel(); s = np.zeros((i.max() + 1, 4)); np.add.at(s, i, c); return ca, (s / np.bincount(i)[:, None])[i]      # one value per vertex: less grain, and vertices stay shared
    every = [o for o in bpy.data.objects if o.type == "MESH"]; hide = lambda which: [setattr(o, "hide_render", o.name == "glass" or which(o.name)) for o in every]; lum = lambda c: c[:, :3] @ [.30, .59, .11]
    for o in objs:
        hide(lambda n: False); ca, c = light(o); a = np.ones(len(c))
        if o.name in NEAR: hide(lambda n: n in CLIP); ca, bare = light(o); a = np.clip(lum(c) / np.maximum(lum(bare), .01), 0, 1); c = bare
        c[:, 3] = a; ca.data.foreach_set("color", c.astype(np.float32).ravel())
    hide(lambda n: False)
    say("vertex light done")
    for o, box, size, name, bare in sheet:                                                    # counter and board get a picture instead: they are flat and need fine contact shadows
        sc.cycles.samples = 40 if QUICK else 256
        (x0, x1), (z0, z1), y = box; me = bpy.data.meshes.new(name); me.from_pydata([tuple(B @ np.array(p)) for p in ((x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0))], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 1, 0, 0, 1, 0, 1, 1]); q = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(q); im = bpy.data.images.new(name, size[0], size[1], float_buffer=True); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*COL[o], 1); b.inputs["Specular IOR Level"].default_value = 0; t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; nt.nodes.active = t; me.materials.append(m)
        src = bpy.data.objects[o]; hide(lambda n: n == o or bare and n in CLIP); bpy.ops.object.select_all(action="DESELECT"); q.select_set(True); bpy.context.view_layer.objects.active = q; bpy.ops.object.bake(type="DIFFUSE", target="IMAGE_TEXTURES"); a = np.empty(size[0] * size[1] * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(size[1], size[0], 4)
        for ax in (0, 1): a = sum(k * np.roll(a, i, ax) for i, k in ((-1, .22), (0, .56), (1, .22)))      # take the grain off
        a = np.sqrt(np.clip(a, 0, 1)); a[..., 3] = 1; out = bpy.data.images.new(name + "_out", size[0], size[1]); out.colorspace_settings.name = "Non-Color"; out.pixels.foreach_set(a.astype(np.float32).ravel()); out.file_format = "PNG"; out.filepath_raw = os.path.join(ROOT, "shaders", "table", name + ".png"); out.save(); hide(lambda n: False); bpy.data.objects.remove(q, do_unlink=True); say(name, "light", a.min().round(3), a.max().round(3))
COL = {"counter": (.42, .47, .43), "board": (.60, .40, .20)}

if __name__ == "__main__":
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    r = random.Random(21); bm_, bshell = bowl(); cm, nails, cshell = crate(); R = rot((0, 1, 0), TURN)
    guide = lathe([(.60, .42), (.60, 3.2), (.60, 8.)], 32, BOWL)[:2]; wall = lambda c, d: (np.array([[a, b, e] for a in (-.5, .5) for b in (-.5, .5) for e in (-.5, .5)]) * d + c) @ R.T + CRATE; Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    cguide = [(wall(c, d), Q) for c, d in (((0, 5, .60), (2, 8.8, .24)), ((0, 5, -.60), (2, 8.8, .24)), ((.80, 5, 0), (.24, 8.8, 2)), ((-.80, 5, 0), (.24, 8.8, 2)))]      # nothing may bounce out
    inbowl = settled("bowl", drop, [bshell], [guide], [BOWL + [r.uniform(-.22, .22), .45 + i * .46, r.uniform(-.22, .22)] for i in range(9)], 230, .200, 500, True, uses=(tuber, pared)); inbowl = [q for q in inbowl if math.hypot(q[0][0] - BOWL[0], q[0][2] - BOWL[2]) < .60 and q[0][1] > .1]
    incrate = settled("crate", drop, cshell, cguide, [CRATE + [(-.32 if i % 2 else .32) + r.uniform(-.06, .06), .40 + (i // 2) * .46, r.uniform(-.2, .2)] for i in range(15)], 320, .188, 700, False, uses=(tuber,)); incrate = [q for q in incrate if abs(q[0][0] - CRATE[0]) < .66 and abs(q[0][2] - CRATE[2]) < .50 and q[0][1] > .05]; say("bowl", len(inbowl), "crate", len(incrate))
    p, w = Mesh(), Mesh(); rows = heap(p, inbowl, True, 5, 0); rows += heap(w, incrate, False, 4, len(inbowl))
    gl, sa, li = shaker(); co, tr, br = counter(); tw = towel(); import fryer, clipboard; st, pl, bell, wd, lamps = fryer.body(); hb, cs, pp, pg, lb = clipboard.body(); fo = Mesh(); [fo.add(np.array([(sx * .39, 0, sz * .49) for sx, sz in ((-1, -1), (-1, 1), (1, 1), (1, -1))]) + fryer.FRYER + [x, fryer.OIL, fryer.TANK[2]], [(0, 1, 2, 3)], np.array([(0, 0), (0, 1), (1, 1), (1, 0)]), (k, 0)) for k, x in enumerate(fryer.TANKS)]
    objs = {"counter": co.build("counter", COL["counter"]), "trim": tr.build("trim", (.55, .56, .56)), "brass": br.build("brass", (.6, .42, .16)), "board": board().build("board", COL["board"], 50), "bowl": bm_.build("bowl", (.82, .81, .76)), "peeled": p.build("peeled", (.86, .74, .42)), "raw": w.build("raw", (.40, .25, .12)), "crate": cm.build("crate", (.58, .40, .22), 40), "nails": nails.build("nails", (.2, .15, .12)), "towel": tw.build("towel", (.78, .75, .66), 60), "salt": sa.build("salt", (.9, .9, .88)), "lid": li.build("lid", (.6, .6, .6), 50), "grains": grains().build("grains", (.9, .9, .9), 30), "soil": soil().build("soil", (.12, .08, .05), 40),
            "steel": st.build("steel", (.60, .61, .61), 40), "plain": pl.build("plain", (.10, .16, .13), 40), "bell": bell.build("bell", (.6, .42, .16), 50), "ledge": wd.build("ledge", COL["board"], 40), "oil": fo.build("oil", (.55, .30, .06)), "hardboard": hb.build("hardboard", (.27, .16, .09), 40), "clip": cs.build("clip", (.6, .6, .6), 50), "sheets": pp.build("sheets", (.74, .66, .50)), "page": pg.build("page", (.74, .66, .50)), "labels": lb.build("labels", (.66, .56, .38)), **{"lamp%d" % i: l.build("lamp%d" % i, (.5, .3, .1), 50) for i, l in enumerate(lamps)}}
    glass = gl.build("glass", (.9, .9, .9)); glass.hide_render = True
    slab = (("counter", ((-5.2, 8.2), (1.9, 6.5), .0006), (686, 236) if QUICK else (1372, 471)))
    bake([o for n, o in objs.items() if n not in ("counter", *CLIP)], [(*slab, "light_counter", False), (*slab, "light_bare", True), ("board", ((-1.65, 1.65), (3.25, 5.15), .1306), (256, 148) if QUICK else (768, 442), "light_board", False)])
    with open(os.path.join(ROOT, "shaders", "table", "spuds.gdshaderinc"), "w") as f:
        f.write("// Written by tools/table.py: where each potato in the bowl and the crate came to rest, and how it lies (quaternion).\nconst int SPUDS = %d;\nconst vec3 REST[%d] = vec3[%d](%s);\nconst vec4 LIE[%d] = vec4[%d](%s);\n" % (len(rows), len(rows), len(rows), ", ".join("vec3(%.4f, %.4f, %.4f)" % tuple(c) for c, _ in rows), len(rows), len(rows), ", ".join("vec4(%.4f, %.4f, %.4f, %.4f)" % q for _, q in rows)))
    bpy.ops.object.select_all(action="SELECT"); [objs[n].select_set(False) for n in CLIP]; bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "models", "table.glb"), export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False, export_texcoords=True, export_vertex_color="ACTIVE", export_materials="PLACEHOLDER"); say("written")
