"""Building blocks for tools/backyard.py: meshes from numpy, materials from a few words, scattering, plants.
Blender axes: x right, y away from the camera, z up. In the game that is x, -z, y."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix
PI = math.pi
R = np.random.default_rng(5)

# ------------------------------------------------------------------ numbers
def rot_to_euler(M):
    """(n,3,3) rotation matrices to XYZ angles."""
    y = -np.arcsin(np.clip(M[:, 2, 0], -1, 1))
    return np.stack([np.arctan2(M[:, 2, 1], M[:, 2, 2]), y, np.arctan2(M[:, 1, 0], M[:, 0, 0])], 1)

def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def frame(d, up=(0, 0, 1), roll=None):
    """Rotations that lay local +y along d with local +z as close to `up` as it gets."""
    d = unit(np.atleast_2d(np.asarray(d, float))); u = np.broadcast_to(np.asarray(up, float), d.shape)
    s = np.cross(d, u); bad = np.linalg.norm(s, axis=1) < 1e-4; s[bad] = (1, 0, 0); s = unit(s); n = np.cross(s, d)
    if roll is not None: c, k = np.cos(roll)[:, None], np.sin(roll)[:, None]; s, n = s * c + n * k, n * c - s * k
    return np.stack([s, d, n], 2)

_G = np.random.default_rng(99).random((256, 256))
def vnoise(x, y):
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - xi, y - yi; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    g = lambda a, b: _G[a % 256, b % 256]
    return (g(xi, yi) * (1 - fx) + g(xi + 1, yi) * fx) * (1 - fy) + (g(xi, yi + 1) * (1 - fx) + g(xi + 1, yi + 1) * fx) * fy
def fbm(x, y, o=4):
    s, a, t = 0., .5, 0.
    for i in range(o): s = s + a * vnoise(x + 17.3 * i, y - 9.1 * i); t += a; a *= .5; x, y = x * 2.03, y * 2.03
    return s / t

# ------------------------------------------------------------------ meshes
def link(o, coll=None): (coll or bpy.context.scene.collection).objects.link(o); return o

def mesh(name, V, F, mat, coll=None, smooth=False, mat_idx=None, do_link=True, **attrs):
    """V (n,3); F one (m,k) array or a list of them; attrs are per-vertex floats or colours."""
    V = np.asarray(V, np.float32); F = [np.asarray(f, np.int32) for f in (F if isinstance(F, list) else [F]) if len(f)]
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    L = np.concatenate([f.ravel() for f in F]); sz = np.concatenate([np.full(len(f), f.shape[1]) for f in F]); st = np.concatenate([[0], np.cumsum(sz)[:-1]])
    me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L); me.polygons.add(len(sz)); me.polygons.foreach_set("loop_start", st.astype(np.int32))
    if mat_idx is not None: me.polygons.foreach_set("material_index", np.asarray(mat_idx, np.int32))
    me.polygons.foreach_set("use_smooth", np.full(len(sz), smooth))
    for k, v in attrs.items():
        v = np.asarray(v, np.float32)
        if v.ndim == 1: me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v)
        else: me.attributes.new(k, "FLOAT_COLOR", "POINT").data.foreach_set("color", np.hstack([v, np.ones((len(v), 1), np.float32)]).ravel())
    me.update(calc_edges=True)
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]): me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    return link(o, coll) if do_link else o

class Heap:
    """Collects boxes, tubes and patches and becomes one mesh. `var` is a random number per part, for colour."""
    def __init__(s): s.V, s.F, s.var, s.n, s.xf = [], {3: [], 4: []}, [], 0, None      # xf: (3x3, offset) for whatever is added next
    def add(s, V, F, var=None):
        V = np.asarray(V, float)
        if s.xf: V = V @ np.asarray(s.xf[0], float).T + np.asarray(s.xf[1], float)
        s.V.append(V); s.var.append(np.full(len(V), R.random() if var is None else var) if np.ndim(var) == 0 else np.asarray(var))
        for f in (F if isinstance(F, list) else [F]): f = np.asarray(f); s.F[f.shape[1]].append(f + s.n)
        s.n += len(V); return s
    def box(s, size, at, rot=(0, 0, 0), bev=.004, var=None, wob=0.):
        """A box whose edges are broken, because no real edge is sharp."""
        x, y, z = np.asarray(size) / 2; b = min(bev, x * .45, y * .45, z * .45); P = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1): P += [(sx * x, sy * (y - b), sz * (z - b)), (sx * (x - b), sy * y, sz * (z - b)), (sx * (x - b), sy * (y - b), sz * z)]
        P = np.array(P)
        if wob: P = P + R.normal(0, wob, P.shape)
        i = lambda a, b_, c, k: ((a > 0) * 4 + (b_ > 0) * 2 + (c > 0)) * 3 + k; Q, T = [], []
        for a in (-1, 1):
            q = [[i(a, -1, -1, 0), i(a, 1, -1, 0), i(a, 1, 1, 0), i(a, -1, 1, 0)], [i(-1, a, -1, 1), i(-1, a, 1, 1), i(1, a, 1, 1), i(1, a, -1, 1)], [i(-1, -1, a, 2), i(1, -1, a, 2), i(1, 1, a, 2), i(-1, 1, a, 2)]]
            Q += [r if a > 0 else r[::-1] for r in q]
            for c in (-1, 1):
                e = [[i(a, c, -1, 0), i(a, c, 1, 0), i(a, c, 1, 1), i(a, c, -1, 1)], [i(a, -1, c, 0), i(a, 1, c, 0), i(a, 1, c, 2), i(a, -1, c, 2)], [i(-1, a, c, 1), i(1, a, c, 1), i(1, a, c, 2), i(-1, a, c, 2)]]
                Q += [r if (a * c > 0) == (k == 1) else r[::-1] for k, r in enumerate(e)]
                for d in (-1, 1): t = [i(a, c, d, 0), i(a, c, d, 1), i(a, c, d, 2)]; T.append(t if a * c * d > 0 else t[::-1])
        M = np.array(Matrix.Identity(3) if not any(rot) else __import__("mathutils").Euler(rot).to_matrix())
        return s.add(P @ M.T + np.asarray(at), [np.array(Q), np.array(T)], var)
    def tube(s, P, r, k=8, var=None, cap=True):
        """A round bar through the points P; r is one radius or one per point."""
        P = np.asarray(P, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), (n,)); T = unit(np.gradient(P, axis=0)); u = np.array([0, 0, 1.]) if abs(T[0, 2]) < .9 else np.array([1., 0, 0]); V = []
        a = np.arange(k) * 2 * PI / k
        for j in range(n):
            x = unit(np.cross(T[j], u)); u = np.cross(x, T[j]); V.append(P[j] + r[j] * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * u))
        V = np.concatenate(V); i = np.arange(k); q = [np.stack([j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i], 1) for j in range(n - 1)]; F = [np.concatenate(q)]
        if cap: V = np.vstack([V, P[0], P[-1]]); F.append(np.concatenate([np.stack([np.full(k, n * k), (i + 1) % k, i], 1), np.stack([np.full(k, n * k + 1), (n - 1) * k + i, (n - 1) * k + (i + 1) % k], 1)]))
        return s.add(V, F, var)
    def lathe(s, prof, at=(0, 0, 0), k=32, var=None):
        p = np.asarray(prof, float); a = np.arange(k) * 2 * PI / k; V = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), np.full(k, z)], 1) for r, z in p]) + np.asarray(at); i = np.arange(k)
        return s.add(V, np.concatenate([np.stack([j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i], 1) for j in range(len(p) - 1)]), var)
    def grid(s, fn, nu, nv, var=None):
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); V = np.asarray(fn(u.ravel(), v.ravel())).T; i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1)); a = (j * nu + i).ravel()
        return s.add(V, np.stack([a, a + 1, a + nu + 1, a + nu], 1), var)
    def put(s, name, mat, smooth=False, coll=None, do_link=True, **extra):
        return mesh(name, np.concatenate(s.V), [np.concatenate(f) for f in s.F.values() if f], mat, coll, smooth, do_link=do_link, var=np.concatenate(s.var), **extra)

# ------------------------------------------------------------------ materials
class Mat:
    """A few words for the shader nodes that are needed again and again."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new("ShaderNodeOutputMaterial")
    def n(s, kind, props={}, **inp):
        x = s.t.nodes.new("ShaderNode" + kind)
        for k, v in props.items(): setattr(x, k, v)
        for k, v in inp.items(): s.set(x.inputs[int(k[1:]) if k[0] == "i" and k[1:].isdigit() else k.replace("_", " ")], v)
        return x
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], sock)
        elif isinstance(v, str): sock.default_value = rgb(v) + (1,)
        elif isinstance(v, tuple) and len(v) == 3 and sock.type == "RGBA": sock.default_value = v + (1,)
        else: sock.default_value = v
    def pos(s): return s.n("NewGeometry").outputs["Position"]
    def obj(s): return s.n("TexCoord").outputs["Object"]
    def attr(s, name, inst=False, color=False): x = s.n("Attribute", {"attribute_name": name, "attribute_type": "INSTANCER" if inst else "GEOMETRY"}); return x.outputs["Color" if color else "Fac"] if color or "Fac" in x.outputs else x.outputs[2]
    def rand(s): return s.n("ObjectInfo").outputs["Random"]
    def scale(s, v, k): return s.n("Mapping", {"vector_type": "POINT"}, Vector=v, Scale=k).outputs[0]
    def noise(s, v, sc, det=4., rough=.55, dist=0.): return s.n("TexNoise", Vector=v, Scale=sc, Detail=det, Roughness=rough, Distortion=dist).outputs[0]
    def voro(s, v, sc, feature="F1", out=0): return s.n("TexVoronoi", {"feature": feature}, Vector=v, Scale=sc).outputs[out]
    def math(s, op, a, b=0., c=0., clamp=False): return s.n("Math", {"operation": op, "use_clamp": clamp}, i0=a, i1=b, i2=c).outputs[0]
    def fit(s, v, a, b, c=0., d=1.): return s.n("MapRange", {"interpolation_type": "SMOOTHSTEP"}, i0=v, i1=a, i2=b, i3=c, i4=d).outputs[0]
    def mix(s, a, b, f, mode="MIX"): return s.n("Mix", {"data_type": "RGBA", "blend_type": mode}, i0=f, i6=a, i7=b).outputs[2]
    def ramp(s, f, *stops):
        x = s.n("ValToRGB", Fac=f) if "Fac" in s.t.nodes.new("ShaderNodeValToRGB").inputs else s.n("ValToRGB", i0=f); e = x.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for el, (p, c) in zip(e, stops): el.position = p; el.color = rgb(c) + (1,)
        return x.outputs[0]
    def bump(s, h, dist=.01, k=1., normal=None):
        x = s.n("Bump", Height=h, Distance=dist, Strength=k)
        if normal is not None: s.set(x.inputs["Normal"], normal)
        return x.outputs[0]
    def pbr(s, color, rough=.6, normal=None, **kw):
        x = s.n("BsdfPrincipled", Base_Color=color, Roughness=rough)
        if normal is not None: s.set(x.inputs["Normal"], normal)
        for k, v in kw.items(): s.set(x.inputs[k.replace("_", " ")], v)
        return x.outputs[0]
    def sway(s, k):
        """How much the wind moves this: goes into its own picture, which the game uses."""
        x = s.t.nodes.new("ShaderNodeOutputAOV"); x.aov_name = "wind"; s.set(x.inputs["Value"], k); return s
    def done(s, surf): s.t.links.new(surf, s.out.inputs[0]); return s.m

