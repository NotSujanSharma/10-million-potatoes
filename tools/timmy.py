"""Cousin Timmy, in person: a boy of twelve on a stool by the flower pots, peeling potatoes. This builds him and moves him; tools/timmy_set.py
builds his corner, tools/timmy_render.py photographs both, tools/timmy.sh is the whole recipe. What he does is in tools/timmy_act.py.
Needs the free MakeHuman generator for Blender (MPFB 2.0.18, extensions.blender.org) switched on in BLENDER_USER_RESOURCES, and its asset pack
(makehuman_system_assets_cc0.zip, public domain) unpacked in ASSETS.
blender -b -P tools/timmy.py -- stage=body|move|dress out=/tmp/timmy"""
import bpy, bmesh, sys, os, math, time, importlib, numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import timmy_act as act
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); OUT = A["out"]; os.makedirs(OUT, exist_ok=True); AS = os.environ.get("ASSETS", os.path.expanduser("~/.cache/timmy-assets/assets")) + "/"
S = bpy.context.scene
def load(f):
    global S; bpy.ops.wm.open_mainfile(filepath=OUT + "/" + f); S = bpy.context.scene

# ================================================================== the boy
def body():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    P = "bl_ext.user_default.mpfb.services."; HS = importlib.import_module(P + "humanservice").HumanService; TS = importlib.import_module(P + "targetservice").TargetService; T = os.path.dirname(importlib.import_module(P + "humanservice").__file__) + "/../data/targets/"
    b = HS.create_human(scale=.1, macro_detail_dict={"gender": 1., "age": .235, "muscle": .42, "weight": .40, "proportions": .55, "height": .5, "cupsize": .5, "firmness": .5, "race": {"asian": .0, "caucasian": 1., "african": .0}})
    look = {"head/head-round": .25, "cheek/l-cheek-volume-incr": .35, "cheek/r-cheek-volume-incr": .35, "nose/nose-point-up": .45, "nose/nose-scale-horiz-incr": .15, "ears/l-ear-rot-forward": .35, "ears/r-ear-rot-forward": .35, "mouth/mouth-scale-horiz-incr": .25, "chin/chin-width-decr": .2, "eyes/l-eye-scale-incr": .15, "eyes/r-eye-scale-incr": .15}
    for k, v in look.items():
        f = T + k + ".target.gz"
        if os.path.exists(f): TS.load_target(b, f, weight=v, name=k.split("/")[1])
        else: print("no such shape", k)
    TS.load_target(b, T + "expression/units/caucasian/mouth-corner-puller.target.gz", weight=0., name="smile"); TS.load_target(b, T + "expression/units/caucasian/eye-left-slit.target.gz", weight=0., name="squintL"); TS.load_target(b, T + "expression/units/caucasian/eye-right-slit.target.gz", weight=0., name="squintR")
    rig = HS.add_builtin_rig(b, "default"); rig.name = "rig"; b.name = "body"
    for kind, name, f in (("Eyes", "eyes", "eyes/high-poly/high-poly.mhclo"), ("Eyebrows", "brows", "eyebrows/eyebrow010/eyebrow010.mhclo"), ("Eyelashes", "lashes", "eyelashes/eyelashes01/eyelashes01.mhclo"), ("Teeth", "teeth", "teeth/teeth_base/teeth_base.mhclo"), ("Clothes", "shoes", "clothes/shoes06/shoes06.mhclo")):
        o = HS.add_mhclo_asset(AS + f, b, asset_type=kind, subdiv_levels=0); o.name = name
    print("shapes", [k.name for k in b.data.shape_keys.key_blocks if not k.name.startswith("$")]); print("masks", [(m.name, m.type) for m in b.modifiers])
    bpy.ops.wm.save_as_mainfile(filepath=OUT + "/body.blend")

