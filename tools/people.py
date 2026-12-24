"""The customers in the queue. Each becomes models/folk_<name>.glb with the parts body, head, eyes, arm_l, arm_r, leg_l, leg_r (and sometimes tail or a
propeller), each turning about its joint, so that src/world/crowd.gd can walk, blink and wave them.
usage: blender -b --factory-startup -P tools/people.py [-- name ... | -- k/n]     (k/n: every n-th figure, to share the work between processes)
Blender's axes: z up, everybody looks towards -y."""
import math, os, random, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Vector, noise
import lib
from lib import Model, PI
lib.PAL.update(denim="3F5F86", check="B23A2C", straw="D9B263", dstraw="A87C38", coatred="B3261E", beret="2B2326", tweed="7A6A4E", dtweed="4F4433", suit="26303F", scarf="E2B23C", parka="3E7A5C", pack="C4622D", knit="C4452F", fur="8A6B4C", lfur="D8C7A6",
    leather="6A4426", trench="B59A6B", dtrench="8C744C", fedora="4A3B2C", coon="77777A", dcoon="2E2C30", lcoon="D6D3CB", dogw="EFE7D8", dogb="9A5B2C", shawl="8E5A8C", cardi="5F8F92", skirt="6B4A5E", spacew="E6E7E3", spaceg="8D969B", alien="7FB65A", lalien="B7DB86", silver="B9C2C6",
    ginger="B4531F", bhair="3A2418", blond="D9A94E", ghair="C9C9C6", lip="B8322E", sock="E9E2D0", tee="3F9BB0", shorts="C9A15A", capr="D8432E", mat="4B8F8C", dsuit="171D28", rwhite="E9E3D3", shirt="F0B432", apron="BE3227", paper="F1EDE2")
KIND = dict.fromkeys(["denim", "coatred", "beret", "tweed", "dtweed", "suit", "dsuit", "parka", "pack", "leather", "trench", "dtrench", "fedora", "shawl", "cardi", "skirt", "spacew", "tee", "shorts", "mat", "sock", "scarf", "rwhite", "shirt", "apron"], 4) | dict.fromkeys(["fur", "lfur", "coon", "dcoon", "lcoon", "dogw", "dogb", "ginger", "bhair", "blond", "ghair", "straw", "dstraw"], 9) \
    | {"check": 10, "knit": 11, "alien": 7, "lalien": 7}
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); N = lambda v: np.asarray(v, float) / max(1e-9, np.linalg.norm(v))
def look(yaw, pitch): return np.array([math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)])      # a direction as seen from the middle of the head
def spline(P, n=4):   # smooth line through points
    P = np.asarray(P, float); Q = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for t in np.arange(n) / n: out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])

