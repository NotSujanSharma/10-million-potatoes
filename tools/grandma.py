"""Grandma Spudsworth, in person: a woman past eighty in her rocking chair where the garden path meets the patio, peeling potatoes with a knife.
This builds her and moves her with the tools made for Cousin Timmy (tools/timmy.py: what it needs is written there); tools/grandma_set.py builds her
corner, tools/grandma_render.py photographs both, tools/grandma.sh is the whole recipe. What she does is in tools/grandma_act.py.
blender -b -P tools/grandma.py -- stage=body|move|dress out=/tmp/grandma"""
import bpy, bmesh, sys, os, math, time, importlib, numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import timmy as ty
A, OUT, AS = ty.A, ty.OUT, ty.AS

# ================================================================== the woman
FACE = {"head/head-age-incr": .55, "head/head-round": .30, "head/head-fat-incr": .30, "cheek/l-cheek-volume-incr": .20, "cheek/r-cheek-volume-incr": .20, "cheek/l-cheek-trans-down": .35, "cheek/r-cheek-trans-down": .35, "cheek/l-cheek-bones-incr": .25, "cheek/r-cheek-bones-incr": .25,
    "chin/chin-jaw-drop-incr": .55, "chin/chin-width-incr": .15, "chin/chin-height-decr": .25, "neck/neck-double-incr": .55, "eyes/l-eye-bag-incr": .55, "eyes/r-eye-bag-incr": .55, "eyes/l-eye-eyefold-down": .45, "eyes/r-eye-eyefold-down": .45, "eyes/l-eye-corner2-down": .30, "eyes/r-eye-corner2-down": .30, "eyes/l-eye-scale-decr": .10, "eyes/r-eye-scale-decr": .10,
    "nose/nose-volume-incr": .25, "nose/nose-point-down": .20, "nose/nose-scale-horiz-incr": .15, "nose/nose-hump-incr": .15, "mouth/mouth-laugh-lines-in": .55, "mouth/mouth-upperlip-volume-decr": .45, "mouth/mouth-lowerlip-volume-decr": .35, "mouth/mouth-upperlip-height-incr": .15, "ears/l-ear-lobe-incr": .55, "ears/r-ear-lobe-incr": .55, "ears/l-ear-scale-incr": .15, "ears/r-ear-scale-incr": .15,
    "torso/torso-scale-depth-incr": .10, "stomach/stomach-tone-decr": .35, "hands/l-hand-fingers-diameter-incr": .20, "hands/r-hand-fingers-diameter-incr": .20}
LIVE = (("smile", "mouth-corner-puller"), ("squintL", "eye-left-slit"), ("squintR", "eye-right-slit"), ("browL", "eyebrows-left-up"), ("browR", "eyebrows-right-up"), ("purse", "mouth-compression"), ("talk", "mouth-open"))
def body():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    P = "bl_ext.user_default.mpfb.services."; HS = importlib.import_module(P + "humanservice").HumanService; TS = importlib.import_module(P + "targetservice").TargetService; T = os.path.dirname(importlib.import_module(P + "humanservice").__file__) + "/../data/targets/"
    b = HS.create_human(scale=.1, macro_detail_dict={"gender": 0., "age": .93, "muscle": .40, "weight": .66, "proportions": .45, "height": .40, "cupsize": .62, "firmness": .15, "race": {"asian": .0, "caucasian": 1., "african": .0}})
    for k, v in FACE.items():
        f = T + k + ".target.gz"
        if os.path.exists(f): TS.load_target(b, f, weight=v, name=k.split("/")[1])
        else: print("no such shape", k)
    for n, f in LIVE: TS.load_target(b, T + "expression/units/caucasian/" + f + ".target.gz", weight=0., name=n)
    rig = HS.add_builtin_rig(b, "default"); rig.name = "rig"; b.name = "body"
    for kind, name, f in (("Eyes", "eyes", "eyes/high-poly/high-poly.mhclo"), ("Eyebrows", "brows", "eyebrows/eyebrow010/eyebrow010.mhclo"), ("Eyelashes", "lashes", "eyelashes/eyelashes01/eyelashes01.mhclo"), ("Teeth", "teeth", "teeth/teeth_base/teeth_base.mhclo"), ("Clothes", "shoes", "clothes/shoes04/shoes04.mhclo")):
        o = HS.add_mhclo_asset(AS + f, b, asset_type=kind, subdiv_levels=0); o.name = name
    B = rig.data.bones; print("joints", {n: tuple(round(q, 3) for q in B[n].head_local) for n in ("root", "spine05", "spine01", "neck01", "head", "eye.L", "clavicle.L", "upperarm01.L", "lowerarm01.L", "wrist.L", "finger3-1.L", "finger3-3.L", "upperleg01.L", "lowerleg01.L", "foot.L", "toe1-1.L")})
    v = ty.evaluated(b); print("tall %.3f" % (v[:, 2].max() - v[:, 2].min()), "groups", [g.name for g in b.vertex_groups if g.name.startswith(("helper", "joint")) and "joint" not in g.name][:30])
    for h in ("helper-tights", "helper-skirt", "body"):
        g = b.vertex_groups.get(h)
        if g: q = v[[i.index for i in b.data.vertices if any(w.group == g.index for w in i.groups)]] if len(v) == len(b.data.vertices) else None; print(h, "none" if q is None else (len(q), q.min(0).round(3), q.max(0).round(3)))
    bpy.ops.wm.save_as_mainfile(filepath=OUT + "/body.blend")
