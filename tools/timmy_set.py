"""Everything around and on Timmy that is not him moving: skin, cap, hair, cloth, and his little station by the flower pots.
Metres in his own space (he sits at the origin and looks along -y, his left is +x). Used by tools/timmy_render.py."""
import bpy, math, os, numpy as np
from mathutils import Vector, Matrix
import timmy_act as act
AS = os.environ.get("ASSETS", os.path.expanduser("~/.cache/timmy-assets/assets")) + "/"
# ------------------------------------------------------------------ shader shorthand
class Mat:
    def __init__(s, name, rough=.6, spec=.5):
        s.m = bpy.data.materials.new(name); s.t = s.m.node_tree; s.N, s.L = s.t.nodes, s.t.links; s.b = next(n for n in s.N if n.type == "BSDF_PRINCIPLED"); s.b.inputs["Roughness"].default_value = rough; s.b.inputs["Specular IOR Level"].default_value = spec
    def put(s, sock, v):
        i = s.b.inputs[sock] if isinstance(sock, str) else sock
        if hasattr(v, "node"): s.L.new(v, i)
        elif isinstance(v, (tuple, list)): i.default_value = (*v, 1) if len(v) == 3 and i.type == "RGBA" else v
        else: i.default_value = v
        return s
    def node(s, kind, out=0, **k):
        n = s.N.new("ShaderNode" + kind)
        for a, v in k.items():
            if a.startswith("i_"): q = a[2:]; s.put(n.inputs[int(q) if q.isdigit() else q.replace("_", " ")], v)
            else: setattr(n, a, v)
        return n.outputs[out]
    def math(s, op, a, b=0., c=None, clamp=False):
        n = s.N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp; [s.put(n.inputs[i], v) for i, v in enumerate((a, b, c)) if v is not None]; return n.outputs[0]
    def mix(s, f, a, b, how="MIX"): n = s.N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = how; s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def attr(s, name, out="Vector"): n = s.N.new("ShaderNodeAttribute"); n.attribute_name = name; return n.outputs[out]
    def obj(s): return s.node("TexCoord", 3)
    def noise(s, at, scale, detail=4., rough=.55, out=0): return s.node("TexNoise", out, i_Vector=at, i_Scale=scale, i_Detail=detail, i_Roughness=rough)
    def span(s, v, a, b, to0=0., to1=1.): n = s.N.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"; s.put(n.inputs[0], v); [s.put(n.inputs[i + 1], q) for i, q in enumerate((a, b, to0, to1))]; return n.outputs[0]
    def xyz(s, v): n = s.N.new("ShaderNodeSeparateXYZ"); s.L.new(v, n.inputs[0]); return n.outputs
    def scale(s, v, k): n = s.N.new("ShaderNodeVectorMath"); n.operation = "MULTIPLY"; s.L.new(v, n.inputs[0]); n.inputs[1].default_value = k; return n.outputs[0]
    def bump(s, h, strength, dist): n = s.N.new("ShaderNodeBump"); n.inputs["Strength"].default_value = strength; n.inputs["Distance"].default_value = dist; s.L.new(h, n.inputs["Height"]); s.L.new(n.outputs[0], s.b.inputs["Normal"]); return s
    def image(s, path, data=False): n = s.N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(path, check_existing=True); n.image.colorspace_settings.name = "Non-Color" if data else "sRGB"; return n
# ------------------------------------------------------------------ shapes
class Shape:
    def __init__(s): s.v, s.f, s.n = [], [], 0
    def add(s, v, f): s.v.append(np.asarray(v, float)); s.f += [[i + s.n for i in q] for q in f]; s.n += len(v); return s
    def lathe(s, prof, seg=40, at=(0, 0, 0), R=None):       # radius, height
        p = np.array(prof, float); a = np.arange(seg) * 2 * math.pi / seg; v = np.stack([np.outer(p[:, 0], np.cos(a)), np.outer(p[:, 0], np.sin(a)), np.repeat(p[:, 1:2], seg, 1)], 2).reshape(-1, 3); v = v if R is None else v @ np.asarray(R).T; return s.add(v + at, [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(len(p) - 1) for j in range(seg)])
    def box(s, c, size, R=None, soft=.0025):
        h = np.array(size, float) / 2; k = min(soft, h.min() * .6); v = []
        for ax in range(3):
            for sg in (-1, 1):
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): q = np.zeros(3); q[ax] = sg * h[ax]; q[(ax + 1) % 3] = a * (h[(ax + 1) % 3] - k); q[(ax + 2) % 3] = b * (h[(ax + 2) % 3] - k); v.append(q)
        v = np.array(v); m = bpy.data.meshes.new("tmp"); import bmesh; bm = bmesh.new(); [bm.verts.new(q) for q in v]; bmesh.ops.convex_hull(bm, input=bm.verts); bm.verts.index_update(); vv = np.array([q.co for q in bm.verts]); ff = [[q.index for q in f.verts] for f in bm.faces]; bm.free(); bpy.data.meshes.remove(m); vv = vv if R is None else vv @ np.asarray(R).T; return s.add(vv + np.asarray(c, float), ff)
    def tube(s, pts, r, seg=10):
        p = np.asarray(pts, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12; r = np.broadcast_to(np.asarray(r, float), len(p)); u = np.cross(t[0], [.31, .17, .93]); v = []; a = np.arange(seg) * 2 * math.pi / seg
        for i in range(len(p)): u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u); w = np.cross(t[i], u); v += [p[i] + r[i] * (math.cos(q) * u + math.sin(q) * w) for q in a]
        return s.add(v, [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(len(p) - 1) for j in range(seg)] + [list(range(seg))[::-1], [(len(p) - 1) * seg + j for j in range(seg)]])
    def make(s, name, mat, smooth=True, angle=40):
        me = bpy.data.meshes.new(name); me.from_pydata(np.concatenate(s.v), [], s.f); me.materials.append(mat.m if isinstance(mat, Mat) else mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle))
        return o
