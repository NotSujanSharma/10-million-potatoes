"""The tent over the counter: hangs the canvas of tools/tent_sim.py on its poles, ties it up with rope, paints it, and lights it path-traced with the yard's own sky and sun.
Writes models/tent.glb and, for each part, two pictures of light: <part>_sky.webp, everything soft, and <part>_sun.webp, the sun as it comes straight
through the cloth, which the game breaks up with the moving shade of the birches (shaders/yard/tent.gdshader). Both hold half the light, as a picture file does.
blender -b --factory-startup -P tools/tent.py -- in=/tmp/tent root=. [spp=96] [only=wall,wood], two halves side by side if you like,
and then python3 tools/tent_grade.py in=/tmp/tent root=."""
import bpy, sys, os, math, numpy as np
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); IN, ROOT, SPP = A["in"], A["root"], int(A.get("spp", 96)); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tent_size import *
YARD = ROOT + "/shaders/yard"; os.makedirs(YARD + "/tent", exist_ok=True); rng = np.random.default_rng(3); S = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
B = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def noise(h, w, kh, kw):      # smooth noise around 0, features kh by kw pixels
    a = rng.normal(size=(h, w)).astype(np.float32); f = np.fft.rfft2(a); y = np.fft.fftfreq(h)[:, None] * kh; x = np.fft.rfftfreq(w)[None] * kw; a = np.fft.irfft2(f * np.exp(-9 * (x * x + y * y)), (h, w)).astype(np.float32); return a / a.std()
def cloudy(h, w, k): return .55 * noise(h, w, k, k) + .3 * noise(h, w, k / 3, k / 3) + .15 * noise(h, w, k / 9, k / 9)
def image(name, a, data=False):
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, float_buffer=True, alpha=True, is_data=True); a = a if a.shape[2] == 4 else np.concatenate([a, np.ones((h, w, 1), a.dtype)], 2); im.pixels.foreach_set(a[::-1].astype(np.float32).ravel()); im.update(); return im

# ------------------------------------------------------------------ paint: colour, and in the fourth channel how much light the cloth lets through
def stitches(d, along, px): return ss(1.3 * px, .5 * px, np.abs(d)) * (np.abs((along / .022) % 1 - .5) < .33)
def cloth(kind, W, H, w, h):  # W, H in units; row 0 is the top (wall, valance) or the ridge (roof)
    x, y = np.meshgrid((np.arange(w) + .5) / w * W, (np.arange(h) + .5) / h * H); px = W / w; c = cloudy(h, w, .8 / px); fine = noise(h, w, .05 / px, .05 / px); slub = noise(h, w, 2, .12 / px) + noise(h, w, .12 / px, 2)
    col = np.ones((h, w, 3), np.float32) * ((.030, .094, .068) if kind == "valance" else (.53, .410, .250)); thin = np.full((h, w), .22 if kind == "valance" else .36, np.float32); shade = 1 + .060 * c + .025 * fine + .030 * slub
    if kind == "valance":     # sun-bleached towards the bottom, bound with cream tape
        e = (1 - y / H) * hem(x); col *= (1 + .5 * (y / H)[..., None] * np.array([1.2, 1., 1.])); tape = ss(.030, .026, e); col = col * (1 - tape[..., None]) + np.array([.50, .43, .30]) * tape[..., None] * (1 - .10 * ss(.012, .0, e))[..., None]
        thin *= 1 - .45 * tape; col *= (1 - .45 * ss(.006, .001, np.abs(e - .031)))[..., None]; s = stitches(e - .023, x, .0035); col = col * (1 - .5 * s[..., None]); top = ss(.055, .05, y / H * hem(x)); thin *= 1 - .5 * top; panel = np.abs((x / 1.84) % 1 - .5) * 1.84; thin *= 1 - .45 * ss(.017, .013, panel); col *= (1 - .3 * ss(.004, .001, np.abs(panel - .015)))[..., None]
    else:
        seam = np.abs(((x + .35) / 1.42) % 1 - .5) * 1.42; lap = ss(.024, .021, seam); thin *= 1 - .42 * lap; shade *= 1 + .03 * lap - .22 * ss(.005, .001, np.abs(seam - .023)); st = stitches(seam - .015, y, .0035); shade *= 1 - .28 * st
        for d in ([y, H - y] + ([x] if kind == "wall" else [])): thin *= 1 - .42 * ss(.075, .071, d); shade *= 1 - .22 * ss(.005, .001, np.abs(d - .073)) - .25 * stitches(d - .064, x if d is not x else y, .0035)
        # years outdoors: rain runs, tide marks, a darker foot where the grass wets it, folds from the bag it is kept in
        runs = np.maximum(noise(h, w, 1.6 / px, .05 / px) - .7, 0) * ss(.0, .5, noise(h, w, 2.5 / px, 1.2 / px)); shade *= 1 - .085 * np.minimum(runs, 2.); tide = cloudy(h, w, 1.7 / px); ring = ss(.10, .0, np.abs(tide - 1.35)); shade *= 1 - .07 * ring - .05 * ss(1.35, 1.6, tide)
        crease = lambda q, n: ss(.012, .0, np.abs(((q / n) % 1 - .5) * n + .004 * fine)); shade *= 1 - .045 * crease(x + .2, .93) - .045 * crease(y + .1, .88)
        if kind == "wall": foot = ss(1.0, .0, H - y + .16 * c + .05 * fine); col = col * (1 - .62 * foot[..., None] * np.array([.80, .84, .98])); thin *= 1 - .55 * foot; spl = ss(1.7, 2.5, noise(h, w, .025 / px, .025 / px)) * ss(.9, .15, H - y); shade *= 1 - .45 * spl
        N = 8 if kind == "wall" else 0      # brass rings along the top, where the rope goes through
        if N:
            g = W / 168 * N; dx = ((x + g / 2) % g) - g / 2; r = np.hypot(dx, y - .045); brass = ss(.024, .021, r); col = col * (1 - brass[..., None]) + np.array([.36, .235, .075]) * brass[..., None]; col *= (1 - .85 * ss(.011, .009, r) - .45 * ss(.006, .0, np.abs(r - .025)))[..., None]; thin *= 1 - brass
    return np.concatenate([np.clip(col * shade[..., None], .004, .8), np.clip(thin, .01, .6)[..., None]], 2).astype(np.float32)

