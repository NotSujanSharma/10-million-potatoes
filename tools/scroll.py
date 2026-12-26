"""The potato peel that achievements and other news are written on (Parts.Scroll): one long strip lying flat, the moist side up, and the roll at its end in 24 positions of one turn.
blender -b --factory-startup -P tools/scroll.py -- /tmp/scroll [OPTIX]   then   python3 tools/scroll_grade.py /tmp/scroll ui"""
import bpy, sys, math, os, numpy as np
A = sys.argv[sys.argv.index("--") + 1:]; OUT = A[0]; os.makedirs(OUT, exist_ok=True); PX = 192; LONG = 14.; R = .27; TURN = math.tau * R; N = 24
rng = np.random.default_rng(5)
def waves(lo, hi, n, tall, seed):      # soft noise over the peel that comes round again after one turn of the roll would show, so it does so only after LONG
    g = np.random.default_rng(seed); k = g.uniform(lo, hi, n) * g.choice([-1, 1], n); m = g.uniform(-tall, tall, n); p = g.uniform(0, math.tau, n); w = 1 / np.sqrt(np.hypot(k, m) + 1)
    def f(s, v):
        o = np.zeros(np.broadcast(s, v).shape); s = np.asarray(s); v = np.asarray(v)
        for a, b, c, d in zip(k, m, p, w): o += d * np.sin(a * s + b * v + c)
        return o / np.sqrt((w ** 2).sum() / 2)
    return f
rim, rim2, cup, lump, blot, fine, fibre, eyes = waves(.5, 5, 9, 0, 1), waves(8, 38, 12, 0, 2), waves(.6, 2.5, 6, 0, 3), waves(1, 7, 24, 7, 4), waves(3, 16, 40, 16, 5), waves(30, 90, 60, 90, 6), waves(1, 5, 40, 90, 7), waves(2, 6, 30, 6, 8)
NET = None
def net(s, z):      # the netting, flakes and eyes of a russet: the same picture the potatoes wear (shaders/skin_c.png, its upper half)
    global NET
    if NET is None: i = bpy.data.images.load(os.path.abspath("shaders/skin_c.png")); i.colorspace_settings.name = "Non-Color"; w, h = i.size; NET = np.array(i.pixels[:], np.float32).reshape(h, w, 4)[h // 2:]
    h, w = NET.shape[:2]; x = (s * 190) % w; y = (z * 190 + h * .5) % h; a, b = np.floor(x).astype(int), np.floor(y).astype(int); u, v = (x - a)[..., None], (y - b)[..., None]; g = lambda i, j: NET[(b + j) % h, (a + i) % w]
    return g(0, 0) * (1 - u) * (1 - v) + g(1, 0) * u * (1 - v) + g(0, 1) * (1 - u) * v + g(1, 1) * u * v
def step(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def build(way, s, name):
    """way(s) gives the place on the floor plan and which way the moist side looks"""
    v = np.linspace(-1, 1, 97); S_, V = np.meshgrid(s, v, indexing="ij"); up = .455 + .018 * rim(S_, 0) + .007 * rim2(S_, 0); dn = .455 + .018 * rim(S_, 9.) * .8 + .018 * rim(S_ + 40, 0) + .007 * rim2(S_ + 21, 0); z = np.where(V > 0, V * up, V * dn)
    x, y, nx, ny = way(s); x, y, nx, ny = [np.asarray(q)[:, None] for q in (x, y, nx, ny)]; e = np.abs(V); lift = .055 * e ** 5 * (1 + .6 * cup(S_, 0)) + (.050 * cup(S_ * .9 + 7, 0) + .014 * lump(S_, z)) * FLAT + .0008 * fibre(S_, z) + .0040 * blot(S_, z)
    thick = .030 * (1 - .75 * e ** 6); q = len(v); n = len(s); verts = []; 
    for o in (lift, lift - thick): verts.append(np.stack([x + nx * o, y + ny * o, z], -1).reshape(-1, 3))
    i = np.arange(n * q).reshape(n, q); a, b, c, d = i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]; top = np.stack([a, b, c, d], -1).reshape(-1, 4); f = [top, top[:, ::-1] + n * q]
    for k in (0, q - 1): r = np.stack([i[:-1, k], i[1:, k], i[1:, k] + n * q, i[:-1, k] + n * q], -1); f.append(r if k else r[:, ::-1])
    f = np.concatenate(f); m = bpy.data.meshes.new(name); m.from_pydata(np.concatenate(verts).tolist(), [], f.tolist()); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); m.polygons.foreach_set("use_smooth", [True] * len(f))
    k = net(S_, z); skin = (np.array([.150, .070, .027]) + np.array([.225, .135, .062]) * k[..., 1:2]) * (.30 + .80 * k[..., :1]) * (1 + .10 * lump(S_, z))[..., None]
    flesh = np.array([.90, .70, .285]) * (1 + .010 * fibre(S_, z) + .045 * lump(S_, z) + .020 * blot(S_, z))[..., None]; t = step(e + .012 * blot(S_, z) + .030 * rim2(S_, z), .85, .915)[..., None]; near = step(e, .55, .95)[..., None]      # it was cut thinner towards the edge: the skin shows through
    front = flesh * (1 - near * np.array([.04, .12, .28])) * (1 - t) + skin * 1.1 * t; col = np.concatenate([front.reshape(-1, 3), skin.reshape(-1, 3)]); at = m.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.c_[np.clip(col, 0, 1), np.ones(len(col))].astype(np.float32).ravel())
    wet = m.attributes.new("wet", "FLOAT", "POINT"); wet.data.foreach_set("value", np.r_[(1 - t[..., 0]).ravel(), np.zeros(n * q)].astype(np.float32)); m.materials.append(MAT); return o