def Rz(a): return np.array(Matrix.Rotation(a, 3, "Z"))
def Rx(a): return np.array(Matrix.Rotation(a, 3, "X"))
def Ry(a): return np.array(Matrix.Rotation(a, 3, "Y"))
def grid(name, v, nu, nv, mat, closed=False):       # a sheet of nu x nv points
    f = [(i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv if closed else nv - 1)]; s = Shape(); s.add(np.asarray(v).reshape(-1, 3), f); return s.make(name, mat, True, 180)
# ------------------------------------------------------------------ surfaces
def wood(name, col, dark, along=(1, 14, 14), rough=.72, worn=.35):
    m = Mat(name, rough, .35); at = m.obj(); g = m.noise(m.scale(at, along), 9., 6., .62); l = m.noise(at, 5., 3.); c = m.mix(m.span(g, .34, .66), dark, col); c = m.mix(m.math("MULTIPLY", m.span(l, .45, .75), worn), c, tuple(min(1, .55 * q + .22) for q in col)); return m.put("Base Color", c).bump(g, .35, .002)
def metal(name, col, rough=.35, dirt=.4):
    m = Mat(name, rough); at = m.obj(); n = m.noise(at, 14., 6., .65); m.put("Metallic", 1.).put("Base Color", m.mix(m.span(n, .42, .72, 0, dirt), col, tuple(q * .45 for q in col))); return m.put("Roughness", m.span(n, .3, .7, rough * .8, min(1, rough * 1.6))).bump(m.noise(at, 40., 3.), .12, .0015)
def enamel(name, col, rim=None, z=None):
    m = Mat(name, .16, .6); m.put("Coat Weight", .5).put("Coat Roughness", .06); at = m.obj(); c = m.mix(m.span(m.noise(at, 23., 5., .7), .66, .72), col, (.05, .035, .03))
    if rim: c = m.mix(m.span(m.xyz(at)[2], z - .004, z - .002), c, rim)
    return m.put("Base Color", c)
def potato_skin():
    """Raw skin where `bare` is 0, wet yellow flesh where it is 1."""
    m = Mat("potato", .7, .4); at = m.obj(); n = m.noise(at, 55., 6., .65); l = m.noise(at, 11., 3.); eye = m.span(m.node("TexVoronoi", 0, i_Vector=at, i_Scale=30.), .05, .16); raw = m.mix(m.span(n, .3, .7), (.205, .118, .052), (.40, .262, .130)); raw = m.mix(m.span(l, .45, .7, 0, .55), raw, (.13, .078, .040)); raw = m.mix(eye, (.09, .05, .025), raw)
    bare = m.attr("bare", "Fac"); fl = m.mix(m.noise(at, 26., 3.), (.72, .53, .205), (.80, .63, .30)); m.put("Base Color", m.mix(bare, raw, fl)); m.put("Roughness", m.span(bare, 0, 1, .72, .30)); m.put("Subsurface Weight", m.math("MULTIPLY", bare, .35)).put("Subsurface Radius", (1., .6, .25)).put("Subsurface Scale", .006); return m.bump(n, .25, .0012)
def spud(seed, size=(.050, .036, .032), nu=26, nv=22):
    r = np.random.default_rng(seed); th = np.linspace(0, math.pi, nu); ph = np.arange(nv) * 2 * math.pi / nv; T, P = np.meshgrid(th, ph, indexing="ij"); d = np.stack([np.cos(T), np.sin(T) * np.cos(P), np.sin(T) * np.sin(P)], 2); k = np.ones(T.shape)
    for _ in range(9): w = r.normal(size=3) * 2.2; k += .035 * np.sin(d @ w + r.uniform(0, 6.3))
    e = 1 - .10 * np.abs(d[..., 0:1]) ** 3; return d * k[..., None] * np.array(size) * np.concatenate([np.ones_like(e), e, e], 2)
