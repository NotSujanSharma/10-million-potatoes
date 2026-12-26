"""The rover that drives by on the Moon, as a model for the game: the one of tools/moon_props.py with somebody at the stick.
There is no air and only one sun, so the game can light this one itself. Dust and wear are painted into the points.
blender -b --factory-startup -P tools/moon_rover.py -- in=<scans> out=models/moon_rover.glb"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from yard_lib import *
ARG = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:] if "=" in a); IN = os.path.abspath(ARG["in"]); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; SOIL = "b0aca5"; on = lambda x, y: 0.
s_ = open(os.path.join(HERE, "moon_props.py")).read(); exec(compile(s_, "moon_props.py", "exec"))
V3 = lambda *a: np.array(a, float); U3 = lambda a, b, n: R.uniform(a, b, n)
LOOKS = {}                                         # every surface becomes a colour, how rough it is, how much of a metal
def plain_(name, col, rough, metal=0.):
    if name not in LOOKS: LOOKS[name] = (bpy.data.materials.new(name), np.array(rgb(col)), rough, metal)
    return LOOKS[name][0]
foil = lambda col="c98a2b", rough=.24, big=5.: plain_("foil" + col, col, .30, .9)
cloth = lambda col="dcd8cd", seams=0., rough=.82: plain_("cloth" + col, col, .9)
paint = lambda col, rough=.42, metal=0., much=1., worn=0.: plain_("paint" + col, col, rough, metal * .8)
alu, dark = (lambda: paint("b4b5b6", .38, .95)), (lambda: paint("26272a", .5)); bark = lambda col="7d5b34": plain_("bark", col, .85); spudskin = lambda: plain_("spudskin", "a37748", .8); burlap = lambda: plain_("burlap", "9a7d50", .95)
def driver(b, at):
    w, g, gold = cloth("e9e6de"), cloth("8d8c88"), plain_("visor", "c8932f", .10, .95); x, y, z = at; T = lambda P, r, m=w: b[m].tube([V3(x, y, z) + V3(*p) for p in P], r, 12)
    ball(b[w], (x - .10, y, z + .30), .27, 18, (.85, 1.02, 1.25), lump=.06); b[w].box((.26, .52, .72), (x - .42, y, z + .42), bev=.08); ball(b[w], (x - .04, y, z + .80), .185, 20, (1, 1, 1.05)); ball(b[gold], (x + .035, y, z + .80), .160, 20, (1, .92, .88)); T([(-.08, 0, .58), (-.06, 0, .66)], .165, g); b[g].box((.10, .30, .20), (x + .14, y, z + .36), bev=.03)
    for s in (-1, 1):
        T([(-.08, s * .12, .06), (.16, s * .15, .09), (.42, s * .16, .10)], (.13, .125, .10)); T([(.42, s * .16, .10), (.50, s * .16, -.10), (.55, s * .16, -.28)], (.10, .095, .085)); b[g].box((.32, .13, .11), (x + .64, y + s * .16, z - .30), bev=.045)
        T([(-.08, s * .25, .50), (.06, s * .33, .30), (.10, s * .32, .22)], (.10, .085, .075)); T([(.10, s * .32, .22), (.28, s * (.20 if s * y < 0 else .28), .18), (.40, s * (.06 if s * y < 0 else .26), .20)], (.075, .068, .06)); ball(b[g], (x + .44, y + s * (.05 if s * y < 0 else .26), z + .20), .065, 10)
def finish(h, m, name, at=(0, 0, 0), wheel=False):
    _, c, rough, metal = LOOKS[m.name]; V = np.concatenate(h.V) - V3(*at); w = V + V3(*at); n = fbm(w[:, 0] * 3 + 9, w[:, 1] * 3 + w[:, 2] * 2 + 9, 4); var = np.concatenate(h.var); k = np.clip(1.15 - w[:, 2] * .95 + (n - .5) * 1.1, .06, .62) * (.8 if wheel else 1.) * np.clip(1.2 - metal * .4, 0, 1); col = c * (.78 + .3 * var[:, None]) * (.85 + .3 * n[:, None]); col = col * (1 - k[:, None]) + np.array(rgb(SOIL)) * .9 * k[:, None]
    if not m.use_nodes: m.use_nodes = True
    p = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal * .8
    if not any(q.type == "VERTEX_COLOR" for q in m.node_tree.nodes): a = m.node_tree.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"; m.node_tree.links.new(a.outputs[0], p.inputs["Base Color"])
    o = mesh(name, V, [np.concatenate(f) for f in h.F.values() if f], m, smooth=True, Col=np.clip(col, 0, 1)); o.location = at; o.data.set_sharp_from_angle(angle=math.radians(40)); o.data.color_attributes.active_color_index = 0; return o
b = Bag("body", (0, 0), 0., z=0.); rover_parts(b); driver(b, (.02, .42, .95)); wheels = {i: {} for i in range(4)}; HUB = [(x, y, .41) for x in (-1.143, 1.143) for y in (-.915, .915)]
for k, (h, m) in b.h.items():                      # whatever lies wholly inside a wheel turns with it
    body = Heap(); W_ = [Heap() for _ in HUB]; at = np.cumsum([0] + [len(v) for v in h.V]); faces = {j: h.F[j] for j in (3, 4)}; which = []
    for v in h.V: i = next((i for i, c in enumerate(HUB) if (np.hypot(v[:, 0] - c[0], v[:, 2] - c[2]) < .437).all() and (np.abs(v[:, 1] - c[1]) < .16).all()), -1); which.append(i)
    to = [np.zeros(at[-1], int) for _ in range(5)]
    for v, var, i, a in zip(h.V, h.var, which, at): H = body if i < 0 else W_[i]; to[i][a:a + len(v)] = H.n + np.arange(len(v)); H.V.append(v); H.var.append(var); H.n += len(v)
    own = np.repeat(which, [len(v) for v in h.V])
    for j in (3, 4):
        for f in faces[j]:
            for i in set(own[f[:, 0]]): H = body if i < 0 else W_[i]; g = f[own[f[:, 0]] == i]; H.F[j].append(to[i][g])
    if body.n: finish(body, m, "body_" + k)
    for i, H in enumerate(W_):
        if H.n: finish(H, m, "wheel%d_%s" % (i, k), HUB[i], True)
for i, at in enumerate(HUB):                       # one node to turn for each wheel
    P = [o for o in S.objects if o.name.startswith("wheel%d_" % i)]; e = link(bpy.data.objects.new("wheel%d" % i, None)); e.location = at
    for o in P: o.location = (0, 0, 0); o.parent = e
[bpy.data.objects.remove(o) for o in list(S.objects) if o.type not in ("MESH", "EMPTY")]
bpy.ops.export_scene.gltf(filepath=os.path.abspath(ARG["out"]), export_format="GLB", export_yup=True, export_vertex_color="MATERIAL", export_texcoords=False, export_materials="EXPORT"); print("rover", sum(len(o.data.vertices) for o in S.objects if o.type == "MESH"), "points", len(LOOKS), "surfaces")