S = None
def scene():
    global S, MAT
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "CYCLES"; c = S.cycles; c.samples = 256; c.use_denoising = True; c.max_bounces = 8
    if len(A) > 1:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = A[1]; p.get_devices()
        for d in p.devices: d.use = d.type == A[1]
        c.device = "GPU"
    MAT = bpy.data.materials.new("peel"); MAT.use_nodes = True; t = MAT.node_tree; b = t.nodes["Principled BSDF"]; k = t.nodes.new("ShaderNodeAttribute"); k.attribute_name = "Col"; w = t.nodes.new("ShaderNodeAttribute"); w.attribute_name = "wet"; r = t.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = .62; r.inputs["To Max"].default_value = .16; b.inputs["Coat Roughness"].default_value = .10
    t.links.new(k.outputs["Color"], b.inputs["Base Color"]); t.links.new(w.outputs["Fac"], r.inputs["Value"]); t.links.new(r.outputs[0], b.inputs["Roughness"]); s = t.nodes.new("ShaderNodeMath"); s.operation = "MULTIPLY"; s.inputs[1].default_value = .35; t.links.new(w.outputs["Fac"], s.inputs[0]); t.links.new(s.outputs[0], b.inputs["Subsurface Weight"]); t.links.new(s.outputs[0], b.inputs["Coat Weight"]); b.inputs["Subsurface Radius"].default_value = (.10, .06, .025); b.inputs["Subsurface Scale"].default_value = .5
    W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = (.80, .88, 1, 1); W.node_tree.nodes["Background"].inputs[1].default_value = .55
    for rot, e, col, ang in (((math.radians(52), 0, math.radians(-38)), 2.7, (1, .90, .76), 14), ((math.radians(70), 0, math.radians(50)), .55, (.75, .86, 1), 30)): l = bpy.data.lights.new("sun", "SUN"); l.energy = e; l.color = col; l.angle = math.radians(ang); o = bpy.data.objects.new("sun", l); o.rotation_euler = rot; S.collection.objects.link(o)
    S.render.film_transparent = True; S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"; S.view_settings.view_transform = "Standard"
def shoot(x0, wide, tall, path):
    cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.ortho_scale = max(wide, tall); o = bpy.data.objects.new("cam", cam); tilt = math.radians(14); o.location = (x0 + wide / 2, -12 * math.cos(tilt), 12 * math.sin(tilt)); o.rotation_euler = (math.pi / 2 - tilt, 0, 0); S.collection.objects.link(o); S.camera = o
    S.render.resolution_x = round(wide * PX); S.render.resolution_y = round(tall * PX); S.render.filepath = path; bpy.ops.render.render(write_still=True); print("PEEL", os.path.basename(path), flush=True)
def flat(s): return s, s * 0, s * 0, s * 0 - 1
FLAT = 1.; scene(); build(flat, np.linspace(-.3, LONG + .3, 1900), "strip"); shoot(0, LONG, 1.25, OUT + "/strip.png")
FLAT = .25
def roll(shift):
    def way(u):      # u: how far from where the peel leaves the floor; less than nothing is still flat
        a = np.maximum(u, 0) / R; r = R - .042 * a / math.tau * 1.15; r = np.maximum(r, .06); a = np.where(u > 0, np.cumsum(np.gradient(np.maximum(u, 0)) / r), 0); x = np.where(u > 0, r * np.sin(a), u); y = np.where(u > 0, -R + r * np.cos(a), 0); return x, y, np.where(u > 0, -np.sin(a), 0), np.where(u > 0, -np.cos(a), -1)
    return way
for i in range(N):
    scene(); u = np.linspace(-.7, TURN * 2.3, 640); f = roll(0); shift = 3. + TURN * i / N; g = lambda s, f=f, u=u: f(u); build(g, u + shift, "roll"); shoot(-.5, 1., 1.25, "%s/roll_%02d.png" % (OUT, i))