def rgb(h):
    if not isinstance(h, str): return tuple(h)
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))

def leaf_mat(name, lo, hi, thru, gloss=.42, wind=.6, dry=None, light=.45):
    """Leaves let light through, and through them it is yellower than off them."""
    m = Mat(name); a, b = m.attr("var"), m.rand(); f = m.math("ADD", m.math("MULTIPLY", a, .55), m.math("MULTIPLY", b, .45)); big = m.noise(m.pos(), .35, 2.)
    c = m.mix(lo, hi, m.math("ADD", f, m.math("SUBTRACT", big, .5), clamp=True))
    if dry: c = m.mix(c, dry, m.fit(a, .93, .97, 0., .8))
    t = m.mix(c, thru, .65); p = m.pbr(c, gloss, Specular_IOR_Level=.45); q = m.n("BsdfTranslucent", Color=t).outputs[0]
    m.sway(wind); return m.done(m.n("MixShader", i0=light, i1=p, i2=q).outputs[0])

def plain(name, color, rough=.6, wind=0., spread=.0, **kw):
    m = Mat(name); c = color
    if spread: c = m.mix(color, tuple(np.array(rgb(color)) * (1 - spread)), m.attr("var"))
    if wind: m.sway(wind)
    return m.done(m.pbr(c, rough, **kw))

