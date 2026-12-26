"""The three things beside the money, photographed as if they were real: a half peeled potato, raw sticks, a carton of fries, and the tube that joins them.
blender -b --factory-startup -P tools/stages.py -- /tmp/stages OPTIX [spud raw carton tube]"""
import bpy, sys, math, os, numpy as np
A = sys.argv[sys.argv.index("--") + 1:]; OUT = A[0]; os.makedirs(OUT, exist_ok=True); WANT = A[2:] or ["spud", "raw", "carton", "tube"]
def step(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v, axis=-1, keepdims=True)
def noise(seed, lo, hi, n=40):      # soft noise in space, about -1..1
    g = np.random.default_rng(seed); k = unit(g.normal(size=(n, 3))) * g.uniform(lo, hi, (n, 1)); p = g.uniform(0, math.tau, n)
    return lambda q: np.sin(q @ k.T + p).sum(-1) / math.sqrt(n / 2) * .6
S = None
def scene(samples=384):
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "CYCLES"; c = S.cycles; c.samples = samples; c.use_denoising = True; c.max_bounces = 10
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = A[1]; p.get_devices()
    for d in p.devices: d.use = d.type == A[1]
    c.device = "GPU"; W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; b = W.node_tree.nodes["Background"]; b.inputs[0].default_value = (.62, .72, 1, 1); b.inputs[1].default_value = .30
    for at, e, size, col in (((-2.6, -3.4, 4.2), 330, 1.1, (1, .84, .62)), ((3.6, -2.2, 1.6), 45, 2.5, (.70, .82, 1)), ((2.0, 3.2, 3.0), 260, 1.2, (1, .80, .55))):      # a warm lamp, a little sky, and a lamp behind for the rim
        l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new("l", l); o.location = at; d = -np.array(at); o.rotation_euler = (math.acos(-d[2] / np.linalg.norm(d)), 0, math.atan2(d[1], d[0]) - math.pi / 2); S.collection.objects.link(o)
    S.render.film_transparent = True; S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"; S.view_settings.view_transform = "Filmic"; S.view_settings.look = "High Contrast"; S.view_settings.exposure = .25
def shoot(name, wide=2.6, up=0., w=768, h=768, tilt=20):
    cam = bpy.data.cameras.new("c"); cam.lens = 85; o = bpy.data.objects.new("c", cam); far = wide * 85 / 36; t = math.radians(tilt); o.location = (0, -far * math.cos(t), far * math.sin(t) + up); o.rotation_euler = (math.pi / 2 - t, 0, 0); S.collection.objects.link(o); S.camera = o
    S.render.resolution_x = w; S.render.resolution_y = h; S.render.filepath = OUT + "/" + name + ".png"; bpy.ops.render.render(write_still=True); print("STAGE", name, flush=True)
def matter(name, rough, sub=0., radius=(.1, .06, .025), coat=0., metal=0.):      # colour, roughness and wetness come from the mesh
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; t.links.new(a.outputs["Color"], b.inputs["Base Color"])
    w = t.nodes.new("ShaderNodeAttribute"); w.attribute_name = "wet"; r = t.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = rough; t.links.new(w.outputs["Fac"], r.inputs["Value"]); t.links.new(r.outputs[0], b.inputs["Roughness"])
    for k, v in (("Subsurface Weight", sub), ("Coat Weight", coat)): x = t.nodes.new("ShaderNodeMath"); x.operation = "MULTIPLY"; x.inputs[1].default_value = v; t.links.new(w.outputs["Fac"], x.inputs[0]); t.links.new(x.outputs[0], b.inputs[k])
    b.inputs["Subsurface Radius"].default_value = radius; b.inputs["Subsurface Scale"].default_value = .6; b.inputs["Coat Roughness"].default_value = .12; b.inputs["Metallic"].default_value = metal; return m
def mesh(v, f, col, wet, mat):
    m = bpy.data.meshes.new("m"); m.from_pydata(np.asarray(v).tolist(), [], np.asarray(f).tolist()); m.polygons.foreach_set("use_smooth", [True] * len(f)); n = len(v)
    m.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[np.clip(col, 0, 1), np.ones(n)].astype(np.float32).ravel()); m.attributes.new("wet", "FLOAT", "POINT").data.foreach_set("value", np.broadcast_to(wet, n).astype(np.float32).copy()); m.materials.append(mat); o = bpy.data.objects.new("o", m); S.collection.objects.link(o); return o
