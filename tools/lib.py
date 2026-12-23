"""Tiny modelling helper: every model is a set of named parts, each with a pivot.
Part-name prefixes drive animation in Godot (see src/world/prop_anim.gd):
  spinx_ spiny_ spinz_ (Godot axes), bob_, swing_ (rocks around Z), nod_ (rocks around X), pulse_ (scales)
Blender is Z-up; the glTF exporter converts, so a model facing -Y here faces the camera (+Z) in Godot."""
import bpy, bmesh, math, os, random, time
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
PI = math.pi
FONT = os.path.join(os.path.dirname(OUT), "fonts", "texgyrebonum-bold.otf")
WOOD = {"bb0", "bb1", "bb2", "bb3", "bb4", "wood", "lwood", "brown", "dbrown", "plank1", "plank2", "floor1", "floor2"}
SOFT = {"tan", "purple", "hair", "blanket", "towel", "sack"}
FOOD = {"potato", "flesh", "fry", "dfry"}
STONE = {"terrazzo"}
GROUND = {"grass", "grass2", "dirt", "moon", "dmoon", "concrete", "asphalt", "rock", "drock", "leaf", "leaf2"}
MATS = {}

PAL = dict(
    red="C93F2C", dred="8C2A20", yellow="F4B53A", mustard="CF8A22", cream="EFE3C6", white="EFEDE4", brown="74492A",
    dbrown="452A19", wood="A8703C", lwood="CF9B5F", tan="C2A075", skin1="EDBB93", skin2="A36C46", skin3="74472F",
    potato="AE8045", flesh="F1DB8E", fry="F9C247", dfry="DE9A26", steel="AEB8B6", dsteel="66736F", black="201F22",
    green="5E8F4C", dgreen="245242", lime="93B955", blue="3F78A3", dblue="2A4660", sky="9CCBD6", purple="7D5AA6",
    dpurple="46305F", pink="E58C95", orange="E0702B", grey="93968F", dgrey="4D5452", lgrey="CFD1C8", hair="C6C8C6",
    copper="B9653A", moon="ADABB6", dmoon="85839A", gold="F6BE3B", teal="2C7566", oil="D9951F", asphalt="43444D",
    bb0="A8703C", bb1="B57C45", bb2="9C6535", bb3="BE8850", bb4="AD7640", enamel="F1EFE7", navy="2F4A66", plate="17342E", terrazzo="8FA097", towel="E9E4D6", stripe="C93F2C", zinc="9BA5A3",
    concrete="9C9A90", brick="A5503A", rock="554541", drock="372C2B",
)
def srgb(h):
    c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]

def mat(name):
    """'red' plain, 'steel*' metal, 'yellow!' glowing, 'sky~' glass"""
    if name in MATS: return MATS[name]
    base = name.rstrip("*!~"); col = srgb(PAL[base])
    m = bpy.data.materials.new(name.replace("*", "_metal").replace("!", "_glow").replace("~", "_glass"))
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = .62
    if name.endswith("*"):
        b.inputs["Metallic"].default_value = .75; b.inputs["Roughness"].default_value = .32
    if name.endswith("!"):
        b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = 2.2
    if name.endswith("~"):
        b.inputs["Alpha"].default_value = .38; b.inputs["Roughness"].default_value = .08
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
    MATS[name] = m
    return m

