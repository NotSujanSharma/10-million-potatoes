"""The Tray Kid, in person: a boy of ten in a paper hat and a red apron, with a tray on his hand. This builds him and moves him with the tools made for
Cousin Timmy (tools/timmy.py: what it needs is written there); tools/kid_set.py is every surface on him, his hair, hat and tray, tools/kid_render.py
the camera, tools/kid.sh the whole recipe. What he does is in tools/kid_act.py.
blender -b -P tools/kid.py -- stage=body|move|dress out=/tmp/kid"""
import bpy, bmesh, sys, os, math, time, importlib, numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import timmy as ty, kid_cut as cut
A, OUT, AS = ty.A, ty.OUT, ty.AS

# ================================================================== the boy
FACE = {"head/head-round": .22, "head/head-scale-vert-decr": .10, "cheek/l-cheek-volume-incr": .25, "cheek/r-cheek-volume-incr": .25, "chin/chin-width-decr": .15, "chin/chin-height-decr": .15, "nose/nose-scale-vert-decr": .15, "nose/nose-point-up": .35, "nose/nose-scale-horiz-decr": .10,
    "eyes/l-eye-scale-incr": .30, "eyes/r-eye-scale-incr": .30, "eyes/l-eye-height2-incr": .20, "eyes/r-eye-height2-incr": .20, "ears/l-ear-rot-forward": .45, "ears/r-ear-rot-forward": .45, "ears/l-ear-scale-incr": .15, "ears/r-ear-scale-incr": .15, "mouth/mouth-scale-horiz-incr": .25, "mouth/mouth-dimples-in": .5, "mouth/mouth-lowerlip-volume-decr": .15}
LIVE = (("smile", "mouth-corner-puller"), ("grin", "mouth-part-later"), ("squintL", "eye-left-slit"), ("squintR", "eye-right-slit"), ("browL", "eyebrows-left-up"), ("browR", "eyebrows-right-up"), ("innerL", "eyebrows-left-inner-up"), ("innerR", "eyebrows-right-inner-up"), ("wideL", "eye-left-opened-up"), ("wideR", "eye-right-opened-up"), ("purse", "mouth-pursing"), ("talk", "mouth-open"), ("press", "mouth-compression"))
PUFF = (("puffL", "cheek/l-cheek-volume-incr"), ("puffR", "cheek/r-cheek-volume-incr")); SHAPES = tuple(n for n, _ in LIVE + PUFF)
def body():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    P = "bl_ext.user_default.mpfb.services."; HS = importlib.import_module(P + "humanservice").HumanService; TS = importlib.import_module(P + "targetservice").TargetService; T = os.path.dirname(importlib.import_module(P + "humanservice").__file__) + "/../data/targets/"
    b = HS.create_human(scale=.1, macro_detail_dict={"gender": 1., "age": .195, "muscle": .46, "weight": .38, "proportions": .60, "height": .52, "cupsize": .5, "firmness": .5, "race": {"asian": .0, "caucasian": .22, "african": .78}})
    for k, v in FACE.items():
        f = T + k + ".target.gz"
        if os.path.exists(f): TS.load_target(b, f, weight=v, name=k.split("/")[1])
        else: print("no such shape", k)
    for n, f in LIVE: TS.load_target(b, T + "expression/units/african/" + f + ".target.gz", weight=0., name=n)
    for n, f in PUFF: TS.load_target(b, T + f + ".target.gz", weight=0., name=n)
    rig = HS.add_builtin_rig(b, "default"); rig.name = "rig"; b.name = "body"
    for kind, name, f in (("Eyes", "eyes", "eyes/high-poly/high-poly.mhclo"), ("Eyebrows", "brows", "eyebrows/eyebrow012/eyebrow012.mhclo"), ("Eyelashes", "lashes", "eyelashes/eyelashes01/eyelashes01.mhclo"), ("Teeth", "teeth", "teeth/teeth_base/teeth_base.mhclo"), ("Tongue", "tongue", "tongue/tongue01/tongue01.mhclo"), ("Clothes", "shoes", "clothes/shoes05/shoes05.mhclo")):
        o = HS.add_mhclo_asset(AS + f, b, asset_type=kind, subdiv_levels=0); o.name = name
    B = rig.data.bones; print("joints", {n: tuple(round(q, 3) for q in B[n].head_local) for n in ("root", "spine05", "spine01", "neck01", "head", "jaw", "eye.L", "clavicle.L", "upperarm01.L", "lowerarm01.L", "wrist.L", "finger3-1.L", "finger3-3.L", "upperleg01.L", "lowerleg01.L", "foot.L", "toe1-1.L")})
    v = np.empty(len(b.data.vertices) * 3, np.float32); b.data.shape_keys.key_blocks[0].data.foreach_get("co", v); v = v.reshape(-1, 3); print("tall %.3f" % (v[:, 2].max() - v[:, 2].min()), [b.name for b in B if "toe" not in b.name and "finger" not in b.name])
    for h in ("helper-tights", "helper-skirt", "helper-hair", "body"):
        g = b.vertex_groups.get(h)
        if g: q = v[[i.index for i in b.data.vertices if any(w.group == g.index for w in i.groups)]]; print(h, len(q), q.min(0).round(3), q.max(0).round(3))
    basics(b, rig); bpy.ops.wm.save_as_mainfile(filepath=OUT + "/body.blend")