class Folk(Model):
    k = 1.
    def _class(s, o, m):
        super()._class(o, m); n = KIND.get(m.rstrip("*!~"))
        if n and not m.endswith(("*", "!", "~")): uv = o.data.uv_layers[0]; a = np.zeros((len(o.data.loops), 2), np.float32); a[:, 0] = n; uv.data.foreach_set("uv", a.ravel())
    def joint(s, part, p): s.pivot(part, Vector(p) * s.k)
    def mesh(s, V, F, mt, part):
        me = bpy.data.meshes.new("x"); me.from_pydata((np.asarray(V, float) * s.k).tolist(), [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("x", me); bpy.context.collection.objects.link(o); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; return s._add(mt, part, None, True, 0)
    def rings(s, R, mt, part, caps=True):   # skin over a list of closed loops
        n = len(R[0]); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(R) - 1) for j in range(n)]
        if caps: F += [tuple(range(n))[::-1], tuple(range((len(R) - 1) * n, len(R) * n))]
        return s.mesh(np.concatenate(R), F, mt, part)
    def ball(s, r, c, mt, part, sc=(1, 1, 1), f=None, seg=20, turn=None):
        d = [[(math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b)) for a in np.arange(seg) / seg * 2 * PI] for b in np.linspace(.0008, PI - .0008, max(8, seg * 5 // 8))]; d = np.array(d); V = np.array([[f(q) for q in x] for x in d]) if f else d * r * np.array(sc)
        if turn is not None: V = V @ np.array(turn).T
        return s.rings(list(V + np.array(c)), mt, part)
    def lathe(s, prof, c, mt, part, sx=1., sy=1., seg=36, warp=None, n=4):
        P = spline(prof, n) if n else np.array(prof, float); a = np.arange(seg) / seg * 2 * PI; R = []
        for r, z in P: V = np.stack([np.cos(a) * r * sx, np.sin(a) * r * sy, np.full(seg, z)], 1); R.append((warp(V, a, r, z) if warp else V) + np.array(c))
        return s.rings(R, mt, part)
    def tube(s, P, r, mt, part, seg=14, n=5, flat=1.):
        P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),)); Q = spline(np.c_[P, r], n); C, rr = Q[:, :3], np.maximum(Q[:, 3], 1e-4); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; u = N(np.cross(T[0], [.13, .97, .2])); a = np.arange(seg) / seg * 2 * PI; R = []
        def loop(c, t, rad): w = np.cross(t, u); return c + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w * flat) * rad
        for b in (1.45, 1.1, .75, .38): R.append(loop(C[0] - T[0] * rr[0] * math.sin(b), T[0], rr[0] * math.cos(b)))
        for i in range(len(C)): u = N(u - T[i] * (u @ T[i])); R.append(loop(C[i], T[i], rr[i]))
        for b in (.38, .75, 1.1, 1.45): R.append(loop(C[-1] + T[-1] * rr[-1] * math.sin(b), T[-1], rr[-1] * math.cos(b)))
        return s.rings(R, mt, part)
    def brick(s, size, c, mt, part, rot=None, bevel=.02): return s.box(tuple(v * s.k for v in size), tuple(v * s.k for v in c), mt, part, rot, bevel * s.k)
    def hoop(s, R, r, c, mt, part, rot=None, scale=None, v=36): return s.ring(R * s.k, r * s.k, tuple(x * s.k for x in c), mt, part, rot, v, scale)
    def say(s, t, c, size, mt, part): return s.text(t, tuple(x * s.k for x in c), size * s.k, mt, part, .004)

    # -------------------------------------------------- a body
    def trunk(s, prof, mt, sy=.80, seg=40, folds=0, part="body"):
        """prof: (radius, height) from the hem up. Returns the surface: (angle from the front, height, outwards) -> point"""
        P = spline(prof, 4); zs, rs = P[:, 1], P[:, 0]; lo = zs[0]; o = np.argsort(zs, kind="stable")
        R = lambda a, z: np.interp(z, zs[o], rs[o]) * (1 + (.045 * folds * math.cos(a * 9 + 1) * float(sm(lo + .42, lo, z)) if folds else 0))
        s.lathe(prof, (0, 0, 0), mt, part, 1, sy, seg, (lambda V, a, r, z: V * np.c_[(1 + .045 * folds * np.cos((a + PI / 2) * 9 + 1) * sm(lo + .42, lo, z))[:, None].repeat(2, 1), np.ones(len(a))]) if folds else None)
        return lambda a, z, out=0.: np.array([math.sin(a) * (R(a, z) + out), -math.cos(a) * (R(a, z) + out) * sy, z])
    def band(s, S, path, w, th, mt, part="body", n=6, closed=False):
        """a ribbon lying on the surface S along (angle, height) points: belts, straps, sashes, lapels, zips"""
        Q = spline(path, n) if len(path) > 2 or n else np.array(path, float); C = np.array([S(a, z) for a, z in Q]); T = np.gradient(C, axis=0); R = []; w = np.interp(np.linspace(0, 1, len(Q)), np.linspace(0, 1, np.size(w)), np.atleast_1d(w))
        for i, (a, z) in enumerate(Q):
            e = 1e-3; nr = N(np.cross(S(a + e, z) - S(a - e, z), S(a, z + e) - S(a, z - e))); nr = nr if nr @ np.array([math.sin(a), -math.cos(a), 0]) > 0 else -nr; b = N(np.cross(nr, T[i])) * w[i] / 2
            R.append(np.array([C[i] - b * 1.02 - nr * .02, C[i] - b + nr * th * .6, C[i] - b * .8 + nr * th, C[i] + b * .8 + nr * th, C[i] + b + nr * th * .6, C[i] + b * 1.02 - nr * .02]))
        if closed: R[-1] = R[0]
        return s.rings(R, mt, part, not closed)
    def button(s, S, a, z, mt="black", r=.018, part="body"): p = S(a, z, .012); s.ball(r, p, mt, part, (1, .55, 1), seg=12)
    def arms(s, sleeve, skin, x=.215, z=1.165, r=(.088, .078, .066), cuff=None, glove=None, bare=0., out=.10, only=None):
        for sx, n in ((-1, "arm_r"), (1, "arm_l")):
            if only and n != only: continue
            s.joint(n, (sx * x, 0, z)); E = np.array([sx * (x + out), .015, z - .25]); W = np.array([sx * (x + out - .015), -.085, z - .47]); A = np.array([sx * x, 0, z])
            if bare: M = A + (E - A) * bare; s.tube([A, M], (r[0], r[1] * 1.04), sleeve, n); s.tube([A + (E - A) * bare * .7, E, W], (r[1] * .78, r[1] * .74, r[2] * .78), skin, n)
            else: s.tube([A, E, W], r, sleeve, n)
            d = N(W - E); h = W + d * .055; hand = glove or skin
            if cuff: s.tube([W - d * .02, W + d * .012], r[2] * 1.16, cuff, n)
            s.ball(.062, h, hand, n, (.72, .92, 1.12), seg=16); s.tube([h + [-sx * .022, -.035, .012], h + [-sx * .040, -.070, -.012]], (.021, .018), hand, n, 10, 3)
            for i in range(3): s.tube([h + [sx * (.012 - i * .004), -.032 + i * .030, -.035], h + [-sx * .012, -.040 + i * .030, -.088]], (.021, .017), hand, n, 10, 3)
    def legs(s, mt, shoe, x=.115, z=.66, r=(.115, .085, .070), sole="black", bare=None, big=1.):
        for sx, n in ((-1, "leg_r"), (1, "leg_l")):
            s.joint(n, (sx * x, 0, z)); X = sx * x
            if bare: s.tube([(X, 0, z), (X, 0, z * .56)], (r[0], r[1] * 1.2), mt, n); s.tube([(X, 0, z * .6), (X, 0, .12)], (r[1] * .72, r[2] * .72), bare, n)
            else: s.tube([(X, 0, z), (X, -.012, z * .5), (X, 0, .13)], r, mt, n)
            f = lambda d: np.array([d[0] * .074 * (1 + .12 * (d[1] < 0)), d[1] * (.135 if d[1] < 0 else .088), max(d[2] * .082, -.045)]) * big; s.ball(1, (X, -.035, .070 * big), shoe, n, f=f, seg=24)
            s.ball(1, (X, -.035, .022), sole, n, f=lambda d: np.array([d[0] * .080 * (1 + .12 * (d[1] < 0)), d[1] * (.142 if d[1] < 0 else .094), np.clip(d[2] * .05, -.022, .014)]) * [big, big, 1], seg=24)

    # -------------------------------------------------- a head
    def skull(s, z, r, skin, cheek=.07, wide=.93, tall=1.04, neck=True):
        c = np.array([0, 0, z]); H = lambda d: np.array([d[0] * r * wide * (1 + cheek * math.exp(-((d[2] + .32) / .36) ** 2)), d[1] * r * .91, d[2] * r * tall]); s.joint("head", (0, .01, z - r * .92)); s.joint("eyes", (0, -r * .85, z - .01))
        s.ball(1, c, skin, "head", f=H, seg=44); s.c, s.H, s.r = c, H, r
        if neck: s.tube([(0, .01, z - r * 1.12), (0, .01, z - r * .7)], (r * .34, r * .36), skin, "head")
        return s
    def at(s, yaw, pitch, k=1.): return s.c + s.H(look(yaw, pitch)) * k
    def patch(s, yaw, pitch, ru, rv, th, mt, part="head", tilt=0., n=5, seg=20):   # a thin pad moulded onto the face
        d = look(yaw, pitch); u = N(np.cross([0, 0, 1], d)); v = np.cross(d, u); u, v = u * math.cos(tilt) + v * math.sin(tilt), v * math.cos(tilt) - u * math.sin(tilt); R = []
        for q in np.linspace(1, .03, n + 1) ** 1.: R.append(np.array([s.c + s.H(N(d + u * math.cos(a) * q * ru + v * math.sin(a) * q * rv)) * (1 + th * math.sqrt(max(0, 1 - q * q)) - .012 * (q > .99)) for a in np.arange(seg) / seg * 2 * PI]))
        return s.rings(R, mt, part)
    def line(s, pts, r, mt, part="head", k=1.005, n=5): return s.tube([s.at(a, b, k) for a, b in pts], r, mt, part, 8, n)
    def eyes(s, yaw=.33, pitch=.0, r=.036, tall=1.25, lids=None):
        for sx in (-1, 1):
            p = s.at(sx * yaw, pitch, .985); s.ball(r, p, "black", "eyes", (.92, .55, tall), seg=18); s.ball(r * .30, p + [r * .22, -r * .50, r * .48], "white!", "eyes", seg=10)
    def face(s, skin, brow="bhair", nose=(.040, .9, .95), smile=.22, lip="dbrown", ears=True, blush=True, angry=0., browr=.012, eye=.036, up=0.):
        s.eyes(r=eye)
        for sx in (-1, 1):
            if brow: s.line([(sx * .20, .245 - angry * .06 + up), (sx * .34, .285 + up), (sx * .47, .225 + angry * .03 + up)], (browr * .85, browr, browr * .55), brow, k=1.012)
            if blush: s.patch(sx * .60, -.235, .155, .115, .012, "blush" if skin != "skin3" else "lip")
            if ears: q = s.at(sx * (PI / 2 + .06), -.04, .97); s.ball(s.r * .215, q, skin, "head", (.42, .72, 1.05), seg=16); s.ball(s.r * .13, q + [sx * s.r * .07, -s.r * .05, 0], "blush", "head", (.25, .6, 1.), seg=12)
        if nose: s.ball(nose[0], s.at(0, -.10, 1.03), skin, "head", (1, nose[1], nose[2]), seg=18)
        if smile: s.line([(-smile, -.325), (-smile * .5, -.385), (0, -.405), (smile * .5, -.385), (smile, -.325)], (.006, .009, .010, .009, .006), lip, k=1.0, n=4)
    def hair(s, mt, line=((-1, -.62), (-.25, -.42), (.30, .22), (1, .58)), vol=1.075, ridges=.016, nf=26, seed=0, puff=None, part="head"):
        """hair is a second skull that dips under the first where the face shows"""
        xs, ys = zip(*line)
        def f(d):
            a = math.atan2(d[0], -d[1]); front = -d[1] / max(1e-6, math.hypot(d[0], d[1])); w = noise.noise(Vector((a * 1.7 + seed, d[2] * 1.2, seed))); on = float(sm(-.05, .06, d[2] - np.interp(front, xs, ys) - .05 * w))
            return s.H(d) * (.93 + (vol - .93 + (puff(d, front) if puff else 0) + ridges * math.sin(a * nf + w * 5) * math.sqrt(max(0, 1 - d[2] ** 2)) + .02 * w) * on)
        s.ball(1, s.c, mt, part, f=f, seg=72)
    def brim(s, z, R, mt, part="head", th=.012, r0=.2, curl=0., sx=1., sy=1., tilt=0., wave=0.):   # hat brim: a disc with a hole, curled at the sides
        def w(V, a, r, zz): t = np.clip((r - r0) / max(1e-6, R - r0), 0, 1); V[:, 2] += curl * t ** 2 * np.cos(a) ** 2 - abs(curl) * .4 * t ** 2 * np.sin(a) ** 2 + wave * t * np.sin(a * 5 + 1) + tilt * V[:, 1]; return V
        s.lathe([(r0 * .8, z), (R * .7, z + th * .2), (R - th, z), (R, z + th), (R - th, z + th * 2), (R * .7, z + th * 2.1), (r0 * .8, z + th * 2)], (0, 0, 0), mt, part, sx, sy, 48, w, 3)