def bare(o, v): a = o.data.attributes.get("bare") or o.data.attributes.new("bare", "FLOAT", "POINT"); a.data.foreach_set("value", np.broadcast_to(np.asarray(v, np.float32).ravel(), len(o.data.vertices)).copy())
def heap(name, mat, spots, v=0., size=(.050, .037, .033), seed=0):
    r = np.random.default_rng(seed); sh = Shape()
    for i, p in enumerate(spots):
        q = spud(seed * 100 + i, np.array(size) * r.uniform(.82, 1.14)); nu, nv = q.shape[:2]; R = Rz(r.uniform(0, 6.3)) @ Ry(r.uniform(-.5, .5)) @ Rx(r.uniform(0, 6.3)); sh.add(q.reshape(-1, 3) @ R.T + p, [(a * nv + b, a * nv + (b + 1) % nv, (a + 1) * nv + (b + 1) % nv, (a + 1) * nv + b) for a in range(nu - 1) for b in range(nv)])
    o = sh.make(name, mat, True, 180); bare(o, v); return o
# ------------------------------------------------------------------ the boy's surfaces
def skin(folder="young_caucasian_female"):
    d = AS + "skins/" + folder + "/"; f = [x for x in sorted(os.listdir(d)) if x.endswith(".png") and "diffuse" in x.lower()] or [x for x in sorted(os.listdir(d)) if x.endswith(".png")]
    m = Mat("skin", .47, .42); r = m.attr("rest"); q = m.xyz(r); t = m.image(d + f[0]).outputs[0]; c = m.mix(1., t, (.90, .70, .57), "MULTIPLY")
    def blob(x, y, z, rad): n = m.N.new("ShaderNodeVectorMath"); n.operation = "DISTANCE"; m.L.new(m.node("CombineXYZ", 0, i_X=m.math("ABSOLUTE", q[0]), i_Y=q[1], i_Z=q[2]), n.inputs[0]); n.inputs[1].default_value = (x, y, z); return m.span(n.outputs[1], rad, 0.)
    c = m.mix(m.math("MULTIPLY", blob(.046, -.135, 1.292, .034), .42), c, (.60, .19, .13)); c = m.mix(m.math("MULTIPLY", blob(0, -.172, 1.300, .020), .30), c, (.62, .22, .15)); fr = m.span(m.noise(r, 190., 2., .5), .58, .65); c = m.mix(m.math("MULTIPLY", m.math("MULTIPLY", fr, m.span(blob(.028, -.150, 1.298, .062), 0., .6)), .62), c, (.27, .12, .055)); c = m.mix(m.span(m.noise(r, 16., 4., .6), .5, .75, 0, .22), c, (.55, .24, .15))
    m.put("Base Color", c).put("Subsurface Weight", .22).put("Subsurface Radius", (1., .36, .18)).put("Subsurface Scale", .007); n = m.noise(r, 420., 3., .6); return m.put("Roughness", m.span(m.noise(r, 60., 3.), .3, .7, .40, .56)).bump(n, .10, .0006)
def creases(m, r, size, seed=0., wide=.085):      # where cloth has been folded and sat on: thin ridges a hand apart, 0..1
    w = m.noise(m.scale(r, tuple(q * 1.7 for q in size)), 1., 3., .5); n = m.noise(m.scale(r, size), 1., 2.5, .5); e = m.math("ADD", n, m.math("MULTIPLY", m.math("SUBTRACT", w, .5), .35)); a = m.math("ABSOLUTE", m.math("SUBTRACT", e, .5 + seed)); return m.math("MULTIPLY", m.math("POWER", m.span(a, wide, 0.), 1.4), m.span(m.noise(r, 6.5, 2., .5), .38, .62))      # not everywhere
