"""The light of the Moon on the game's own things: what the counter and the queue see all round, with the sun itself left out (the game has that one).
blender -b moon.blend -P tools/moon_light.py -- raw=/tmp/light out=shaders/moon
  view.exr            all that can be seen from the counter, for what shines
  light.gdshaderinc   soft light from all sides, nine numbers a colour, as tools/yard_light.py does it for the backyard"""
import bpy, sys, os, math, numpy as np; from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from exr import exr, pick; import roadside_device
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); RAW, OUT = A["raw"], A["out"]; os.makedirs(RAW, exist_ok=True); os.makedirs(OUT, exist_ok=True); S = bpy.context.scene; r = S.render; c = S.cycles; roadside_device.use(S)
STANDS = {"counter": (.9, -4.3, 1.75), "queue": (7.6, -.2, 1.5)}
def box(name, col, size, at, glow=0.):
    me = bpy.data.meshes.new(name); v = [(at[0] + i * size[0] / 2, at[1] + j * size[1] / 2, at[2] + k * size[2] / 2) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]; me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = .6
    if glow: b.inputs["Emission Color"].default_value = (1., .90, .76, 1); b.inputs["Emission Strength"].default_value = glow
    me.materials.append(m); S.collection.objects.link(bpy.data.objects.new(name, me))
box("counter", (.385, .40, .37), (20, 4.4, .5), (0, -4.25, .25)); box("belt", (.05, .10, .08), (10, .6, .35), (0, -.7, .2)); box("machines", (.35, .33, .32), (11, 8, 3.4), (-1, 17.5, 1.7))
for x in (-2.6, 2.6): box("tube", (.8, .8, .8), (3.6, .22, .10), (x + .6, -8.3, 5.4), 26.)      # two work lamps hang over the player's head: without them nobody could see what he peels
box("hood", (.80, .78, .74), (15, 5.5, .06), (.6, -10., 6.5), .34); box("wall", (.42, .41, .39), (12, .1, 5), (.6, -11.5, 2.5))
cam = bpy.data.cameras.new("light"); co = bpy.data.objects.new("light", cam); S.collection.objects.link(co); S.camera = co; cam.clip_end = 90000; cam.clip_start = .05; cam.type = "PANO"; cam.panorama_type = "EQUIRECTANGULAR"; f = r.image_settings
c.samples = 256; c.use_adaptive_sampling = True; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 5; c.sample_clamp_indirect = 5; r.film_transparent = False
try: f.media_type = "MULTI_LAYER_IMAGE"
except Exception: pass
f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"; f.exr_codec = "ZIP"; P = {}
for n, at in STANDS.items(): w = 1024 if n == "counter" else 256; r.resolution_x, r.resolution_y = w, w // 2; r.resolution_percentage = 100; co.location = at; co.rotation_euler = (math.pi / 2, 0, 0); r.filepath = "%s/%s.exr" % (RAW, n); bpy.ops.render.render(write_still=True); q = exr(r.filepath); P[n] = np.minimum(np.stack([pick(q, "Combined." + k) for k in "RGB"], 2), 40.); print("seen from", n)
def harmonics(p):
    h, w = p.shape[:2]; th = (np.arange(h) + .5) / h * np.pi; ph = ((np.arange(w) + .5) / w - .5) * 2 * np.pi; y = np.cos(th)[:, None] * np.ones(w); x = np.sin(th)[:, None] * np.sin(ph); z = -np.sin(th)[:, None] * np.cos(ph); d = (np.sin(th) * np.pi / h * 2 * np.pi / w)[:, None] * np.ones(w)
    B = [.282095 + 0 * x, .488603 * y, .488603 * z, .488603 * x, 1.092548 * x * y, 1.092548 * y * z, .315392 * (3 * y * y - 1), 1.092548 * x * z, .546274 * (x * x - z * z)]; k = [1.] + [2 / 3.] * 3 + [.25] * 5; return [[float((p[..., i] * b * d).sum()) * a for i in range(3)] for b, a in zip(B, k)]
def picture(a, path): h, w = a.shape[:2]; im = bpy.data.images.new("w", w, h, float_buffer=True, is_data=True); im.pixels.foreach_set(np.concatenate([a[::-1], np.ones((h, w, 1), np.float32)], 2).astype(np.float32).ravel()); im.filepath_raw = path; im.file_format = "OPEN_EXR"; im.save()
picture(np.minimum(P["counter"], 16.), OUT + "/view.exr"); vec = lambda a: "vec3(%.5f, %.5f, %.5f)" % tuple(a)
with open(OUT + "/light.gdshaderinc", "w") as g:
    g.write("// Written by tools/moon_light.py: soft light on the Moon on a surface facing any way, by the counter and where the queue stands. Nearly all of it comes from the ground.\n")
    for n, k in (("MOON_COUNTER", "counter"), ("MOON_QUEUE", "queue")): g.write("const vec3 %s[9] = vec3[9](%s);\n" % (n, ", ".join(vec(a) for a in harmonics(P[k]))))
for n in STANDS: q = harmonics(P[n]); print(n, "from above", [round(a * .282095 + b * .488603 + e * .630783, 3) for a, b, e in zip(q[0], q[1], q[6])], "from below", [round(a * .282095 - b * .488603 + e * .630783, 3) for a, b, e in zip(q[0], q[1], q[6])], "from the left", [round(a * .282095 - b * .488603 - e * .3154 + f_ * .5463, 3) for a, b, e, f_ in zip(q[0], q[3], q[6], q[8])])