# ================================================================== moving her
import grandma_act as act
FLIP = np.array([-1., 1, 1])
class Puppet(ty.Puppet):
    def hand(s, q, wr, fin, thumb, pole, sit, share=(.22, .42)):       # one arm: the wrist there, the fingers that way, the thumb on that side
        P, e = s.P, 1 if q == "L" else -1; G = s.G[q]; s.limb("arm", q, act.lerp(s.h("wrist." + q), wr, sit), act.lerp([e * .3, 1, -.2], pole, sit)); w = Matrix((ty.frame_of(fin, thumb) @ G.T).tolist()).to_quaternion(); now = lambda n: (P[n].matrix.to_3x3() @ s.B[n].matrix_local.to_3x3().inverted()).to_quaternion()
        bpy.context.view_layer.update()
        if sit < 1: w = now("wrist." + q).slerp(w, sit)
        lo = P["lowerarm02." + q].matrix.copy(); dq = w @ now("lowerarm02." + q).inverted(); ax = lo.to_3x3().col[1].normalized(); tw = 2 * math.atan2(Vector((dq.x, dq.y, dq.z)).dot(ax), dq.w); tw = (tw + math.pi) % (2 * math.pi) - math.pi
        for n, k in (("lowerarm01.", share[0]), ("lowerarm02.", share[1])): m = P[n + q].matrix.copy(); P[n + q].matrix = Matrix.LocRotScale(m.translation, Quaternion(ax, tw * k).to_matrix() @ m.to_3x3(), None); bpy.context.view_layer.update()      # the forearm takes its share of the twist
        s.orient("wrist." + q, np.array(w.to_matrix()))
    def fingers(s, q, bend, thumb, g, sit, spread=.07):
        G = s.G[q]; e = 1 if q == "L" else -1; d_, t_ = G[:, 0], G[:, 1]; n_ = np.cross(d_, t_) * (1 if q == "R" else -1); curl = np.cross(d_, n_)       # turning about this closes the hand
        for i, bs in enumerate(bend):
            for j, a in enumerate(bs): s.turn("finger%d-%d.%s" % (i + 2, j + 1, q), (curl, -a * g * sit), (n_, (1.5 - i) * spread * (1 - g) * sit * e))
        for j, a in enumerate(thumb): s.turn("finger1-%d.%s" % (j + 1, q), (curl * .55 + d_ * (.75 if j == 0 else .2) * e, a * g * sit))
    def set(s, d, sit=1.):
        """sit goes from 0, as she was made, to 1, in her chair. Everything in the space of the chair, which rocks: only her feet stay on the ground."""
        P = s.P; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
        for b in P: b.rotation_quaternion = Quaternion(); b.location = Vector(); b.scale = (1, 1, 1)
        lean, side, br = d["lean"] * sit, d["side"] * sit, d["breath"] * sit; up = lambda: bpy.context.view_layer.update()
        r0 = s.B["root"].matrix_local.copy(); hip = (s.h("upperleg01.L") + s.h("upperleg01.R")) / 2; to = act.lerp(hip, [0, .045, act.SEAT + .110], sit); R = Matrix.Rotation((-.13 + lean * .4) * sit, 3, "X"); m = R.to_4x4(); m.translation = Vector(to) - R @ Vector(hip); P["root"].matrix = m @ r0; up()
        for n, k in (("spine05", .06), ("spine04", .08), ("spine03", .10), ("spine02", .11), ("spine01", .09)): s.turn(n, (X, (k + lean * .24) * sit + (.007 * br if n in ("spine02", "spine01") else 0.)), (Y, side * .18), (Z, side * .26))
        for q, e in (("L", 1), ("R", -1)): s.turn("clavicle." + q, (Y, (.05 - .012 * br) * e * sit), (Z, -.13 * e * sit)); s.turn("shoulder01." + q, (Z, -.05 * e * sit))
        # the head looks where she looks; the eyes do the rest, and over the rim of her glasses at that
        up(); hd = P["head"].matrix.translation; v = np.asarray(d["gaze"], float) - np.array(hd) - [0, 0, .05]; yaw = math.atan2(v[0], -v[1]); pit = math.atan2(-v[2], math.hypot(v[0], v[1])); h = d["head"]; bare = lambda n: P[n].matrix.to_3x3() @ s.B[n].matrix_local.to_3x3().inverted()
        want = Matrix.Rotation((yaw * .74 + h[2]) * sit, 3, "Z") @ Matrix.Rotation((max(pit, 0) * .52 + min(pit, 0) * .45 - h[0] + .02) * sit, 3, "X") @ Matrix.Rotation(h[1] * sit, 3, "Y")
        for n, k in (("neck01", .25), ("neck02", .33), ("neck03", .5)): up(); w = P[n].matrix.copy(); P[n].matrix = Matrix.LocRotScale(w.translation, Quaternion().slerp((want @ bare("head").inverted()).to_quaternion(), k).to_matrix() @ w.to_3x3(), None)
        s.orient("head", np.array(want))
        for q in "LR":
            up(); m = P["eye." + q].matrix; c = np.array(m.translation); v = act.unit(np.asarray(d["gaze"], float) - c) if sit > .5 else np.array(want) @ np.array([0, -1, 0]); f0 = bare("eye." + q) @ Vector((0, -1, 0)); r = f0.rotation_difference(Vector(v)); r = Quaternion(r.axis, min(r.angle, .55)); P["eye." + q].matrix = Matrix.LocRotScale(m.translation, r.to_matrix() @ m.to_3x3(), None)
            down = max(0., -float((np.array(bare("head")).T @ v)[2])); rest = .10; lid = min(1., d["blink"] + (1 - d["blink"]) * (rest + .75 * down)); s.turn("orbicularis03." + q, (X, .62 * lid)); s.turn("orbicularis04." + q, (X, -.10 * lid - .08 * d["smile"]))
        # her feet stay where they are and the chair moves over them
        back = np.linalg.inv(act.rolled(d["f"]))
        for q, e in (("L", 1), ("R", -1)):
            ank = np.array([e * (.105 if e > 0 else .118), -.395 if e > 0 else -.345, .094]); ank = back[:3, :3] @ ank + back[:3, 3]; s.limb("leg", q, act.lerp(s.h("foot." + q) + [0, 0, .012], ank, sit), act.lerp([e * .1, -1, .0], [e * .10, -.8, .7], sit)); s.orient("foot." + q, np.array(Matrix((act.lerp(np.eye(3), back[:3, :3], sit)).tolist()).to_quaternion().to_matrix() @ Matrix.Rotation(e * .16 * sit, 3, "Z")))
        # her right hand holds the potato: worked out as for a left one, then mirrored
        r_, pm = d["reach"], d["palm"]; fin = act.unit(act.lerp([-.80, -.58, .10], [.60, -.74, -.22] if r_ < 0 else [.46, -.80, -.32], abs(r_))); u_ = np.array([-.10, .05, .98]); u_ = act.unit(u_ - fin * (u_ @ fin)); sd = np.cross(u_, fin); sd = sd if sd @ np.array([-1, .3, 0]) > 0 else -sd; pal = act.unit(u_ * math.cos(math.pi * pm) + sd * math.sin(math.pi * pm)); th = np.cross(pal, fin); c = np.asarray(d["right"], float) * FLIP; wr = c - pal * .040 - fin * .078
        s.hand("R", wr * FLIP, fin * FLIP, th * FLIP, act.lerp([-.72, .55, -.45], [-.50, .75, -.55], pm), sit); s.fingers("R", ((.70, .85, .55), (.74, .90, .58), (.80, .95, .60), (.88, 1.0, .64)), (.35, .30, .35), d["grip"], sit)
        # and her left the knife: its handle lies across her fingers, her thumb goes to the potato
        K = act.KNIFE; pal = act.unit([-.30, .28, -.91]); pal = act.unit(pal - K * (pal @ K) * .9); fin = act.unit(np.array([-.34, -.84, -.42]) - K * .35); fin = act.unit(fin - pal * (fin @ pal)); th = np.cross(fin, pal); th = th if th @ K > 0 else -th; b = np.asarray(d["blade"], float); g = b - K * .078; wr = g - fin * .086 - pal * .022
        s.hand("L", wr, fin, th, [.80, .45, -.40], sit); s.fingers("L", ((.95, 1.10, .60), (1.10, 1.25, .70), (1.18, 1.30, .75), (1.22, 1.30, .75)), (.30, .20 + .15 * d["thumb"], .15 + .25 * d["thumb"]), 1., sit)
        k = s.shape.key_blocks; k["smile"].value = d["smile"] * .85 * sit; k["squintL"].value = k["squintR"].value = (.15 + .40 * d["smile"]) * sit * (1 - d["blink"]) * .55; k["browL"].value = k["browR"].value = d["brow"] * .8 * sit; k["purse"].value = d["purse"] * .7 * sit; k["talk"].value = d["talk"] * sit; up()