def denim():
    m = Mat("denim", .86, .25); r = m.attr("rest"); q = m.xyz(r); ax = m.math("ABSOLUTE", q[0]); w = m.noise(m.scale(r, (900, 900, 260)), 1., 2., .7); n = m.noise(r, 7., 5., .62); fade = m.math("ADD", m.math("MULTIPLY", m.span(m.math("ABSOLUTE", m.math("SUBTRACT", q[2], .43)), .16, .02), m.span(q[1], .02, -.06)), m.span(n, .48, .75, 0, .55), clamp=True)
    c = m.mix(fade, (.018, .036, .082), (.105, .165, .265)); c = m.mix(m.span(w, .35, .7, 0, .20), c, (.20, .27, .37)); k = m.math("MAXIMUM", creases(m, r, (8, 8, 26), 0., .15), m.math("MULTIPLY", creases(m, r, (20, 20, 13), .06, .13), .5)); c = m.mix(m.math("MULTIPLY", k, .20), c, (.19, .26, .36)); c = m.mix(m.span(m.noise(r, 34., 4., .65), .52, .72, 0, .30), c, (.014, .028, .062)); c = m.mix(m.span(m.noise(r, 4.2, 4., .7), .60, .74, 0, .55), c, (.115, .085, .055))       # soil on the knees
    def line(v, at, wd): return m.span(m.math("ABSOLUTE", m.math("SUBTRACT", v, at)), wd, wd * .4)
    front = m.span(q[1], -.03, -.05); box = m.math("MAXIMUM", m.math("MULTIPLY", line(ax, .052, .0035), m.math("MULTIPLY", m.span(q[2], .885, .890), m.span(q[2], .992, .988))), m.math("MULTIPLY", m.math("MAXIMUM", line(q[2], .888, .0035), line(q[2], .984, .005)), m.span(ax, .054, .052)))
    st = m.math("MULTIPLY", box, front); st = m.math("MAXIMUM", st, m.math("MAXIMUM", line(q[2], .855, .004), line(q[2], 1.010, .004))); st = m.math("MAXIMUM", st, m.math("MULTIPLY", line(ax, .150, .0035), m.span(q[2], .80, .78))); c = m.mix(m.math("MULTIPLY", st, .75), c, (.46, .27, .10)); c = m.mix(m.span(q[2], .158, .156), c, (.27, .36, .47)); c = m.mix(m.math("MULTIPLY", line(q[2], .158, .006), .8), c, (.02, .035, .07))
    h = m.math("ADD", m.math("MULTIPLY", w, .15), m.math("ADD", m.math("MULTIPLY", st, .5), m.math("ADD", m.noise(m.scale(r, (30, 30, 16)), 1., 5., .6), m.math("MULTIPLY", k, .55)))); return m.put("Base Color", c).put("Sheen Weight", .08).put("Sheen Roughness", .5).bump(h, .75, .0075)
def jersey():
    m = Mat("jersey", .9, .2); r = m.attr("rest"); q = m.xyz(r); n = m.noise(r, 5., 5., .6); c = m.mix(m.span(n, .35, .7), (.006, .105, .108), (.016, .185, .178)); c = m.mix(m.span(m.noise(r, 300., 2.), .3, .7, 0, .18), c, (.06, .27, .26)); a = m.attr("hem", "Fac"); c = m.mix(m.math("MULTIPLY", a, .6), c, (.003, .055, .058)); k = m.math("MAXIMUM", creases(m, r, (13, 13, 8)), m.math("MULTIPLY", creases(m, r, (8, 8, 19), -.05), .8)); c = m.mix(m.span(q[2], 1.02, 1.14, 0, .28), c, (.05, .24, .23)); c = m.mix(m.span(m.noise(r, 9., 5., .7), .60, .76, 0, .38), c, (.035, .070, .058))      # faded on the shoulders, and not quite clean
    h = m.math("ADD", m.math("ADD", m.noise(m.scale(r, (26, 26, 20)), 1., 5., .6), m.math("MULTIPLY", k, .7)), m.math("MULTIPLY", a, .35)); return m.put("Base Color", c).put("Sheen Weight", .10).bump(h, .8, .0085)
def eyes(m0):
    n = m0.node_tree.nodes; b = next(q for q in n if q.type == "BSDF_PRINCIPLED"); [setattr(q.image, "filepath", AS + "eyes/materials/blue_eye.png") for q in n if q.type == "TEX_IMAGE"]; b.inputs["Roughness"].default_value = .08; b.inputs["Coat Weight"].default_value = 1.; b.inputs["Coat Roughness"].default_value = .02
    t = m0.node_tree; l = b.inputs["Base Color"].links      # in the shade of his brow, not glowing
    if l: h = n.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = .45; h.inputs["Value"].default_value = .44; t.links.new(l[0].from_socket, h.inputs["Color"]); t.links.new(h.outputs[0], b.inputs["Base Color"])