def tube(n, k): i = np.arange(n * k).reshape(n, k); j = np.roll(i, -1, 1); return np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)
def stick(foot, head, w, seed, mat, fried):
    """a square stick of potato from foot to head, cut with a blade; fried it is crisp, bent, blistered and browner at the edges"""
    g = np.random.default_rng(seed); foot, head = np.array(foot, float), np.array(head, float); L = np.linalg.norm(head - foot); ax = unit(head - foot); n = 260; k = 96; u = np.linspace(0, 1, n); a = np.linspace(0, math.tau, k, endpoint=False) + math.pi / 4
    p = 7. if fried else 16.; c, s = np.cos(a), np.sin(a); r = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p); edge = step(r, 1.10, 1.34)
    side = unit(np.cross(ax, [0, 1, .01])); front = np.cross(side, ax); spin = g.uniform(-.55, .55); X, Y = side * math.cos(spin) + front * math.sin(spin), front * math.cos(spin) - side * math.sin(spin)
    d = np.minimum(u, 1 - u) * L; rd = .16 if fried else .05; cap = np.sqrt(np.clip(1 - (1 - np.clip(d / (w * rd), 0, 1)) ** 2, 0, 1)); cap = np.where(d < w * rd, 1 - rd * 2 * (1 - cap), 1); cap[[0, -1]] = 0
    wx, wy = w / 2 * g.uniform(.88, 1.12), w / 2 * g.uniform(.88, 1.12); bend = (g.normal(0, .022, 2) if fried else g.normal(0, .010, 2)) * L; arc = 4 * u * (1 - u); q = foot + (head - foot) * u[:, None] + np.outer(arc, X * bend[0] + Y * bend[1])
    P = q[:, None] + (cap[:, None] * r * c * wx)[..., None] * X + (cap[:, None] * r * s * wy)[..., None] * Y; out = unit(P - q[:, None] + 1e-9); o = np.array([seed * 3.1, 0, 0]); F = P + o; low, mid, fine = noise(1, 4, 14)(F), noise(2, 20, 60, 60)(F), noise(3, 80, 190, 80)(F)
    if fried: P = P + out * (w * (.035 * low + .014 * mid + .010 * fine) - w * .03 * (1 - edge) * arc[:, None])[..., None]
    else: P = P + out * (w * (.006 * low + .004 * mid))[..., None]
    if fried:
        tan = step(edge * .55 + .30 * low + .20 * mid + step(1 - d / (w * 1.3), 0, 1)[:, None] * .55 + g.uniform(-.12, .16), .15, 1.15)[..., None]; col = np.array([.90, .55, .085]) * (1 - tan) + np.array([.56, .215, .022]) * tan; col = col * (1 + .07 * fine + .05 * mid)[..., None]; wet = .55 + .25 * mid
    else: col = np.array([.92, .77, .30]) * (1 + .035 * low + .020 * mid + g.uniform(-.05, .05))[..., None]; wet = np.clip(.85 + .2 * mid, 0, 1)
    return mesh(P.reshape(-1, 3), tube(n, k), col.reshape(-1, 3), np.clip(wet, 0, 1).ravel(), mat)