lib.PAL["blush"] = "E39A86"
R = {}
def folk(f): R[f.__name__] = f; return f
BODY = lambda b=0., hem=.60: [(.02, hem), (.19, hem), (.235 + .05 * b, hem + .05), (.248 + .11 * b, .80), (.242 + .09 * b, .94), (.235 + .03 * b, 1.07), (.215, 1.17), (.160, 1.255), (.095, 1.30), (.080, 1.33)]
COAT = lambda hem=.34, fl=.0, b=0.: [(.02, hem + .01), (.24 + fl, hem), (.262 + fl, hem + .012), (.250 + fl * .7, hem + .16), (.236 + fl * .2 + .03 * b, .74), (.226 + .07 * b, .90), (.236 + .04 * b, 1.05), (.225, 1.16), (.168, 1.25), (.100, 1.30), (.085, 1.33)]
def collar(m, mt, r=.105, z=1.285, h=.07, op=.6, part="body", flare=.05, sy=.95):   # turned-up collar, open at the throat
    A = np.linspace(op / 2, 2 * PI - op / 2, 33); P = [(r, z - .03), (r + flare * .4, z + h * .55), (r + flare, z + h), (r + flare + .016, z + h - .006), (r + flare * .4 + .022, z + h * .5), (r + .03, z - .035)]
    m.rings([np.array([(math.sin(a) * q, -math.cos(a) * q * sy, zz) for q, zz in P]) for a in A], mt, part)

@folk
def farmer(m):
    m.legs("denim", "leather"); S = m.trunk(BODY(.75), "check", .86); m.arms("check", "skin1", r=(.090, .084, .074), cuff="check")
    m.band(S, [(a, .665) for a in np.linspace(-PI, PI, 25)], .19, .014, "denim", closed=True, n=2); m.band(S, [(0, .73), (0, .85), (0, 1.0)], (.34, .33, .27), .020, "denim"); m.band(S, [(0, .84), (0, .92)], .16, .028, "denim", n=3)
    for sx in (-1, 1): m.band(S, [(sx * .52, .98), (sx * .62, 1.12), (sx * .95, 1.215), (sx * 2.2, 1.16), (sx * 2.7, .92), (sx * 2.85, .72)], .055, .020, "denim"); m.button(S, sx * .52, .985, "gold*", .024)
    m.skull(1.575, .285, "skin1", .10); m.face("skin1", "ginger", (.050, 1.0, .95), .24, browr=.017); m.hair("ginger", seed=2)
    m.hair("ginger", ((-1, 2), (-.1, 2), (.0, -.1), (.25, -.35), (1, -.52)), 1.0) if False else None
    m.ball(1, m.c, "ginger", "head", f=lambda d: m.H(d) * (.93 + .15 * float(sm(.02, -.06, d[2] + .16 + .30 * max(0, -d[1]) - .0)) * float(sm(-.15, .1, -d[1])) + .012 * math.sin(math.atan2(d[0], -d[1]) * 30)), seg=64)     # a round beard
    m.line([(-.20, -.40), (0, -.46), (.20, -.40)], .010, "dbrown", k=1.10)
    m.brim(1.715, .47, "straw", curl=.07, r0=.24, wave=.010, tilt=-.10); m.lathe([(.272, 1.70), (.262, 1.80), (.235, 1.90), (.15, 1.935), (.02, 1.925)], (0, .01, 0), "straw", "head"); m.lathe([(.276, 1.725), (.280, 1.745), (.274, 1.785), (.262, 1.79)], (0, .01, 0), "coatred", "head")
    m.tube([m.at(.16, -.36, 1.04), m.at(.30, -.36, 1.45), m.at(.36, -.30, 1.75)], (.006, .005, .004), "dstraw", "head", 8); [m.ball(.014, m.at(.36 + i * .012, -.30 + i * .03, 1.75 + i * .05), "straw", "head", (1, 1, 1.7), seg=8) for i in range(4)]
@folk
def lady(m):
    m.legs("black", "black", r=(.080, .066, .050), big=.88); S = m.trunk(COAT(.36, .115), "coatred", .84, folds=1); m.arms("coatred", "skin2", x=.200, r=(.080, .072, .064), cuff="beret", glove="beret")
    m.band(S, [(a, .845) for a in np.linspace(-PI, PI, 25)], .062, .018, "beret", closed=True, n=2); p = S(0, .845, .026); m.brick((.085, .018, .075), p, "gold*", "body", bevel=.008); m.brick((.050, .022, .042), p, "beret", "body", bevel=.004)
    m.band(S, [(.05, 1.24), (.05, .62), (.06, .40)], .012, .008, "beret"); [m.button(S, .17, z, "gold*", .020) for z in (1.10, .97, .72, .60)]
    for sx in (-1, 1): m.band(S, [(sx * .10, 1.02), (sx * .30, 1.15), (sx * .75, 1.255)], (.03, .11, .09), .024, "coatred")
    collar(m, "beret", .098, 1.27, .055, .9); m.skull(1.575, .275, "skin2", .06, .92); m.face("skin2", "bhair", (.030, .9, .9), 0, browr=.009, up=.02)
    m.patch(0, -.375, .115, .058, .030, "lip"); m.line([(-.10, -.365), (0, -.378), (.10, -.365)], .004, "dred", k=1.024)
    m.hair("bhair", ((-1, -.98), (.12, -.92), (.42, -.12), (.62, .30), (1, .50)), 1.10, .010, 34, 5, lambda d, f: .13 * float(sm(.2, -.55, d[2])) * float(sm(.75, .2, f)))
    for sx in (-1, 1): m.ball(.024, m.at(sx * 1.05, -.42, 1.10), "white", "head", seg=12)
    m.lathe([(.02, 1.76), (.26, 1.752), (.305, 1.79), (.29, 1.845), (.18, 1.885), (.02, 1.89)], (.055, .03, 0), "beret", "head", warp=lambda V, a, r, z: V + np.c_[0 * a, 0 * a, V[:, 0] * -.20]); m.tube([(.055, .03, 1.88), (.065, .03, 1.925)], (.012, .009), "beret", "head", 8, 2)
    m.brick((.20, .085, .15), (.315, -.09, .565), "beret", "arm_l", bevel=.025); m.tube([(.245, -.09, .63), (.265, -.09, .72), (.315, -.09, .745), (.365, -.09, .72), (.385, -.09, .63)], .010, "gold*", "arm_l", 8); m.ball(.018, (.315, -.137, .60), "gold*", "arm_l", seg=10)