# ------------------------------------------------------------------ cap and hair, in the resting space of his head
SKULL, ROUND = np.array([0, -.053, 1.322]), np.array([.081, .101, .098])
def head_dir(az, el): return np.array([math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)])       # az 0 is his face, positive to his left
def edge(az): return .50 * (1 + math.cos(az)) / 2 + .10 * (1 - math.cos(az)) / 2          # how high round the head the cap sits: up on the brow, down at the back
def cap():
    m = Mat("cap", .88, .25); at = m.attr("rest"); n = m.noise(at, 9., 4.); c = m.mix(m.span(n, .35, .7), (.245, .008, .008), (.400, .017, .013)); c = m.mix(m.span(m.noise(at, 420., 2.), .3, .7, 0, .16), c, (.50, .08, .06)); h = m.math("ADD", m.noise(at, 40., 3.), m.math("MULTIPLY", m.attr("seam", "Fac"), -1.6)); m.put("Base Color", m.mix(m.math("MULTIPLY", m.attr("seam", "Fac"), .55), c, (.10, .004, .004))).put("Sheen Weight", .08).bump(h, .5, .003); made = []
    nu, nv = 26, 96; v = np.zeros((nu, nv, 3)); seam = np.zeros((nu, nv)); az = np.arange(nv) * 2 * math.pi / nv
    for j, a in enumerate(az):
        e0 = edge(a) + .44 * math.exp(-(math.atan2(math.sin(a), math.cos(a)) / .36) ** 4)          # the half-moon above the strap, on his forehead now
        for i in range(nu): e = e0 + (math.pi / 2 - e0) * (i / (nu - 1)); d = head_dir(a, e); puff = .0085 + .006 * math.sin(min(1, i / 9) * math.pi / 2) - .003 * (i / nu) ** 3; v[i, j] = SKULL + d * (ROUND + puff) * (1 + .010 * math.cos(6 * a) * math.sin(e * 2)); seam[i, j] = max(0, 1 - abs(((a * 6 / (2 * math.pi) + .5) % 1) - .5) * nv / 6 / 1.1) + (i < 1)
    o = grid("cap", v, nu, nv, m, True); made.append((o, v.reshape(-1, 3), seam.ravel()))
    u = np.linspace(-1, 1, 41); s = np.linspace(0, 1, 14); b = np.zeros((14, 41, 3))              # the bill, down his neck
    for i, q in enumerate(s):
        for j, k in enumerate(u): a = math.pi + k * .95; d = head_dir(a, edge(a)); p = SKULL + d * (ROUND + .010); reach = .068 * math.sqrt(max(0, 1 - (abs(k) ** 2.6))); b[i, j] = p + np.array([d[0] * .15 * q * reach, reach * q, -.42 * reach * q - .020 * q * (k * k) + .004 * math.sin(q * 3)])
    o = grid("bill", b, 14, 41, m); made.append((o, b.reshape(-1, 3), (np.repeat(s[:, None], 41, 1) > .93).ravel() * .8)); sh = o.modifiers.new("thick", "SOLIDIFY"); sh.thickness = .0035
    st = np.linspace(-.52, .52, 25); p = np.array([SKULL + head_dir(a, edge(a) + .035) * (ROUND + .0100) for a in st]); w = np.stack([p + [0, 0, -.008], p + [0, 0, .008]]); o = grid("strap", w, 2, 25, m); made.append((o, w.reshape(-1, 3), np.zeros(50))); sh = o.modifiers.new("thick", "SOLIDIFY"); sh.thickness = .002
    s = Shape().lathe([(0, .0045), (.0055, .0035), (.0068, 0), (.006, -.002)], 14, SKULL + [0, 0, ROUND[2] + .0095]); o = s.make("button", m); made.append((o, np.concatenate(s.v), np.zeros(len(s.v[0]))))
    for o, r, sm in made: a = o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", r.astype(np.float32).ravel()); a = o.data.attributes.new("seam", "FLOAT", "POINT"); a.data.foreach_set("value", np.clip(sm, 0, 1).astype(np.float32))
    return [q[0] for q in made]
