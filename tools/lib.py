"""Tiny modelling helper: every model is a set of named parts, each with a pivot.
Part-name prefixes drive animation in Godot (see src/world/prop_anim.gd):
  spinx_ spiny_ spinz_ (Godot axes), bob_, swing_ (rocks around Z), nod_ (rocks around X), pulse_ (scales)
Blender is Z-up; the glTF exporter converts, so a model facing -Y here faces the camera (+Z) in Godot."""
import bpy, math, os, random
from mathutils import Vector, Matrix, noise
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
PI = math.pi
MATS = {}

PAL = dict(
    red="D7263D", dred="9E1B2E", yellow="FFC02E", mustard="E59A12", cream="FFF1D0", white="FAF6EE", brown="7A4A25",
    dbrown="4A2B17", wood="B9793F", lwood="DDA868", tan="D9B27C", skin1="F2C29B", skin2="A9714B", skin3="7A4B33",
    potato="B88746", flesh="F6DF93", fry="FFCB4A", dfry="E8A52B", steel="B9C2CB", dsteel="6D7884", black="23212A",
    green="5FAE4B", dgreen="3A7D3D", lime="9BD45B", blue="3E8ED0", dblue="28517F", sky="9AD8F2", purple="8A5CC9",
    dpurple="4C2F80", pink="F58FB0", orange="F27B2C", grey="9A9AA3", dgrey="55555F", lgrey="D5D5DA", hair="C9C9D6",
    copper="C9703A", moon="B9B6C4", dmoon="8F8B9E", gold="FFC93C", teal="2FB5A5", oil="E8A21C", asphalt="4B4A55",
    concrete="A7A29B", brick="B5523B", rock="5B4540", drock="3C2D2C",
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
        L = s.parts.setdefault(part, [])
        if len(L) >= 24: L[:] = [s._join(L)]   # bpy.ops cost grows with object count, so keep scenes small
        L.append(o)
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        return o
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
        o = bpy.context.object; o.data.body = txt; o.data.size = size; o.data.extrude = depth; o.data.bevel_depth = size * .025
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
        s.cyl(w * .22, .01, (x, y - w * .325, z + h * .34), "yellow", part, (PI / 2 + .1, 0, 0), v=16)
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
        s.ball(.245 * k, P(0, .035, .97), hair, part, (1, .95, .92))
        for sx in (-.085, .085):
            s.ball(.032 * k, P(sx, -.215, .92), "black", part, (1, .6, 1.25), v=10)
            s.ball(.03 * k, P(sx * 1.6, -.19, .85), "pink", part, (1, .4, .7), v=10)
            if glasses: s.ring(.062 * k, .011 * k, P(sx, -.235, .92), "mustard", part, (PI / 2, 0, 0), v=16)
        s.ball(.03 * k, P(0, -.235, .87), skin, part, v=10)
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
        import numpy as np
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
    def export(s):
        roots = []
        for part, objs in s.parts.items():
            o = s._join(objs)
            bpy.context.scene.cursor.location = s.pivots.get(part, Vector((0, 0, 0)))
            bpy.ops.object.origin_set(type="ORIGIN_CURSOR"); s._paint(o); o.name = part; o.data.name = s.name + "_" + part
            roots.append(o)
        bpy.ops.object.select_all(action="DESELECT")
        for o in roots: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, s.name + ".glb"), export_format="GLB", use_selection=True,
                                  export_apply=True, export_yup=True, export_animations=False, export_texcoords=False, export_vertex_color="ACTIVE")
        print("MODEL", s.name, sum(len(o.data.polygons) for o in roots), "faces", len(roots), "parts")
