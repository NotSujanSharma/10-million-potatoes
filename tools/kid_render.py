"""Photographs the Tray Kid in the light measured by tools/timmy_light.py, from where the game looks, with how far away every dot of him is.
WHO=kid blender -b /tmp/kid/dressed.blend -P tools/kid_render.py -- dir=/tmp/kid out=/tmp/kid/layer/ frames=0:786 [px=1640] [spp=40] [view=game|face|front|side|hands|feet] [look=1]
The window goes along with him: tools/kid_grade.py reads where it was from track.npz, which frames=track writes. look=1: a finished picture, for looking at."""
import bpy, sys, os, math, time, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import kid_act as act, timmy_light as tl, timmy_set as ts, kid_set as ks, kid_cut as cut, timmy_render as tr
from timmy_act import unit
S = bpy.context.scene; EYE = np.array([1.65, -9.75, 5.35]); VIEW = np.array((Vector((1.65, 0, 1.72)) - Vector(EYE)).to_track_quat("-Z", "Y").to_matrix().transposed()); PX = 1640.; MARGIN = 6; SHUTTER = .5
WEAR = ("shorts", "tee", "bib", "panel", "socks")
def spots(p): q = (np.asarray(p, float) @ np.array(tl.place())[:3, :3].T + np.array(tl.AT) - EYE) @ VIEW.T; return q[:, :2] / -q[:, 2:]         # his space -> tangents
import kid_pose as kp
def opened(D, f):      # unpacked next to the original and read from there as needed: several of these run at once, and memory is short
    z = np.load(D + "/%s.npz" % f); out = {}
    for n in z.files:
        p = D + "/%s.%s.npy" % (f, n)
        if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(D + "/%s.npz" % f): np.save(p + ".%d.npy" % os.getpid(), z[n]); os.replace(p + ".%d.npy" % os.getpid(), p)
        out[n] = np.load(p, mmap_mode="r")
    return out