def spud():
    i = bpy.data.images.load(os.path.abspath("shaders/skin_c.png")); i.colorspace_settings.name = "Non-Color"; w, h = i.size; NET = np.array(i.pixels[:], np.float32).reshape(h, w, 4)[h // 2:]
    def net(x, y):
        x = x * 160 + 256; y = y * 160 + 256; a, b = np.floor(x).astype(int), np.floor(y).astype(int); u, v = (x - a)[..., None], (y - b)[..., None]; q = lambda i, j: NET[np.clip(b + j, 0, 511), np.clip(a + i, 0, 511)]; return q(0, 0) * (1 - u) * (1 - v) + q(1, 0) * u * (1 - v) + q(0, 1) * (1 - u) * v + q(1, 1) * u * v
    n, k = 900, 1400; t = np.linspace(.001, math.pi - .001, n); a = np.linspace(-math.pi, math.pi, k, endpoint=False); T, L = np.meshgrid(t, a, indexing="ij"); D = np.stack([np.sin(T) * np.sin(L), -np.sin(T) * np.cos(L), np.cos(T)], -1)
    axes = np.array([1.16, .86, .84]); r = 1 / np.linalg.norm(D / axes, axis=-1); r = r * (1 + .035 * noise(11, 1.2, 2.6, 14)(D) + .012 * noise(12, 4, 7, 30)(D)); K = net(L, math.pi / 2 - T)
    for q in ([-.75, -.55, .30], [-.55, -.60, -.45], [.62, -.62, -.48], [.1, -.55, .80], [-.2, -.75, -.62], [.93, -.35, .1]): x = np.arccos(np.clip(D @ unit(q), -1, 1)); r = r - .040 * np.exp(-(x / .055) ** 2) + .012 * np.exp(-((x - .12) / .05) ** 2)      # eyes
    skin_r = r + .010 * (K[..., 0] - .8) + .006 * (K[..., 1] - .5) + .0012 * noise(13, 60, 120, 60)(D); inner = r - .022
    for e, ro, dep in ((.80, .1, .035), (.48, -.05, .040), (.16, .06, .040), (-.18, -.04, .038)):      # each stroke of the peeler leaves a flat
        m = unit([.18 + ro, -math.cos(e), math.sin(e)]); at = 1 / np.linalg.norm(m / axes) ; c = D @ m; inner = np.where(c > .35, np.minimum(inner, np.where(c > .35, (at * 1.0 - dep) / np.maximum(c, .35) * (1 + .10 * (D[..., 0] - m[0]) ** 2 * -1) , 9)), inner)
    x, z = D[..., 0], D[..., 2]; wob = .035 * noise(14, 3, 8, 20)(D) + .010 * noise(15, 14, 30, 30)(D); left = x + .40 + .12 * z + wob; top = .80 - .62 * np.maximum(x + .1, 0) - z + wob * 1.2; low = z + .42 - .10 * x + wob; right = .80 - x - .22 * np.abs(z - .1) + wob; inside = np.minimum(np.minimum(left, right), np.minimum(top, low)); inside = np.where(D[..., 1] < 0, inside, -1); cut = step(inside, -.004, .012); lip = np.exp(-(inside / .020) ** 2)
    R = skin_r * (1 - cut) + inner * cut + .0018 * cut * noise(16, 20, 50, 40)(D); P = D * R[..., None]; crust = (np.array([.185, .088, .036]) + np.array([.300, .180, .085]) * K[..., 1:2]) * (.35 + .80 * K[..., :1]) * (1 + .14 * noise(17, 2, 6, 30)(D))[..., None]
    flesh = np.array([.93, .77, .27]) * (1 + .03 * noise(18, 2, 9, 40)(D) + .012 * noise(19, 40, 90, 40)(D))[..., None]; flesh = flesh * (1 - (np.exp(-np.clip(inside, 0, 1) / .030) * cut)[..., None] * np.array([.10, .22, .42])); col = crust * (1 - cut[..., None]) + flesh * cut[..., None]
    c = math.cos(.16); s = math.sin(.16); M = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); mesh(P.reshape(-1, 3) @ M, tube(n, k)[:, ::-1], col.reshape(-1, 3), cut.ravel(), matter("spud", (.66, .20), .30, coat=.45))
def raw():
    g = np.random.default_rng(21); m = matter("raw", (.40, .20), .45, coat=.5); i = 0
    for y, n, off in ((.17, 6, .07), (-.03, 6, -.06), (-.23, 4, .03)):
        for k in range(n): x = (k - (n - 1) / 2) * (.255 if n > 4 else .33) + off + g.uniform(-.03, .03); lean = g.uniform(-.13, .13) - x * .05; b = -.95 + g.uniform(-.06, .16); t = .78 + g.uniform(-.16, .20); stick((x - lean, y, b), (x + lean, y + g.uniform(-.03, .03), t), .150, 40 + i, m, False); i += 1