class Model:
    def __init__(s, name):
        s.name = name; s.parts = {}; s.pivots = {}
        bpy.ops.object.select_all(action="DESELECT")
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    def pivot(s, part, p): s.pivots[part] = Vector(p)
    def _add(s, m, part, rot, smooth, bevel, seg=2):
        o = bpy.context.object
        o.data.materials.clear(); o.data.materials.append(mat(m))
        if rot: o.rotation_euler = rot
        if bevel:
            md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = seg; md.limit_method = "ANGLE"; md.angle_limit = .7
            bpy.ops.object.modifier_apply(modifier="b")
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        if smooth: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
        s._class(o, m)
        L = s.parts.setdefault(part, [])
        if len(L) >= 24: L[:] = [s._join(L)]   # bpy.ops cost grows with object count, so keep scenes small
        L.append(o)
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        return o
    def _class(s, o, m):
        """uv.x tells the Godot shader what a part is made of: 0 enamel, 1-3 wood grain along x/y/z, 4 cloth, 5 food, 6 ground, 7 skin, 8 terrazzo"""
        me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        k = 0
        if m in WOOD: k = 1 + int(np.argmax(np.ptp(co, axis=0)))
        elif m in SOFT: k = 4
        elif m in FOOD: k = 5
        elif m in GROUND: k = 6
        elif m.startswith("skin"): k = 7
        elif m in STONE: k = 8
        for u in list(me.uv_layers): me.uv_layers.remove(u)
        uv = me.uv_layers.new(name="UVMap"); a = np.zeros((len(me.loops), 2), np.float32); a[:, 0] = k; uv.data.foreach_set("uv", a.ravel())
    def _join(s, objs):
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1: bpy.ops.object.join()
        return bpy.context.object
    def box(s, size, loc, m, part="base", rot=None, bevel=.03):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        o = bpy.context.object; o.scale = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bv = min(bevel, min(size) * .45)
        return s._add(m, part, rot, bv > 0, bv)
    def cyl(s, r, h, loc, m, part="base", rot=None, r2=None, v=24, bevel=0):
        if r2 is None: bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=v)
        else: bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, location=loc, vertices=v)
        return s._add(m, part, rot, True, bevel)
    def ball(s, r, loc, m, part="base", scale=None, rot=None, v=20):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=v, ring_count=max(8, v // 2))
        if scale: bpy.context.object.scale = scale
        return s._add(m, part, rot, True, 0)
    def ring(s, R, r, loc, m, part="base", rot=None, v=32, scale=None):
        bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, major_segments=v, minor_segments=10)
        if scale: bpy.context.object.scale = scale
        return s._add(m, part, rot, True, 0)
    def rod(s, a, b, r, m, part="base", v=12, r2=None):
        a, b = Vector(a), Vector(b); d = b - a
        return s.cyl(r, d.length, (a + b) / 2, m, part, d.to_track_quat("Z", "Y").to_euler(), r2=r2, v=v)
    def limb(s, a, b, r, m, part="base"):
        s.rod(a, b, r, m, part); s.ball(r, a, m, part, v=12); s.ball(r, b, m, part, v=12)
    def text(s, txt, loc, size, m, part="base", depth=.05, rot=(PI / 2, 0, 0)):
        bpy.ops.object.text_add(location=loc)
        o = bpy.context.object; o.data.body = txt; o.data.font = bpy.data.fonts.get("TeXGyreBonum-Bold") or bpy.data.fonts.load(FONT, check_existing=True); o.data.size = size; o.data.extrude = depth; o.data.bevel_depth = size * .025
        o.data.align_x = "CENTER"; o.data.align_y = "CENTER"; o.data.offset = size * .012; o.data.resolution_u = 4
        bpy.ops.object.convert(target="MESH")
        return s._add(m, part, rot, False, 0)
    def spud(s, r, loc, m="potato", part="base", rot=None, seed=0):
        o = s.ball(r, loc, m, part, scale=(1.35, .95, .9), v=20)
        for v in o.data.vertices:
            v.co *= 1 + .22 * noise.noise(v.co.normalized() * 1.3 + Vector((seed * 7.1, 3, seed)))
        if rot: o.rotation_euler = rot; bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
        return o
    def fries(s, loc, w=.26, h=.34, part="base", seed=1, n=16, carton="red"):
        """a carton of fries, loc = base centre"""
        rnd = random.Random(seed); x, y, z = loc
        o = s.box((w, w * .55, h * .62), (x, y, z + h * .31), carton, part, bevel=.012)
        for v in o.data.vertices:
            if v.co.z > 0: v.co.x *= 1.28; v.co.y *= 1.25
        for k in (-1, 0, 1):
            t = s.box((w * .13, .006, h * .6), (x + k * w * .3, y - w * .322, z + h * .315), "enamel", part, bevel=0)
            for v in t.data.vertices:
                if v.co.z > 0: v.co.x += k * w * .084; v.co.y -= w * .034
                else: v.co.y += w * .036
        for i in range(n):
            fx = x + (i / (n - 1) - .5) * w * 1.1; fy = y + rnd.uniform(-.2, .2) * w
            hh = h * rnd.uniform(.5, .85)
            s.box((w * .105, w * .105, hh), (fx, fy, z + h * .5 + hh * .35), rnd.choice(["fry", "fry", "dfry"]), part,
                  (rnd.uniform(-.16, .16), (fx - x) / w * .55 + rnd.uniform(-.1, .1), 0), bevel=.006)
    def person(s, loc, shirt="red", skin="skin1", hair="dbrown", part="base", scale=1., hat=None, apron=None, legs="dblue", arms=True, glasses=False, bun=False):
        x, y, z = loc; k = scale
        P = lambda a, b, c: (x + a * k, y + b * k, z + c * k)
        for sx in (-.1, .1):
            s.limb(P(sx, 0, .06), P(sx, 0, .3), .07 * k, legs, part); s.ball(.085 * k, P(sx, -.04, .05), "black", part, (1, 1.45, .7), v=12)
        s.cyl(.22 * k, .42 * k, P(0, 0, .5), shirt, part, r2=.15 * k, bevel=.05 * k)
        if apron: s.box((.25 * k, .05 * k, .36 * k), P(0, -.19, .47), apron, part, (.16, 0, 0), .02)
        s.ball(.235 * k, P(0, 0, .92), skin, part, (1, .95, .98))
        s.ball(.244 * k, P(0, .055, .985), hair, part, (1, .93, .9))
        for sx in (-.082, .082):
            s.ball(.026 * k, P(sx, -.222, .9), "black", part, (1, .5, 1.3), v=12); s.ball(.008 * k, P(sx + .008, -.236, .915), "white", part, v=8)
            s.ball(.036 * k, P(sx * 1.75, -.178, .845), "pink", part, (1, .35, .62), v=10)
            if glasses: s.ring(.06 * k, .009 * k, P(sx, -.238, .9), "mustard", part, (PI / 2, 0, 0), v=20)
        if glasses: s.rod(P(-.025, -.245, .905), P(.025, -.245, .905), .008 * k, "mustard", part)
        s.ball(.027 * k, P(0, -.24, .855), skin, part, (1, .8, .85), v=10)
        s.ring(.034 * k, .007 * k, P(0, -.214, .822), "dbrown", part, (PI / 2, 0, 0), v=14, scale=(1, .55, 1))
        if bun: s.ball(.11 * k, P(0, .06, 1.22), hair, part, v=12)
        if hat == "cap":
            s.ball(.25 * k, P(0, .02, 1.0), "red", part, (1, 1, .8)); s.box((.24 * k, .2 * k, .03 * k), P(0, -.27, 1.02), "dred", part, (.12, 0, 0))
        if hat == "paper":
            s.box((.3 * k, .2 * k, .13 * k), P(0, 0, 1.18), "white", part, bevel=.02); s.box((.31 * k, .21 * k, .035 * k), P(0, 0, 1.15), "red", part, bevel=.005)
        if hat == "chef":
            s.cyl(.17 * k, .13 * k, P(0, 0, 1.18), "white", part); s.ball(.23 * k, P(0, 0, 1.3), "white", part, (1, 1, .62))
        if arms:
            for sx in (-1, 1):
                s.limb(P(.17 * sx, 0, .62), P(.24 * sx, -.17, .46), .055 * k, shirt, part); s.ball(.065 * k, P(.23 * sx, -.21, .46), skin, part, v=12)
    def wheel(s, r, loc, part="base", w=.1):
        s.cyl(r, w, loc, "black", part, (0, PI / 2, 0), bevel=.02); s.cyl(r * .5, w * 1.1, loc, "lgrey", part, (0, PI / 2, 0))
    def _paint(s, o):
        """Bake every plain colour into vertex colours on one shared material: one draw call instead of one per colour."""
        me = o.data; mats = [m.name for m in me.materials]; plain = [not n.split(".")[0].endswith(("_metal", "_glow", "_glass")) for n in mats]
        if "paint" not in bpy.data.materials:
            pm = bpy.data.materials.new("paint"); pm.use_nodes = True
            b = next(n for n in pm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (1, 1, 1, 1); b.inputs["Roughness"].default_value = .62
        keep = [m for m, p in zip(me.materials, plain) if not p]; slot = {}; k = 1
        for i, p in enumerate(plain):
            slot[i] = 0 if p else k; k += 0 if p else 1
        idx = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", idx)
        tot = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", tot)
        pal = np.array([[*srgb(PAL[n.split(".")[0]]), 1] if p else [1, 1, 1, 1] for n, p in zip(mats, plain)], np.float32)
        ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); ca.data.foreach_set("color", np.repeat(pal[idx], tot, axis=0).ravel()); me.color_attributes.active_color = ca
        me.materials.clear(); [me.materials.append(m) for m in [bpy.data.materials["paint"], *keep]]
        me.polygons.foreach_set("material_index", np.array([slot[i] for i in idx], np.int32)); me.update()
    def _refine(s, o, step):
        """split long edges so baked shading has vertices to live on"""
        bm = bmesh.new(); bm.from_mesh(o.data)
        for _ in range(6):
            long_ = [e for e in bm.edges if e.calc_length() > step]
            if not long_ or len(bm.verts) > 60000: break
            bmesh.ops.subdivide_edges(bm, edges=long_, cuts=1, use_grid_fill=True)
            big = [f for f in bm.faces if len(f.verts) > 4]
            if big: bmesh.ops.triangulate(bm, faces=big)
        bm.to_mesh(o.data); bm.free(); o.data.update()
    def _occlusion(s, objs, reach, rays, floor, lift):
        """per-vertex ambient occlusion against the whole model, stored in uv.y"""
        V, F, base = [], [], 0
        for o in objs:
            me = o.data; me.calc_loop_triangles(); n = len(me.vertices)
            co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); V.append(co.reshape(-1, 3) + np.array(o.matrix_world.translation, np.float32))
            t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); F.append(t.reshape(-1, 3) + base); base += n
        if floor: V.append(np.array([[-9, -9, -.004], [9, -9, -.004], [9, 9, -.004], [-9, 9, -.004]], np.float32)); F.append(np.array([[0, 1, 2], [0, 2, 3]], np.int32) + base)
        tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist(), all_triangles=True)
        i = np.arange(rays) + .5; r = np.sqrt(i / rays); th = i * 2.399963; dirs = np.stack([r * np.cos(th), r * np.sin(th), np.sqrt(1 - i / rays)], 1)
        cast = tree.ray_cast
        for o, vs in zip(objs, V):
            me = o.data; n = len(me.vertices); nr = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", nr); nr = nr.reshape(-1, 3)
            up = np.where(np.abs(nr[:, 2:3]) < .9, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]])); tx = np.cross(up, nr); tx /= np.linalg.norm(tx, axis=1, keepdims=True) + 1e-9; ty = np.cross(nr, tx)
            ao = np.empty(n, np.float32)
            for k in range(n):
                p = Vector(vs[k] + nr[k] * lift); D = dirs[:, :1] * tx[k] + dirs[:, 1:2] * ty[k] + dirs[:, 2:] * nr[k]; h = 0.
                for d in D.tolist():
                    q = cast(p, d, reach)[3]
                    if q is not None: h += 1. - q / reach * .75
                ao[k] = 1. - h / rays
            li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
            uv = me.uv_layers[0]; a = np.empty(len(me.loops) * 2, np.float32); uv.data.foreach_get("uv", a); a = a.reshape(-1, 2); a[:, 0] = np.round(a[:, 0]); a[:, 1] = np.clip(ao, 0, 1)[li]; uv.data.foreach_set("uv", a.ravel())
    def export(s, step=.3, reach=.55, rays=20, floor=True, lift=.006):
        t0 = time.time(); roots = []
        for part, objs in s.parts.items():
            o = s._join(objs)
            bpy.context.scene.cursor.location = s.pivots.get(part, Vector((0, 0, 0)))
            bpy.ops.object.origin_set(type="ORIGIN_CURSOR"); s._paint(o); o.name = part; o.data.name = s.name + "_" + part
            roots.append(o)
        if step:
            for o in roots: s._refine(o, step)
        bpy.context.view_layer.update(); s._occlusion(roots, reach, rays, floor, lift)
        bpy.ops.object.select_all(action="DESELECT")
        for o in roots: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, s.name + ".glb"), export_format="GLB", use_selection=True,
                                  export_apply=True, export_yup=True, export_animations=False, export_texcoords=True, export_vertex_color="ACTIVE")
        print("MODEL", s.name, sum(len(o.data.polygons) for o in roots), "faces", len(roots), "parts", "%.1fs" % (time.time() - t0))
