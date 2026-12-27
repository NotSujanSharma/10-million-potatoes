"""The main menu, photographed: eight fries, the carton they lie in (whole, and only its front), and the peeler.
blender -b --factory-startup -P tools/menu.py -- /tmp/menu OPTIX [fry0..fry7 carton peeler]      then tools/menu_grade.py /tmp/menu ui/menu"""
import bpy, sys, math, os, numpy as np
A = sys.argv[sys.argv.index("--") + 1:]; OUT = A[0]; os.makedirs(OUT, exist_ok=True); WANT = A[2:] or ["fry%d" % i for i in range(8)] + ["carton", "peeler"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = None
def step(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): return v / np.linalg.norm(v, axis=-1, keepdims=True)
def scene(samples, exposure):
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "CYCLES"; c = S.cycles; c.samples = samples; c.use_denoising = True; c.max_bounces = 8
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = A[1]; p.get_devices()
    for d in p.devices: d.use = d.type == A[1]
    c.device = "GPU"; W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; b = W.node_tree.nodes["Background"]; b.inputs[0].default_value = (.90, .92, 1, 1); b.inputs[1].default_value = .55
    for at, e, size, col in (((-2.4, -2.4, 4.2), 430, 1.0, (1, .93, .83)), ((3.8, -3.0, .4), 50, 3., (1, .82, .74)), ((1.5, 1.2, 4.0), 130, 1.2, (1, .90, .76))):      # a lamp from the upper left, red card on the right, a soft one along the top
        l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new("l", l); o.location = at; d = -np.array(at); o.rotation_euler = (math.acos(-d[2] / np.linalg.norm(d)), 0, math.atan2(d[1], d[0]) - math.pi / 2); S.collection.objects.link(o)
    S.render.film_transparent = True; S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"; S.render.image_settings.color_depth = "16"; S.view_settings.view_transform = "Filmic"; S.view_settings.look = "High Contrast"; S.view_settings.exposure = exposure
def shoot(name, wide, w, h, tilt=0, up=0.):
    cam = bpy.data.cameras.new("c"); cam.lens = 85; o = bpy.data.objects.new("c", cam); far = wide * 85 / 36; t = math.radians(tilt); o.location = (0, -far * math.cos(t), far * math.sin(t) + up); o.rotation_euler = (math.pi / 2 - t, 0, 0); S.collection.objects.link(o); S.camera = o
    S.render.resolution_x = w; S.render.resolution_y = h; S.render.filepath = OUT + "/" + name + ".png"; bpy.ops.render.render(write_still=True); print("MENU", name, flush=True); bpy.data.objects.remove(o)
def matter(rough, sub, radius, coat):      # colour and oiliness come from the mesh
    m = bpy.data.materials.new("m"); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; t.links.new(a.outputs["Color"], b.inputs["Base Color"])
    w = t.nodes.new("ShaderNodeAttribute"); w.attribute_name = "wet"; r = t.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = rough; t.links.new(w.outputs["Fac"], r.inputs["Value"]); t.links.new(r.outputs["Result"], b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value = sub; b.inputs["Subsurface Radius"].default_value = radius; b.inputs["Subsurface Scale"].default_value = .5; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .18; return m
def mesh(v, f, col, wet, mat):
    f = np.asarray(f, np.int32); m = bpy.data.meshes.new("m"); m.vertices.add(len(v)); m.vertices.foreach_set("co", v.astype(np.float32).ravel()); m.loops.add(f.size); m.loops.foreach_set("vertex_index", f.ravel()); m.polygons.add(len(f)); m.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32)); m.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); m.update()
    m.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[np.clip(col, 0, 1), np.ones(len(v))].astype(np.float32).ravel()); m.attributes.new("wet", "FLOAT", "POINT").data.foreach_set("value", wet.astype(np.float32).ravel()); m.materials.append(mat); o = bpy.data.objects.new("o", m); S.collection.objects.link(o); return o
def tube(n, k): i = np.arange(n * k).reshape(n, k); j = np.roll(i, -1, 1); return np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)