def hair(n=6500, seed=4):
    """Sandy hair that sticks out under the cap: over the ears, down the neck, and a tuft through the half-moon."""
    r = np.random.default_rng(seed); P, R = [], []; seg = 7; clump = {}
    while len(P) < n:
        tuft = r.random() < .30; az = r.normal(0, .26) if tuft else r.uniform(-math.pi, math.pi)
        if tuft: el = edge(az) + r.uniform(.05, .36)
        else:
            el = edge(az) + r.uniform(-.42, .10); face = abs(az) < 1.28
            if face and el < edge(az) - .02 - .10 * max(0, abs(az) - .5): continue
            if abs(abs(az) - 1.62) < .22 and el < edge(az) - .16: continue                       # leave the ears free
        root = SKULL + head_dir(az, el) * (ROUND + .001); d = head_dir(az, el); key_ = (round(az * 9), round(el * 9)); c = clump.setdefault(key_, r.normal(size=3))
        L = r.uniform(.030, .050) if tuft else r.uniform(.018, .036); down = np.array([0, 0, -1.]); fwd = np.array([.35 + .3 * c[0], -1, 0]) if tuft or abs(az) < 1.2 else np.array([math.sin(az) * .3, .5, 0]); p = root.copy(); q = act.unit(d * (1.2 if tuft else .7) + fwd * (.55 if tuft else .15) + down * (.1 if tuft else .8) + c * .16 + r.normal(size=3) * .10); line = [p.copy()]
        for i in range(seg - 1): q = act.unit(q + down * (.26 if tuft else .16) + c * .05 + r.normal(size=3) * .05); p = p + q * L / (seg - 1); e = (p - SKULL) / (ROUND + .002); k = np.linalg.norm(e); p = SKULL + e / k * (ROUND + .002) if k < 1 else p; line.append(p.copy())
        P.append(line); R.append(r.uniform(.00016, .00026))
    P = np.array(P, np.float32); cu = bpy.data.hair_curves.new("hair"); cu.add_curves([seg] * n); cu.attributes["position"].data.foreach_set("vector", P.ravel()); rad = np.repeat(np.array(R, np.float32)[:, None], seg, 1) * np.linspace(1.5, .5, seg, dtype=np.float32); a = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", rad.ravel())
    m = bpy.data.materials.new("hair"); t = m.node_tree; t.nodes.clear(); h = t.nodes.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = "MELANIN"; h.inputs["Melanin"].default_value = .36; h.inputs["Melanin Redness"].default_value = .62; h.inputs["Roughness"].default_value = .34; h.inputs["Radial Roughness"].default_value = .5; h.inputs["Random Color"].default_value = .5; t.links.new(h.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); cu.materials.append(m); o = bpy.data.objects.new("hair", cu); bpy.context.scene.collection.objects.link(o); return [o]