# ================================================================== moving him
def frame_of(t, d): t = act.unit(t); d = np.asarray(d, float); d = act.unit(d - t * (d @ t)); return np.stack([t, d, np.cross(t, d)], 1)      # columns
class Puppet:
    """Puts the skeleton where timmy_act says. Arms and legs are solved here (elbow and knee from the two lengths and a side to bend to)."""
    def __init__(s, rig, shape):
        s.rig, s.shape = rig, shape; s.B = rig.data.bones; s.P = rig.pose.bones; s.G = {}
        for b in s.P: b.rotation_mode = "QUATERNION"
        h = lambda n: np.array(s.B[n].head_local); s.h = h; s.lens = {}
        for q in "LR":
            s.lens["arm" + q] = (np.linalg.norm(h("lowerarm01." + q) - h("upperarm01." + q)), np.linalg.norm(h("wrist." + q) - h("lowerarm01." + q))); s.lens["leg" + q] = (np.linalg.norm(h("lowerleg01." + q) - h("upperleg01." + q)), np.linalg.norm(h("foot." + q) - h("lowerleg01." + q)))
            d = h("finger3-1." + q) - h("wrist." + q); across = h("finger2-1." + q) - h("finger5-1." + q); s.G[q] = frame_of(d, across)      # fingers, thumb side, and what is square to both
    def rot(s, name, axis, a):       # turn a bone about an axis of the resting body
        m = np.array(s.B[name].matrix_local.to_3x3()); ax = m.T @ act.unit(axis); return Quaternion(Vector(ax), a)
    def turn(s, name, *ts):
        q = Quaternion()
        for ax, a in ts: q = s.rot(name, ax, a) @ q
        s.P[name].rotation_quaternion = q
    def world(s, name): return np.array(s.P[name].matrix)
    def aim(s, names, target, ref):   # point a run of bones at a place, turned least from where their parent carries them
        for n in names:
            bpy.context.view_layer.update(); m = s.P[n].matrix.copy(); head = m.translation; d = (Vector(target) - head).normalized(); y = m.to_3x3().col[1].normalized(); r = y.rotation_difference(d).to_matrix() @ m.to_3x3(); s.P[n].matrix = Matrix.LocRotScale(head, r, None)
    def limb(s, kind, q, goal, pole):
        a, b = (("upperarm01.", "upperarm02."), ("lowerarm01.", "lowerarm02.")) if kind == "arm" else (("upperleg01.", "upperleg02."), ("lowerleg01.", "lowerleg02.")); L1, L2 = s.lens[kind + q]; bpy.context.view_layer.update()
        o = np.array(s.P[a[0] + q].head); g = np.asarray(goal, float); v = g - o; D = min(np.linalg.norm(v), (L1 + L2) * .999); v = act.unit(v); x = (L1 * L1 - L2 * L2 + D * D) / (2 * D); h = math.sqrt(max(L1 * L1 - x * x, 0.)); p = np.asarray(pole, float); p = act.unit(p - v * (p @ v)); mid = o + v * x + p * h
        s.aim([n + q for n in a], mid, None); s.aim([n + q for n in b], o + v * D, None); return mid
    def orient(s, name, R, share=None):     # give a bone the attitude R @ its resting one
        bpy.context.view_layer.update(); m = Matrix(np.asarray(R, float).tolist()) @ s.B[name].matrix_local.to_3x3(); s.P[name].matrix = Matrix.LocRotScale(s.P[name].matrix.translation, m, None)
    def set(s, d, sit=1.):
        """sit goes from 0, as he was made, to 1, on the stool."""
        P = s.P; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
        for b in P: b.rotation_quaternion = Quaternion(); b.location = Vector(); b.scale = (1, 1, 1)       # setting a matrix sets a scale too, and that would pile up
        lean, side, br = d["lean"] * sit, d["side"] * sit, d["breath"] * sit
        r0 = s.B["root"].matrix_local.copy(); hip = (s.h("upperleg01.L") + s.h("upperleg01.R")) / 2; to = act.lerp(hip, [0, .02, act.SEAT + .095], sit); R = Matrix.Rotation((.10 + lean * .5) * sit, 3, "X"); m = R.to_4x4(); m.translation = Vector(to) - R @ Vector(hip); P["root"].matrix = m @ r0; bpy.context.view_layer.update()
        for n, k in (("spine05", .10), ("spine04", .10), ("spine03", .09), ("spine02", .08), ("spine01", .05)): s.turn(n, (X, (k + lean * .22) * sit + (.006 * br if n in ("spine02", "spine01") else 0.)), (Y, side * .16), (Z, side * .30))
        for q, e in (("L", 1), ("R", -1)): s.turn("clavicle." + q, (Y, -.012 * br * e), (Z, -.10 * e * sit)); s.turn("shoulder01." + q, (Z, -.05 * e * sit))
        # the head looks where he looks; the eyes do the rest
        bpy.context.view_layer.update(); hd = P["head"].matrix.translation; v = np.asarray(d["gaze"], float) - np.array(hd) - [0, 0, .05]; yaw = math.atan2(v[0], -v[1]); pit = math.atan2(-v[2], math.hypot(v[0], v[1])); h = d["head"]
        want = Matrix.Rotation((yaw * .72 + h[2]) * sit, 3, "Z") @ Matrix.Rotation((pit * .56 - h[0] - .02) * sit, 3, "X") @ Matrix.Rotation(h[1] * sit, 3, "Y"); now = P["head"].matrix.to_3x3() @ s.B["head"].matrix_local.to_3x3().inverted(); dq = (want @ now.inverted()).to_quaternion()
        for n, k in (("neck01", .25), ("neck02", .33), ("neck03", .5)): bpy.context.view_layer.update(); w = P[n].matrix.copy(); P[n].matrix = Matrix.LocRotScale(w.translation, Quaternion().slerp((want @ (P["head"].matrix.to_3x3() @ s.B["head"].matrix_local.to_3x3().inverted()).inverted()).to_quaternion(), k).to_matrix() @ w.to_3x3(), None)
        s.orient("head", np.array(want))
        for q in "LR":
            bpy.context.view_layer.update(); m = P["eye." + q].matrix; c = np.array(m.translation); v = act.unit(np.asarray(d["gaze"], float) - c) if sit > .5 else np.array(want) @ np.array([0, -1, 0]); f0 = m.to_3x3() @ s.B["eye." + q].matrix_local.to_3x3().inverted() @ Vector((0, -1, 0)); r = f0.rotation_difference(Vector(v)); r = Quaternion(r.axis, min(r.angle, .55)); P["eye." + q].matrix = Matrix.LocRotScale(m.translation, r.to_matrix() @ m.to_3x3(), None)
            down = max(0., -float((np.array(P["head"].matrix.to_3x3() @ s.B["head"].matrix_local.to_3x3().inverted()).T @ v)[2])); lid = min(1., d["blink"] + (1 - d["blink"]) * .75 * down); s.turn("orbicularis03." + q, (X, .62 * lid)); s.turn("orbicularis04." + q, (X, -.10 * lid - .08 * d["smile"]))
        # legs: knees apart, shoes flat, now and then a tapping toe
        for q, e in (("L", 1), ("R", -1)):
            rest = s.h("foot." + q); ank = act.lerp(rest + [0, 0, .012], [e * (.185 if e > 0 else .20), -.335 if e > 0 else -.29, .070], sit); out = e * (.26 if e > 0 else .34) * sit; s.limb("leg", q, ank, act.lerp([e * .1, -1, .0], [e * .32, -.75, .7], sit))
            s.orient("foot." + q, np.array(Matrix.Rotation(out, 3, "Z") @ Matrix.Rotation(-.20 * d["tap"] * (e > 0) * sit, 3, "X")))
        # arms and hands
        for q, e in (("L", 1), ("R", -1)):
            G = s.G[q]
            if q == "L": 
                r_ = d["reach"]; fin = act.unit(act.lerp([-.62, -.76, .02], [-.74, -.55, -.26] if r_ < 0 else [.42, -.74, -.42], abs(r_))); up_ = np.array([-.30, .10, .95]); up_ = act.unit(up_ - fin * (up_ @ fin)); side_ = np.cross(up_, fin); side_ = side_ if side_ @ np.array([-1, .3, 0]) > 0 else -side_; pal = up_ * math.cos(math.pi * d["palm"]) + side_ * math.sin(math.pi * d["palm"]); c = np.asarray(d["left"], float); wr = c - pal * .042 - fin * .074; thumb = np.cross(pal, fin); pole = act.lerp([.75, .50, -.40], [.42, .72, -.62], d["palm"])
            else: tip = act.unit(act.LONG * 1. + np.array([.22, 0, -.02])); c = np.asarray(d["blade"], float); fin = act.unit([.50, -.70, -.38]); pal = act.unit(np.array([.42, .05, -.9])); pal = act.unit(pal - fin * (pal @ fin)); wr = c - fin * .124 - pal * .016 + np.array([0, 0, .020]); thumb = np.cross(fin, pal); pole = [-.80, .42, -.36]
            goal = act.lerp(s.h("wrist." + q), wr, sit); el = s.limb("arm", q, goal, act.lerp([e * .3, 1, -.2], pole, sit)); want = frame_of(fin, thumb) @ G.T; qr = Quaternion(); w = Matrix(want.tolist()).to_quaternion()
            if sit < 1: bpy.context.view_layer.update(); cur = (P["wrist." + q].matrix.to_3x3() @ s.B["wrist." + q].matrix_local.to_3x3().inverted()).to_quaternion(); w = cur.slerp(w, sit)
            # the forearm takes its share of the twist
            bpy.context.view_layer.update(); lo = P["lowerarm02." + q].matrix.copy(); cur = (lo.to_3x3() @ s.B["lowerarm02." + q].matrix_local.to_3x3().inverted()).to_quaternion(); dq = w @ cur.inverted(); ax = lo.to_3x3().col[1].normalized(); tw = 2 * math.atan2(Vector((dq.x, dq.y, dq.z)).dot(ax), dq.w); tw = (tw + math.pi) % (2 * math.pi) - math.pi
            lo01 = P["lowerarm01." + q].matrix.copy(); P["lowerarm01." + q].matrix = Matrix.LocRotScale(lo01.translation, Quaternion(ax, tw * .22).to_matrix() @ lo01.to_3x3(), None); bpy.context.view_layer.update(); lo = P["lowerarm02." + q].matrix.copy(); P["lowerarm02." + q].matrix = Matrix.LocRotScale(lo.translation, Quaternion(ax, tw * .42).to_matrix() @ lo.to_3x3(), None)
            s.orient("wrist." + q, np.array(w.to_matrix())); d_, t_ = G[:, 0], G[:, 1]; n_ = np.cross(d_, t_) * (1 if q == "R" else -1); curl = np.cross(d_, n_)       # turning about this closes the hand
            g = d["grip"] if q == "L" else d["tool"]; bend = ((.80, .92, .60), (.86, .98, .64), (.92, 1.02, .66), (.98, 1.06, .70)) if q == "L" else ((.80, 1.05, .55), (1.15, 1.30, .75), (1.30, 1.40, .8), (1.35, 1.40, .8))
            for i, bs in enumerate(bend):
                for j, a in enumerate(bs): s.turn("finger%d-%d.%s" % (i + 2, j + 1, q), (curl, -a * g * sit), (n_, (1.5 - i) * .07 * (1 - g) * sit * e))
            for j, a in enumerate((.35, .30, .35) if q == "L" else (.55, .35, .45)): s.turn("finger1-%d.%s" % (j + 1, q), (curl * .55 + d_ * (.75 if j == 0 else .2) * (e), a * g * sit))
        k = s.shape.key_blocks; k["smile"].value = d["smile"] * .95 * sit; k["squintL"].value = k["squintR"].value = (.25 + .35 * d["smile"]) * sit * (1 - d["blink"]) * .6
        bpy.context.view_layer.update()