LONG, THICK = 1.56, .172
def fry(i):
    """square stick, fried: bent a little, a crust with creases and blisters, brown where it is thin, a few grains of salt"""
    g = np.random.default_rng(900 + i * 13); n, k = 3000, 640; u = np.linspace(0, 1, n); a = np.linspace(0, math.tau, k, endpoint=False)
    fx = np.fft.fftfreq(n, LONG / n)[:, None]; fy = np.fft.fftfreq(k, 4 * THICK / k)[None]; f = np.maximum(np.hypot(fx, fy), 1e-3)
    def grain(size, spread=.45):      # noise whose lumps are about this big
        x = np.fft.ifft2(np.fft.fft2(g.standard_normal((n, k))) * np.exp(-(np.log(f * size) / spread) ** 2)).real; return x / x.std()
    big, mid, small, fine = grain(.30, .6), grain(.10), grain(.040), grain(.014); crease = 1 - np.minimum(1, np.abs(grain(.060)) * 1.7); blister = step(grain(.034), 1.05, 2.3); spots = step(grain(.016), 1.5, 2.6)
    p = 9.; c, s = np.cos(a), np.sin(a); r = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p); edge = step(r, 1.10, 1.33)[None]
    d = np.minimum(u, 1 - u) * LONG; rd = THICK * .13; cap = np.where(d < rd, 1 - .22 * (1 - np.sqrt(np.clip(1 - (1 - d / rd) ** 2, 0, 1))), 1.); cap[[0, -1]] = 0; cap[[1, -2]] = .5; cap[[2, -3]] = .74
    spin = [.05, -.16, .10, -.06, .17, .42, -.40, .30][i]; cs, sn = math.cos(spin), math.sin(spin); wx, wy = THICK / 2 * g.uniform(.94, 1.06, 2); taper = 1 + .05 * np.sin(u * math.pi * g.uniform(.8, 1.6) + g.uniform(0, 3))
    X, Z = (cap * taper)[:, None] * (r * c * wx)[None], (cap * taper)[:, None] * (r * s * wy)[None]; o = np.stack([np.zeros_like(X), X * cs - Z * sn, X * sn + Z * cs], -1); out = unit(o + 1e-9)
    high = .0030 * big + .0014 * mid + .00055 * small + .00030 * fine - .0010 * crease + .0036 * blister
    ends = step(1 - d / (THICK * 1.1), 0, 1)[:, None]; high = high - .004 * ends * (1 - edge) * step(small, -1, 1); arc = (4 * u * (1 - u))[:, None]; bend = g.normal(0, .010, 2)
    P = o + out * high[..., None]; P[..., 0] += ((u - .5) * LONG)[:, None]; P[..., 1] += bend[0] * arc; P[..., 2] += bend[1] * arc + .004 * np.sin(u * 9 + i)[:, None]
    tan = np.clip(.16 + .52 * edge * step(.6 * mid + .8 * big, -1.8, 1.6) + .55 * ends + .16 * big + .10 * mid + .30 * blister - .10 * crease + .28 * spots + g.uniform(-.05, .07), 0, 1)[..., None]
    pale, gold, brown = np.array([.90, .475, .060]), np.array([.80, .290, .020]), np.array([.34, .085, .008]); t2 = tan * 2; col = np.where(t2 < 1, pale + (gold - pale) * t2, gold + (brown - gold) * (t2 - 1)) * (1 + .05 * small + .04 * fine)[..., None]
    wet = np.clip(.35 + .30 * mid + .25 * big, 0, 1); mesh(P.reshape(-1, 3), tube(n, k), col.reshape(-1, 3), wet.ravel(), matter((.62, .36), .22, (.07, .028, .008), .10))
    # salt, on what faces the camera
    face = np.argwhere((out[..., 1] < -.55) & (d > .02)[:, None]); pick = face[g.choice(len(face), 70, replace=False)]; V, F = [], []; cube = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float); quad = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
    for a_, b_ in pick:
        q = unit(g.normal(size=4)); w, x, y, z = q; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]); h = g.uniform(.0014, .0034) * g.uniform(.75, 1.25, 3)
        F.append(quad + 8 * len(V)); V.append((cube * h) @ R.T + P[a_, b_] + out[a_, b_] * h.min() * .6)
    o = mesh(np.concatenate(V), np.concatenate(F), np.full((8 * len(V), 3), .93), np.ones(8 * len(V)), matter((.25, .12), .35, (.02, .02, .02), 0)); o.data.polygons.foreach_set("use_smooth", np.zeros(len(o.data.polygons), bool))

