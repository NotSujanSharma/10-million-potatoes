"""Photographs Timmy in the light measured by tools/timmy_light.py, from where the game looks.
blender -b /tmp/timmy/dressed.blend -P tools/timmy_render.py -- dir=/tmp/timmy out=/tmp/timmy/f frames=0,12 [px=2343] [spp=48] [mode=layer|all] [view=game|face|front|hands|side]
mode=layer: him alone with a see-through background (his station still hides what it hides); mode=all: everything, for looking at."""
import bpy, sys, os, math, time, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import timmy_act as act, timmy_light as tl, timmy_set as ts
S = bpy.context.scene; EYE, FOV = Vector((1.65, -9.75, 5.35)), None; PX = 2343.; U0, V1, WIDE, HIGH = tl.CORNERS.get("timmy", (-.69, .17, 1408, 864)); WIN = (U0, U0 + WIDE / PX, V1 - HIGH / PX, V1)      # his corner of the yard, with room for his shadow
def hidden(r):          # skin that is under cloth, by where it was on the standing figure
    x = np.abs(r[:, 0]); q = np.where(r[:, :1] < 0, r * [-1, 1, 1], r); a = (q - [.151, -.015, 1.106]) @ act.unit([.66, 0, -.75]); shirt = ((x < .165) | ((a > 0) | (r[:, 2] > 1.0)) & (a < .135) & (r[:, 2] > .85)) & ((r - [0, -.088, 1.118]) @ act.unit([0, -.530, .848]) < 0) & (r[:, 2] > .76); return shirt | (r[:, 2] < .88) & (r[:, 2] > .135) & (x < .27)