# ------------------------------------------------------------------ scattering
def _nodes():
    if "scatter" in bpy.data.node_groups: return bpy.data.node_groups["scatter"]
    g = bpy.data.node_groups.new("scatter", "GeometryNodeTree"); I = g.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); I.new_socket("What", in_out="INPUT", socket_type="NodeSocketCollection"); I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = g.nodes.new; i, o = N("NodeGroupInput"), N("NodeGroupOutput"); ci = N("GeometryNodeCollectionInfo"); ip = N("GeometryNodeInstanceOnPoints"); L = g.links.new
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True; ip.inputs["Pick Instance"].default_value = True
    L(i.outputs["Geometry"], ip.inputs["Points"]); L(i.outputs["What"], ci.inputs["Collection"]); L(ci.outputs[0], ip.inputs["Instance"])
    def at(name, kind, sock):
        a = N("GeometryNodeInputNamedAttribute"); a.data_type = kind; a.inputs["Name"].default_value = name; L(next(s for s in a.outputs if s.enabled and s.name == "Attribute"), sock)
    at("idx", "INT", ip.inputs["Instance Index"]); at("scl", "FLOAT_VECTOR", ip.inputs["Scale"])
    e = N("FunctionNodeEulerToRotation"); at("rot", "FLOAT_VECTOR", e.inputs[0]); L(e.outputs[0], ip.inputs["Rotation"]); L(ip.outputs[0], o.inputs[0]); return g