def moment(i):       # picture number -> what she does, and how far she has sat down
    if i < act.LEAD: q = i - act.LEAD; d = act.work(q % act.WORK) if q >= -act.PRE else act.work(act.WORK - act.PRE); d["f"] = q; return d, float(act.ease(i / (act.SIT * .62)))
    i -= act.LEAD; return act.act("work", i) if i < act.WORK else act.act("look", i - act.WORK), 1.
LAST = act.LEAD + act.WORK + act.LOOK
# ================================================================== her clothes
from grandma_cut import *
def skirt_off(p): t = np.clip((.80 - p[:, 2]) / .62, 0, 1); return .010 + .040 * t + .010 * t * np.sin(np.arctan2(p[:, 0], -p[:, 1] - .03) * 9)
def dress_off(p): return (.009 + .004 * np.clip((1. - p[:, 2]) / .2, 0, 1)) * np.clip(.12 - ((p - NECK) @ NECKN) / .050, .12, 1)       # close round her neck
def wool_off(p): a = along(p); return .020 + .008 * np.clip((.95 - p[:, 2]) / .15, 0, 1) * (np.abs(p[:, 0]) < .2) + .004 * (a > .3)
def dress_keep(c, n): return (np.abs(c[:, 0]) < .150) & (c[:, 2] > .80) & ((c - NECK) @ NECKN < 0)
def wool_keep(c, n):
    q = np.where(c[:, :1] < 0, c * FLIP, c); sleeve = arm(c) & ((q - CUFF) @ CUFFN < 0); trunk = ~arm(c) & (np.abs(c[:, 0]) < .22) & (c[:, 2] > HEM); front = ((np.abs(c) * [1, 0, 1] - EDGE) @ EDGEN < 0) & (c[:, 1] < -.055); return (sleeve | trunk) & ~front & ((c - COLLAR) @ NECKN < 0)