def resting(b):      # the standing figure, with all its fixed shapes
    kb = b.data.shape_keys.key_blocks; base = np.empty(len(b.data.vertices) * 3, np.float32); kb[0].data.foreach_get("co", base); r = base.copy(); t = base.copy()
    for k in kb[1:]:
        if k.value and k.name not in SHAPES: k.data.foreach_get("co", t); r += (t - base) * k.value
    return r.reshape(-1, 3)
def basics(b, rig):
    """He is never without clothes, in no picture on the way either: what is under his shirt and shorts is taken away here, and until the real ones are sewn he wears plain ones."""
    r = resting(b); g = b.vertex_groups.new(name="seen"); g.add([int(i) for i in np.nonzero(~cut.covered(r))[0]], 1., "REPLACE"); m = b.modifiers.new("seen", "MASK"); m.vertex_group = "seen"
    for n, f, c in (("plain_shirt", cut.shirt, (.75, .48, .06)), ("plain_shorts", cut.shorts, (.07, .10, .18))):
        o = ty.cloth_from(b, n, lambda c_, n_, f=f: f(c_), [], lambda v: np.full(len(v), .012 if n == "plain_shirt" else .009)); m = o.modifiers.new("rig", "ARMATURE"); m.object = rig; o.color = (*c, 1); q = bpy.data.materials.new(n); next(k for k in q.node_tree.nodes if k.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*c, 1); o.data.materials.append(q)