def evaluated(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); m = np.array(o.matrix_world); e.to_mesh_clear(); return v @ m[:3, :3].T + m[:3, 3]

# ================================================================== his clothes
def cloth_from(b, name, keep, cuts, off, levels=1, suit="helper-tights", both=False):
    """Cuts a garment out of the body suit that comes with the figure: `cuts` are planes that give clean edges, keep(centres) says which faces stay,
    off(points) how far it hangs off the skin. Weights come along, so that pinned parts follow the bones."""
    o = b.copy(); o.data = b.data.copy(); o.name = name; S.collection.objects.link(o); o.modifiers.clear(); o.parent = None
    kb = o.data.shape_keys.key_blocks; v = np.empty(len(o.data.vertices) * 3, np.float32); base = np.empty_like(v); kb[0].data.foreach_get("co", base); v[:] = base; t = np.empty_like(v)
    for k in kb[1:]:
        if k.value: k.data.foreach_get("co", t); v += (t - base) * k.value
    o.shape_key_clear(); o.data.vertices.foreach_set("co", v); gi = o.vertex_groups[suit].index; bm = bmesh.new(); bm.from_mesh(o.data); dl = bm.verts.layers.deform.verify()
    bmesh.ops.delete(bm, geom=[q for q in bm.verts if gi not in q[dl]], context="VERTS"); bm.to_mesh(o.data); bm.free(); o.data.materials.clear()
    if levels: m = o.modifiers.new("fine", "SUBSURF"); m.levels = m.render_levels = levels
    bpy.context.view_layer.objects.active = o; [q.select_set(False) for q in S.objects]; o.select_set(True); levels and bpy.ops.object.modifier_apply(modifier="fine")
    bm = bmesh.new(); bm.from_mesh(o.data)
    for _ in range(5): bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for q, d in zip(bm.verts, off(np.array([q.co for q in bm.verts]))): q.co += q.normal * float(d)
    for co, no in cuts: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no)
    if keep is None: bm.to_mesh(o.data); bm.free(); return o
    bm.normal_update(); c = np.array([f.calc_center_median() for f in bm.faces]); n = np.array([f.normal for f in bm.faces]); ok = keep(c, n); bmesh.ops.delete(bm, geom=[f for f, k in zip(bm.faces[:], ok) if not k], context="FACES")
    # crumbs along the cuts would trouble the cloth
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.003); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.002); seen = set(); best = []
    for f0 in bm.faces:
        if f0 in seen: continue
        st, isl = [f0], []; seen.add(f0)
        while st:
            f = st.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        if both: best = best + isl
        elif len(isl) > len(best): best = isl
    best = set(best); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in best], context="FACES"); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(o.data); bm.free()
    r = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", r); a = o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", r); [setattr(f, "use_smooth", True) for f in o.data.polygons]; print(name, len(o.data.vertices), "points"); return o