@folk
def kid(m):
    m.k = .76; m.legs("shorts", "capr", r=(.120, .100, .072), bare="skin1", sole="white", big=1.12); S = m.trunk(BODY(.25), "tee", .84); m.arms("tee", "skin1", r=(.090, .086, .074), bare=.55)
    for z in (.74, .90, 1.06): m.band(S, [(a, z) for a in np.linspace(-PI, PI, 25)], .062, .005, "sock", closed=True, n=2)
    for sx in (-1, 1): m.tube([(sx * .115, 0, .20), (sx * .115, 0, .30)], .066, "sock", "leg_l" if sx > 0 else "leg_r", n=2); m.band(S, [(sx * .60, .74), (sx * .62, 1.05), (sx * .95, 1.215), (sx * 1.9, 1.20)], .050, .024, "pack")
    m.ball(1, (0, .285, .97), "pack", "body", f=lambda d: np.sign(d) * np.abs(d) ** .72 * [.19, .12, .235], seg=28); m.ball(1, (0, .385, .87), "scarf", "body", f=lambda d: np.sign(d) * np.abs(d) ** .72 * [.13, .05, .10], seg=20)
    m.skull(1.60, .325, "skin1", .12); m.face("skin1", "blond", (.036, .9, .9), 0, eye=.046, browr=.012); m.patch(0, -.42, .20, .125, .010, "dred"); m.patch(0, -.355, .125, .030, .018, "white"); m.patch(0, -.485, .10, .045, .020, "blush")
    for i, (a, b) in enumerate([(.34, -.20), (.42, -.27), (.50, -.19), (.27, -.28)]): [m.patch(sx * a, b, .017, .017, .010, "dogb", seg=8, n=2) for sx in (-1, 1)]
    m.hair("blond", ((-1, -.50), (-.25, -.30), (.30, .20), (1, .40)), 1.085, .028, 17, 3)
    m.ball(1, m.c + [0, .012, .035], "capr", "head", f=lambda d: m.H(d) * (.92 + .20 * float(sm(.16, .24, d[2]))), seg=48); m.brim(1.70, .30, "scarf", r0=.10, sx=.95, sy=.9, th=.011) if False else m.lathe([(.02, 0), (.20, .0), (.225, .008), (.20, .018), (.02, .020)], (0, -.30, 1.695), "scarf", "head", 1.0, .82, 36, lambda V, a, r, z: V + np.c_[0 * a, 0 * a, -.9 * V[:, 0] ** 2 + .10 * V[:, 1]])
    for i in range(6): m.line([(i * PI / 3 + .52, .30), (i * PI / 3 + .52, .85), (i * PI / 3 + .52, 1.35)], .009, "scarf", k=1.125)
    m.tube([(0, .012, 1.98), (0, .012, 2.07)], .014, "scarf", "head", 8, 2); m.joint("spiny_prop", (0, .012, 2.075)); [m.ball(1, (sx * .095, .012, 2.075), mt, "spiny_prop", f=lambda d, sx=sx: np.array([d[0] * .10, d[1] * .034, d[2] * .008 + d[1] * sx * .018]), seg=20) for sx, mt in ((-1, "tee"), (1, "scarf"))]; m.ball(.022, (0, .012, 2.078), "capr", "spiny_prop", seg=12)
@folk
def mayor(m):
    m.legs("dsuit", "black", r=(.110, .084, .070)); S = m.trunk(BODY(1.25, .56), "suit", .90); m.arms("suit", "skin1", x=.225, r=(.092, .084, .072), cuff="white", glove=None)
    m.band(S, [(0, .70), (0, .95), (0, 1.26)], (.03, .16, .11), .012, "white"); m.band(S, [(0, .66), (0, .86), (0, 1.0)], (.20, .20, .05), .018, "tweed"); [m.button(S, 0, z, "gold*", .017) for z in (.72, .81, .90)]
    for sx in (-1, 1): m.band(S, [(sx * .17, .80), (sx * .30, 1.02), (sx * .52, 1.22)], (.03, .115, .07), .026, "dsuit"); m.tube([(sx * .02, -.215, 1.235), (sx * .085, -.215, 1.245)], (.014, .034), "coatred", "body", 12, 3, .55)
    m.ball(.020, (0, -.222, 1.238), "coatred", "body", seg=10)
    m.band(S, [(-.95, 1.21), (-.55, 1.06), (-.2, .955), (0, .935), (.2, .955), (.55, 1.06), (.95, 1.21)], .038, .036, "gold*"); m.ball(.062, S(0, .905, .050), "gold*", "body", (1, .32, 1), seg=24); m.ball(.034, S(0, .905, .070), "coatred", "body", (1, .3, 1), seg=16)
    m.skull(1.575, .292, "skin1", .13, .95); m.face("skin1", "ghair", (.052, 1., .95), .14, browr=.019, up=.03); m.hair("ghair", ((-1, -.60), (-.25, -.42), (.18, .05), (.45, 1.2), (1, 1.4)), 1.085, .012, 30, 7)
    for sx in (-1, 1): m.line([(0, -.235), (sx * .18, -.27), (sx * .38, -.24), (sx * .50, -.12)], (.024, .034, .020, .006), "ghair", k=1.045)
    q = m.at(.33, .0, 1.05); m.hoop(.062, .007, q, "gold*", "head", (PI / 2, 0, .30)); m.tube([q + [.055, .01, -.03], q + [.085, .04, -.16], (.16, -.215, 1.27)], .004, "gold*", "head", 6)
    m.brim(1.775, .355, "dsuit", curl=.055, r0=.2); m.lathe([(.225, 1.77), (.222, 1.86), (.225, 2.02), (.240, 2.10), (.232, 2.112), (.02, 2.115)], (0, .0, 0), "dsuit", "head", n=3); m.lathe([(.226, 1.79), (.232, 1.80), (.230, 1.86), (.222, 1.866)], (0, 0, 0), "coatred", "head", n=2)
@folk
def hiker(m):
    m.legs("dtweed", "leather", r=(.112, .088, .078), big=1.15); S = m.trunk(BODY(.30, .57), "parka", .86); m.arms("parka", "skin3", r=(.098, .090, .078), cuff="dtweed")
    m.band(S, [(0, 1.22), (0, .90), (0, .60)], .020, .012, "scarf"); [m.band(S, [(a, z) for a in np.linspace(-PI, PI, 25)], .010, .004, "dgreen", closed=True, n=2) for z in (.74, .90, 1.06)]
    for sx in (-1, 1): m.band(S, [(sx * .75, .72), (sx * .62, 1.0), (sx * .90, 1.215), (sx * 1.9, 1.20)], .058, .026, "dtweed"); m.brick((.10, .03, .11), S(sx * .62, .74, .012), "parka", "body", (0, 0, sx * .5), .012)
    m.band(S, [(-.62, .985), (0, .975), (.62, .985)], .026, .026, "dtweed"); m.brick((.05, .02, .035), S(0, .975, .034), "black", "body", bevel=.006)
    q = lambda a: lambda d: np.sign(d) * np.abs(d) ** .70 * a; m.ball(1, (0, .36, 1.06), "pack", "body", f=q([.235, .165, .36]), seg=32); m.ball(1, (0, .37, 1.40), "dtweed", "body", f=q([.225, .165, .09]), seg=24); m.ball(1, (0, .52, .92), "pack", "body", f=q([.16, .07, .14]), seg=24)
    m.tube([(-.32, .36, 1.545), (.32, .36, 1.545)], .092, "mat", "body", 20); [m.hoop(.095, .012, (x, .36, 1.545), "dtweed", "body", (0, PI / 2, 0)) for x in (-.17, .17)]; m.ball(.075, (.27, .33, .86), "steel*", "body", (.8, .8, 1.3)); m.tube([(.27, .33, .95), (.27, .33, .985)], .026, "black", "body", 10, 2)
    m.lathe([(.12, 1.235), (.165, 1.25), (.178, 1.29), (.160, 1.335), (.10, 1.35)], (0, 0, 0), "scarf", "body", 1, .95, warp=lambda V, a, r, z: V + np.c_[0 * a, 0 * a, .012 * np.sin(a * 3)]); m.tube([(.07, -.165, 1.27), (.095, -.225, 1.13), (.085, -.238, 1.00)], (.045, .050, .055), "scarf", "body", 14, 4, .45)
    m.skull(1.585, .280, "skin3", .08); m.face("skin3", "bhair", (.044, 1., .85), .24, browr=.014); m.ball(1, m.c, "bhair", "head", f=lambda d: m.H(d) * (.94 + .082 * float(sm(.03, -.05, d[2] + .20 + .22 * max(0, -d[1]))) * float(sm(-.35, -.1, -d[1]))), seg=56); m.line([(-.17, -.355), (0, -.41), (.17, -.355)], .013, "blush", k=1.035)
    m.ball(1, m.c + [0, .01, .03], "knit", "head", f=lambda d: m.H(d) * (.90 + .24 * float(sm(.10, .22, d[2])) + .004 * math.cos(math.atan2(d[0], d[1]) * 36)), seg=72); m.lathe([(.262, 1.63), (.305, 1.64), (.315, 1.675), (.305, 1.715), (.265, 1.725)], (0, .01, 0), "sock", "head", .98, .97, 72); m.ball(1, (0, .02, 1.945), "sock", "head", f=lambda d: d * (.075 + .014 * noise.noise(Vector(d * 7))), seg=28)