# ------------------------------------------------------------------ his station
def ease_out(t): t = min(1., max(0., t)); return 1 - (1 - t) ** 2
BUCKET = np.array([-.02, -.47, 0.]); SLATE, SLATE_TURN, SLATE_TILT, SLATE_SIZE = np.array([.500, -.470, .150]), .36, .30, (.36, .28)       # its middle, how it stands, how big: the game writes on it
def station():
    """What stands still. Returns the objects that belong to the garden picture, not to the moving one."""
    legs = wood("old_legs", (.33, .235, .145), (.135, .088, .050), (14, 14, 1)); old = wood("old_wood", (.33, .235, .145), (.135, .088, .050)); pale = wood("crate_wood", (.46, .33, .195), (.23, .150, .082)); zinc = metal("zinc", (.60, .62, .63), .36, .5); r = np.random.default_rng(3); S0 = []; T = act.SEAT - .004
    S0.append(Shape().lathe([(0, T), (.150, T), (.160, T - .004), (.163, T - .014), (.158, T - .030), (.145, T - .034), (0, T - .034)], 48, (0, .02, 0)).make("seat", old)); s = Shape()
    for i in range(4): a = math.pi / 4 + i * math.pi / 2; c, q = math.cos(a), math.sin(a); s.tube([(.085 * c, .02 + .085 * q, T - .03), (.115 * c, .02 + .115 * q, T * .5), (.142 * c, .02 + .142 * q, 0)], (.015, .017, .013), 12)
    for i in range(4): a, b = math.pi / 4 + i * math.pi / 2, math.pi / 4 + (i + 1) * math.pi / 2; h = .10 + .03 * (i % 2); k = .127; s.tube([(k * math.cos(a), .02 + k * math.sin(a), h), (k * math.cos(b), .02 + k * math.sin(b), h)], .008, 8)
    S0.append(s.make("stool", legs))
    # crate of raw potatoes on an upturned one, at his left hand
    s = Shape(); cx, cy = act.CRATE[:2]; W, Dp = .40, .30; ang = Rz(.10)
    def slat(c, size): s.box(ang @ np.array(c) + [cx, cy, 0], np.array(size), ang)
    for base, H, up in ((0., .205, False), (.208, .175, True)):
        for sy in (-1, 1):
            for i in range(3): z = base + .030 + i * (H - .050) / 2.; slat((r.normal(0, .002), sy * (Dp / 2), z), (W, .010, .046))
        for sx in (-1, 1):
            for i in range(3): z = base + .030 + i * (H - .050) / 2.; slat((sx * (W / 2 - .006), 0, z), (.010, Dp - .012, .046))
            for sy in (-1, 1): slat((sx * (W / 2 - .024), sy * (Dp / 2 - .016), base + H / 2), (.026, .020, H))
        for i in range(5): slat((-W / 2 + .045 + i * (W - .09) / 4, 0, base + (.006 if up else H - .004)), (.066, Dp - .01, .009))
    S0.append(s.make("crate", pale)); raw = potato_skin(); spots = []
    for lay, (nx, ny, z) in enumerate(((5, 4, .285), (5, 4, .335), (4, 3, .378), (2, 2, .405))): spots += [ang @ np.array([(i - (nx - 1) / 2) * .072 + r.normal(0, .008), (j - (ny - 1) / 2) * .066 + r.normal(0, .008), 0]) + [cx, cy, z + r.normal(0, .006)] for i in range(nx) for j in range(ny)]
    S0.append(heap("raw", raw, spots, 0., seed=1))
    # little bench with the enamel basin at his right
    s = Shape(); bx, by = act.BASIN[:2]; tz = .285; R = Rz(-.16)
    for i in range(3): s.box(R @ np.array([0, (i - 1) * .122, 0]) + [bx, by, tz - .012], (.40, .117, .022), R)
    q = Shape(); [q.box(R @ np.array([sx * .150, 0, 0]) + [bx, by, (tz - .024) / 2], (.024, .30, tz - .024), R) for sx in (-1, 1)]; S0.append(q.make("bench_legs", legs))
    for sx in (-1, 1): s.box(R @ np.array([sx * .15, 0, 0]) + [bx, by, tz - .036], (.034, .33, .026), R)
    s.box(R @ np.array([0, 0, 0]) + [bx, by, .10], (.30, .05, .022), R); S0.append(s.make("bench", old))
    z0 = tz; basin = enamel("enamel", (.80, .79, .74), (.022, .055, .16), z0 + .107); S0.append(Shape().lathe([(0, z0 + .001), (.100, z0 + .001), (.118, z0 + .010), (.150, z0 + .070), (.163, z0 + .104), (.176, z0 + .108), (.177, z0 + .112), (.160, z0 + .110), (.146, z0 + .070), (.114, z0 + .014), (.098, z0 + .006), (0, z0 + .006)], 64, (bx, by, 0)).make("basin", basin))
    w = Mat("water", .02, .5); w.put("Transmission Weight", 1.).put("IOR", 1.33).put("Base Color", (.95, .95, .88)); S0.append(Shape().lathe([(0, z0 + .078), (.151, z0 + .078)], 64, (bx, by, 0)).make("water", w)); peeled = [np.array([bx, by, z0 + .045 + .034 * (k > 6)]) + np.array([math.cos(a) * q, math.sin(a) * q, r.normal(0, .003)]) for k, (a, q) in enumerate([(i * 1.047, .088) for i in range(6)] + [(0, 0)] + [(i * 1.57 + .5, .052) for i in range(4)])]; S0.append(heap("peeled", raw, peeled, 1., (.043, .033, .030), seed=2))
    # the school slate that says how many Timmys there are (the game writes the number), leaning on the crate
    R = Rz(SLATE_TURN) @ Rx(-SLATE_TILT); w, t = SLATE_SIZE; s = Shape(); [s.box(SLATE + R @ np.array([0, 0, k * (t / 2 + .009)]), (w + .040, .017, .022), R) for k in (-1, 1)]; [s.box(SLATE + R @ np.array([k * (w / 2 + .009), 0, 0]), (.022, .016, t + .002), R) for k in (-1, 1)]; S0.append(s.make("frame", pale))
    m = Mat("slate", .62, .4); at = m.obj(); n = m.noise(m.scale(at, (3, 3, 9)), 2.2, 5., .65); m.put("Base Color", m.mix(m.span(n, .42, .78, 0, .5), (.022, .026, .028), (.115, .125, .125))); S0.append(Shape().box(SLATE, (w, .007, t), R).make("slate", m))
    # a burlap sack with the rest of the harvest, and three that rolled away
    m = Mat("burlap", .95, .1); at = m.obj(); wv = m.math("MULTIPLY", m.math("SINE", m.math("MULTIPLY", m.xyz(at)[2], 900.)), m.math("SINE", m.math("MULTIPLY", m.math("ADD", m.xyz(at)[0], m.xyz(at)[1]), 700.))); n = m.noise(at, 8., 5., .6); m.put("Base Color", m.mix(m.span(n, .3, .7), (.205, .140, .075), (.375, .275, .160))).bump(m.math("ADD", m.math("MULTIPLY", wv, .2), m.noise(m.scale(at, (1, 1, .35)), 26., 4., .6)), .7, .006)
    c0 = np.array([.90, .02, 0]); nu, nv = 40, 72; v = np.zeros((nu, nv, 3)); an = np.arange(nv) * 2 * math.pi / nv
    for i, q in enumerate(np.linspace(0, 1, nu)):
        z = .40 * max(0, min((q - .055) / .745, 1)) - .07 * max(0, (q - .86) / .14); rad = .148 * min(1, q * 13) ** .5 * (1 + .16 * math.sin(min(q / .8, 1) * math.pi * .95)) * (1 - .10 * min(q / .8, 1)) + .034 * float(ease_out((q - .78) / .22)); fold = 1 + (.018 + .040 * q ** 2) * np.sin(an * 7 + 1.3 * math.sin(q * 5)) + .020 * np.sin(an * 3 + q * 4) + .012 * np.sin(an * 13 - q * 9); v[i] = np.stack([np.cos(an) * rad * fold, np.sin(an) * rad * fold * .88, np.full(nv, z) + .012 * q * np.sin(an * 2 + 1) + .010 * q * np.sin(an * 5)], 1) + c0
    o = grid("sack", v, nu, nv, m, True); S0.append(o); spots = [c0 + [math.cos(a) * q, math.sin(a) * q * .85, .335 + z_ + r.normal(0, .006)] for a, q, z_ in [(i * 1.05 + .2, .088, 0) for i in range(6)] + [(0, 0, .03), (2., .045, .045), (4.4, .05, .04)]]; spots += [np.array(q) for q in ((.745, -.36, .032), (.235, -.60, .031), (.80, -.46, .030))]; S0.append(heap("more", raw, spots, 0., seed=5))
    # galvanised bucket for the peelings
    H, a0, a1 = .235, .098, .132; prof = [(0, .008), (a0 - .004, .008), (a0, 0), (a0 + .001, .012)] + [(a0 + (a1 - a0) * t + .0022 * (abs(t - .30) < .02 or abs(t - .72) < .02), H * t) for t in np.linspace(.06, .97, 30)] + [(a1 + .004, H * .985), (a1 + .0045, H), (a1, H + .002), (a1 - .003, H * .98), (a0 - .001, .016), (0, .014)]
    s = Shape().lathe(prof, 64, BUCKET); s.tube([BUCKET + [math.cos(a) * (a1 + .006), math.sin(a) * (a1 + .006) * .55 - .055 * math.sin(a), H * .93 - .10 * math.sin(a)] for a in np.linspace(math.pi, 2 * math.pi, 1 + 24)][::1], .0028, 8); S0.append(s.make("bucket", zinc))
    return S0