def material(name, im, wood=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; T.nodes.clear(); n = lambda k: T.nodes.new("ShaderNode" + k); L = T.links.new; t = n("TexImage"); t.image = im; t.extension = "EXTEND"; o = n("OutputMaterial"); d = n("BsdfDiffuse"); L(t.outputs[0], d.inputs[0])
    if wood: L(d.outputs[0], o.inputs[0])
    else:                     # light that comes through is warmer than what bounces off
        l = n("BsdfTranslucent"); g = n("Gamma"); g.inputs[1].default_value = .8; mx = n("MixShader"); L(t.outputs[0], g.inputs[0]); L(g.outputs[0], l.inputs[0]); L(t.outputs[1], mx.inputs[0]); L(d.outputs[0], mx.inputs[1]); L(l.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    b = n("TexImage"); b.name = "bake"; T.nodes.active = b; return m
def add(name, V, F, UV, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(V.reshape(-1, 3).tolist(), [], F.tolist()); u = me.uv_layers.new(name="UV"); u.data.foreach_set("uv", UV.astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(mat); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o
def grid(name, q, mat, flip):
    nv, nu = q.shape[:2]; i = np.arange(nu * nv).reshape(nv, nu); f = [i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]]; f = f[::-1] if flip else f; F = np.stack(f, -1).reshape(-1, 4); uv = np.stack(np.meshgrid(np.linspace(0, 1, nu), 1 - np.linspace(0, 1, nv)), -1).reshape(-1, 2); return add(name, q, F, uv[F.ravel()], mat)

# ------------------------------------------------------------------ canvas: every face looks at the player
q = {k: np.load("%s/%s.npy" % (IN, k)) for k in ("wall", "roof", "valance")}; q["roof"] = q["roof"][::-1]; e = q["roof"][-1:]; q["roof"] = np.concatenate([q["roof"][:-1], e + [0, .030, .005], np.stack([e[..., 0], 0 * e[..., 1] - FRONT + .062, 0 * e[..., 2] + EAVES - .045], -1)]);      # its edge is turned down over the beam, outside the valance, so no light gets in between
size = {"wall": (8.4, 5.5, 3072, 2048), "roof": (17.8, 5.25, 4096, 1216), "valance": (17.8, DROP, 6144, 96)}; ob = {}
towards = {"wall": (1, 0, 0), "roof": (0, 0, -1), "valance": (0, -1, 0)}
for k in q:
    v = q[k]; n = np.cross(v[1, 0] - v[0, 0], v[0, 1] - v[0, 0]) if 0 else np.cross((v[1:, :-1] - v[:-1, :-1]).mean((0, 1)), (v[:-1, 1:] - v[:-1, :-1]).mean((0, 1))); ob[k] = grid(k, v, material(k, image(k + "_c", cloth(k, *size[k]))), n @ np.array(towards[k]) < 0)

# ------------------------------------------------------------------ wood and rope: every stick is a strip of one picture
AW, AH, ROW, PPU = 4096, 1024, 32, 220.; tubes = []; at = [0, 0]; art = np.zeros((AH, AW, 3), np.float32) + .1; V, F, UV = [], [], []; count = 0
def tube(path, r0, r1, kind, sides=12):
    global count
    p = np.asarray(path, float); seg = np.linalg.norm(np.diff(p, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)]); ln = s[-1]; px = min(int(ln * PPU), AW - 8)
    if at[0] + px + 8 > AW: at[0] = 0; at[1] += ROW
    x0, y0 = at[0] + 4, at[1]; at[0] += px + 8; assert y0 + ROW <= AH, "picture full"
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; up = np.array([.3, .9, .2]) if abs(t[0][1]) < .8 else np.array([1., 0, .1]); a = np.cross(t, up); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(t, a); r = np.linspace(r0, r1, len(p)); wob = 1 + (.035 * np.sin(s * 2.3 + x0) + .02 * np.sin(s * 5.9) if kind == "wood" else 0 * s)
    ang = np.arange(sides) / sides * 2 * np.pi; ring = p[:, None] + (r * wob)[:, None, None] * (np.cos(ang)[None, :, None] * a[:, None] + np.sin(ang)[None, :, None] * b[:, None]); V.append(ring.reshape(-1, 3)); n = len(p)
    for i in range(n - 1):
        for j in range(sides):
            k = (j + 1) % sides; F.append([count + i * sides + j, count + i * sides + k, count + (i + 1) * sides + k, count + (i + 1) * sides + j]); uv = lambda i_, j_: ((x0 + s[i_] / ln * px) / AW, 1 - (y0 + 3 + j_ / sides * (ROW - 6)) / AH); UV.append([uv(i, j), uv(i, j + 1), uv(i + 1, j + 1), uv(i + 1, j)])
    count += n * sides; yy, xx = np.mgrid[0:ROW, 0:px + 8]
    if kind == "wood":        # a debarked, oiled pole: long grain, cracks, a few knots, grey where hands and rain have been
        g = noise(ROW, px + 8, 5, 150); f = noise(ROW, px + 8, 2, 60); w = noise(ROW, px + 8, 40, 260); c = np.array([.235, .135, .066]) * (1 + .20 * g + .13 * f)[..., None]; c = c * (1 - .35 * ss(.3, 1.6, w)[..., None]) + np.array([.17, .15, .125]) * .35 * ss(.3, 1.6, w)[..., None]; c *= (1 - .6 * ss(1.7, 2.3, noise(ROW, px + 8, 2, 110)))[..., None]
        for _ in range(max(1, int(ln * .9))): kx, ky = rng.uniform(0, px), rng.uniform(4, ROW - 4); d = np.hypot((xx - kx) / 7., (yy - ky) / 3.5); c *= (1 - .55 * np.exp(-d * d) - .16 * np.exp(-((d - 1.8) / .5) ** 2))[..., None]
    else: tw = np.sin((xx * .55 + yy / (ROW - 6) * 2 * np.pi * 1.)); c = np.array([.40, .30, .175]) * (.76 + .15 * tw + .06 * noise(ROW, px + 8, 3, 3))[..., None]
    art[y0:y0 + ROW, x0 - 4:x0 + px + 4] = np.clip(c, .01, .8)
line = lambda a, b, n: np.linspace(a, b, n); FZ = FRONT + .02; BEAM = EAVES - .015
for x in POLES: tube(line((x, 0, FZ + .03), (x, EAVES + .02, FZ + .03), 26), .064, .054, "wood", 20)
tube(line((LEFT - .12, BEAM, FZ), (RIGHT + .1, BEAM, FZ), 70), .040, .036, "wood", 16)
sl = np.array([0, RIDGE - EAVES, (BACK - FRONT) / 2]); sl_n = np.array([0, -sl[2], sl[1]]); sl_n /= np.linalg.norm(sl_n)
for x in [LEFT + .06] + RAFTERS: tube(line(np.array([x, EAVES, FRONT]) + sl_n * .05, np.array([x, EAVES, FRONT]) + sl + sl_n * .05, 14), .034, .030, "wood", 12)
tube(line((LEFT + .02, EAVES - .03, FRONT), (LEFT + .02, EAVES - .03, FRONT + 8.4), 34), .036, .034, "wood", 12)
def lash(c, axis, r, turns, rise, thick=.0095):      # rope wound round a pole
    ax = np.asarray(axis, float); u = np.cross(ax, [.31, .2, .93]); u /= np.linalg.norm(u); w = np.cross(ax, u); t = np.linspace(0, turns * 2 * np.pi, int(turns * 14) + 1); tube(np.asarray(c)[None] + r * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w) + ax * (t / t[-1] - .5)[:, None] * rise, thick, thick, "rope", 6)
for i in range(1, 8): lash((POLES[0], EAVES * (1 - i / 8), FZ + .03), (0, 1, 0), .072, 3, .062); e = np.array([POLES[0] - .03, EAVES * (1 - i / 8), FZ + .03]); tube(np.stack([e + [.05, -.02, .06], e + [.055, -.09, .075], e + [.045, -.17, .07], e + [.05, -.235, .078]]), .008, .006, "rope", 6)
for x in POLES: lash((x, BEAM - .01, FZ + .01), (0, 1, 0), .076, 5, .11, .011); lash((x, BEAM, FZ + .005), (1, 0, 0), .058, 4, .15, .011)
for k in range(1, int((RIGHT - LEFT) / (17.8 / 1068 * 24))): lash((LEFT + k * 17.8 / 1068 * 24, BEAM, FZ - .008), (1, 0, 0), .052, 1.6, .030, .0075)
for x in RAFTERS: lash((x, BEAM + .012, FZ + .02), (1, 0, 0), .062, 4, .085, .010)
for k in range(1, 20): lash((LEFT + .012, EAVES - .035, FRONT + .10 + k * 8.4 / 21), (0, 0, 1), .052, 1.6, .035, .0075)
print("strips use", at[1] + ROW, "of", AH); ob["wood"] = add("wood", B(np.concatenate(V)), np.array(F), np.array(UV), material("wood", image("wood_c", art), True)); size["wood"] = (0, 0, AW, AH)
bpy.ops.object.select_all(action="DESELECT"); w = ob["wood"]; w.select_set(True); bpy.context.view_layer.objects.active = w; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode="OBJECT")

bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in ob.values()]
if "wall" in A.get("only", "wall"): bpy.ops.export_scene.gltf(filepath=ROOT + "/models/tent.glb", use_selection=True, export_materials="NONE", export_yup=True, export_tangents=False)
# ------------------------------------------------------------------ light: what the counter sees of the yard; where the old tent hid it, sky and trees
def back(x0, x1, zr):         # the slope behind the player and the counter below: never in the picture, but they hold light back and throw it
    m = (FRONT + BACK) / 2; v = B(np.array([[x0, RIDGE, m], [x1, RIDGE, m], [x1, EAVES, BACK], [x0, EAVES, BACK]], float)); return v
im = image("c2", np.full((4, 4, 4), 1., np.float32) * np.array([.53, .410, .250, .36], np.float32)); add("back", back(LEFT, RIGHT, 0), np.array([[0, 1, 2, 3]]), np.zeros((4, 2)), material("back", im))
im = image("c3", np.full((4, 4, 4), 1., np.float32) * np.array([.30, .32, .28, 0], np.float32)); add("top", np.array([(x, -y, .5) for x, y in ((-10, 2.05), (10, 2.05), (10, 6.45), (-10, 6.45))], float), np.array([[3, 2, 1, 0]]), np.zeros((4, 2)), material("top", im, True))
gb = B(np.array([[LEFT, EAVES - .04, FRONT], [LEFT, EAVES - .04, BACK], [LEFT, RIDGE, (FRONT + BACK) / 2]], float)); ob_g = add("gable", gb, np.array([[0, 1, 2]]), np.zeros((3, 2)), bpy.data.materials["back"])
view = bpy.data.images.load(YARD + "/view.exr"); w, h = view.size; a = np.empty(w * h * 4, np.float32); view.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1, :, :3]
el = (.5 - (np.arange(h) + .5) / h) * np.pi; ph = -((np.arange(w) + .5) / w - .5) * 2 * np.pi; el, ph = np.meshgrid(el, ph, indexing="ij"); d = np.stack([np.cos(ph) * np.cos(el), np.sin(el), -np.sin(ph) * np.cos(el)], -1)      # directions in the game's axes, laid out the way Cycles reads a panorama
u = (np.arctan2(d[..., 0], -d[..., 2]) / (2 * np.pi) + .5) * w; y = np.arccos(np.clip(d[..., 1], -1, 1)) / np.pi * h; env = a[np.clip(y.astype(int), 0, h - 1), u.astype(int) % w]
eye = np.array([.9, 1.75, 4.3]); t = lambda k, wall: np.where(d[..., k] * (wall - eye[k]) > 0, (wall - eye[k]) / np.where(np.abs(d[..., k]) < 1e-6, 1e-6, d[..., k]), 1e9); tf = t(2, 1.6); tl = t(0, -6.3); tr = t(0, 11.); tb = t(2, 11.5); first = np.minimum(np.minimum(tf, tl), np.minimum(tr, tb)); yy = eye[1] + d[..., 1] * first; hid = (yy > 5.3) | ((tl == first) & (yy > .0))
sky = np.array([.50, .68, .98]) * (1 + .5 * np.exp(-np.maximum(el, 0) * 2.5))[..., None]; leaf = np.array([.085, .125, .040]) * (1 + .5 * cloudy(h, w, 24))[..., None].clip(.3, 2.2); tree = ss(.62, .40, el + .10 * cloudy(h, w, 60)); fill = sky * (1 - tree[..., None]) + leaf * tree[..., None]; env = np.where(hid[..., None], fill, np.minimum(env, 6.)); print("yard light: hidden part", round(float(hid.mean()), 3), "sky", env[el > .8].mean(0).round(3))
W = bpy.data.worlds.new("yard"); S.world = W; W.use_nodes = True; T = W.node_tree; e = T.nodes.new("ShaderNodeTexEnvironment"); e.image = image("env", env.astype(np.float32)); bg = next(n for n in T.nodes if n.type == "BACKGROUND"); T.links.new(e.outputs[0], bg.inputs[0])
from mathutils import Vector
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 4.6; sun.angle = math.radians(.8); sun.color = (1., .863, .694); so = bpy.data.objects.new("sun", sun); S.collection.objects.link(so); so.rotation_euler = Vector((.760227, .276700, -.587785)).to_track_quat("-Z", "Y").to_euler()