# ================================================================== moving him
import kid_act as act
from timmy_act import unit, lerp
from grandma import Puppet as Hers
from kid_pose import Rot, TURNED, stance, tray, held
class Puppet(Hers):
    def set(s, d, sit=1.):
        P = s.P; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); up = lambda: bpy.context.view_layer.update(); bare = lambda n: P[n].matrix.to_3x3() @ s.B[n].matrix_local.to_3x3().inverted()
        for b in P: b.rotation_quaternion = Quaternion(); b.location = Vector(); b.scale = (1, 1, 1)
        G = stance(d); T = G[:3, :3]; into = lambda v: T @ np.asarray(v, float); lean, br = d["lean"], d["breath"]
        r0 = s.B["root"].matrix_local.copy(); hip = (s.h("upperleg01.L") + s.h("upperleg01.R")) / 2; to = G[:3, 3] + into([d["sway"], hip[1] + .19 * max(lean, 0) + .05 * d["drop"], 0]) + [0, 0, hip[2] + .020 - d["drop"]]; R = Matrix((T @ Rot("Y", d["side"] * .5 - d["sway"] * 1.6) @ Rot("X", lean * .42)).tolist()); m = R.to_4x4(); m.translation = Vector(to.tolist()) - R @ Vector(hip); P["root"].matrix = m @ r0; up()
        for n, k in (("spine05", .16), ("spine04", .24), ("spine03", .24), ("spine02", .20), ("spine01", .16)): s.turn(n, (X, k * lean * .62 + (.007 * br if n in ("spine02", "spine01") else 0.)), (Y, d["side"] * k + d["sway"] * 1.6 * k), (Z, d["twist"] * k))
        for q, e in (("L", 1), ("R", -1)): s.turn("clavicle." + q, (Y, (-.012 * br - .20 * d["shrug"] - (.10 if q == "L" else 0.)) * e), (Z, -.04 * e)); s.turn("shoulder01." + q, (Y, -.10 * d["shrug"] * e))
        # the head goes where he looks, as far as a neck will; the eyes do the rest
        up(); c = np.array(P["head"].matrix.translation) + [0, 0, .045]; v = np.asarray(d["gaze"], float) + [0, 0, act.UP] - c; yaw = d["yaw"]; rel = (math.atan2(v[0], -v[1]) - yaw + math.pi) % (2 * math.pi) - math.pi; rel = float(np.clip(rel, -1.35, 1.35)); pit = math.atan2(-v[2], math.hypot(v[0], v[1]))
        want = Matrix((Rot("Z", yaw + rel * .74 + d["look"]) @ Rot("X", float(np.clip(pit * .62, -.45, .75)) + d["nod"]) @ Rot("Y", d["roll"])).tolist())
        for n, k in (("neck01", .25), ("neck02", .33), ("neck03", .5)): up(); w = P[n].matrix.copy(); P[n].matrix = Matrix.LocRotScale(w.translation, Quaternion().slerp((want @ bare("head").inverted()).to_quaternion(), k).to_matrix() @ w.to_3x3(), None)
        s.orient("head", np.array(want)); s.turn("jaw", (X, d["jaw"]))
        for q in "LR":
            up(); m = P["eye." + q].matrix; v = unit(np.asarray(d["gaze"], float) + [0, 0, act.UP] - np.array(m.translation)); f0 = bare("eye." + q) @ Vector((0, -1, 0)); r = f0.rotation_difference(Vector(v.tolist())); r = Quaternion(r.axis, min(r.angle, .50)); P["eye." + q].matrix = Matrix.LocRotScale(m.translation, r.to_matrix() @ m.to_3x3(), None)
            down = max(0., -float((np.array(bare("head")).T @ (np.array(r.to_matrix()) @ np.array(f0)))[2])); lid = min(1., d["blink"] + (1 - d["blink"]) * (.05 + .75 * down)); s.turn("orbicularis03." + q, (X, .62 * lid)); s.turn("orbicularis04." + q, (X, -.10 * lid - .07 * d["smile"]))
        # feet where they were put, knees over the toes
        for q, e in (("L", 1), ("R", -1)):
            x, y, z, a, p = d["foot" + q]; F = Rot("Z", a) @ Rot("X", -p); ball = np.array([0, -.112 if p < 0 else .050, -.058]); g = np.array([x, y, z + act.UP + .058]) + Rot("Z", a) @ ball - F @ ball; s.limb("leg", q, g, unit(Rot("Z", a * .7 + yaw * .3) @ [e * .12, -1, .15])); s.orient("foot." + q, F)
        # the tray on his left hand: flat on spread fingers, or spinning on the tip of one
        t = tray(d); n = t[:3, 2]; k = d["tip"]; f = into(TURNED); f = unit(f - n * (f @ n)); fin = unit(f * (1 - k) + np.array([0, 0, 1.]) * k + into([-.25, 0, 0]) * k * (1 - k)); back = into([-.35, .94, 0]); pal = unit(n * (1 - k) + back * k); pal = unit(pal - fin * (pal @ fin)); th = np.cross(fin, pal); c = t[:3, 3]; wr = c - n * .024 * (1 - k) - fin * (.080 * (1 - k) + .160 * k) - pal * .004 * k
        s.hand("L", wr, fin, th, into(lerp([.62, .42, -.66], [.70, .10, -.70], k)), 1.); lo = ((.10, .12, .08), (.06, .10, .08), (.08, .12, .10), (.14, .16, .12)); up_ = ((.02, .05, .03), (1.25, 1.45, .8), (1.4, 1.5, .8), (1.45, 1.5, .8)); s.fingers("L", [tuple(a * (1 - k) + b * k for a, b in zip(u, w)) for u, w in zip(lo, up_)], (.10 + .5 * k, .10 + .5 * k, .05 + .4 * k), 1., 1., 0.)
        for i in range(4): j = "finger%d-1.L" % (i + 2); G_ = s.G["L"]; P[j].rotation_quaternion = s.rot(j, np.cross(G_[:, 0], G_[:, 1]), -(1.5 - i) * -.13 * (1 - k)) @ P[j].rotation_quaternion
        # and the right one, free
        fin = into(unit(d["fin"])); th = into(d["thumb"]); th = unit(th - fin * (th @ fin)); pal = np.cross(th, fin); g = d["grip"]; wr = G[:3, 3] + into(d["hand"]) - fin * .072 - pal * (.026 + .012 * g); s.hand("R", wr, fin, th, into(d["pole"]), 1.); s.fingers("R", ((.85, .95, .55), (.92, 1.02, .62), (1.0, 1.10, .66), (1.08, 1.16, .70)), (.55, .40, .35), g, 1., .10)
        K = s.shape.key_blocks; w = 1 - d["blink"]
        for n, v in dict(smile=d["smile"], grin=d["grin"] * .8, squintL=(.10 + .55 * d["squint"]) * w, squintR=(.10 + .55 * d["squint"]) * w, browL=d["brow"], browR=d["brow"] * .9, innerL=d["inner"], innerR=d["inner"], wideL=d["wide"] * w, wideR=d["wide"] * w, purse=d["purse"], talk=d["talk"], press=d["press"], puffL=d["puff"] * .8, puffR=d["puff"] * .55).items(): K[n].value = float(np.clip(v, 0, 1))
        up()
