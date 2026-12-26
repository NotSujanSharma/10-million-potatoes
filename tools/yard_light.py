"""The light of the backyard, for the game's own things that stand in it: the counter, the potato, the machines, the customers.
Two birches stand behind the player, out of the picture; the sun comes through them. This writes
  leaves.png          where the sun gets through, seen along its rays: one picture serves everything on the stage
  view.exr            all that can be seen from the counter, for what shines, and for the engine's own sky light
  light.gdshaderinc   the soft light from all sides, by the counter and by the queue, and where the pictures go
blender -b yard.blend -P tools/yard_light.py -- raw=/tmp/light out=shaders/yard [only=write]"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); RAW, OUT = A["raw"], A["out"]; os.makedirs(RAW, exist_ok=True)
BEHIND = [("birch", -8.83, -6.97, 2., .90), ("birch", -6.83, -9.97, 1., .95)]            # tree, x, y, turn, size; so that the potato gets most of the sun and the counter around it about half
STANDS = {"view": (.9, -4.3, 1.75), "queue": (7.6, -.2, 1.5)}                         # the counter, and where the customers wait
TENT = (-6.8, 11., 1.6, 11.5, 5.95, 7.7)                                               # left, right, front, back, eaves, ridge, with z towards the player: as in tools/tent_size.py and shaders/yard/tent.gdshaderinc
EL, AZ = math.radians(36), math.radians(-70); T = Vector((-math.sin(AZ) * math.cos(EL), math.cos(AZ) * math.cos(EL), -math.sin(EL)))      # the way the sun's rays go, as in backyard.py
U = Vector((T.y, -T.x, 0)).normalized(); V = U.cross(T); V = V if V.z > 0 else -V; SIZE, MID, BEFORE = 22., 4.3, 8.2      # the picture of the leaves: its axes, its width, the height of its middle, how far before the stage it hangs
S = bpy.context.scene; r = S.render; c = S.cycles

def setup(spp, w, h, bounces=6):
    r.engine = "CYCLES"; c.device = "CPU"; r.threads_mode = "FIXED"; r.threads = 11; c.samples = spp; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = bounces; c.diffuse_bounces = min(4, bounces); c.sample_clamp_indirect = 6; c.caustics_reflective = c.caustics_refractive = False; r.resolution_x, r.resolution_y = w, h; r.resolution_percentage = 100; r.use_persistent_data = False
    f = r.image_settings
    try: f.media_type = "MULTI_LAYER_IMAGE"
    except Exception: pass
    f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"; f.exr_codec = "ZIP"
def flat(name, col, box, cut=False):
    me = bpy.data.meshes.new(name); (x, y, z), (a, b, d) = box; v = [(x + i * a / 2, y + j * b / 2, z + k * d / 2) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]; me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); m = bpy.data.materials.new(name); m.use_nodes = True; b_ = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b_.inputs["Base Color"].default_value = (*col, 1); b_.inputs["Roughness"].default_value = .6; me.materials.append(m); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o

def tent():                # the player works under it: a roof and a wall of cream canvas that glow where the sun strikes them, and a green valance to the yard
    x0, x1, f, b, e, t = TENT; f, b = -f, -b; m = (f + b) / 2
    for n, col, thin, faces in (("canvas", (.86, .79, .66), .55, [((x0, f, e), (x1, f, e), (x1, m, t), (x0, m, t)), ((x0, m, t), (x1, m, t), (x1, b, e), (x0, b, e)), ((x0, f, 0), (x0, b, 0), (x0, b, e), (x0, m, t), (x0, f, e))]), ("valance", (.035, .10, .075), .15, [((x0, f, e), (x1, f, e), (x1, f, e - .6), (x0, f, e - .6))])):
        me = bpy.data.meshes.new(n); v = [q for g in faces for q in g]; i = 0; F = []
        for g in faces: F.append(tuple(range(i, i + len(g)))); i += len(g)
        me.from_pydata(v, [], F); k = bpy.data.materials.new(n); k.use_nodes = True; T_ = k.node_tree; T_.nodes.clear(); d, l, mix, o = (T_.nodes.new("ShaderNode" + q) for q in ("BsdfDiffuse", "BsdfTranslucent", "MixShader", "OutputMaterial")); d.inputs[0].default_value = l.inputs[0].default_value = (*col, 1); mix.inputs[0].default_value = thin
        T_.links.new(d.outputs[0], mix.inputs[1]); T_.links.new(l.outputs[0], mix.inputs[2]); T_.links.new(mix.outputs[0], o.inputs[0]); me.materials.append(k); S.collection.objects.link(bpy.data.objects.new(n, me))

if A.get("only") != "write":
    for k, x, y, a, s in BEHIND: e = bpy.data.objects.new("behind", None); e.instance_type = "COLLECTION"; e.instance_collection = bpy.data.collections[k]; e.location = (x, y, -.1); e.rotation_euler.z = a; e.scale = (s,) * 3; S.collection.objects.link(e)
    cam = bpy.data.cameras.new("light"); co = bpy.data.objects.new("light", cam); S.collection.objects.link(co); S.camera = co; cam.clip_end = 400
    # what stands on the stage, in its own colours, throws light back at its neighbours
    st = bpy.data.objects.get("stand"); st.hide_render = True; mine = [flat("top", (.385, .424, .363), ((0, -4.25, .25), (20, 4.4, .5))), flat("tier", (.05, .13, .105), ((0, .9, .37), (9.7, 2.15, .74))), flat("deck", (.36, .15, .05), ((0, .9, .77), (9.7, 2.15, .06)))]
    tent()
    for n, at in STANDS.items():
        w = 1024 if n == "view" else 256; setup(int(A.get("spp", 96)) if n == "view" else 144, w, w // 2); c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; cam.type = "PANO"; cam.panorama_type = "EQUIRECTANGULAR"; co.location = at; co.rotation_euler = (math.pi / 2, 0, 0); r.filepath = "%s/%s.exr" % (RAW, n); bpy.ops.render.render(write_still=True); print("seen from", n)
    # the leaves: a white card hung across the sun's rays, just before the stage; only trees count
    tree = {q.name for q in bpy.data.collections} & {"linden", "oak", "maple", "birch", "spruce"}
    for o in S.objects: o.hide_render = not (o.type == "LIGHT" or o == co or (o.instance_collection and o.instance_collection.name in tree))
    centre = V * MID - T * BEFORE; me = bpy.data.meshes.new("card"); me.from_pydata([centre + U * (i * SIZE * .6) + V * (j * SIZE * .6) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new("card"); m.use_nodes = True; m.node_tree.nodes.clear(); q = m.node_tree.nodes.new("ShaderNodeBsdfDiffuse"); q.inputs[0].default_value = (1, 1, 1, 1); m.node_tree.links.new(q.outputs[0], m.node_tree.nodes.new("ShaderNodeOutputMaterial").inputs[0]); me.materials.append(m); S.collection.objects.link(bpy.data.objects.new("card", me))
    S.world.node_tree.nodes["Background"].inputs[1].default_value = 0.; [S.world.node_tree.links.remove(l) for l in list(S.world.node_tree.links) if l.to_node.type == "BACKGROUND"]; S.world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    cam.type = "ORTHO"; cam.ortho_scale = SIZE; co.location = centre - T * .02; cam.clip_start = .001; from mathutils import Matrix; R = U.cross(V); co.matrix_world = Matrix((( U.x, V.x, R.x, co.location.x), (U.y, V.y, R.y, co.location.y), (U.z, V.z, R.z, co.location.z), (0, 0, 0, 1)))
    if R.dot(T) > 0: co.matrix_world = Matrix(((-U.x, V.x, -R.x, co.location.x), (-U.y, V.y, -R.y, co.location.y), (-U.z, V.z, -R.z, co.location.z), (0, 0, 0, 1))); print("mirrored")
    print("looking along the sun", round((co.matrix_world.to_3x3() @ Vector((0, 0, -1))).dot(T), 3)); setup(48, 1024, 1024, 0); r.filepath = RAW + "/leaves.exr"; bpy.ops.render.render(write_still=True); print("leaves")

# ------------------------------------------------------------------ writing it down
g = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "backyard_grade.py")).read(); g = g[:g.index("day, win = join")]; keep_argv = sys.argv; sys.argv = ["x", "--", "in=" + RAW, "out=" + RAW]; exec(g); sys.argv = keep_argv; OUT = keep_argv and dict(a.split("=", 1) for a in keep_argv[keep_argv.index("--") + 1:])["out"]
def picture(a, path, kind, real):
    h, w = a.shape[:2]; im = bpy.data.images.new("w", w, h, float_buffer=real, is_data=True); im.pixels.foreach_set(np.concatenate([a[::-1], np.ones((h, w, 1), np.float32)], 2).astype(np.float32).ravel()); im.filepath_raw = path; im.file_format = kind; im.save()
def harmonics(p):          # soft light on a surface facing any way, divided by pi; axes as in the game (y up, z towards the player)
    h, w = p.shape[:2]; th = (np.arange(h) + .5) / h * np.pi; ph = ((np.arange(w) + .5) / w - .5) * 2 * np.pi; y = np.cos(th)[:, None] * np.ones(w); x = np.sin(th)[:, None] * np.sin(ph); z = -np.sin(th)[:, None] * np.cos(ph); d = (np.sin(th) * np.pi / h * 2 * np.pi / w)[:, None] * np.ones(w)
    B = [.282095 + 0 * x, .488603 * y, .488603 * z, .488603 * x, 1.092548 * x * y, 1.092548 * y * z, .315392 * (3 * y * y - 1), 1.092548 * x * z, .546274 * (x * x - z * z)]; k = [1.] + [2 / 3.] * 3 + [.25] * 5
    return [[float((p[..., i] * b * d).sum()) * a for i in range(3)] for b, a in zip(B, k)]
S.view_settings.view_transform = "Standard"; P = {n: np.minimum(rgb(exr("%s/%s.exr" % (RAW, n))), 40.) for n in STANDS}; picture(np.minimum(P["view"], 16), OUT + "/view.exr", "OPEN_EXR", True)
lv = rgb(exr(RAW + "/leaves.exr"))[..., 0]; full = np.percentile(lv, 99.5); lv = np.clip(lv / full, 0, 1); lv = np.sqrt(blur(lv, 1)); picture(np.repeat(lv[..., None], 3, 2), OUT + "/leaves.png", "PNG", False); print("sun gets through", round(float((lv ** 2).mean()), 3), "full", full)
game = lambda v: "vec3(%.6f, %.6f, %.6f)" % (v[0], v[2], -v[1]); vec = lambda a: "vec3(%.5f, %.5f, %.5f)" % tuple(a)
with open(OUT + "/light.gdshaderinc", "w") as f:
    f.write("// Written by tools/yard_light.py: the light of the backyard. LEAVES: axes of the picture of the leaves, across the sun's rays; its middle and width.\n")
    f.write("const vec3 LEAVES_U = %s;\nconst vec3 LEAVES_V = %s;\nconst vec2 LEAVES_AT = vec2(%.3f, %.3f);\n" % (game(U), game(V), MID, SIZE))
    f.write("// Soft light on a surface facing any way, as nine numbers per colour: by the counter, and further back where the queue stands.\n")
    for n, k in (("AT_COUNTER", "view"), ("AT_QUEUE", "queue")): f.write("const vec3 %s[9] = vec3[9](%s);\n" % (n, ", ".join(vec(a) for a in harmonics(P[k]))))
for n in STANDS: q = harmonics(P[n]); print(n, "from above", [round(a * .282095 + b * .488603 + e * .630783, 3) for a, b, e in zip(q[0], q[1], q[6])], "from below", [round(a * .282095 - b * .488603 + e * .630783, 3) for a, b, e in zip(q[0], q[1], q[6])])
print("light written")