def ribbon(name, mat, line, side, width):       # a strip of peel along a line
    p, w = np.asarray(line, float), np.asarray(side, float); k = np.asarray(width, float)[:, None] * w / 2; v = np.stack([p - k, p - k * .4 + np.cross(np.gradient(p, axis=0), w) * .10, p + k * .4 + np.cross(np.gradient(p, axis=0), w) * .10, p + k], 1); return grid(name, v, len(p), 4, mat)
def curl(r, L=.09, n=16):          # one that has dropped: a loose twist
    a = np.cumsum(np.full(n, r.uniform(.12, .42))) * r.choice((-1, 1)); q = np.stack([np.cos(a), np.sin(a), .10 * np.sin(np.arange(n) * .5 + r.uniform(0, 6))], 1); p = np.cumsum(q * L / n, 0); p -= p.mean(0); return p, np.tile(act.unit(r.normal(0, .5, 3) + [0, 0, 1.]), (n, 1)), .013 * np.sin(np.linspace(.25, math.pi - .2, n)) ** .5
def peelings():
    m = Mat("peel", .6, .4); at = m.obj(); n = m.noise(at, 60., 5., .6); f = m.N.new("ShaderNodeNewGeometry").outputs["Backfacing"]; m.put("Base Color", m.mix(f, m.mix(m.span(n, .3, .7), (.17, .095, .042), (.36, .230, .112)), (.74, .56, .25))).put("Subsurface Weight", .2).put("Subsurface Scale", .003); r = np.random.default_rng(9); out = []
    for i in range(130): a, q = r.uniform(0, 6.3), .112 * math.sqrt(r.random()); p, s, w = curl(r, r.uniform(.05, .10)); R = Rz(r.uniform(0, 6.3)) @ Rx(r.normal(0, .5)); out.append(ribbon("pl", m, p @ R.T + BUCKET + [math.cos(a) * q, math.sin(a) * q, .125 + .05 * (1 - (q / .112) ** 2) + r.uniform(0, .03)], s @ R.T, w))
    for i in range(13): a, q = r.uniform(0, 6.3), r.uniform(.17, .34); p, s, w = curl(r, r.uniform(.05, .09)); R = Rz(r.uniform(0, 6.3)); g = p @ R.T; g[:, 2] = np.abs(g[:, 2]) + .006; out.append(ribbon("pl", m, g + BUCKET + [math.cos(a) * q, math.sin(a) * q * .8, 0], s @ R.T, w))
    return m, join(out, "peelings")
def join(objs, name):
    bpy.context.view_layer.objects.active = objs[0]; [o.select_set(False) for o in bpy.context.scene.objects]; [o.select_set(True) for o in objs]; bpy.ops.object.join(); objs[0].name = name; return objs[0]