LAST = act.LEAD + act.ALL
def moment(i): return act.at(max(i - act.LEAD, 0)), 1.
ty.BONES = ("head", "wrist.L", "wrist.R", "root", "spine01", "spine03", "upperarm01.L", "lowerarm01.L", "upperarm01.R", "lowerarm01.R", "upperleg01.L", "lowerleg01.L", "foot.L", "upperleg01.R", "lowerleg01.R", "foot.R"); ty.BODY = ("body", "eyes", "brows", "lashes", "teeth", "tongue", "shoes")
# ================================================================== his clothes
def flat(p, y=1): return tuple(float(q) for q in p)
def tee_off(p): a = cut.along(p); return .0045 + .0085 * np.clip(((cut.NECK - p) @ cut.NECKN) / .045, 0, 1) + .011 * np.clip(a / .11, 0, 1) * (np.abs(p[:, 0]) > .155) + .008 * np.clip((1.0 - p[:, 2]) / .2, 0, 1)
def shorts_off(p): return .007 + .022 * np.clip((.74 - p[:, 2]) / .28, 0, 1)
def bib_keep(c, n):
    x, z = np.abs(c[:, 0]), c[:, 2]; front = n[:, 1] < .10; body = (x < .17) & (cut.along(c) < .02) | (x < cut.BIB)
    return body & (z > cut.WAIST - .022) & ((z < cut.WAIST + .012) | front & (z < cut.BIBTOP) & (x < cut.BIB) | (z > np.where(front, cut.BIBTOP - .02, cut.WAIST)) & (x > .062) & (x < .088))
def dress():
    ty.load("moved.blend"); b = bpy.data.objects["body"]; F = cut.FLIP; [bpy.data.objects.remove(bpy.data.objects[n]) for n in ("plain_shirt", "plain_shorts")]
    te = ty.cloth_from(b, "tee", lambda c, n: cut.shirt(c), [(flat(cut.NECK), flat(cut.NECKN)), (flat(cut.SH + cut.ARM * cut.SLEEVE), flat(cut.ARM)), (flat(cut.SH * F + cut.ARM * F * cut.SLEEVE), flat(cut.ARM * F)), ((0, 0, cut.HEM), (0, 0, 1))], tee_off); ty.pin(te, lambda r: np.clip(1 - np.abs((r - cut.NECK) @ cut.NECKN + .006) / .016, 0, 1) ** .5)
    sh = ty.cloth_from(b, "shorts", lambda c, n: cut.shorts(c), [((0, 0, z), (0, 0, 1)) for z in (cut.KNEE, cut.WAIST)], shorts_off); ty.pin(sh, lambda r: np.clip((r[:, 2] - cut.WAIST + .020) / .012, 0, 1))
    bi = ty.cloth_from(b, "bib", bib_keep, [((0, 0, z), (0, 0, 1)) for z in (cut.WAIST - .022, cut.WAIST + .012, cut.BIBTOP)] + [((e * x, 0, 0), (1, 0, 0)) for e in (-1, 1) for x in (.062, .088, cut.BIB)], lambda p: .024 - .010 * np.clip((p[:, 2] - 1.06) / .05, 0, 1)); ty.pin(bi, lambda r: np.maximum((np.abs(r[:, 2] - cut.WAIST + .005) < .020) * .8, (r[:, 2] > 1.105) * .25))
    pa = ty.cloth_from(b, "panel", lambda c, n: (c[:, 2] > cut.SKIRT) & (c[:, 2] < cut.WAIST) & (np.abs(c[:, 0]) < cut.SIDE) & (c[:, 1] < -.01), [((0, 0, z), (0, 0, 1)) for z in (cut.SKIRT, cut.WAIST)] + [((e * cut.SIDE, 0, 0), (1, 0, 0)) for e in (-1, 1)], lambda p: .022 + .012 * np.clip((.78 - p[:, 2]) / .2, 0, 1) + .008 * np.clip((np.abs(p[:, 0]) - .09) / .05, 0, 1), suit="helper-skirt"); ty.pin(pa, lambda r: np.clip((r[:, 2] - cut.WAIST + .022) / .012, 0, 1))
    so = ty.cloth_from(b, "socks", lambda c, n: (c[:, 2] < cut.SOCK) & (c[:, 2] > .045), [((0, 0, z), (0, 0, 1)) for z in (.045, cut.SOCK)], lambda p: .0032 + .0016 * (np.abs(p[:, 2] - cut.SOCK + .010) < .010), both=True)
    for o in (te, sh, bi, pa, so): v = np.array([q.co for q in o.data.vertices]); print(o.name, len(v), v.min(0).round(3), v.max(0).round(3))
    ty.cloth_from(b, "suit", None, [], lambda v: np.full(len(v), .001)); ty.record(("suit", "tee", "shorts", "bib", "panel", "socks"), act.LEAD, LAST, SHAPES)