ARM = act.unit([.66, 0, -.75]); SH = np.array([.151, -.015, 1.106]); FLIP = np.array([-1, 1, 1])
def along(c): q = np.where(c[:, :1] < 0, c * FLIP, c); return (q - SH) @ ARM
def on_arm(c): return along(c) > .0
NECK, NECKN = np.array([0, -.088, 1.150]), act.unit([0, -.530, .848])
WAIST, BIB, BACK, STRAP = .850, 1.020, .945, (.074, .110)
def tee_off(p): return .013 + .010 * np.clip(along(p) / .12, 0, 1) * (np.abs(p[:, 0]) > .165) + .006 * np.clip((1.0 - p[:, 2]) / .2, 0, 1)
def tee_keep(c, n):
    x = np.abs(c[:, 0]); a = along(c); return ((x < .165) | ((a > 0) | (c[:, 2] > 1.0)) & (a < .150) & (c[:, 2] > .85)) & ((c - NECK) @ NECKN < 0) & (c[:, 2] > .76)
def dun_off(p): leg = np.clip((.70 - p[:, 2]) / .5, 0, 1); return .016 + .016 * leg + .006 * np.clip((p[:, 2] - WAIST) / .05, 0, 1)
def dun_keep(c, n):
    x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]; front = n[:, 1] < .10; w = np.full(len(x), STRAP[1]); trunk = (x < .165) | (z < .80) & (x < .26)
    return (z > .105) & trunk & ((z < WAIST) & (x < .30) | (z < np.where(front, BIB, BACK)) & (x < w) | (z >= WAIST) & (x > STRAP[0]) & (x < STRAP[1]))