def carton():
    g = np.random.default_rng(8); m = matter("fry", (.62, .34), .25, (.08, .035, .01), .25); i = 0; c, s = math.cos(-.38), math.sin(-.38); turn = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    for b in range(4):
        n = 7 if b % 2 else 6
        for k in range(n): u = (k - (n - 1) / 2) / 3.; v = (b - 1.5) / 1.5; top = .60 + g.uniform(-.24, .30) + v * .12; fan = (top + .55) / .75; p = np.array([u * .33, v * .13, -.55]); q = np.array([u * (.33 + .17 * fan) + g.normal(0, .012), v * (.13 + .10 * fan) + g.normal(0, .010), top]); stick(turn @ p, turn @ q, .150, 80 + i, m, True); i += 1
    n, k = 220, 900; u = np.linspace(0, 1, n); a = np.linspace(0, math.tau, k, endpoint=False); p = 22.; ca, sa = np.cos(a), np.sin(a); r = (np.abs(ca) ** p + np.abs(sa) ** p) ** (-1 / p); ex, ey = r * ca, r * sa
    def wall(inn, z0=-.98, z1=.20):
        W = (.50 + .17 * u)[:, None] - inn; Dp = (.27 + .13 * u)[:, None] - inn; bulge = .030 * np.sin(math.pi * u)[:, None]; x = ex * (W + bulge * .3 * (1 - np.abs(ey) ** 4)); y = ey * (Dp + bulge * (1 - np.abs(ex) ** 2) * (np.abs(ey) > .99)); z = np.broadcast_to((z0 + (z1 - z0) * u)[:, None], x.shape).copy(); z = z - .055 * u[:, None] ** 3 * np.where(np.abs(ey) > .99, 1 - ex ** 2, 0); return np.stack([x, y, z], -1)
    O, I = wall(0.), wall(.016); q = noise(31, 2, 6, 20)(O) * .004; O[..., 1] += q; I[..., 1] += q; face = np.abs(ey) > .985; f = ex; stripe = np.zeros(k)
    for at in (-.62, 0., .62): stripe = np.maximum(stripe, step(.135 - np.abs(f - at), -.004, .004) * face)
    red = np.array([.62, .030, .022]); white = np.array([.86, .82, .74]); fibre = noise(33, 60, 160, 60)(O); col = (red * (1 - stripe[:, None]) + white * stripe[:, None])[None] * (1 + .03 * fibre + .05 * noise(34, 2, 6, 20)(O))[..., None]; worn = (np.exp(-((r - r.max()) / .05) ** 2)[None] * step(noise(35, 8, 40, 40)(O), .1, .9))[..., None] * .35; rim = step(u, .990, .998)[:, None, None]; col = col * (1 - worn) + np.array([.80, .62, .52]) * worn; col = col * (1 - rim) + np.array([.84, .78, .68]) * rim
    grease = (step(noise(36, 3, 9, 30)(O) + u[:, None] * .5, .75, 1.3) * .22)[..., None]; col = col * (1 - grease); V = np.concatenate([O.reshape(-1, 3), I.reshape(-1, 3)]) @ turn.T; t = tube(n, k); top = np.arange(k) + (n - 1) * k; nxt = np.roll(top, -1); F = np.concatenate([t, t[:, ::-1] + n * k, np.stack([top, nxt, nxt + n * k, top + n * k], -1)]); pc = matter("paper", (.42, .30)); mesh(V, F, np.concatenate([col.reshape(-1, 3), np.tile([.72, .64, .52], (n * k, 1))]), 0., pc)
def pipe():
    for name, base, rough in (("tube", (.80, .50, .17), .24), ("tube_slow", (.55, .045, .022), .30)):
        scene(256); n, k = 700, 240; x = np.linspace(-6, 6, n); a = np.linspace(0, math.tau, k, endpoint=False); X, B = np.meshgrid(x, a, indexing="ij"); P = np.stack([X, .5 * np.cos(B), .5 * np.sin(B)], -1); P = P * [1, 1, 1] + 0; m = matter(name, (rough, rough), metal=1. if name == "tube" else 0., coat=.6); mesh(P.reshape(-1, 3), tube(n, k), (np.array(base) * (1 + .10 * noise(51, 2, 9, 40)(P) + .04 * noise(52, 20, 60, 40)(P))[..., None]).reshape(-1, 3), .5, m); shoot(name, 6., 0., 1536, 256)
for name, make, kw in (("spud", spud, dict(wide=2.55)), ("raw", raw, dict(wide=2.35, up=-.08)), ("carton", carton, dict(wide=2.35, up=-.04))):
    if name in WANT: scene(); make(); shoot(name, **kw)
if "tube" in WANT: pipe()
