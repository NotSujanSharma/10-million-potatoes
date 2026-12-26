"""Photographs Grandma in the light at her place (WHO=grandma for tools/timmy_light.py), from where the game looks. Options as in tools/timmy_render.py.
blender -b /tmp/grandma/dressed.blend -P tools/grandma_render.py -- dir=/tmp/grandma out=/tmp/grandma/f frames=0,12 [mode=layer|all|yard] [view=game|face|front|hands|side]"""
import bpy, sys, os, math, numpy as np
os.environ["WHO"] = "grandma"
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import grandma_act as act, timmy_light as tl, timmy_set as ts, timmy_render as tr, grandma_set as gs, grandma_cut as cut
RUG = .012; CORNER = tl.CORNERS.get("grandma", (-.095, .175, 1216, 704))            # the chair stands on the rug; her corner of the yard, with room for her shadow
def coords(me): v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); return v.reshape(-1, 3)
def rest(me): v = np.empty(len(me.vertices) * 3, np.float32); me.attributes["rest"].data.foreach_get("vector", v); return v.reshape(-1, 3)
def normals(v, t):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); m = np.stack([sum(np.bincount(t[:, j], f[:, k], len(v)) for j in range(3)) for k in range(3)], 1); return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
def hidden(r):          # skin that is under cloth
    q = np.where(r[:, :1] < 0, r * [-1, 1, 1], r); sleeve = cut.arm(r) & ((q - cut.CUFF) @ cut.CUFFN < -.075); trunk = ~cut.arm(r) & (np.abs(r[:, 0]) < .24) & ((r - cut.NECK) @ cut.NECKN < -.020) & (r[:, 2] > .30); return sleeve | trunk