def pin(o, w): g = o.vertex_groups.new(name="pin"); r = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", r); [g.add([i], float(k), "REPLACE") for i, k in enumerate(w(r.reshape(-1, 3))) if k > 0]
LAST = act.LEAD + act.WORK + act.LOOK                 # one more than he needs: it shows whether everything comes back to where it began
def moment(i):       # picture number -> what he does, and how far he has sat down
    if i < act.LEAD: return act.act("work", max(i - act.SIT, 0) - act.PRE), float(act.ease(i / (act.SIT * .62)))
    i -= act.LEAD; return (act.act("work", i) if i < act.WORK else act.act("look", i - act.WORK)), 1.
BONES = ("head", "wrist.L", "wrist.R", "root", "finger3-1.L", "finger2-1.R", "spine01"); BODY = ("body", "eyes", "brows", "lashes", "teeth", "shoes")
def move(puppet=Puppet, moment=moment, lead=act.LEAD, LAST=LAST, live=("smile", "squintL", "squintR")):
    """Keys the skeleton for every picture."""
    load("body.blend"); rig, b = bpy.data.objects["rig"], bpy.data.objects["body"]; p = puppet(rig, b.data.shape_keys); t0 = time.time(); [setattr(o, "hide_viewport", True) for o in S.objects if o != rig]; bones = []; prev = {}
    S.frame_start, S.frame_end = 0, LAST; S.render.fps = act.FPS
    for i in range(LAST + 1):
        p.set(*moment(i)); bones.append([np.array(p.P[n].matrix @ rig.data.bones[n].matrix_local.inverted()) for n in BONES])
        for x in p.P:
            q = x.rotation_quaternion.copy()
            if x.name in prev and prev[x.name].dot(q) < 0: x.rotation_quaternion = -q       # or it would turn the long way round
            prev[x.name] = x.rotation_quaternion.copy(); x.keyframe_insert("rotation_quaternion", frame=i)
            if x.name == "root" or x.bone.parent is None or i == 0 or x.location.length > 1e-5: x.keyframe_insert("location", frame=i)
        for n in live: b.data.shape_keys.key_blocks[n].keyframe_insert("value", frame=i)
    [setattr(o, "hide_viewport", False) for o in S.objects]; np.savez(OUT + "/bones.npz", names=np.array(BONES), heads=np.array([rig.data.bones[n].head_local for n in BONES], np.float32), bones=np.array(bones, np.float32)[lead:]); bpy.ops.wm.save_as_mainfile(filepath=OUT + "/moved.blend"); print("moved %d pictures in %.0f s" % (LAST + 1, time.time() - t0), flush=True)