@folk
def viking(m):
    m.legs("dtweed", "leather", r=(.128, .100, .086), big=1.18); S = m.trunk(BODY(.85, .46), "leather", .90); m.arms("skin1", "skin1", x=.245, r=(.108, .094, .080))
    for sx, n in ((-1, "arm_r"), (1, "arm_l")): m.lathe([(.083, 0), (.090, .02), (.092, .10), (.086, .115)], (sx * .333, -.050, .755), "leather", n, n=2)
    for z in (.62, .78, .94): m.band(S, [(a, z) for a in np.linspace(-PI, PI, 25)], .016, .006, "dbrown", closed=True, n=2); [m.button(S, a, z - .07, "steel*", .017) for a in np.linspace(-1.2, 1.2, 7)]
    m.band(S, [(a, .70) for a in np.linspace(-PI, PI, 25)], .085, .020, "dbrown", closed=True, n=2); m.ball(.075, S(0, .70, .022), "gold*", "body", (1, .32, 1), seg=24); m.hoop(.045, .008, S(0, .70, .046), "gold*", "body", (PI / 2, 0, 0))
    m.ball(1, (0, .02, 1.20), "fur", "body", f=lambda d: d * [.335, .245, .115] * (1 + .10 * noise.noise(Vector(d * 6)) + .05 * math.sin(math.atan2(d[1], d[0]) * 23 + d[2] * 5)), seg=64)
    m.skull(1.60, .295, "skin1", .10, .95); m.face("skin1", "ginger", (.058, 1., .9), 0, browr=.024, angry=.6); m.hair("ginger", ((-1, -.95), (-.1, -.80), (.22, .0), (1, .50)), 1.09, .022, 22, 4)
    m.ball(1, m.c, "ginger", "head", f=lambda d: m.H(d) * (.93 + .17 * float(sm(.02, -.06, d[2] + .13 + .26 * max(0, -d[1]))) * float(sm(-.2, .05, -d[1])) + .016 * math.sin(math.atan2(d[0], -d[1]) * 26)), seg=72)
    for sx in (-1, 1):
        m.line([(0, -.22), (sx * .20, -.27), (sx * .40, -.36), (sx * .46, -.52)], (.030, .040, .030, .012), "ginger", k=1.08); P = [(sx * .10, -.27, 1.34), (sx * .115, -.315, 1.22), (sx * .11, -.330, 1.08)]
        for i in range(5): t = i / 4; m.ball(.046 - .004 * i, spline(P, 8)[int(t * 16)], "ginger", "head", (1, .85, .9), seg=16)
        m.tube([(sx * .11, -.330, 1.052), (sx * .11, -.330, 1.03)], .028, "gold*", "head", 12, 2); m.ball(.026, (sx * .11, -.330, .995), "ginger", "head", (1, 1, 1.4), seg=12)
        m.tube([(sx * .24, .0, 1.80), (sx * .37, .0, 1.86), (sx * .435, -.01, 1.98), (sx * .42, -.03, 2.12)], (.060, .050, .034, .008), "rwhite", "head", 18); m.tube([(sx * .235, 0, 1.797), (sx * .265, 0, 1.812)], .070, "gold*", "head", 18, 2)
    m.ball(1, m.c + [0, .005, .02], "steel*", "head", f=lambda d: m.H(d) * (.90 + .24 * float(sm(.24, .32, d[2]))), seg=52); m.lathe([(.285, 1.685), (.312, 1.69), (.314, 1.735), (.285, 1.745)], (0, .005, 0), "gold*", "head", .98, .96, 48, n=2); m.line([(PI, .35), (PI, 1.2), (0, 1.35), (0, .35)], .016, "gold*", k=1.15); m.tube([(0, -.305, 1.70), (0, -.325, 1.60)], (.022, .018), "gold*", "head", 10, 3, .5)
@folk
def baron(m):
    m.legs("dsuit", "black", r=(.095, .076, .062)); S = m.trunk(COAT(.27, .06), "trench", .84, folds=.6); m.arms("trench", "skin1", r=(.088, .080, .072), cuff="dtrench", glove="black")
    m.band(S, [(a, .84) for a in np.linspace(-PI, PI, 25)], .062, .018, "dtrench", closed=True, n=2); m.brick((.078, .016, .078), S(.10, .84, .026), "gold*", "body", bevel=.008); m.brick((.050, .020, .050), S(.10, .84, .028), "dtrench", "body", bevel=.004); m.tube([S(.22, .83, .02), S(.30, .74, .03), S(.27, .66, .03)], (.026, .028, .028), "dtrench", "body", 10, 4, .35)
    m.band(S, [(.04, 1.2), (.04, .60), (.05, .30)], .012, .008, "dtrench"); [m.button(S, sx * .28, z, "dbrown", .020) for z in (1.06, .95, .70, .58) for sx in (-1, 1)]
    for sx in (-1, 1): m.band(S, [(sx * .10, 1.0), (sx * .34, 1.14), (sx * .80, 1.25)], (.03, .13, .10), .026, "trench")
    collar(m, "trench", .115, 1.27, .15, .95, flare=.075); m.skull(1.60, .272, "skin1", .04, .90, 1.10); m.face("skin1", None, (.046, 1.5, .85), .10, blush=True); m.hair("bhair", seed=9)
    for sx in (-1, 1):
        m.patch(sx * .35, .02, .235, .175, .055, "black", "head"); m.line([(sx * .55, .05), (sx * 1.0, .06), (sx * 1.45, .0)], .009, "black", k=1.03)
        m.tube([m.at(0, -.235, 1.05), m.at(sx * .22, -.29, 1.10), m.at(sx * .50, -.24, 1.20), m.at(sx * .74, -.05, 1.34), m.at(sx * .76, .12, 1.36), m.at(sx * .66, .14, 1.30)], (.026, .044, .032, .018, .012, .006), "bhair", "head", 14)
    m.line([(-.14, .06), (0, .085), (.14, .06)], .010, "black", k=1.05); m.line([(-.05, -.39), (.03, -.40), (.13, -.36)], .009, "dbrown", k=1.0) if False else None
    m.brim(1.765, .40, "fedora", curl=.050, r0=.22, tilt=.10); m.lathe([(.248, 1.755), (.240, 1.84), (.215, 1.925), (.13, 1.945), (.02, 1.915)], (0, .005, 0), "fedora", "head", .94, 1.04); m.lathe([(.250, 1.775), (.256, 1.785), (.250, 1.835), (.240, 1.842)], (0, .005, 0), "black", "head", .95, 1.05, n=2)