class Kid:
    def __init__(s, D):
        s.b = opened(D, "skin_body"); s.c = {n: v for n, v in opened(D, "clothes").items()}; s.c["socks"] = opened(D, "skin_socks")["skin"][act.LEAD:]; z = np.load(D + "/bones.npz"); s.names = list(z["names"]); s.B = z["bones"].astype(float); s.heads = z["heads"].astype(float); s.o = {n: bpy.data.objects[n] for n in list(s.b) + list(s.c)}
        o = s.o["body"]; me = o.data; r = np.empty(len(me.vertices) * 3, np.float32); me.attributes["rest"].data.foreach_get("vector", r); r = r.reshape(-1, 3); faces = [tuple(f.vertices) for f in me.polygons]; sc = ks.Scalp(r, faces); ks.put(o, "scalp", ks.scalp(r)); g = o.vertex_groups.get("seen") or o.vertex_groups.new(name="seen"); seen = ~cut.covered(r); g.remove(list(range(len(r)))); g.add([int(i) for i in np.nonzero(seen)[0]], 1., "REPLACE"); s.o["body"].modifiers.clear(); m = o.modifiers.new("seen", "MASK"); m.vertex_group = "seen"
        ks.hems(s.o["tee"]); [ks.edges(s.o[n]) for n in ("bib", "panel")]; red = ks.apron()
        for n, m in (("body", ks.skin()), ("tee", ks.tee()), ("shorts", ks.shorts()), ("bib", red), ("panel", red), ("socks", ks.socks())): me = s.o[n].data; me.materials.clear(); me.materials.append(m.m)
        ks.eyes(s.o["eyes"].data.materials[0]); ks.brows(s.o["brows"]); ks.sneakers(s.o["shoes"])
        s.soft = list(s.o.values()); [s.pair(o) for o in s.soft]
        for n, t in (("tee", .0018), ("shorts", .0026), ("bib", .0022), ("panel", .0022), ("socks", .0015)): q = s.o[n].modifiers.new("thick", "SOLIDIFY"); q.thickness = t; q.offset = -1
        for n in ("body", "tee", "shorts", "bib", "panel", "socks", "shoes"): q = s.o[n].modifiers.new("fine", "SUBSURF"); q.levels = q.render_levels = 1; s.o[n].data.shade_smooth()
        h = ks.hair(sc); s.head = ks.hat() + (h if isinstance(h, list) else [h]); s.tray = ks.tray_top(); s.fry = ks.fry(); s.skates = {q: ks.skate() for q in "LR"} if act.SKATES else {}; S.render.use_motion_blur = True; S.render.motion_blur_shutter = SHUTTER; S.render.motion_blur_position = "CENTER"
    def pair(s, o):      # two shapes, half a picture before and half a picture after: what is between them is the blur
        if o.data.shape_keys: o.shape_key_clear()
        o.shape_key_add(name="before"); k = o.shape_key_add(name="after"); k.slider_min, k.slider_max = 0, 1
        for f, v in ((0, 0.), (2, 1.)): k.value = v; k.keyframe_insert("value", frame=f)
        s.straight(o.data.shape_keys)
    def straight(s, a):
        d = a.animation_data; act_ = d.action
        for c in act_.layers[0].strips[0].channelbag(d.action_slot).fcurves:
            for p in c.keyframe_points: p.interpolation = "LINEAR"
    def mat(s, k, n): return s.B[k][s.names.index(n)]
    def near(s, k):       # the pictures before and after, but never across a cut
        c = max(q for q in act.START.values() if q <= k); e = c + next(n for q, n in act.CLIPS if act.START[q] == c) - 1; return max(k - 1, c), min(k + 1, e)
    def go(s, o, a, b):   # a stiff thing, from one place to another
        if o.animation_data: o.animation_data_clear()
        for f, m in ((0, a), (2, b)): o.matrix_world = s.M @ Matrix(np.asarray(m, float).tolist()); [o.keyframe_insert(c, frame=f) for c in ("location", "rotation_euler", "scale")]
        s.straight(o)
    def show(s, k):
        S.frame_set(1); a, b = s.near(k); d = act.at(k)
        for n, o in s.o.items():
            q = s.b[n] if n in s.b else s.c[n]; v = (q[b] - q[a]) / 2; K = o.data.shape_keys.key_blocks; K["before"].data.foreach_set("co", (q[k] - v).ravel()); K["after"].data.foreach_set("co", (q[k] + v).ravel()); o.data.update()
        def between(f): x, y, z = [np.asarray(f(q), float) for q in (a, k, b)]; return y - (z - x) / 2, y + (z - x) / 2
        for o in s.head: s.go(o, *between(lambda q: s.mat(q, "head")))
        s.go(s.tray, *between(lambda q: kp.tray(act.at(q)))); s.fry.hide_render = bool(d["fry"] <= .05)
        if d["fry"] > .05: L = np.diag([1, 1, d["fry"], 1.]); s.go(s.fry, *between(lambda q: kp.fry(act.at(q)) @ L))
        for q in s.skates: [s.go(o, *between(lambda i, q=q: s.mat(i, "foot." + q) @ s.under(q))) for o in s.skates[q]]
        S.frame_set(1); return d
    def under(s, q): m = np.eye(4); h = s.heads[s.names.index("foot." + q)]; m[:3, 3] = [h[0], h[1] - .030, 0]; m[:3, :3] = ts.Rz(.12 * (1 if q == "L" else -1)); return m