def dress():
    """Cuts his clothes, plays the film once and writes down where the bones alone would carry every point; tools/timmy_cloth.py does the rest."""
    load("moved.blend"); b = bpy.data.objects["body"]
    tee = cloth_from(b, "tee", tee_keep, [(tuple(NECK), tuple(NECKN)), (tuple(SH + ARM * .150), tuple(ARM)), (tuple(SH * FLIP + ARM * FLIP * .150), tuple(ARM * FLIP))], tee_off); pin(tee, lambda r: np.clip(1 - np.abs((r - NECK) @ NECKN + .006) / .016, 0, 1) ** .5)
    dun = cloth_from(b, "dungarees", dun_keep, [((0, 0, z), (0, 0, 1)) for z in (.105, WAIST, BIB, BACK)] + [((s * x, 0, 0), (1, 0, 0)) for s in (-1, 1) for x in STRAP], dun_off); pin(dun, lambda r: np.maximum((r[:, 2] > 1.150) * 1., .02 * (np.abs(r[:, 2] - WAIST) < .025)))
    suit = cloth_from(b, "suit", None, [], lambda v: np.full(len(v), .001)); record(("suit", "tee", "dungarees"), act.LEAD, LAST)
def record(wear, lead, last, live=("smile", "squintL", "squintR")):
    rig, b = bpy.data.objects["rig"], bpy.data.objects["body"]; t0 = time.time()
    kb = b.data.shape_keys.key_blocks; r = np.empty(len(b.data.vertices) * 3, np.float32); base = r.copy(); t = r.copy(); kb[0].data.foreach_get("co", base); r[:] = base
    for k in kb[1:]:
        if k.value and k.name not in live: k.data.foreach_get("co", t); r += (t - base) * k.value
    b.data.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", r)          # where everything was on the standing figure: paint goes by that
    for n in wear: o = bpy.data.objects[n]; m = o.modifiers.new("rig", "ARMATURE"); m.object = rig
    rec = {n: [] for n in BODY + wear}
    for i in range(last + 1):
        S.frame_set(i); [rec[n].append(evaluated(bpy.data.objects[n])) for n in (BODY if i >= lead else ()) + wear]
    made = {}
    for n in BODY + wear: e = bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get()); made[n] = bpy.data.meshes.new_from_object(e)
    for n in wear:
        me = made[n]; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); r = np.empty(len(me.vertices) * 3, np.float32); bpy.data.objects[n].data.vertices.foreach_get("co", r)
        g = bpy.data.objects[n].vertex_groups.get("pin"); pw = np.zeros(len(me.vertices), np.float32)
        if g: [pw.__setitem__(v.index, q.weight) for v in bpy.data.objects[n].data.vertices for q in v.groups if q.group == g.index]
        np.savez(OUT + "/skin_%s.npz" % n, skin=np.array(rec[n], np.float32), tri=t.reshape(-1, 3), edge=e.reshape(-1, 2), rest=r.reshape(-1, 3), pin=pw)
    for o in list(S.objects): bpy.data.objects.remove(o)
    for n in BODY + wear[1:]: o = bpy.data.objects.new(n, made[n]); S.collection.objects.link(o); made[n].vertices.foreach_set("co", rec[n][0 if n in BODY else lead].ravel()); made[n].update()
    np.savez(OUT + "/skin_body.npz", **{n: np.array(rec[n], np.float32) for n in BODY}); bpy.ops.wm.save_as_mainfile(filepath=OUT + "/dressed.blend"); print("kept", {n: np.array(rec[n]).shape for n in rec}, "%.0f s" % (time.time() - t0), flush=True)
def try_pose(clip, f):
    load("body.blend"); rig, b = bpy.data.objects["rig"], bpy.data.objects["body"]; p = Puppet(rig, b.data.shape_keys); p.set(act.act(clip, f), float(A.get("sit", 1))); return p
if __name__ != "__main__": pass          # tools/grandma.py borrows the puppet and the tailor
elif A["stage"] == "body": body()
elif A["stage"] == "pose": p = try_pose(A.get("clip", "work"), int(A.get("f", 0))); bpy.ops.wm.save_as_mainfile(filepath=OUT + "/pose.blend")
elif A["stage"] == "move": move()
elif A["stage"] == "dress": dress()