def coonhead(m, c, r, part, eyes, hat=False):
    m.c = np.array(c, float); m.r = r; m.H = lambda d: np.array([d[0] * r * 1.06 * (1 + .16 * math.exp(-((d[2] + .25) / .35) ** 2)), d[1] * r * .92, d[2] * r * .92]) * (1 + .02 * math.sin(math.atan2(d[0], d[2]) * 19)); m.ball(1, m.c, "coon", part, f=m.H, seg=52)
    for sx in (-1, 1):
        m.patch(sx * .46, .32, .34, .13, .030, "lcoon", part, sx * -.25); m.patch(sx * .46, .02, .42, .20, .045, "dcoon", part, sx * -.32); m.patch(sx * .95, -.32, .30, .20, .035, "lcoon", part)
        q = m.at(sx * .75, .85, .96) + [0, r * .12, 0]; m.ball(1, q, "dcoon", part, f=lambda d: np.array([d[0] * .27, d[1] * .12, d[2] * .34]) * r, seg=20); m.ball(1, q + [0, -r * .075, -r * .02], "lcoon", part, f=lambda d: np.array([d[0] * .16, d[1] * .08, d[2] * .22]) * r, seg=16)
        p = m.at(sx * .40, .03, 1.045); m.ball(r * .125, p, "black", eyes, (.95, .6, 1.15), seg=16); m.ball(r * .040, p + [r * .03, -r * .072, r * .055], "white!", eyes, seg=8)
        for i in range(3): m.tube([m.at(sx * .30, -.34 + i * .06, 1.28), m.at(sx * (.75), -.38 + i * .14, 1.62)], (.004, .002), "white", part, 6, 2)
    m.ball(1, m.at(0, -.28, .98), "lcoon", part, f=lambda d: np.array([d[0] * .36, d[1] * .44 if d[1] < 0 else d[1] * .2, d[2] * .27]) * r, seg=28); m.ball(r * .125, m.at(0, -.16, 1.44), "black", part, (1.15, .8, .8), seg=16); m.line([(-.16, -.46), (0, -.42), (.16, -.46)], r * .022, "dcoon", part, 1.36)