def carton(front):
    """a paper carton, red with cream stripes, its mouth to the right; `front` leaves only the side that covers the fries"""
    g = np.random.default_rng(8); n, k = 700, 2400; u = np.linspace(0, 1, n); a = np.linspace(0, math.tau, k, endpoint=False); p = 22.; ca, sa = np.cos(a), np.sin(a); r = (np.abs(ca) ** p + np.abs(sa) ** p) ** (-1 / p); ex, ey = r * ca, r * sa
    fx = np.fft.fftfreq(n, 1.18 / n)[:, None]; fy = np.fft.fftfreq(k, 3.4 / k)[None]; f = np.maximum(np.hypot(fx, fy), 1e-3)
    def grain(size, spread=.5): x = np.fft.ifft2(np.fft.fft2(g.standard_normal((n, k))) * np.exp(-(np.log(f * size) / spread) ** 2)).real; return x / x.std()
    dent = grain(.55, .6) * .0045 + grain(.16) * .0011; fibre = grain(.010); blot = grain(.30)
    def wall(inn):
        W = (.50 + .17 * u)[:, None] - inn; D = (.27 + .13 * u)[:, None] - inn; bulge = .030 * np.sin(math.pi * u)[:, None]; dip = (1 - np.abs(ex) ** 2.2) * np.where(ey < 0, .085, -.055) * (np.abs(ey) > .5)      # the mouth is cut in a shallow bow, the back stands higher
        x = ex * (W + bulge * .3 * (1 - np.abs(ey) ** 4)); y = ey * (D + bulge * (1 - np.abs(ex) ** 4)) + dent * np.sign(ey); z = -.98 + 1.18 * u[:, None] - dip * step(u, .55, 1)[:, None]; return np.stack([x, y, np.broadcast_to(z, x.shape)], -1)
    O, I = wall(0.), wall(.012); face = np.abs(ey) > .985; stripe = np.zeros(k)
    for at in (-.62, 0., .62): stripe = np.maximum(stripe, step(.135 - np.abs(ex - at), -.0025, .0025) * face)
    red, cream = np.array([.60, .022, .018]), np.array([.93, .86, .72]); col = (red * (1 - stripe[:, None]) + cream * stripe[:, None])[None] * (1 + .022 * fibre + .012 * blot)[..., None]; lip = step(u, .984, .990)[:, None, None]; col = col * (1 - lip) + np.array([.90, .84, .72]) * lip
    grease = (step(blot + u[:, None] * 1.4, 1.5, 2.9) * .20)[..., None]; col = col * (1 - grease * np.array([.6, .9, 1.2])); inner = np.broadcast_to(np.array([.80, .72, .58]) * (1 - .55 * step(1 - u, 0, .5))[:, None, None], O.shape)
    lie = np.array([[0, 0, -1.], [0, 1., 0], [1., 0, 0]]); V = np.concatenate([O.reshape(-1, 3), I.reshape(-1, 3)]) @ lie; t = tube(n, k); rim = np.arange(k); q = np.roll(rim, -1); e = (n - 1) * k; F = np.concatenate([t, t[:, ::-1] + n * k, np.stack([e + rim, e + q, n * k + e + q, n * k + e + rim], -1)])
    if front: F = F[(V[F][..., 1] < -.02).all(1)]
    mesh(V, F, np.concatenate([col.reshape(-1, 3), inner.reshape(-1, 3)]), np.concatenate([np.clip(.45 + .2 * blot, 0, 1).ravel(), np.zeros(n * k)]), matter((.60, .40), 0., (.1, .1, .1), .12))

for i in range(8):
    if "fry%d" % i in WANT: scene(200, -.30); fry(i); shoot("fry%d" % i, 1.66, 2300, 420, 6)
if "carton" in WANT:
    for f in (False, True): scene(200, -.30); carton(f); shoot("carton_front" if f else "carton", 1.62, 1900, 1900)
if "peeler" in WANT:
    scene(200, -.35); bpy.ops.import_scene.gltf(filepath=ROOT + "/models/peeler.glb")
    for o in S.objects:
        if o.type != "MESH": continue
        m = bpy.data.materials.new("p"); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; hd = o.name.startswith("handle"); p.inputs["Base Color"].default_value = (.95, .52, .03, 1) if hd else (.75, .76, .78, 1); p.inputs["Metallic"].default_value = 0 if hd else 1; p.inputs["Roughness"].default_value = .25 if hd else .22; p.inputs["Coat Weight"].default_value = .6 if hd else 0; o.data.materials.clear(); o.data.materials.append(m)
    shoot("peeler", 1.75, 1400, 1400, 0, .72)