_n = [0]
def kinds(objs):
    """Things to scatter: kept out of the scene, only their copies are seen."""
    _n[0] += 1; c = bpy.data.collections.new("k%03d" % _n[0])
    for i, o in enumerate(objs): o.name = "k%03d_%03d" % (_n[0], i); c.objects.link(o)
    return c

def scatter(name, coll, P, rot=None, scl=1., tint=None, coll_out=None, idx=None):
    P = np.asarray(P, np.float32).reshape(-1, 3); n = len(P); me = bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set("co", P.ravel()); A = me.attributes.new
    if rot is None: rot = np.stack([np.zeros(n), np.zeros(n), R.uniform(0, 2 * PI, n)], 1)
    rot = np.asarray(rot, np.float32); scl = np.asarray(scl, np.float32); scl = np.broadcast_to(scl[..., None] if scl.ndim < 2 else scl, (n, 3))
    A("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", rot.ravel()); A("scl", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", scl.astype(np.float32).ravel())
    A("idx", "INT", "POINT").data.foreach_set("value", (R.integers(0, len(coll.objects), n) if idx is None else np.asarray(idx)).astype(np.int32))
    A("tint", "FLOAT", "POINT").data.foreach_set("value", (R.random(n) if tint is None else np.broadcast_to(np.asarray(tint, float), (n,))).astype(np.float32))
    o = link(bpy.data.objects.new(name, me), coll_out); m = o.modifiers.new("s", "NODES"); g = _nodes(); m.node_group = g; key = next(s.identifier for s in g.interface.items_tree if s.name == "What")
    try: m[key] = coll
    except Exception: getattr(m.properties.inputs, key).value = coll
    return o

# ------------------------------------------------------------------ plants
def blades(n, rad, h, w, lean, seed=0, levels=(0, .4, .75), bias=(0, 0)):
    """A round tuft of n blades: arched, tapered, no two alike."""
    r = np.random.default_rng(seed); a = r.uniform(0, 2 * PI, n); q = rad * np.sqrt(r.random(n)); x, y = q * np.cos(a), q * np.sin(a); H = r.uniform(*h, n) * (1 - .25 * (q / max(rad, 1e-6)) ** 2)
    f, b = r.uniform(0, PI, n), r.uniform(0, 2 * PI, n); k = np.abs(r.normal(lean, lean * .5, n)); lx, ly = np.cos(b) * k + bias[0], np.sin(b) * k + bias[1]; W = r.uniform(*w, n) / 2; V = []
    for t in list(levels) + [1.]:
        c = np.stack([x + lx * H * t * t, y + ly * H * t * t, H * (t - .3 * np.hypot(lx, ly) * t * t)], 1); s = np.stack([np.cos(f), np.sin(f), np.zeros(n)], 1) * (W * (1 - t ** 2.2))[:, None]
        V += [c - s, c + s] if t < 1 else [c]
    m = len(levels); V = np.stack(V, 1).reshape(-1, 3); o = np.arange(n)[:, None] * (2 * m + 1); Q = np.concatenate([o + np.array([[2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2]]) for j in range(m - 1)]); T = o + np.array([[2 * m - 2, 2 * m - 1, 2 * m]])
    tt = np.tile(np.array(sum(([t, t] for t in levels), []) + [1.]), n); return V, [Q, T], np.repeat(r.random(n), 2 * m + 1), tt

LEAF = {  # half widths along the length
    "oak": [(0, .02), (.10, .05), (.20, .15), (.27, .11), (.38, .22), (.46, .14), (.58, .27), (.67, .17), (.80, .22), (.90, .15), (1, .0)],
    "ovate": [(0, .02), (.12, .17), (.30, .30), (.50, .30), (.72, .19), (.90, .06), (1, 0)], "maple": [(0, .03), (.10, .30), (.20, .22), (.34, .50), (.44, .26), (.62, .30), (.74, .12), (1, 0)],
    "long": [(0, .02), (.2, .09), (.5, .11), (.8, .06), (1, 0)], "petal": [(0, .05), (.35, .16), (.75, .20), (.95, .11), (1, .03)], "round": [(0, .06), (.2, .30), (.5, .46), (.8, .36), (1, .08)]}

def leaves(shape, base, d, up, size, fold=.35, curl=.25, seed=0, wave=0.):
    """Many leaves at once: base points, directions, upper sides, lengths."""
    r = np.random.default_rng(seed); L = np.array(LEAF[shape]); m = len(L); n = len(base); M = frame(d, up) if np.ndim(up) == 1 else np.stack([unit(np.cross(d, up)), unit(d), unit(np.cross(unit(np.cross(d, up)), unit(d)))], 2)
    t, w = L[:, 0], L[:, 1]; cu = (r.normal(curl, .18, n))[:, None]; fo = np.clip(r.normal(fold, .15, n), .02, 1.)[:, None]; wv = wave * np.sin(t * 19)[None] * r.uniform(.5, 1, n)[:, None]
    mid = np.stack([np.zeros((n, m)), np.broadcast_to(t, (n, m)) * (1 - .15 * np.abs(cu)), -cu * t ** 2], 2); L_ = mid + np.stack([np.broadcast_to(-w, (n, m)), np.zeros((n, m)), fo * w + wv], 2); R_ = mid + np.stack([np.broadcast_to(w, (n, m)), np.zeros((n, m)), fo * w - wv], 2)
    P = np.concatenate([L_, mid, R_], 1) * np.asarray(size)[:, None, None]; V = np.einsum("nij,nkj->nki", M, P) + np.asarray(base)[:, None]; j = np.arange(m - 1)
    f = np.concatenate([np.stack([j, j + m, j + m + 1, j + 1], 1), np.stack([j + m, j + 2 * m, j + 2 * m + 1, j + m + 1], 1)]); F = (np.arange(n)[:, None, None] * 3 * m + f[None]).reshape(-1, 4)
    return V.reshape(-1, 3), F, np.repeat(r.random(n), 3 * m)

def twig(name, shape, mats, n=15, length=.42, size=(.08, .12), spread=.95, droop=.3, seed=0, fold=.35, tip=3, fruit=None):
    """A shoot with leaves all round, longest in the middle. Trees and shrubs are built of thousands of these."""
    r = np.random.default_rng(seed); s = np.sort(r.uniform(.12, 1, n)); s[-tip:] = 1.; bend = r.normal(0, .12, 2); c = lambda t: np.stack([bend[0] * t ** 2, t, bend[1] * t ** 2 - droop * .35 * t ** 2], 1) * length
    a = np.arange(n) * 2.4 + r.normal(0, .3, n); fw = np.where(s >= 1, .75, .35) + r.normal(0, .15, n); d = np.stack([np.cos(a) * spread, fw, np.sin(a) * spread * .55 - droop * r.uniform(.2, 1, n)], 1); up = unit(np.stack([r.normal(0, .35, n), r.normal(0, .35, n), np.ones(n)], 1))
    V, F, var = leaves(shape, c(s), d, up, r.uniform(*size, n) * (1.1 - .35 * np.abs(s - .6)), fold=fold, seed=seed); h = Heap(); h.add(V, F, var); nl = len(F); t = np.linspace(0, 1, 5); h.tube(c(t), np.linspace(.0045, .0015, 5), 3, cap=False)
    return mesh(name, np.concatenate(h.V), np.concatenate(h.F[4]), mats, smooth=True, do_link=False, mat_idx=np.r_[np.zeros(nl), np.ones(12)], var=np.concatenate(h.var))

def grow(seed, height, trunk_r, limbs=14, lean=(0, 0), first=.28, spread=1., shape="round", dens=1., extra=(), up=.25):
    """Trunk, limbs, branches, branchlets: tubes for the wood, and where twigs go."""
    r = np.random.default_rng(seed); wood = Heap(); tips = []
    def path(p, d, L, n, wander, lift):
        P = [np.array(p, float)]; d = unit(np.array(d, float))
        for i in range(n): d = unit(d + r.normal(0, wander, 3) + np.array([0, 0, lift])); P.append(P[-1] + d * L / n)
        return np.array(P)
    def at(P, f): x = f * (len(P) - 1); i = min(int(x), len(P) - 2); return P[i] + (P[i + 1] - P[i]) * (x - i), unit(P[i + 1] - P[i])
    def off(d, ang, az): s = unit(np.cross(d, (0, 0, 1.) if abs(d[2]) < .95 else (1., 0, 0))); u = np.cross(s, d); return unit(d * math.cos(ang) + (s * math.cos(az) + u * math.sin(az)) * math.sin(ang))
    T = path((0, 0, 0), (lean[0], lean[1], 1), height * .88, 14, .055, .03); tr = trunk_r * (1 - np.linspace(0, 1, 15) ** 1.1 * .9); T = np.vstack([T[0], T[0] + (T[1] - T[0]) * .12, T[0] + (T[1] - T[0]) * .4, T[1:]]); tr = np.r_[trunk_r * 1.75, trunk_r * 1.28, trunk_r * 1.05, tr[1:]]; wood.tube(T, tr, 28)
    prof = {"round": lambda f: .55 + .55 * math.sin(PI * min(1, f * .9 + .12)) - .35 * f, "tall": lambda f: .75 - .45 * f, "cone": lambda f: 1.05 - .95 * f}[shape]; todo = [(first + (1 - first) * ((i + .5) / limbs) ** .9, i * 2.4 + r.normal(0, .3), None, None) for i in range(limbs)] + list(extra)
    for f, az, ln, ang in todo:
        p, d = at(T, f); L = ln or height * .46 * prof(f) * spread * r.uniform(.8, 1.15); lr = max(.012, float(np.interp(f, np.linspace(0, 1, len(tr)), tr)) * (.62 if ln is None else .7)); B = path(p, off(d, ang or r.uniform(.85, 1.25) * (1 - .35 * f), az), L, 8, .13, up * .22); wood.tube(B, lr * (1 - np.linspace(0, 1, 9) * .85), 10); nb = max(3, int(L * 2.1 * dens))
        for j in range(nb):
            g = .22 + .78 * (j + r.random()) / nb; q, e = at(B, min(g, .99)); L2 = L * .42 * (1.15 - .6 * g) * r.uniform(.7, 1.25); C = path(q, off(e, r.uniform(.6, 1.1), j * 2.4 + r.normal(0, .4)), L2, 5, .18, up * .22); wood.tube(C, max(.006, lr * .34 * (1.1 - .6 * g)) * (1 - np.linspace(0, 1, 6) * .8), 5, cap=False); nc = max(3, int(L2 * 4.6 * dens))
            for k in range(nc):
                g2 = .2 + .8 * (k + r.random()) / nc; q2, e2 = at(C, min(g2, .99)); L3 = min(1.1, L2 * .5) * r.uniform(.6, 1.2); D = path(q2, off(e2, r.uniform(.5, 1.1), k * 2.4 + r.normal(0, .5)), L3, 3, .2, .05); wood.tube(D, np.linspace(.008, .003, 4), 3, cap=False)
                for g3 in np.linspace(.25, 1., max(2, int(L3 * 5.5 * dens))): q3, e3 = at(D, min(g3, .999)); tips.append(np.r_[q3, off(e3, r.uniform(.1, .9), r.uniform(0, 6.28))])
            tips.append(np.r_[C[-1], unit(C[-1] - C[-2])])
    return wood, np.array(tips)

def tree(name, coll_twigs, bark, seed, height, trunk_r, scl=1., at=None, turn=0., thin=1., **kw):
    """Its own collection, so that it can be planted more than once."""
    wood, tips = grow(seed, height, trunk_r, **kw); c = bpy.data.collections.new(name); wood.put(name + "_wood", bark, True, c); r = np.random.default_rng(seed)
    if thin < 1: tips = tips[r.random(len(tips)) < thin]
    M = frame(unit(tips[:, 3:] + np.array([0, 0, -.12])), roll=r.normal(0, .5, len(tips))); scatter(name + "_leaves", coll_twigs, tips[:, :3], rot_to_euler(M), r.uniform(.75, 1.25, len(tips)) * scl, coll_out=c); print("tree", name, len(tips), "twigs")
    if at is not None: plant(c, at, turn)
    return c

def plant(c, at, turn=0., scl=1.): e = bpy.data.objects.new(c.name + "_i", None); e.instance_type = "COLLECTION"; e.instance_collection = c; e.location = at; e.rotation_euler.z = turn; e.scale = (scl,) * 3 if np.ndim(scl) == 0 else scl; return link(e)

def mound(name, twigs, at, rad, n, scl=1., seed=0, inner=.55, lift=.35, tint=None):
    """A shrub: shoots pointing out of a lumpy dome."""
    r = np.random.default_rng(seed); d = unit(r.normal(0, 1, (n, 3))); d[:, 2] = np.abs(d[:, 2]) * 1.1 - .12; d = unit(d); lump = 1 + .28 * (fbm(d[:, 0] * 2.2 + seed * 3.1, d[:, 1] * 2.2 + d[:, 2] * 1.7) - .5) * 2; q = (inner + (1 - inner) * r.random(n) ** .5) * lump
    P = d * np.asarray(rad) * q[:, None]; P[:, 2] = np.maximum(P[:, 2], .03); M = frame(unit(d + np.array([0, 0, lift]) + r.normal(0, .28, (n, 3))), roll=r.normal(0, .6, n)); return scatter(name, twigs, P + np.asarray(at), rot_to_euler(M), r.uniform(.75, 1.2, n) * scl, tint=tint)