def preview():       # the acting alone, in grey, for looking at: frames=a:b:step
    ty.load("body.blend"); S = bpy.context.scene; rig, b = bpy.data.objects["rig"], bpy.data.objects["body"]; p = Puppet(rig, b.data.shape_keys); from timmy_set import Shape, Mat; t0 = time.time(); rig.hide_render = True
    col = dict(body=(.35, .19, .11), eyes=(.9, .9, .9), brows=(.02, .02, .02), lashes=(.02, .02, .02), teeth=(.9, .9, .9), tongue=(.5, .1, .1), shoes=(.6, .05, .04))
    for n, c in col.items(): bpy.data.objects[n].color = (*c, 1)
    disc = Shape().lathe([(0, 0), (.165, 0), (.180, .012), (.176, .014), (.163, .004), (0, .004)], 40).make("disc", Mat("a")); disc.color = (.7, .7, .72, 1); box = Shape().box((0, 0, 0), (.09, .055, .11)).make("box", Mat("b")); box.color = (.8, .1, .1, 1); floor = Shape().box((0, 0, -.05), (6, 6, .1)).make("floor", Mat("c")); floor.color = (.55, .52, .47, 1); belt = Shape().box((0, -.525, .10), (3, .30, .19)).make("belt", Mat("d")); belt.color = (.1, .3, .27, 1); belt.hide_render = "nobelt" in A
    S.render.engine = "BLENDER_WORKBENCH"; h = S.display.shading; h.light = "STUDIO"; h.color_type = "OBJECT"; h.show_shadows = True; h.show_cavity = True; S.render.resolution_x, S.render.resolution_y = int(A.get("w", 300)), int(A.get("h", 400)); cam = bpy.data.cameras.new("c"); cam.sensor_fit = "VERTICAL"; co = bpy.data.objects.new("c", cam); S.collection.objects.link(co); S.camera = co
    e, t, fov = {"game": (act.LENS, (.25, 0, .68), 13.5), "front": ((.3, -4, 1.3), (.3, 0, .72), 24), "side": ((-3.8, -.9, 1.2), (.1, 0, .72), 24), "left": ((3.8, -1.2, 1.2), (.3, 0, .72), 24), "face": None}[A.get("view", "game")] if A.get("view") != "face" else (None, None, 7)
    a, z, st = [int(q) for q in A["frames"].split(":")]
    for i in range(a, z, st):
        d = act.at(i); p.set(d); disc.matrix_world = Matrix(tray(d).tolist()); box.matrix_world = Matrix(held(d).tolist()); c = next(c for c in reversed(act.START) if i >= act.START[c]); k = i - act.START[c]; box.hide_render = not (c in act.MARKS and act.MARKS[c][0] <= k <= act.MARKS[c][1])
        if e is None: q = Vector(p.P["head"].matrix.translation) + Vector((0, 0, .05)); E = Vector(act.LENS.tolist()); T = q
        else: o_ = Vector((d["x"], d["y"], 0)); E, T = Vector(np.asarray(e, float).tolist()) + (o_ if A.get("view", "game") != "game" else Vector()), Vector(t) - Vector((.25 if A.get("view", "game") == "game" else 0, 0, 0)) + o_
        co.location = E; co.rotation_euler = (T - E).to_track_quat("-Z", "Y").to_euler(); cam.angle = math.radians(fov);S.render.image_settings.file_format = "JPEG"; S.render.filepath = A["to"] + "/%03d.jpg" % i; bpy.ops.render.render(write_still=True)
    print("previewed in %.0f s" % (time.time() - t0))
if __name__ == "__main__":
    if A["stage"] == "body": body()
    elif A["stage"] == "move": ty.move(Puppet, moment, act.LEAD, LAST, SHAPES)
    elif A["stage"] == "dress": dress()
    elif A["stage"] == "preview": preview()