def track(D):      # where the window has to be: as big as he ever is, and going along with him
    b = np.load(D + "/skin_body.npz"); c = np.load(D + "/clothes.npz"); z = np.load(D + "/bones.npz"); H = z["bones"][:, list(z["names"]).index("head")]; n = act.ALL; lim = np.zeros((n, 4)); sets = [b["body"], b["shoes"], c["tee"], c["shorts"], c["panel"]]; a = np.linspace(0, 6.28, 24)
    hat = np.concatenate([np.c_[ks.HAT[0] * k * np.sin(a), -ks.HAT[1] * k * np.cos(a), np.full(24, h)] @ ks.HAT_TILT.T + ks.HAT_AT for k, h in ((1.18, .062), (.9, .088))]); ring = np.c_[.183 * np.cos(a), .183 * np.sin(a), np.zeros(24), np.ones(24)]
    for k in range(n):
        d = act.at(k); p = [q[k][::5] for q in sets] + [hat @ H[k][:3, :3].T + H[k][:3, 3], (ring @ kp.tray(d).T)[:, :3]] + ([np.c_[b["shoes"][k][:, :2], b["shoes"][k][:, 2] - act.UP]] if act.SKATES else []); t = spots(np.concatenate(p)); lim[k] = np.r_[t.min(0), t.max(0)]
    W = int(math.ceil(((lim[:, 2] - lim[:, 0]).max() * PX + 2 * MARGIN) / 4) * 4); Hh = int(math.ceil(((lim[:, 3] - lim[:, 1]).max() * PX + 2 * MARGIN) / 4) * 4); mid = np.stack([(lim[:, 0] + lim[:, 2]) / 2, (lim[:, 1] + lim[:, 3]) / 2], 1); x0 = np.round(mid[:, 0] * PX - W / 2); y1 = np.round(mid[:, 1] * PX + Hh / 2)      # whole dots, so that he does not swim
    np.savez(D + "/track.npz", x0=x0, y1=y1, w=W, h=Hh, px=PX); print("window %d x %d dots" % (W, Hh)); return x0, y1, W, Hh
def tent():        # he works in the shade of the tent over the counter: only his head reaches into the sun (shaders/yard/tent.gdshaderinc)
    me = bpy.data.meshes.new("tent"); me.from_pydata([(-6.3, -1.6, 5.95), (11, -1.6, 5.95), (11, -11, 5.95), (-6.3, -11, 5.95)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new("tent"); t = m.node_tree; t.nodes.clear(); a, b, x = t.nodes.new("ShaderNodeBsdfDiffuse"), t.nodes.new("ShaderNodeBsdfTranslucent"), t.nodes.new("ShaderNodeMixShader"); a.inputs[0].default_value = (.60, .57, .50, 1); b.inputs[0].default_value = (.42, .38, .30, 1); x.inputs[0].default_value = .5
    [t.links.new(q.outputs[0], x.inputs[i + 1]) for i, q in enumerate((a, b))]; t.links.new(x.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); me.materials.append(m); o = bpy.data.objects.new("tent", me); S.collection.objects.link(o); o.visible_camera = False
VIEWS = {"face": ((-.05, -1.45, 1.52), (0, -.06, 1.30), 17), "front": ((.75, -3.4, 1.75), (.05, 0, .70), 27), "side": ((-3.0, -1.6, 1.4), (0, -.1, .70), 27), "hands": ((.35, -1.5, 1.35), (.12, -.2, .98), 22), "feet": ((.5, -1.5, .7), (0, 0, .2), 22), "left": ((2.6, -2.2, 1.5), (0, -.1, .7), 27)}
def shadow(D):     # a coarse figure of him that only casts his shadow in the game: some of his own points, joined up again
    b = np.load(D + "/skin_body.npz"); c = np.load(D + "/clothes.npz"); so = np.load(D + "/skin_socks.npz")["skin"][act.LEAD:]; z = np.load(D + "/bones.npz"); H = z["bones"][:, list(z["names"]).index("head")]; pos, tri, n = [], [], 0; hat = ks.hat(); disc = ks.tray_top()
    def rest(o): r = np.empty(len(o.data.vertices) * 3, np.float32); a = o.data.attributes.get("rest"); a.data.foreach_get("vector", r) if a else o.data.vertices.foreach_get("co", r); return r.reshape(-1, 3)
    def add(o, P, cell, keep=None):
        nonlocal n; r = rest(o); o.data.calc_loop_triangles(); t = np.array([q.vertices for q in o.data.loop_triangles]); t = t if keep is None else t[keep(r)[t].all(1)]; key = np.unique(np.floor(r / cell).astype(int), axis=0, return_inverse=True)[1].ravel(); first = np.full(key.max() + 1, -1)
        for g in np.unique(key[t]): i = np.nonzero(key == g)[0]; first[g] = i[np.argmin(((r[i] - r[i].mean(0)) ** 2).sum(1))]
        q = key[t]; q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 0] != q[:, 2])]; q = q[np.unique(np.sort(q, 1), axis=0, return_index=True)[1]]; use = np.unique(q); new = np.zeros(len(first), int); new[use] = np.arange(len(use)); tri.append(new[q] + n); pos.append(P(first[use]).astype(np.float32)); n += len(use)
    carried = lambda r, M: np.einsum("kij,vj->kvi", M[:, :3, :3], r) + M[:, None, :3, 3]
    add(S.objects["body"], lambda i: b["body"][:act.ALL, i], .022, lambda r: ~cut.covered(r) & (r[:, 2] > .05)); add(S.objects["shoes"], lambda i: b["shoes"][:act.ALL, i], .035)
    for w, e in (("tee", .034), ("shorts", .038), ("panel", .045)): add(S.objects[w], lambda i, w=w: c[w][:, i], e)
    for o in hat: add(o, lambda i, o=o: carried(rest(o)[i], H[:act.ALL]), .035)
    add(disc, lambda i: carried(rest(disc)[i], np.array([kp.tray(act.at(k)) for k in range(act.ALL)])), .045); np.savez(D + "/shadow.npz", pos=np.concatenate(pos, 1), tri=np.concatenate(tri)); print("shadow of", n, "points,", sum(map(len, tri)), "triangles")