def dress():
    ty.load("moved.blend"); b = bpy.data.objects["body"]
    sk = ty.cloth_from(b, "skirt", lambda c, n: c[:, 2] > SKIRT_HEM, [((0, 0, z), (0, 0, 1)) for z in (SKIRT_HEM, .878, .848, APRON[1])] + [((e * APRON[0], 0, 0), (1, 0, 0)) for e in (-1, 1)], skirt_off, suit="helper-skirt"); ty.pin(sk, lambda r: np.clip((r[:, 2] - .845) / .02, 0, 1))
    dr = ty.cloth_from(b, "bodice", dress_keep, [(tuple(NECK), tuple(NECKN)), (tuple(LACE), tuple(NECKN)), ((0, 0, BIB[1]), (0, 0, 1))] + [((e * x, 0, 0), (1, 0, 0)) for e in (-1, 1) for x in (BIB[0], BIB[2])], dress_off)
    wo = ty.cloth_from(b, "cardigan", wool_keep, [(tuple(CUFF), tuple(CUFFN)), (tuple(CUFF * FLIP), tuple(CUFFN * FLIP)), ((0, 0, HEM), (0, 0, 1)), (tuple(COLLAR), tuple(NECKN)), (tuple(EDGE), tuple(EDGEN)), (tuple(EDGE * FLIP), tuple(EDGEN * FLIP))], wool_off); ty.pin(wo, lambda r: np.maximum(np.clip(1 - np.abs((r - COLLAR) @ NECKN + .008) / .02, 0, 1) ** .5 * (r[:, 1] > -.06), .3 * np.exp(-np.maximum(0, (r[:, 2] - 1.235) / -.02) ** 2) * (np.abs(r[:, 0]) < .16)))
    ty.cloth_from(b, "suit", None, [], lambda v: np.full(len(v), .001)); ty.record(("suit", "skirt", "bodice", "cardigan"), act.LEAD, LAST, tuple(n for n, _ in LIVE))
if __name__ == "__main__":
    if A["stage"] == "body": body()
    elif A["stage"] == "move": ty.move(Puppet, moment, act.LEAD, LAST, tuple(n for n, _ in LIVE))
    elif A["stage"] == "dress": dress()
    elif A["stage"] == "pose":       # one moment, for looking at
        ty.load("body.blend"); rig, b = bpy.data.objects["rig"], bpy.data.objects["body"]; p = Puppet(rig, b.data.shape_keys); p.set(act.at(int(A.get("f", 0))), float(A.get("sit", 1))); bpy.ops.wm.save_as_mainfile(filepath=OUT + "/pose.blend")