@folk
def raccoons(m):
    m.legs("coon", "dcoon", x=.10, z=.40, r=(.085, .070, .060), sole="dcoon", big=.85); S = m.trunk(COAT(.24, .10, 1.2), "trench", .92, folds=.8); m.arms("trench", "dcoon", x=.215, r=(.086, .080, .074), cuff="dtrench", glove="dcoon")
    for z in (1.10, .54, .42): m.button(S, .16 if z > 1 else .11, z, "dbrown", .022)
    m.band(S, [(.04, 1.22), (.04, 1.06), (.04, .98)], .012, .008, "dtrench"); m.band(S, [(.0, .64), (.0, .45), (.0, .27)], .012, .008, "dtrench")
    for sx in (-1, 1): m.band(S, [(sx * .10, 1.06), (sx * .34, 1.16), (sx * .80, 1.25)], (.03, .12, .10), .026, "trench")
    m.joint("nod_mid", (0, -.10, .80)); m.lathe([(.02, .0), (.150, .0), (.165, .012), (.150, .026), (.02, .028)], (0, 0, 0), "dtrench", "body", 1, 1.12, 32, lambda V, a, r, z: np.c_[V[:, 0], 0 * a - z - .262, V[:, 1] + .80], 2)
    coonhead(m, (0, -.215, .80), .150, "nod_mid", "nod_mid"); [m.ball(.034, (sx * .105, -.330, .665), "dcoon", "body", (1, .8, .8), seg=14) for sx in (-1, 1)]
    T = spline([(0, .16, .42), (.10, .34, .34), (.24, .46, .42), (.30, .50, .62), (.24, .52, .76)], 10); m.joint("tail", (0, .18, .42)); n = len(T)
    for i in range(7): a = int(i * (n - 1) / 7); b = int((i + 1) * (n - 1) / 7); w = lambda t: .040 + .060 * math.sin(PI * min(1, t * .85 + .12)); m.tube([T[a], T[(a + b) // 2], T[b]], (w(i / 7), w((i + .5) / 7) * 1.06, w((i + 1) / 7)), "dcoon" if i % 2 else "coon", "tail", 16, 3)
    m.joint("head", (0, .01, 1.31)); m.joint("eyes", (0, -.25, 1.545)); coonhead(m, (0, 0, 1.53), .262, "head", "eyes"); m.lathe([(.12, 1.26), (.16, 1.275), (.165, 1.31), (.12, 1.34)], (0, 0, 0), "coatred", "body")
    m.brim(1.735, .325, "fedora", curl=.040, r0=.16, tilt=.08); m.lathe([(.190, 1.73), (.185, 1.81), (.160, 1.88), (.09, 1.90), (.02, 1.875)], (0, .0, 0), "fedora", "head", .96, 1.04); m.lathe([(.192, 1.75), (.198, 1.758), (.194, 1.80), (.184, 1.806)], (0, 0, 0), "coatred", "head", .97, 1.05, n=2)
@folk
def dog(m):
    fr = lambda a, s=1.: lambda d: d * np.array(a) * (1 + s * .035 * noise.noise(Vector(d * 7)) + s * .018 * math.sin(math.atan2(d[1], d[0]) * 21 + d[2] * 4))
    m.legs("dogw", "dogw", x=.14, z=.52, r=(.135, .100, .085), sole="dcoon", big=1.25); S = m.trunk([(.02, .42), (.17, .42), (.265, .50), (.315, .68), (.300, .88), (.262, 1.06), (.215, 1.18), (.15, 1.27), (.10, 1.31)], "dogw", .92); m.arms("dogw", "dogw", x=.225, z=1.13, r=(.100, .088, .082))
    m.ball(1, (0, .13, .86), "dogb", "body", f=fr([.315, .215, .37]), seg=44)
    m.lathe([(.15, 1.21), (.198, 1.225), (.205, 1.265), (.15, 1.285)], (0, -.005, 0), "coatred", "body", n=2); m.lathe([(.02, -.10), (.075, -.10), (.092, -.05), (.097, 0), (.092, .05), (.075, .10), (.02, .10)], (0, 0, 0), "wood", "body", warp=lambda V, a, r, z: np.c_[V[:, 2], V[:, 0] - .295, V[:, 1] + 1.105]); [m.lathe([(r, x - .010), (r + .006, x - .006), (r + .006, x + .006), (r, x + .010)], (0, 0, 0), "steel*", "body", n=0, warp=lambda V, a, r, z: np.c_[V[:, 2], V[:, 0] - .295, V[:, 1] + 1.105]) for r, x in ((.092, -.058), (.092, .058))]; m.say("FRY", (0, -.396, 1.105), .055, "cream", "body")
    m.joint("head", (0, .02, 1.30)); m.joint("eyes", (0, -.25, 1.64)); m.c = np.array([0, 0, 1.585]); r = m.r = .285; m.H = lambda d: np.array([d[0] * r * .96, d[1] * r * .95, d[2] * r * 1.0]) * (1 + .015 * math.sin(math.atan2(d[0], d[2]) * 17)); m.ball(1, m.c, "dogw", "head", f=m.H, seg=48)
    for sx in (-1, 1):
        m.patch(sx * .62, .22, .52, .50, .030, "dogb", "head", sx * -.2); p = m.at(sx * .37, .10, 1.02); m.ball(.036, p, "black", "eyes", (.95, .6, 1.1), seg=16); m.ball(.011, p + [.008, -.019, .016], "white!", "eyes", seg=8); m.line([(sx * .28, .33), (sx * .42, .35), (sx * .54, .28)], (.012, .016, .010), "dogw", k=1.035)
        m.tube([m.at(sx * 1.25, .72, .95), m.at(sx * 1.45, .30, 1.20), m.at(sx * 1.45, -.18, 1.22), m.at(sx * 1.30, -.42, 1.14)], (.055, .088, .092, .050), "dogb", "head", 18, 5, .42)
        m.ball(1, m.at(sx * .24, -.34, 1.18), "dogw", "head", f=fr([.115, .125, .098]), seg=28); [m.ball(.007, m.at(sx * a, b, 1.60 - abs(a) * .3), "dcoon", "head", seg=6) for a, b in ((.20, -.27), (.27, -.30), (.24, -.34))]
    m.ball(1, m.at(0, -.22, 1.10), "dogw", "head", f=fr([.095, .13, .085]), seg=24); m.ball(1, m.at(0, -.155, 1.50), "black", "head", f=lambda d: d * [.058, .036, .042], seg=20); m.tube([m.at(0, -.50, 1.20), m.at(0, -.62, 1.36), m.at(.02, -.80, 1.42)], (.036, .044, .034), "pink", "head", 16, 4, .30)
    m.joint("tail", (0, .28, .62)); m.tube([(0, .26, .60), (.02, .42, .66), (.05, .52, .82), (.04, .53, .98)], (.060, .078, .070, .030), "dogb", "tail", 18); m.ball(.040, (.04, .53, 1.00), "dogw", "tail", (1, 1, 1.5), seg=12)
@folk
def granny(m):
    m.k = .90; m.legs("sock", "leather", z=.50, r=(.080, .066, .056), big=.95); S = m.trunk([(.02, .33), (.34, .32), (.362, .332), (.318, .48), (.262, .66), (.225, .76), (.20, .90), (.18, 1.10), (.08, 1.20)], "skirt", .90, folds=.9)
    T = m.trunk([(.02, .69), (.262, .69), (.282, .705), (.278, .82), (.268, .98), (.245, 1.10), (.215, 1.18), (.160, 1.255), (.10, 1.29)], "cardi", .92); m.arms("cardi", "skin1", x=.215, r=(.086, .080, .070), cuff="white")
    m.band(T, [(0, 1.20), (0, .95), (0, .70)], (.10, .035, .02), .010, "white"); [m.button(T, .09, z, "white", .017) for z in (1.04, .94, .84, .75)]; [m.band(T, [(sx * .62, .80), (sx * .95, .80)], .012, .010, "white", n=4) for sx in (-1, 1)]
    m.ball(1, (0, .03, 1.165), "shawl", "body", f=lambda d: np.array([d[0] * .325, d[1] * .262, d[2] * .135 - .10 * max(0, -d[1]) * (1 - abs(d[0]))]) * (1 + .012 * math.sin(math.atan2(d[1], d[0]) * 40)), seg=72); m.ball(.030, (0, -.262, 1.115), "gold*", "body", (1, .5, 1), seg=14); m.ball(.016, (0, -.276, 1.115), "coatred", "body", seg=10)
    m.skull(1.545, .280, "skin1", .11, .95); m.face("skin1", "ghair", (.036, .95, .9), .22, browr=.010, up=.04); m.hair("ghair", ((-1, -.55), (-.25, -.35), (.30, .18), (1, .50)), 1.10, .024, 24, 6); m.ball(1, (0, .07, 1.90), "ghair", "head", f=lambda d: d * (.125 + .008 * math.sin(math.atan2(d[1], d[0]) * 3 + d[2] * 26)), seg=44); m.tube([(-.16, .05, 1.86), (.17, .09, 1.95)], .008, "shawl", "head", 8, 2); [m.ball(.016, p, "scarf", "head", seg=8) for p in ((-.165, .05, 1.858), (.175, .09, 1.952))]
    for sx in (-1, 1): q = m.at(sx * .33, -.02, 1.07); m.hoop(.066, .0075, q, "gold*", "head", (PI / 2, 0, sx * .30)); m.tube([q + [sx * .06, .015, .01], m.at(sx * 1.05, .03, 1.05), m.at(sx * 1.5, .03, 1.03)], .005, "gold*", "head", 6)
    m.tube([m.at(-.14, .0, 1.09), m.at(0, .03, 1.09), m.at(.14, .0, 1.09)], .0065, "gold*", "head", 6)
    m.brick((.23, .10, .17), (-.310, -.095, .50), "coatred", "arm_r", bevel=.035); m.tube([(-.385, -.095, .57), (-.36, -.095, .67), (-.31, -.095, .69), (-.26, -.095, .67), (-.235, -.095, .57)], .011, "leather", "arm_r", 8); m.hoop(.020, .006, (-.31, -.148, .535), "gold*", "arm_r", (PI / 2, 0, 0))
@folk
def astronaut(m):
    m.legs("spacew", "spaceg", r=(.135, .118, .104), sole="black", big=1.28); S = m.trunk([(.02, .56), (.19, .56), (.262, .61), (.285, .78), (.282, .98), (.268, 1.12), (.215, 1.22), (.17, 1.27), (.15, 1.30)], "spacew", .92); m.arms("spacew", "spaceg", x=.245, r=(.112, .102, .090), cuff="coatred", glove="spaceg")
    for sx, n in ((-1, "leg_r"), (1, "leg_l")): m.lathe([(.108, .22), (.120, .23), (.120, .255), (.108, .265)], (sx * .115, 0, 0), "coatred", n, n=2); m.lathe([(.112, .40), (.121, .41), (.112, .42)], (sx * .115, 0, 0), "spaceg", n, n=2)
    m.lathe([(.16, 1.24), (.205, 1.25), (.212, 1.285), (.18, 1.305)], (0, 0, 0), "steel*", "body", n=2); m.band(S, [(a, .70) for a in np.linspace(-PI, PI, 25)], .05, .014, "spaceg", closed=True, n=2)
    p = S(0, .93, .02); m.brick((.25, .06, .17), p, "spaceg", "body", bevel=.02); [m.ball(.020, p + [-.08 + i * .05, -.032, .038], c, "body", (1, .5, 1), seg=10) for i, c in enumerate(("red!", "yellow!", "lime!"))]; m.brick((.09, .012, .045), p + [.055, -.031, -.028], "black", "body", bevel=.004); m.tube([p + [-.10, -.02, -.05], p + [-.20, -.02, -.12], S(-1.3, .84, .02)], .020, "steel*", "body", 10)
    m.ball(1, (0, .34, .98), "spacew", "body", f=lambda d: np.sign(d) * np.abs(d) ** .6 * [.235, .145, .33], seg=32); m.brick((.30, .03, .08), (0, .485, 1.10), "coatred", "body", bevel=.01); [m.tube([(sx * .13, .36, 1.28), (sx * .15, .22, 1.36), (sx * .13, .12, 1.30)], .018, "spaceg", "body", 10) for sx in (-1, 1)]
    m.joint("head", (0, .01, 1.30)); m.joint("eyes", (0, -.2, 1.60)); r = m.r = .325; m.c = np.array([0, 0, 1.60]); m.H = lambda d: d * r; m.ball(r, m.c, "spacew", "head", seg=48); m.patch(0, .04, .92, .66, .035, "steel*", "head", n=9, seg=44); m.patch(0, .04, .82, .57, .055, "gold*", "head", n=9, seg=44)
    m.patch(-.33, .28, .13, .055, .066, "white!", "eyes", -.5); [m.ball(1, (sx * .325, 0, 1.60), "spaceg", "head", f=lambda d: d * [.040, .085, .085], seg=20) for sx in (-1, 1)]; m.tube([(.33, .02, 1.66), (.37, .02, 1.86)], (.010, .006), "steel*", "head", 8, 2); m.ball(.022, (.372, .02, 1.875), "red!", "head", seg=10); m.say("SPUD", (0, -.222, 1.835), .06, "coatred", "head") if False else None
@folk
def alien(m):
    m.legs("silver", "spaceg", x=.095, r=(.080, .062, .054), sole="black", big=.95); S = m.trunk([(.02, .56), (.14, .56), (.185, .61), (.195, .78), (.180, .95), (.190, 1.08), (.175, 1.17), (.12, 1.25), (.07, 1.29)], "silver", .84); m.arms("silver", "alien", x=.170, r=(.068, .056, .050), cuff="teal", glove="alien")
    m.band(S, [(a, .80) for a in np.linspace(-PI, PI, 25)], .05, .014, "teal", closed=True, n=2); m.ball(.045, S(0, .80, .018), "lime!", "body", (1, .4, 1), seg=20); m.band(S, [(-.75, 1.20), (0, .98), (.75, 1.20)], .030, .012, "teal")
    m.lathe([(.07, 1.24), (.15, 1.25), (.245, 1.335), (.252, 1.33), (.17, 1.235), (.10, 1.215)], (0, 0, 0), "teal", "body")
    m.joint("head", (0, .01, 1.30)); m.joint("eyes", (0, -.26, 1.64)); r = m.r = .310; m.c = np.array([0, 0, 1.62]); m.H = lambda d: np.array([d[0] * r * (1.12 + .10 * d[2]), d[1] * r * .92, d[2] * r * .92]); m.ball(1, m.c, "alien", "head", f=m.H, seg=48); m.tube([(0, .01, 1.25), (0, .01, 1.42)], (.060, .075), "alien", "head")
    for a, b, q in ((-.50, .02, 1.), (.50, .02, 1.), (0, .30, .85)): p = m.at(a, b, .97); m.ball(.075 * q, p, "white", "eyes", (1, .7, 1.1), seg=22); p = m.at(a * .97, b - .01, 1.13); m.ball(.040 * q, p, "black", "eyes", (1, .5, 1.1), seg=16); m.ball(.012 * q, p + [.012, -.020, .018], "white!", "eyes", seg=8)
    m.line([(-.34, -.33), (-.17, -.43), (0, -.46), (.17, -.43), (.34, -.33)], .010, "dgreen", k=1.0); [m.patch(sx * .78, -.24, .13, .09, .012, "lalien") for sx in (-1, 1)]; [m.patch(a, b, c, c, .012, "lalien", seg=12, n=3) for a, b, c in ((-.5, .75, .10), (.35, .85, .07), (.62, .62, .09), (-.2, 1.05, .08))]
    for sx in (-1, 1): m.tube([m.at(sx * .7, .95, .95), m.at(sx * .8, .95, 1.30), m.at(sx * 1.0, .85, 1.62)], (.018, .013, .011), "alien", "head", 10); m.ball(.040, m.at(sx * 1.02, .84, 1.70), "lime!", "head", seg=16)

@folk
def server(m):
    """the Tray Kid: a waiter's tray up on the left hand, the right one free to hand over; skates for the day they are bought"""
    m.k = .74; m.legs("dsuit", "coatred", r=(.112, .088, .074), sole="white", big=1.12); S = m.trunk(BODY(.15), "shirt", .84); m.arms("shirt", "skin2", r=(.090, .084, .074), bare=.55, only="arm_r")
    A, E, W = np.array([.215, 0, 1.165]), np.array([.430, -.03, 1.03]), np.array([.545, -.075, 1.315]); m.joint("arm_l", A); M = A + (E - A) * .72; m.tube([A, M], (.090, .086), "shirt", "arm_l"); m.tube([A + (E - A) * .5, E, W], (.066, .064, .056), "skin2", "arm_l"); h = W + [.012, -.008, .050]
    m.ball(1, h, "skin2", "arm_l", f=lambda d: d * [.066, .070, .040], seg=16)
    for a in (-.9, -.2, .5, 1.2): m.tube([h + [.03 * math.sin(a), -.03 * math.cos(a), .004], h + [.095 * math.sin(a), -.095 * math.cos(a), .030]], (.019, .016), "skin2", "arm_l", 10, 3)
    T = h + [.035, -.010, .050]; m.joint("tray", T); m.lathe([(.02, .000), (.255, .000), (.292, .012), (.312, .036), (.320, .036), (.318, .028), (.300, .000), (.262, -.012), (.02, -.012)], T, "steel*", "tray", seg=56, n=2); m.lathe([(.02, .002), (.238, .002), (.246, .0055), (.02, .0055)], T, "apron", "tray", seg=48, n=0)
    m.joint("sample", T); [m.fries(tuple((T + [x, y, .010]) * m.k), .125 * m.k, .20 * m.k, "sample", i, 8) for i, (x, y) in enumerate(((0, -.115), (-.115, .070), (.115, .070)))]      # only for the picture in the shop
    m.band(S, [(0, 1.10), (0, .95), (0, .80), (0, .635)], (.21, .27, .36, .40), .014, "apron"); [m.band(S, [(sx * .30, 1.09), (sx * .42, 1.19), (sx * .85, 1.245)], .030, .015, "apron") for sx in (-1, 1)]; m.band(S, [(a, .84) for a in np.linspace(-PI, PI, 25)], .034, .017, "apron", closed=True, n=2)
    p = S(0, .735, .020); m.brick((.20, .022, .095), p, "apron", "body", bevel=.012); m.brick((.085, .014, .060), S(0, .985, .018), "paper", "body", (.10, 0, 0), .006); m.say("FRY KID", S(0, .985, .030), .020, "coatred", "body") if False else None
    m.lathe([(.085, 1.262), (.135, 1.258), (.150, 1.285), (.120, 1.315), (.088, 1.318)], (0, 0, 0), "paper", "body", 1, .92, n=2); [m.ball(1, (sx * .050, -.140, 1.262), "coatred", "body", f=lambda d: d * [.046, .020, .032], seg=14) for sx in (-1, 1)]; m.ball(.017, (0, -.152, 1.262), "coatred", "body", seg=10)
    m.skull(1.60, .325, "skin2", .12); m.face("skin2", "bhair", (.036, .9, .9), 0, eye=.046, browr=.013, up=.03); m.patch(0, -.42, .21, .135, .010, "dred"); m.patch(0, -.352, .135, .030, .018, "white"); m.patch(0, -.49, .10, .045, .020, "blush"); m.hair("bhair", ((-1, -.52), (-.25, -.30), (.30, .20), (1, .46)), 1.085, .026, 19, 9)
    q = lambda a, z0=0.: lambda d: np.array([np.sign(d[0]) * abs(d[0]) ** .8 * a[0], np.sign(d[1]) * abs(d[1]) ** .8 * a[1], np.sign(d[2]) * abs(d[2]) ** .45 * a[2] * (1 + .16 * d[0] ** 2)]); c = m.c + [.035, .015, .335]; t = lib.Matrix.Rotation(.12, 3, "Y") if hasattr(lib, "Matrix") else [[math.cos(.12), 0, math.sin(.12)], [0, 1, 0], [-math.sin(.12), 0, math.cos(.12)]]
    m.ball(1, c, "paper", "head", f=q([.215, .150, .098]), seg=44, turn=t); m.ball(1, c + [0, 0, -.052], "coatred", "head", f=q([.222, .157, .026]), seg=44, turn=t)
    for sx, n in ((-1, "skate_r"), (1, "skate_l")):
        X = sx * .115; m.joint(n, (X, 0, .66)); m.brick((.115, .270, .026), (X, -.045, -.008), "steel*", n, bevel=.006)
        for y in (-.150, .050): [m.tube([(X + s * .040, y, -.052), (X + s * .068, y, -.052)], .044, "scarf", n, 18, 1) for s in (-1, 1)]; m.tube([(X - .05, y, -.052), (X + .05, y, -.052)], .014, "steel*", n, 8, 1)

names = list(R)
if "--" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]
    if a and "/" in a[0]: k, n = map(int, a[0].split("/")); names = names[k::n]
    elif a: names = a
for n in names: m = Folk("folk_" + n); R[n](m); m.export(step=.09, reach=.45, rays=16)