class Boy:
    def __init__(s, D, objs=None):
        s.b = dict(np.load(D + "/skin_body.npz")); s.c = dict(np.load(D + "/clothes.npz")); z = np.load(D + "/bones.npz"); s.names = list(z["names"]); s.B = z["bones"].astype(float); s.heads = z["heads"].astype(float); s.o = objs or {n: bpy.data.objects[n] for n in list(s.b) + list(s.c)}
        o = s.o["body"]; me = o.data; r = np.empty(len(me.vertices) * 3, np.float32); me.attributes["rest"].data.foreach_get("vector", r); hid = hidden(r.reshape(-1, 3)); g = o.vertex_groups.new(name="seen"); g.add([int(i) for i in np.nonzero(~hid)[0]], 1., "REPLACE"); m = o.modifiers.new("seen", "MASK"); m.vertex_group = "seen"
        t = s.o["tee"].data; r = np.empty(len(t.vertices) * 3, np.float32); t.attributes["rest"].data.foreach_get("vector", r); r = r.reshape(-1, 3); e = np.empty(len(t.edges) * 2, np.int32); t.edges.foreach_get("vertices", e); d = np.abs((r - [0, -.088, 1.150]) @ act.unit([0, -.530, .848])); q = np.where(r[:, :1] < 0, r * [-1, 1, 1], r); a = np.abs((q - [.151, -.015, 1.106]) @ act.unit([.66, 0, -.75]) - .150); t.attributes.new("hem", "FLOAT", "POINT").data.foreach_set("value", (np.minimum(d, np.where(np.abs(r[:, 0]) > .17, a, 9)) < .014).astype(np.float32))
        for n, m in (("body", ts.skin()), ("tee", ts.jersey()), ("dungarees", ts.denim())): me = s.o[n].data; me.materials.clear(); me.materials.append(m.m)
        ts.eyes(s.o["eyes"].data.materials[0])
        for n in ("tee", "dungarees"): q = s.o[n].modifiers.new("thick", "SOLIDIFY"); q.thickness = .003 if n == "dungarees" else .0018; q.offset = -1
        for n in ("body", "tee", "dungarees", "shoes"): q = s.o[n].modifiers.new("fine", "SUBSURF"); q.levels = q.render_levels = 1; s.o[n].data.shade_smooth()
        s.head = ts.cap() + ts.hair() + (tl.helmet((0, -.072, 1.318), .186, 1.176) if tl.MOON else []); s.spud = ts.grid("held", ts.spud(77, (.049, .037, .034), 60, 96), 60, 96, ts.potato_skin(), True); s.sv = np.empty(5760 * 3, np.float32); s.spud.data.vertices.foreach_get("co", s.sv); s.sv = s.sv.reshape(-1, 3).astype(float)
        T, P = np.meshgrid(np.linspace(0, math.pi, 60), np.arange(96) * 2 * math.pi / 96, indexing="ij"); s.along = (1 - np.cos(T)) / 2; q = (P - math.pi / 2 + .10 * np.sin(T * 5 + P * 2)) / (2 * math.pi) * act.STROKES; s.sector = np.mod(np.round(q), act.STROKES)
        s.steel = ts.metal("steel", (.70, .71, .72), .20, .15); s.grip = ts.wood("grip", (.30, .10, .045), (.12, .035, .02), rough=.45); s.peel, s.pile = ts.peelings(); s.tool = []; s.moving = list(s.o.values()) + s.head + [s.spud]
    def mat(s, k, n): return s.B[k][s.names.index(n)]
    def at(s, k, n): m = s.mat(k, n); return m[:3, :3] @ s.heads[s.names.index(n)] + m[:3, 3]
    def show(s, k):
        d = act.act("work", k) if k < act.WORK else act.act("look", k - act.WORK)
        for n, o in s.o.items(): o.data.vertices.foreach_set("co", (s.b if n in s.b else s.c)[n][k].ravel()); o.data.update()
        H = Matrix(s.mat(k, "head").tolist())
        for o in s.head: o.matrix_world = s.M @ H
        X = act.LONG; Z = act.unit(np.array([0, .25, .97]) - X * (X @ np.array([0, .25, .97]))); R = np.stack([X, np.cross(Z, X), Z], 1); t = d["turn"]; R = R @ np.array(Matrix.Rotation(t, 3, "X")); c = np.asarray(d["left"], float)
        if d.get("fall", 0) > 0: c = np.asarray(d["drop"]) + [0, 0, -.165 * d["fall"] ** 2]
        s.spud.hide_render = not d.get("carry", True) and not 0 < d.get("fall", 0) < 1; s.spud.data.vertices.foreach_set("co", (s.sv @ R.T + c).astype(np.float32).ravel()); s.spud.data.update(); n = d["done"]; i = int(n); ts.bare(s.spud, (s.sector < i) | (s.sector == i) & (s.along < n - i))
        [bpy.data.objects.remove(o) for o in s.tool]; s.tool = []; b = np.asarray(d["blade"], float); w, f = s.at(k, "wrist.R"), s.at(k, "finger2-1.R"); g = w * .30 + f * .70 + act.unit(np.cross(f - w, [0, 0, 1.])) * .0 + np.array([0, 0, -.022]); a = act.unit(b - g); side = act.unit(np.cross(a, [0, .2, 1.])); L = np.linalg.norm(b - g)
        q = ts.Shape().tube([g - a * .055, g - a * .045, g, b - a * .060, b - a * .052], [.006, .0085, .0095, .0080, .0055], 12); s.tool.append(q.make("grip", s.grip)); q = ts.Shape().tube([b - a * .054, b - a * .044 + side * .006, b - a * .030 + side * .009, b + a * .020 + side * .009, b + a * .028 + side * .004, b + a * .028 - side * .004, b + a * .020 - side * .009, b - a * .030 - side * .009, b - a * .044 - side * .006, b - a * .054], .0016, 8); q.box(b - a * .004, (.046, .0085, .0011), np.stack([a, side, np.cross(a, side)], 1), .0003); s.tool.append(q.make("blade", s.steel))
        if k < act.PEEL + 8:      # the strip that comes off, and falls into the bucket
            for st in (int(k // act.BEAT), int(k // act.BEAT) - 1):
                u = k / act.BEAT - st; full = np.clip((u - .12) / .52, 0, 1)
                if st < 0 or st >= act.STROKES or full <= .04: continue
                drop = max(0., (u - .66) * act.BEAT / act.FPS); fall = 4.9 * drop * drop; p0 = np.asarray(act.work(min(k, st * act.BEAT + int(.64 * act.BEAT)))["blade"]) + np.array([-.004, -.02 * min(1, drop * 6), -fall])
                if p0[2] < .20: continue
                m = 18; e = np.linspace(0, 1, m); ln = .105 * full; r = np.random.default_rng(st); an = 1.25 - e * (2.7 + .6 * r.random()) * min(1, full * 1.4) - drop * 3; dr = np.stack([.25 * np.sin(e * 3 + st), -np.cos(an) * .8, np.sin(an)], 1); line = p0 + np.cumsum(dr / np.linalg.norm(dr, axis=1, keepdims=True), 0) * ln / m; s.tool.append(ts.ribbon("strip", s.peel, line, np.tile(act.unit([1., .1, .15]), (m, 1)), .0145 * np.sin(np.linspace(.35, math.pi - .1, m)) ** .5))
        for o in s.tool + [s.spud]: o.matrix_world = s.M
        return d
def film(S, spp, px=2343., win=WIN, thr=.02):
    tl.cycles(S, spp, round((win[1] - win[0]) * px), round((win[3] - win[2]) * px)); c = S.cycles; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.adaptive_min_samples = min(16, spp); c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "FAST"; c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.3; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 4; S.render.use_persistent_data = False
def aim(S, win=WIN):
    cam = bpy.data.cameras.new("game"); co = bpy.data.objects.new("game", cam); S.collection.objects.link(co); S.camera = co; co.location = EYE; co.rotation_euler = (Vector((1.65, 0, 1.72)) - EYE).to_track_quat("-Z", "Y").to_euler(); cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36; w = win[1] - win[0]; cam.lens = 36 / w; cam.shift_x = (win[0] + win[1]) / 2 / w; cam.shift_y = (win[2] + win[3]) / 2 / w; return co
def reach(D):      # the part of the picture he ever gets to, dot on dot with the rest
    b, c, z = [dict(np.load(D + f)) for f in ("/skin_body.npz", "/clothes.npz", "/bones.npz")]; H = z["bones"][:, list(z["names"]).index("head")]; R = np.array(tl.place() ); V = np.array((Vector((1.65, 0, 1.72)) - EYE).to_track_quat("-Z", "Y").to_matrix().transposed()); lim = []
    cap = np.array([ts.SKULL + ts.head_dir(a, e) * (ts.ROUND + r) for a in np.linspace(0, 6.3, 24) for e, r in ((0., .03), (.6, .03), (1.5, .02))] + [[x, .14, 1.27] for x in (-.07, .07)] + ([np.array([0, -.072, 1.318]) + .188 * ts.head_dir(a, e) for a in np.linspace(0, 6.3, 24) for e in (0., .6, 1.1, 1.5)] if tl.MOON else [])); held = np.array([[.10, -.50, .42], [-.10, -.50, .42], [-.02, -.47, .22]])
    for k in range(act.WORK + act.LOOK): p = np.concatenate([b["body"][k], b["shoes"][k], c["tee"][k], c["dungarees"][k], cap @ H[k][:3, :3].T + H[k][:3, 3], held]); q = (p @ R[:3, :3].T + R[:3, 3] - np.array(EYE)) @ V.T; t = q[:, :2] / -q[:, 2:]; lim.append(np.r_[t.min(0), t.max(0)])
    lim = np.array(lim); lo, hi = lim[:, :2].min(0), lim[:, 2:].max(0); x0, x1 = int((lo[0] - U0) * PX) - 5, int((hi[0] - U0) * PX) + 6; y0, y1 = int((V1 - hi[1]) * PX) - 5, int((V1 - lo[1]) * PX) + 6; x1 += -(x1 - x0) % 4; y1 += -(y1 - y0) % 4; return x0, y0, x1, y1
def spot(p, co=None):      # where a point of his space lands, in tangents
    e = (Vector((1.65, 0, 1.72)) - EYE).to_track_quat("-Z", "Y").to_matrix().transposed() @ (tl.place() @ Vector(p) - EYE); return e.x / -e.z, e.y / -e.z
VIEWS = {"face": ((.42, -1.35, 1.22), (0, -.22, .93), 18), "front": ((1.1, -2.7, 1.5), (0, -.2, .52), 33), "hands": ((.40, -1.25, 1.12), (0, -.33, .60), 19), "side": ((-2.4, -1.2, 1.0), (0, -.2, .52), 33), "wide": ((1.0, -3.2, 1.9), (0, -.15, .45), 36), "back": ((1.2, 2.2, 1.6), (0, -.1, .7), 26)}
POINTS = (("feet", (0, -.6, 0)), ("cap", (0, -.1, 1.1)), ("basin", (-.62, -.34, .3)), ("sack", (1.08, 0, .3)))
def run(Person=Boy, station=ts.station, reach=reach, views=VIEWS, points=POINTS, corner=(U0, V1, WIDE, HIGH)):
    U0, V1, WIDE, HIGH = corner; WIN = (U0, U0 + WIDE / PX, V1 - HIGH / PX, V1); A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); D = A["dir"]; M = tl.place(); t0 = time.time(); yard = A.get("mode") == "yard"; objs = None
    if yard: tl.balance(S); S.render.film_transparent = False
    if yard:        # yard.blend is open: bring him along
        with bpy.data.libraries.load(os.path.realpath(D + "/dressed.blend")) as (a, b): want = list(a.objects); b.objects = list(want)
        objs = dict(zip(want, b.objects)); [S.collection.objects.link(o) for o in objs.values()]
    boy = Person(D, objs); boy.M = M; still = station() + ([boy.pile] if boy.pile else [])
    for o in still + boy.moving: o.matrix_world = M @ o.matrix_world
    None if yard else tl.hang(S, D + "/raw"); mode = A.get("mode", "all"); view = A.get("view", "game"); px = float(A.get("px", 2343)); spp = int(A.get("spp", 48))
    for n, p in points: print("AT", n, "%.3f %.3f" % spot(p))
    if mode == "layer" and not yard: x0, y0, x1, y1 = reach(D); print("AT box", x0, y0, x1, y1); w = (U0 + x0 / PX, U0 + x1 / PX, V1 - y1 / PX, V1 - y0 / PX); aim(S, w); film(S, spp, px, w, float(A.get("noise", .02))); S.cycles.denoising_prefilter = A.get("pre", "FAST")
    elif view == "game": aim(S, WIN); film(S, spp, px, WIN)
    else:
        e, t, fov = views[view]; cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); S.collection.objects.link(co); S.camera = co; e, t = M @ Vector(e), M @ Vector(t); co.location = e; co.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler(); cam.angle = math.radians(fov); film(S, spp, px, (0, 1, 0, float(A.get("tall", 1))))
    if yard:         # the corner as it is, then with his station and only the shadow of himself, and with full=1 himself as well, to compare
        S.render.use_persistent_data = True; S.cycles.denoising_prefilter = "ACCURATE"; k = int(A["frames"]); boy.show(k); every = boy.moving + boy.tool
        for name, there, seen in (("empty", False, False), ("plate", True, False), ("full", True, True))[:3 if "full" in A else 2]:
            if os.path.exists(A["out"] + name + ".exr"): continue
            [setattr(o, "hide_render", not there) for o in still + every]; [setattr(o, "visible_camera", seen) for o in every]; t1 = time.time(); tl.exr(S, A["out"] + "%s.exr" % name, True); bpy.ops.render.render(write_still=True); print("picture %s in %.0f s (%.0f s in all)" % (name, time.time() - t1, time.time() - t0), flush=True)
        sys.exit(0)
    if mode == "layer":
        S.render.film_transparent = True
        for o in still: o.is_holdout = True
    elif not yard: S.objects["patio"].visible_camera = True
    if A["frames"] == "station":      # where the still things are, to cut them out
        for o in still: o.is_holdout = False
        [setattr(o, "hide_render", True) for o in boy.moving]; aim(S, WIN); film(S, int(A.get("spp", 32)), px, WIN); tl.exr(S, A["out"] + "station.exr"); S.render.image_settings.color_mode = "RGBA"; bpy.ops.render.render(write_still=True); print("picture station"); sys.exit(0)
    if "threads" in A: S.render.threads = int(A["threads"])
    a, _, b = A["frames"].partition(":"); todo = range(int(a), int(b)) if b else [int(q) for q in a.split(",")]
    for k in todo:
        if b and os.path.exists(A["out"] + "%03d.exr" % k): continue        # so that it can be stopped and started again
        boy.show(k); [setattr(o, "is_holdout", False) for o in boy.moving]; t1 = time.time()
        if mode == "layer": tl.exr(S, A["out"] + "%03d.exr" % k); S.render.image_settings.color_mode = "RGBA"
        else: S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = .6; f = S.render.image_settings; f.media_type = "IMAGE"; f.file_format = "PNG"; S.render.filepath = A["out"] + "%03d.png" % k
        bpy.ops.render.render(write_still=True); print("picture %d in %.1f s (%.0f s in all)" % (k, time.time() - t1, time.time() - t0), flush=True)
if __name__ == "__main__" and "timmy_render" in " ".join(sys.argv): run()