# ------------------------------------------------------------------ baking
S.render.engine = "CYCLES"; c = S.cycles; c.samples = SPP; c.use_denoising = False; c.max_bounces = 6; c.diffuse_bounces = 5; c.transmission_bounces = 6; c.sample_clamp_indirect = 4; S.render.threads_mode = "FIXED"; S.render.threads = 6
try:
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices(); g = [x for x in pr.devices if x.type == "OPTIX"]; [setattr(x, "use", x.type == "OPTIX") for x in pr.devices]; c.device = "GPU" if g else "CPU"
except Exception as x: c.device = "CPU"; print("no gpu", x)
print("baking on", c.device); import time; t0 = time.time(); bk = S.render.bake; bk.margin = 6; bk.use_clear = True; only = A.get("only", ",".join(ob)).split(",")
def bake(k, sky_on, sun_on, bounces, spp):
    w, h = size[k][2:]; im = bpy.data.images.new("b", w, h, float_buffer=True, is_data=True); o = ob[k]; o.data.materials[0].node_tree.nodes["bake"].image = im; bg.inputs[1].default_value = float(sky_on); so.hide_render = not sun_on; c.max_bounces = bounces; c.samples = spp
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type="COMBINED"); a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1, :, :3].astype(np.float16)
for k in only:                # half the sun gets past the birches, so half of what it throws about goes with the soft light
    direct = bake(k, 0, 1, 0, max(8, SPP // 4)); glow = bake(k, 0, 1, 6, max(8, SPP // 2)); soft_ = bake(k, 1, 0, 6, SPP); paint = np.empty(size[k][2] * size[k][3] * 4, np.float32); bpy.data.images[k + "_c"].pixels.foreach_get(paint); paint = paint.reshape(size[k][3], size[k][2], 4)[::-1]
    np.savez(IN + "/light_%s.npz" % k, sun=direct, sky=soft_ + .5 * np.maximum(glow - direct, 0), paint=paint.astype(np.float16)); print("BAKED %s %.0fs" % (k, time.time() - t0), "sky", soft_.mean((0, 1)).round(3), "sun", direct.mean((0, 1)).round(3), flush=True)