class Woman:
    def __init__(s, D, objs=None):
        s.b = dict(np.load(D + "/skin_body.npz")); s.c = dict(np.load(D + "/clothes.npz")); z = np.load(D + "/bones.npz"); s.names = list(z["names"]); s.B = z["bones"].astype(float); s.heads = z["heads"].astype(float); s.o = objs or {n: bpy.data.objects[n] for n in list(s.b) + list(s.c)}; s.pile = None; s.extra = {}
        o = s.o["body"]; r = rest(o.data); g = o.vertex_groups.new(name="seen"); g.add([int(i) for i in np.nonzero(~hidden(r))[0]], 1., "REPLACE"); m = o.modifiers.new("seen", "MASK"); m.vertex_group = "seen"; gs.put(o, "scalp", gs.scalp(r)); s.dress()
        for n, m in (("body", gs.skin()), ("skirt", s.print), ("bodice", s.print), ("cardigan", gs.wool())): me = s.o[n].data; me.materials.clear(); me.materials.append(m.m)
        gs.eyes(s.o["eyes"].data.materials[0]); s.grey()
        for n, k in (("skirt", .0018), ("bodice", .0018), ("cardigan", .0055)): q = s.o[n].modifiers.new("thick", "SOLIDIFY"); q.thickness = k; q.offset = -1 if n != "cardigan" else 0
        for n in ("body", "skirt", "bodice", "cardigan", "shoes"): q = s.o[n].modifiers.new("fine", "SUBSURF"); q.levels = q.render_levels = 1; s.o[n].data.shade_smooth()
        s.head = gs.hair(gs.Scalp(r, [tuple(p.vertices) for p in o.data.polygons if all(r[i][2] > 1.30 for i in p.vertices)])) + gs.glasses() + (tl.helmet((0, -.052, 1.442), .192, 1.292) if tl.MOON else []); s.chair = gs.chair(); s.spud = ts.grid("held", ts.spud(31, (.049, .037, .035), 60, 96), 60, 96, ts.potato_skin(), True); s.sv = coords(s.spud.data).astype(float); T, P = np.meshgrid(np.linspace(0, math.pi, 60), np.arange(96) * 2 * math.pi / 96, indexing="ij"); s.along = (1 - np.cos(T)) / 2 + .010 * np.sin(P * 3 + T * 7); s.psi = np.mod((math.pi / 2 - P) / (2 * math.pi), 1.)
        k = s.c["skirt"][:act.WORK:12]; at = np.array([-.018, -.298]); lap = np.mean([v[np.linalg.norm(v[:, :2] - at, axis=1) < .06][:, 2].max() for v in k]); s.lap = np.array([at[0], at[1], lap + .007]); s.peel, bowl = gs.bowl(s.lap); print("lap", s.lap.round(3), flush=True)
        s.steel = ts.metal("steel", (.72, .73, .74), .17, .12); s.grip = gs.oak("grip", (20, 20, 20)); s.tool = []; s.kit = s.knife(); s.moving = list(s.o.values()) + [q[0] for q in s.extra.values()] + s.head + s.chair + bowl + [s.spud] + s.kit + s.buttons; s.fixed = s.chair + bowl; s.home = s.mat(0, "wrist.R")[:3, :3]
    def dress(s):
        """What is cut from the same cloth: apron over the skirt, bib and lace over the dress; and how the threads run in all of it."""
        s.print = gs.print_(); lin, lac = gs.linen(), gs.lace(); s.tri = {}
        for n in ("skirt", "bodice", "cardigan"): me = s.o[n].data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); s.tri[n] = t.reshape(-1, 3)
        for n in ("skirt", "bodice"): r = rest(s.o[n].data); a = np.arctan2(r[:, 0], -(r[:, 1] + .035)); gs.put(s.o[n], "weave", np.stack([a * .17, r[:, 2], 0 * a], 1), "FLOAT_VECTOR")
        r = rest(s.o["cardigan"].data); arm = cut.arm(r); al = cut.along(r); q = np.where(r[:, :1] < 0, r * [-1, 1, 1], r); u = cut.WRIST - cut.SH; u = u / np.linalg.norm(u); e1 = np.cross(u, [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(u, e1); d = q - cut.SH; ph = np.arctan2(d @ e2, d @ e1) * .055; tr_ = np.arctan2(r[:, 0], -(r[:, 1] + .04)) * .17
        cu = (cut.CUFF - q) @ cut.CUFFN; ed = (np.abs(r) * [1, 0, 1] - cut.EDGE) @ cut.EDGEN; hem = r[:, 2] - cut.HEM; nk = -((r - cut.COLLAR) @ cut.NECKN); front = (r[:, 1] < -.055) & (ed < .026); me = s.o["cardigan"].data; L = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", L); of = np.repeat(np.arange(len(me.polygons)), [len(p.vertices) for p in me.polygons]); most = lambda q: (np.bincount(of, q[L].astype(float)) / np.bincount(of) > .5)[of]        # face by face, so that the seams between sleeve and body are sharp
        arm, front, low, end = most(arm), most(front), most(hem < .042), most(cu < .040); ph, al, tr_, zz = ph[L], al[L], tr_[L], r[L, 2]; band = np.where(arm, end, front | low); a = me.attributes.new("band", "FLOAT", "CORNER"); a.data.foreach_set("value", band.astype(np.float32)); a = me.attributes.new("weave", "FLOAT_VECTOR", "CORNER"); a.data.foreach_set("vector", np.where(arm[:, None], np.stack([ph, al * .2, ph], 1), np.stack([tr_, zz, np.where(front, zz, tr_)], 1)).astype(np.float32).ravel())
        def piece(name, src, keep, off, mat, thick):
            me = s.o[src].data; r = rest(me); c = [np.mean(r[list(p.vertices)], 0) for p in me.polygons]; n0 = normals(coords(me).astype(float), s.tri[src]); F = [tuple(p.vertices) for p, q in zip(me.polygons, c) if keep(q)]; used = sorted({i for f in F for i in f}); m = {i: k for k, i in enumerate(used)}; nw = bpy.data.meshes.new(name); nw.from_pydata(np.zeros((len(used), 3)).tolist(), [], [tuple(m[i] for i in f) for f in F]); nw.materials.append(mat.m); o = bpy.data.objects.new(name, nw); bpy.context.scene.collection.objects.link(o); gs.put(o, "rest", r[used], "FLOAT_VECTOR"); q = o.modifiers.new("thick", "SOLIDIFY"); q.thickness = thick; q.offset = 1; q = o.modifiers.new("fine", "SUBSURF"); q.levels = q.render_levels = 1; nw.shade_smooth(); s.extra[name] = (o, src, np.array(used), off); return o
        A, B = cut.APRON, cut.BIB; f_ = lambda q: q[1] < -.02
        o = piece("apron", "skirt", lambda q: abs(q[0]) < A[0] and q[2] > A[1] and f_(q) or q[2] > .848, .0035, lin, .0016); piece("bib", "bodice", lambda q: q[1] < -.02 and q[2] > .86 and (abs(q[0]) < B[0] and q[2] < B[1] or B[2] < abs(q[0]) < B[0]) or q[1] >= -.02 and B[2] < abs(q[0]) < B[0] and q[2] > .86, .0035, lin, .0016); piece("collar", "bodice", lambda q: (q - cut.LACE) @ cut.NECKN > 0, .0045, lac, .0018)
        s.buttons = []; s.sewn = []; pearl = ts.Mat("button", .25, .5); pearl.put("Base Color", (.62, .50, .36)).put("Coat Weight", .4); r = rest(s.o["cardigan"].data)
        for z in (1.165, 1.085, 1.005, .925, .845): e = cut.EDGE[0] + .021 - (z - cut.EDGE[2]) * cut.EDGEN[2] / cut.EDGEN[0]; i = int(np.argmin(np.linalg.norm((r - [e, -.16, z]) * [1, .35, 1], axis=1))); s.buttons.append(ts.Shape().lathe([(0, .0028), (.0060, .0030), (.0092, .0040), (.0100, .0022), (.0092, 0), (0, 0)], 20).make("button", pearl)); s.sewn.append(i)
    def grey(s):       # brows and lashes went white with the rest
        for n, c in (("brows", (.40, .38, .36)), ("lashes", (.16, .14, .13))):
            for m in s.o[n].data.materials:
                t = m.node_tree; b = next((q for q in t.nodes if q.type == "BSDF_PRINCIPLED"), None)
                if b: [t.links.remove(l) for l in list(b.inputs["Base Color"].links)]; b.inputs["Base Color"].default_value = (*c, 1)
    def knife(s):       # along +x from the bolster at 0, the edge towards +y
        q = ts.Shape(); out = np.array([(0, -.0066), (.040, -.0066), (.056, -.0045), (.068, .0012), (.060, .0052), (.046, .0068), (0, .0074)]); n = len(out); v = np.concatenate([np.c_[out, np.where(out[:, 1] < 0, .0009, .0001)], np.c_[out, np.where(out[:, 1] < 0, -.0009, -.0001)]]); q.add(v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]); q.tube([(-.010, 0, 0), (-.002, 0, 0), (.002, 0, 0)], (.0062, .0062, .0030), 12); h = ts.Shape(); h.tube([(-.100, 0, 0), (-.096, 0, 0), (-.080, .001, 0), (-.050, -.001, 0), (-.022, 0, 0), (-.010, 0, 0)], (.0045, .0082, .0092, .0082, .0078, .0064), 14); a = q.make("knife", s.steel, True, 30); return [a, h.make("handle", s.grip)]
    def mat(s, k, n): return s.B[k][s.names.index(n)]
    def show(s, k):
        d = act.at(k); K = s.M @ Matrix.Translation((0, 0, RUG)) @ Matrix(act.rolled(d["f"]).tolist())
        for n, o in s.o.items(): o.data.vertices.foreach_set("co", (s.b if n in s.b else s.c)[n][k].ravel()); o.data.update(); o.matrix_world = K
        N = {n: normals(s.c[n][k].astype(float), s.tri[n]) for n in ("skirt", "bodice", "cardigan")}
        for o, src, used, off in s.extra.values(): o.data.vertices.foreach_set("co", (s.c[src][k][used] + N[src][used] * off).astype(np.float32).ravel()); o.data.update(); o.matrix_world = K
        for o, i in zip(s.buttons, s.sewn): n = N["cardigan"][i]; o.matrix_world = K @ Matrix.Translation(Vector((s.c["cardigan"][k][i] + n * .0045).tolist())) @ Vector(n.tolist()).to_track_quat("Z", "Y").to_matrix().to_4x4()
        H = K @ Matrix(s.mat(k, "head").tolist())
        for o in s.head: o.matrix_world = H
        for o in s.fixed: o.matrix_world = K
        # the potato lies in her right hand and turns with it, and under the knife it turns about its own axis
        f = d["fall"]; last = act.PEEL + int(.44 * act.SWAP); kk = last if f > 0 and k < act.WORK else k; X = act.LONG; Z = act.unit(act.UP - X * (X @ act.UP)); R = s.mat(kk, "wrist.R")[:3, :3] @ s.home.T @ np.stack([X, np.cross(Z, X), Z], 1) @ np.array(Matrix.Rotation(d["turns"] * 2 * math.pi, 3, "X")); c = np.asarray(d["right"], float)
        if f > 0: c = np.asarray(d["drop"]) + [0, 0, -.175 * f ** 2]
        s.spud.hide_render = not d["carry"] and not 0 < f < 1; s.spud.data.vertices.foreach_set("co", (s.sv @ R.T + c).astype(np.float32).ravel()); s.spud.data.update(); n, NT = d["turns"], act.TURNS + 1.; j = np.maximum(np.ceil(s.along * NT - s.psi - .5), 0); ts.bare(s.spud, (j + s.psi <= n) & (n > .01) | (n >= NT)); s.spud.matrix_world = K
        b = np.asarray(d["blade"], float); u = act.KNIFE; w = act.unit(np.cross(act.UP, u)); w = w if w[1] > 0 else -w; m = Matrix(np.stack([u, w, np.cross(u, w)], 1).tolist()).to_4x4(); m.translation = Vector((b - u * .034).tolist())
        for o in s.kit: o.matrix_world = K @ m
        [bpy.data.objects.remove(o) for o in s.tool]; s.tool = []; drop = max(0, k - act.PEEL + 2) / act.FPS; floor = s.lap[2] + .046
        if .12 < n and k < act.PEEL + 9:         # the peel, all in one piece, down into the bowl
            e = min(k, act.PEEL - 2); q = act.at(e); n = q["turns"]; p0 = np.asarray(q["blade"]) + act.UP * .0025 + np.array([.004, -.006, 0]); total = .19 * (n - .10) * (1 - .25 * abs(q["along"] - .5)); pitch, rad = .27, .0125; long_ = min(total, (p0[2] - floor + .02) / pitch + .03); m = max(8, int(long_ / .0045)); a = np.linspace(0, long_, m); r = rad * (1 + .18 * np.sin(a * 30 + 1)) * np.minimum(1, a / .02); th = a / rad - n * 2.6 - 1.2; sway = .006 * math.sin(2 * math.pi * k / 24. + 1) * a / .3
            ln = np.stack([p0[0] - .006 * np.minimum(1, a / .03) + r * np.sin(th) + sway, p0[1] - .016 * np.minimum(1, a / .03) - r * np.cos(th), p0[2] + .004 * np.sin(np.minimum(1, a / .03) * math.pi) - np.maximum(0, a - .012) * pitch - 4.9 * drop * drop], 1); ln[:, 2] = np.maximum(ln[:, 2], floor - .02); side = np.stack([.25 * np.sin(th), -.25 * np.cos(th), np.full(m, 1.)], 1); side /= np.linalg.norm(side, axis=1, keepdims=True); bl = np.clip(1 - a / .02, 0, 1)[:, None]; side = side * (1 - bl) + np.asarray(act.LONG) * bl; side /= np.linalg.norm(side, axis=1, keepdims=True); wd = .0135 * np.minimum(1, (a + .004) / .012) * np.clip((long_ - a) / .02 + .25, 0, 1) ** .5 * (1 + .12 * np.sin(a * 70)); s.tool.append(ts.ribbon("strip", s.peel, ln, side, wd))
        for o in s.tool: o.matrix_world = K
        return d
def reach(D):      # the part of the picture she and her chair ever get to, dot on dot with the rest
    b, c, z = [dict(np.load(D + f)) for f in ("/skin_body.npz", "/clothes.npz", "/bones.npz")]; H = z["bones"][:, list(z["names"]).index("head")]; M = np.array(tl.place()); V = np.array((Vector((1.65, 0, 1.72)) - tr.EYE).to_track_quat("-Z", "Y").to_matrix().transposed()); lim = []; U0, V1, _, _ = CORNER; PX = tr.PX
    crown = np.array([gs.SKULL + gs.head_dir(a, e) * (gs.ROUND + .022) for a in np.linspace(0, 6.3, 24) for e in (0., .6, 1.5)] + [gs.BUN + np.array(q) * .052 for q in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1))] + ([np.array([0, -.052, 1.442]) + .194 * gs.head_dir(a, e) for a in np.linspace(0, 6.3, 24) for e in (0., .6, 1.1, 1.5)] if tl.MOON else [])); ch = np.array([[e * x, y, z_] for e in (-1, 1) for x, y, z_ in ((.265, -.455, .10), (.265, .60, .16), (.30, -.32, .66), (.27, .42, 1.20), (.29, .46, .70))] + [[0, -.4, .55], [0, .42, 1.26]])
    for k in range(0, act.WORK + act.LOOK, 2): p = np.concatenate([b["body"][k], b["shoes"][k], c["skirt"][k], c["cardigan"][k], crown @ H[k][:3, :3].T + H[k][:3, 3], ch]); r = act.rolled(k); p = p @ r[:3, :3].T + r[:3, 3] + [0, 0, RUG]; q = (p @ M[:3, :3].T + M[:3, 3] - np.array(tr.EYE)) @ V.T; t = q[:, :2] / -q[:, 2:]; lim.append(np.r_[t.min(0), t.max(0)])
    lim = np.array(lim); lo, hi = lim[:, :2].min(0), lim[:, 2:].max(0); x0, x1 = int((lo[0] - U0) * PX) - 5, int((hi[0] - U0) * PX) + 6; y0, y1 = int((V1 - hi[1]) * PX) - 5, int((V1 - lo[1]) * PX) + 6; x1 += -(x1 - x0) % 4; y1 += -(y1 - y0) % 4; return x0, y0, x1, y1
VIEWS = {"face": ((.62, -1.70, 1.42), (0, -.12, 1.17), 13), "front": ((1.1, -3.0, 1.7), (0, -.1, .62), 34), "hands": ((.55, -1.55, 1.30), (0, -.30, .72), 19), "side": ((3.0, -1.0, 1.1), (0, -.05, .60), 32), "wide": ((1.0, -3.4, 2.0), (0, -.10, .50), 40), "left": ((-2.3, -2.2, 1.5), (-.2, -.1, .6), 32), "table": ((-.2, -1.8, 1.5), (-.6, -.25, .6), 26), "hoop": ((1.0, -1.7, 1.0), (.6, -.3, .15), 22), "back": ((1.6, 2.4, 1.8), (0, .1, .6), 32)}
POINTS = (("feet", (0, -.45, 0)), ("crest", (0, .4, 1.28)), ("table", (-.90, -.25, .5)), ("hoop", (.75, -.45, 0)), ("shadow", (1.3, 1.6, 0)))
if __name__ == "__main__" and "grandma_render" in " ".join(sys.argv): tr.run(Woman, gs.station, reach, VIEWS, POINTS, CORNER)