def run():
    A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); D = A["dir"]; t0 = time.time()
    if A["frames"] == "track": track(D); shadow(D); return
    kid = Kid(D); kid.M = tl.place()
    for o in kid.soft: o.matrix_world = kid.M
    tl.hang(S, D + "/raw"); None if tl.NIGHT else tent(); view = A.get("view", "game"); px = float(A.get("px", PX)); spp = int(A.get("spp", 40)); cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); S.collection.objects.link(co); S.camera = co
    if view == "game": z = np.load(D + "/track.npz"); W, H = int(z["w"]), int(z["h"]); co.matrix_world = Matrix.Translation(EYE.tolist()) @ Matrix(VIEW.T.tolist()).to_4x4(); cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36; tr.film(S, spp, px, (0, W / PX, 0, H / PX), float(A.get("noise", .025)))
    else: tr.film(S, spp, px, (0, 1, 0, float(A.get("tall", 1))))
    S.render.threads = int(A.get("threads", 11)); S.render.use_persistent_data = False; S.cycles.max_bounces = 5; look = "look" in A
    if look: S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = .6; S.objects["patio"].visible_camera = True
    else: S.render.film_transparent = True; S.view_layers[0].use_pass_z = True
    a, _, b = A["frames"].partition(":"); st = 1
    if ":" in b: b, _, st = b.partition(":")
    for k in (range(int(a), int(b), int(st)) if b else [int(q) for q in a.split(",")]):
        f = A["out"] + ("%03d.png" if look else "%03d.exr") % k
        if b and os.path.exists(f): continue          # so that it can be stopped and started again
        t1 = time.time(); kid.show(k)
        if view == "game": w = W / PX; cam.lens = 36 / w; cam.shift_x = (z["x0"][k] / PX + w / 2) / w; cam.shift_y = (z["y1"][k] / PX - H / PX / 2) / w
        else:
            e, t, fov = VIEWS[view]; d = act.at(k); R = ts.Rz(d["yaw"] * (0 if "still" in A else 1)); at = np.array([d["x"], d["y"], act.UP]); e, t = [kid.M @ Vector((R @ np.array(q) + at).tolist()) for q in (e, t)]; co.location = e; co.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler(); cam.angle = math.radians(fov)
        if look: q = S.render.image_settings; q.media_type = "IMAGE"; q.file_format = "PNG"; S.render.filepath = f
        else: tl.exr(S, f, True)
        bpy.ops.render.render(write_still=True); print("picture %d in %.1f s (%.0f s in all)" % (k, time.time() - t1, time.time() - t0), flush=True)
if __name__ == "__main__" and "kid_render" in " ".join(sys.argv): run()
