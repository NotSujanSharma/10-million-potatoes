"""Heaven, the last location: a round terrace of polished marble above the clouds, and a causeway that leads from it to the gate.
Modelled here and path-traced from exactly where the game's camera stands; the light and what is mirrored come from tools/heaven_sky.py.
The game shows the picture (src/world/heaven.gd). See tools/heaven.sh for the whole recipe.
blender -b --factory-startup -P tools/heaven.py -- clouds=<folder> pano=/tmp/pano.exr save=/tmp/heaven.blend"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from yard_lib import *; from heaven_light import *
ARG = dict(a.split("=", 1) for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if "=" in a)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; U3 = lambda a, b, n: R.uniform(a, b, n)
_src = open(os.path.join(HERE, "backyard.py")).read(); exec(_src[_src.index("# ================================================================== surfaces"):_src.index("# ================================================================== ground")])      # leaves, shoots and blossoms are those of the backyard

# ================================================================== where things are
MID, RIM = np.array([.8, -.5]), 13.5                                       # the terrace
OPEN, WIDE = math.radians(23), math.radians(10.5)                         # where the causeway leaves it, by the place where customers come from (src/world/crowd.gd, DOOR)
GATE, GATE_Z = np.array([32.2, 50.]), -3.6; TURN = math.atan2(GATE[0] - 9., GATE[1] + 2.)      # the gate, which looks at the terrace
STAGE = np.array([.15, 19.9]); LAND, LAND_RIM = STAGE + [0., 4.1], 9.2       # the stage with the machines (World.HEAVEN_STAGE) and the round it stands on
on_rim = lambda a, r=RIM: np.array([MID[0] + math.cos(a) * r, MID[1] + math.sin(a) * r])
def way(n=400):                                                            # the causeway: leaves at right angles, arrives head-on
    a = on_rim(OPEN, RIM - .3); d0 = np.array([math.cos(OPEN), math.sin(OPEN)]); d1 = np.array([math.sin(TURN), math.cos(TURN)]); b = GATE - d1 * 4.2; t = np.linspace(0, 1, n)[:, None]; p1, p2 = a + d0 * 13., b - d1 * 22.
    P = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * b; s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.linspace(0, s[-1], n); P = np.stack([np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])], 1); D = unit(np.gradient(P, axis=0)); return P, np.stack([D[:, 1], -D[:, 0]], 1), q
WAY, WAY_SIDE, WAY_S = way(); STEPS, RISE, TREAD = 21, .16, .40; FIRST = 1.3
def way_z(s): return np.where(s < FIRST, 0., -np.minimum(np.floor((s - FIRST) / TREAD) + 1, STEPS) * RISE)
LOW = -STEPS * RISE

# ================================================================== marble and gold
def marble(name, tones=("e9e3d8", "f4f0e8"), vein="8d8a8c", warm="cfa877", k=1., rough=.32, sc=1., attr=None, gloss=.5, skin=.10):
    """White marble: clouded inside, crossed by grey veins that fork, with a breath of rust in some of them. Light goes in a little and comes out again."""
    m = Mat(name); p = m.pos(); v = m.attr("var") if attr is None else m.attr(attr); p = m.n("VectorMath", {"operation": "ADD"}, i0=p, i1=m.n("CombineXYZ", i0=m.math("MULTIPLY", v, 47.), i1=m.math("MULTIPLY", v, 83.), i2=m.math("MULTIPLY", v, 29.)).outputs[0]).outputs[0]
    w = m.n("VectorMath", {"operation": "ADD"}, i0=p, i1=m.n("VectorMath", {"operation": "SCALE"}, i0=m.n("TexNoise", Vector=p, Scale=1.1 * sc, Detail=6., Roughness=.62).outputs[1], Scale=1.5 / sc).outputs[0]).outputs[0]
    line = lambda s, wd: m.fit(m.math("ABSOLUTE", m.math("SUBTRACT", m.noise(w, s * sc, 3., .5), .5)), wd, 0.)
    big, cloudy = m.noise(p, .5 * sc, 4.), m.noise(w, .9 * sc, 7., .62); c = m.mix(tones[0], tones[1], m.fit(cloudy, .34, .62)); c = m.mix(c, m.mix(c, vein, .55), m.math("MULTIPLY", m.fit(m.noise(w, .55 * sc, 5.), .52, .72), .55 * k))
    a = m.math("MULTIPLY", line(.62, .020), m.fit(big, .40, .58)); b = m.math("MULTIPLY", line(1.7, .012), m.fit(m.noise(p, .8 * sc, 3.), .46, .62)); c = m.mix(c, vein, m.math("MULTIPLY", a, .62 * k)); c = m.mix(c, m.mix(vein, warm, m.fit(big, .45, .55)), m.math("MULTIPLY", b, .42 * k)); c = m.mix(c, m.mix(c, "2e2a2a", .06), v)
    f = m.noise(p, 60., 4., .7); return m, c, m.pbr(c, m.math("ADD", rough, m.math("MULTIPLY", m.math("SUBTRACT", f, .5), .10)), m.bump(m.math("ADD", f, m.math("MULTIPLY", m.noise(p, 9.), .6)), .0012), Specular_IOR_Level=gloss, Subsurface_Weight=skin, Subsurface_Radius=(1., .75, .55), Subsurface_Scale=.05)
def stone_of(*a, **k): m, c, s = marble(*a, **k); return m.done(s)
def gilt(name="gold", rough=.24, tone=("d39a35", "f0c063")):
    """Leaf gold on carved wood and stone: soft, a little uneven, red bole where hands have worn it."""
    m = Mat(name); p = m.pos(); a, f = m.noise(p, 5., 6., .65), m.noise(p, 48., 4., .7); c = m.mix(tone[0], tone[1], m.fit(a, .3, .7)); c = m.mix(c, "8c4a22", m.fit(m.math("ADD", a, m.math("MULTIPLY", f, .3)), .80, .88, 0., .5)); return m.done(m.pbr(c, m.math("ADD", rough, m.math("MULTIPLY", f, .14)), m.bump(m.math("ADD", f, a), .0025), Metallic=1.))
def floor_mat(onyx=False):
    """Polished slabs, each from another block, that people have walked on for as long as there is time."""
    m, c, _ = marble("onyx" if onyx else "floor", ("ddd3c3", "f3ede2"), "8b8488", "c79a63", 1.1, .1, .8); p = m.pos(); f, s = m.noise(p, 1.7, 6., .65), m.noise(p, 34., 4., .7)
    if onyx: v = m.attr("var"); p2 = m.n("VectorMath", {"operation": "ADD"}, i0=p, i1=m.n("CombineXYZ", i0=m.math("MULTIPLY", v, 31.), i1=m.math("MULTIPLY", v, 17.), i2=0.).outputs[0]).outputs[0]; ox = m.noise(m.n("VectorMath", {"operation": "ADD"}, i0=p2, i1=m.n("VectorMath", {"operation": "SCALE"}, i0=m.n("TexNoise", Vector=p2, Scale=.8, Detail=5.).outputs[1], Scale=1.6).outputs[0]).outputs[0], 1.4, 6., .6); c = m.ramp(ox, (.28, "a8743d"), (.45, "d9ac6c"), (.55, "ecd2a0"), (.70, "b9823f"))
    rough = m.math("ADD", m.math("ADD", .085, m.math("MULTIPLY", m.fit(f, .42, .70), .13)), m.math("MULTIPLY", s, .05)); return m.done(m.pbr(c, rough, m.bump(f, .0004), Specular_IOR_Level=.55, Coat_Weight=.35, Coat_Roughness=.05))
M_wall = stone_of("marble", rough=.34); M_fine = stone_of("marble_fine", ("efe9de", "f8f5ee"), "a5a0a0", "d8b68a", .55, .30, 1.6, skin=.18); M_far = stone_of("marble_far", ("ece3d3", "f6f0e4"), "9a9290", "caa676", .8, .36, .35); M_step = stone_of("marble_step", ("ddd3c4", "eee7da"), "8f898b", "c59d6c", 1., .22, .9); M_gold = gilt(); M_goldf = gilt("goldf", .30, ("c98f2e", "eab656")); M_floor, M_onyx = floor_mat(), floor_mat(True); M_grout = plain('grout', 'a3937c', .8)
M_pearl = plain("pearl", "f3e9e2", .12, Specular_IOR_Level=.8, Coat_Weight=1., Coat_Roughness=.05, Sheen_Weight=.2)
P_rosew = petal_mat("p_rosew", "f6efe4", "fffaf2"); P_blush = petal_mat("p_blush", "f3cfc4", "fbe6dc"); F_white = kinds([bloom("rw%d" % i, [P_rosew if i % 3 else P_blush, P_rosew if i % 3 else P_blush, M_stem], 7, .052, .010, .02, .30, 5, "round", False, 90 + i) for i in range(6)])

# ================================================================== the terrace
def slabs(mid, edges, rim):
    """Rings of slabs cut to follow the circle, with narrow bands of honey onyx between lines of gold."""
    h, x_, g = Heap(), Heap(), Heap()
    for i, (lo, hi) in enumerate(zip(edges, edges[1:])):
        narrow = hi - lo < .8 and hi < rim - 1.5; n = 1 if lo == 0 else max(8, round(2 * PI * hi / (.95 if narrow else 1.45))); pad = .045 if narrow else .004
        for k in range(n):
            m = max(4, int(300 / n)); a = np.linspace(0, 1, m + 1) * 2 * PI / n + (k + .5 * (i % 2)) * 2 * PI / n; r0, r1 = lo + pad, hi - pad; g0, g1 = (.0035 / max(r, .1) for r in (r0, r1)); t = np.linspace(1, -1, m + 1) if n > 1 else 0.; A0, A1 = a + g0 * np.where(np.arange(m + 1) == 0, 1, np.where(np.arange(m + 1) == m, -1, 0)) * (n > 1), a + g1 * np.where(np.arange(m + 1) == 0, 1, np.where(np.arange(m + 1) == m, -1, 0)) * (n > 1)
            V = np.concatenate([np.stack([mid[0] + np.cos(A) * r, mid[1] + np.sin(A) * r, np.zeros(m + 1)], 1) for r, A in ((r0, A0), (r1, A1))]); q = np.arange(m); (x_ if narrow else h).add(V, np.stack([q, q + m + 1, q + m + 2, q + 1], 1))
        if narrow: [g.lathe([(e - .035, .0), (e + .035, .0)], (*mid, .0005), 300) for e in (lo, hi)]
    h.put("floor", M_floor); x_.put("floor_onyx", M_onyx); g.put("floor_gold", M_gold); h = Heap(); h.lathe([(.0, 0), (rim + .29, 0)], (*mid, -.006), 200); h.put("grout", M_grout)
    h = Heap(); prof = [(rim + .30, 0), (rim + .36, -.03), (rim + .38, -.10), (rim + .34, -.17), (rim + .22, -.22), (rim + .20, -.55), (rim + .10, -.60), (rim + .10, -1.7), (rim - .05, -1.8), (rim - .4, -2.6), (rim - 1.6, -4.4), (rim - 4., -7.)]; h.lathe(prof, (*mid, 0), 300); h.put("plinth", M_wall, True)
def terrace(): slabs(MID, [0., 1.2, 2.6, 4.2, 4.75, 6.3, 7.9, 9.4, 10.9, 11.45, 12.9, RIM + .31], RIM)

BAL = [(.075, 0), (.075, .05), (.055, .06), (.048, .09), (.060, .13), (.086, .20), (.092, .26), (.080, .33), (.052, .43), (.040, .50), (.040, .54), (.058, .56), (.058, .59), (.045, .60), (.070, .63), (.070, .68)]
def baluster(mat): h = Heap(); h.lathe(BAL, k=20); return kinds([h.put("baluster", mat, True, do_link=False)])
def rail(P, z, name, mat, spacing=.27, posts=True, top=.98):
    """A balustrade along the points P (x, y): plinth, turned balusters, a moulded rail."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; z = np.broadcast_to(z, (len(P),)); D = unit(np.gradient(P, axis=0)); N = np.stack([D[:, 1], -D[:, 0]], 1); h = Heap()
    for prof in ([(-.16, 0), (-.16, .13), (-.12, .16), (.12, .16), (.16, .13), (.16, 0)], [(-.10, .84), (-.17, .87), (-.19, .91), (-.17, .95), (-.08, .985), (0, .995), (.08, .985), (.17, .95), (.19, .91), (.17, .87), (.10, .84)]):
        p = np.array(prof); n, k = len(P), len(p); V = np.concatenate([np.concatenate([P[:, None] + N[:, None] * p[None, :, :1], (z[:, None] + p[None, :, 1])[..., None]], 2).reshape(-1, 3)]); a = (np.arange(n - 1)[:, None] * k + np.arange(k - 1)[None]).ravel(); h.add(V, np.stack([a, a + 1, a + k + 1, a + k], 1), .5)
    h.put(name, mat, False); s = np.arange(spacing / 2, d[-1], spacing); scatter(name + "_b", BALS[mat.name], np.stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1]), np.interp(s, d, z) + .16], 1), scl=1.)
BALS = {}
def pedestal(h, x, y, z, turn, w=.62, high=1.12):
    h.xf = (np.array(Matrix.Rotation(turn, 3, "Z")), (x, y, z)); 
    for s, z0, z1 in ((1.18, 0, .12), (1.10, .12, .18), (1., .18, high - .16), (1.08, high - .16, high - .11), (1.20, high - .11, high)): h.box((w * s, w * s, z1 - z0), (0, 0, (z0 + z1) / 2), bev=.012, var=.4)
    for q in range(4):      # a sunk panel on each side
        c, s_ = math.cos(q * PI / 2), math.sin(q * PI / 2)
        for a, b, wd, ht in ((0, high / 2 + .27, w * .70, .028), (0, high / 2 - .27, w * .70, .028), (w * .34, high / 2, .028, .56), (-w * .34, high / 2, .028, .56)): h.box((wd if q % 2 == 0 else .022, .022 if q % 2 == 0 else wd, ht), (c * a - s_ * -(w / 2) if q % 2 == 0 else -s_ * -(w / 2), c * -(w / 2) if q % 2 == 0 else a, b), bev=.006, var=.4)
    h.xf = None
def urn(x, y, z, s=1.):
    """A gilded urn with roses that spill over its lip."""
    h = Heap(); h.lathe([(r * s, q * s) for r, q in [(.17, 0), (.17, .04), (.09, .08), (.06, .14), (.09, .17), (.20, .22), (.29, .32), (.33, .44), (.31, .54), (.27, .60), (.30, .64), (.37, .67), (.38, .70), (.34, .71), (.28, .66), (.0, .62)]], (x, y, z), 40)
    for i in range(24): a = i * 2 * PI / 24; t = np.linspace(0, 1, 7); h.tube(np.stack([x + np.cos(a) * s * (.20 + .125 * np.sin(t * 1.5)), y + np.sin(a) * s * (.20 + .125 * np.sin(t * 1.5)), z + s * (.225 + t * .20)], 1), .012 * s * np.sin(np.linspace(.4, PI - .1, 7)), 5)
    h.put("urn", M_gold, True); bouquet((x, y, z + .66 * s), .40 * s, 210, int(x * 7 + y * 13) % 97)
def bouquet(at, rad, n, seed, fall=.55):
    r = np.random.default_rng(seed); mound("roseleaf", T_rose, at, (rad * 1.1, rad * 1.1, rad * .95), n, .72, seed, .35, .1); k = int(n * .42); d = unit(r.normal(0, 1, (k, 3)) + np.array([0, -.35, .35])); d[:, 2] = np.where(d[:, 2] < -.2, -d[:, 2], d[:, 2]); P = np.asarray(at) + d * rad * r.uniform(.90, 1.16, k)[:, None]
    m = int(n * .35); a = r.uniform(0, 2 * PI, m); t = r.random(m); Q = np.asarray(at) + np.stack([np.cos(a) * rad * (.95 + .25 * t), np.sin(a) * rad * (.95 + .25 * t), -t ** 1.3 * rad * 1.7], 1); scatter("fall", T_rose, Q, rot_to_euler(frame(unit(np.stack([np.cos(a) * .5, np.sin(a) * .5, -np.ones(m)], 1) + r.normal(0, .25, (m, 3))))), r.uniform(.5, .85, m))
    P = np.vstack([P, Q[::3] + r.normal(0, .03, (len(Q[::3]), 3))]); d = np.vstack([d, unit(np.stack([np.cos(a[::3]), np.sin(a[::3]), np.zeros(len(a[::3]))], 1))]); M = frame(np.cross(d, r.normal(0, 1, d.shape)), up=(0, 0, 1)); Z = d; X = unit(np.cross(Z, r.normal(0, 1, Z.shape))); Y = np.cross(Z, X); scatter("rose", F_white, P, rot_to_euler(np.stack([X, Y, Z], 2)), r.uniform(.75, 1.35, len(P)))

def shaft(h, r, z0, z1, at, flutes=24, k=8, rows=26):
    """Fluted, and swelling a little on the way up, as Vitruvius wants it."""
    n = flutes * k; a = np.arange(n) * 2 * PI / n; f = np.abs(((a * flutes / (2 * PI)) % 1) - .5) * 2; t = np.linspace(0, 1, rows); fade = np.clip(np.minimum(t, 1 - t) / .035, 0, 1) ** .5; V = []
    for u, fd in zip(t, fade): q = r * (1 - .155 * u ** 1.9); g = q * (1 - .075 * fd * np.sqrt(np.clip(1 - (f / .82) ** 2, 0, 1))); V.append(np.stack([at[0] + np.cos(a) * g, at[1] + np.sin(a) * g, np.full(n, at[2] + z0 + (z1 - z0) * u)], 1))
    i = np.arange(n); h.add(np.concatenate(V), np.concatenate([np.stack([j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i], 1) for j in range(rows - 1)]), .5)
def capital(h, r, high, at, turn=0.):
    """Corinthian: two rows of acanthus round a bell, scrolls under the corners of the abacus."""
    x, y, z = at; h.lathe([(r * 1.02, 0), (r * 1.10, .02 * high), (r * 1.10, .05 * high), (r * .98, .07 * high), (r * .96, .4 * high), (r * 1.05, .7 * high), (r * 1.32, .88 * high)], at, 40)
    def leaf(a, z0, tall, wide, out):
        d, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0]); 
        def f(u, v):      # v up the leaf, u across: it leans out, curls over at the tip, and its edge is cut into lobes
            lobes = 1 - .30 * np.abs(np.sin(v * PI * 4.5)) * (v > .08); w = wide * (np.sin(np.clip(v * .86 + .14, 0, 1) * PI) ** .55) * lobes; c = (u - .5) * 2; bend = np.clip((v - .55) / .45, 0, 1); go = r * .99 + out * (v ** 2 * .45 + bend ** 1.6 * .75) - np.abs(c) ** 1.6 * wide * .30 + .018 * high * np.cos(c * 11) * (1 - v * .5); up = z0 + tall * (np.sin(np.clip(v, 0, 1) * PI * .60) / math.sin(PI * .60)) - bend ** 2 * tall * .17
            return np.stack([x + d[0] * go + s[0] * c * w, y + d[1] * go + s[1] * c * w, z + up])
        h.grid(f, 13, 17, .5)
    for i in range(8): leaf(turn + i * PI / 4, .06 * high, .43 * high, r * .40, r * .42)
    for i in range(8): leaf(turn + (i + .5) * PI / 4, .10 * high, .70 * high, r * .40, r * .52)
    for i in range(4):
        a = turn + PI / 4 + i * PI / 2
        for sd in (-1, 1):
            q = np.linspace(0, 1, 30); th = q * PI * 3.4; c0 = r * 1.46; rad = r * .24 * (1 - q * .78); d, s = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]); o = c0 + np.sin(th) * rad; u = .80 * high + np.cos(th) * rad - .02 * high; P = np.stack([x + d[0] * o + s[0] * sd * .045 * (1 - q * .2), y + d[1] * o + s[1] * sd * .045 * (1 - q * .2), z + u], 1); root = np.array([[x + math.cos(a + sd * .42) * r * 1.02, y + math.sin(a + sd * .42) * r * 1.02, z + .48 * high]]); P = np.vstack([root, (root + P[:1]) / 2 + np.array([[0, 0, .05 * high]]), P]); h.tube(P, r * .062 * np.r_[.6, .9, np.linspace(1, .7, 30)], 6)
    m = np.array(Matrix.Rotation(turn, 3, "Z")); n = 9; pts = []
    for i in range(4):      # the abacus: a square slab whose sides are hollowed out
        for u in np.linspace(0, 1, n, endpoint=False): a0 = PI / 4 + i * PI / 2; A_, B_ = np.array([math.cos(a0), math.sin(a0)]), np.array([math.cos(a0 + PI / 2), math.sin(a0 + PI / 2)]); q = (A_ * (1 - u) + B_ * u) * r * 1.86; pts.append(q * (1 - .22 * math.sin(u * PI)))
    pts = np.array(pts) @ m[:2, :2].T; k = len(pts); V = np.vstack([np.column_stack([pts * s + [x, y], np.full(k, z + q * high)]) for s, q in ((.95, .88), (1., .91), (1., .97), (1.04, 1.), (0., 1.))]); i = np.arange(k); h.add(V, np.concatenate([np.stack([j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i], 1) for j in range(4)]), .5)
def base(h, r, at): h.lathe([(r * 1.42, 0), (r * 1.46, .03), (r * 1.46, .09), (r * 1.38, .13), (r * 1.20, .15), (r * 1.15, .19), (r * 1.20, .22), (r * 1.29, .24), (r * 1.29, .28), (r * 1.18, .31), (r * 1.06, .32), (r * 1.0, .36)], at, 48)
def spud(at, rad, mat, seed=3):      # what heaven is about: a potato of gold
    h = Heap(); h.grid(lambda u, v: (np.cos(u * 2 * PI) * np.sin(v * PI), np.sin(u * 2 * PI) * np.sin(v * PI), -np.cos(v * PI)), 72, 48); V = h.V[0]; n = fbm(V[:, 0] * 1.3 + seed * 5, V[:, 1] * 1.3 + V[:, 2] * 1.1 + seed, 3) - .5; V = V * (1 + .30 * n)[:, None]
    for q in np.random.default_rng(seed).normal(0, 1, (11, 3)): d = np.linalg.norm(unit(V) - unit(q), axis=1); V = V * (1 - .055 * np.exp(-(d / .13) ** 2))[:, None]      # its eyes
    h.V[0] = V * np.array([.84, .80, 1.16]) * rad + np.asarray(at); return h.put("goldspud", mat, True)
def column(a):
    """On a pedestal in the balustrade, with a gilded capital and a potato of gold on it."""
    x, y = on_rim(a); h, g = Heap(), Heap(); pedestal(h, x, y, 0, a, 1.12, 1.12); r = .40; base(h, r, (x, y, 1.12)); shaft(h, r, 1.48, 5.75, (x, y, 0)); capital(g, r * .845, .86, (x, y, 5.75), a + PI / 4); h.xf = (np.array(Matrix.Rotation(a, 3, "Z")), (x, y, 0)); h.box((1.04, 1.04, .16), (0, 0, 6.70), bev=.02, var=.4); h.box((1.18, 1.18, .10), (0, 0, 6.83), bev=.025, var=.4); h.box((.74, .74, .20), (0, 0, 6.98), bev=.02, var=.4); h.xf = None; h.put("column", M_fine, False); g.lathe([(.21, 7.08), (.23, 7.12), (.12, 7.17), (.10, 7.22), (.17, 7.28), (.18, 7.31)], (x, y, 0), 28); o = g.put("capital", M_gold, True); spud((x, y, 7.66), .36, M_gold, int(a * 10) % 7)
    # roses climb the shaft
    n = 420; t = R.random(n) ** 1.5; q = t * 15 + R.normal(0, .35, n) + a * 3; rr = r * (1.06 + .10 * R.random(n)); P = np.stack([x + np.cos(q) * rr, y + np.sin(q) * rr, 1.35 + t * 3.0], 1); o = np.stack([np.cos(q), np.sin(q), np.zeros(n)], 1); d = unit(o * .9 + R.normal(0, .4, (n, 3)) + np.array([0, 0, -.25])); scatter("climb", T_rose, P, rot_to_euler(frame(d)), U3(.45, .8, n)); k = R.random(n) < .30; Z = unit(o[k] + R.normal(0, .3, (k.sum(), 3))); X = unit(np.cross(Z, (0, 0, 1.))); scatter("climbrose", F_white, P[k] + o[k] * .09, rot_to_euler(np.stack([X, np.cross(Z, X), Z], 2)), U3(.8, 1.4, k.sum()))
COLS = [math.radians(d) for d in (52, 132, 157, 183, -7)]; URNS = [math.radians(d) for d in (12.2, 33.8, 68, 115.5, 144.5, 170)]
def edge():
    global BALS; BALS = {M_wall.name: baluster(M_wall), M_far.name: baluster(M_far)}; stops = sorted(COLS + URNS + [math.radians(-28), math.radians(208)]); h = Heap()
    for a, b in zip(stops, stops[1:]):
        if a < OPEN < b and b - a < .5: continue
        ga, gb = ((.60 if q in COLS else .36) / RIM for q in (a, b)); t = np.linspace(a + ga, b - gb, max(6, int((b - a) * 60))); rail(np.stack([MID[0] + np.cos(t) * RIM, MID[1] + np.sin(t) * RIM], 1), 0., "rail", M_wall)
    for a in URNS: x, y = on_rim(a); pedestal(h, x, y, 0, a, .62, 1.12); urn(x, y, 1.12, .92)
    h.put("pedestals", M_wall)
    for a in COLS: column(a)

# ================================================================== the causeway
def causeway():
    hw = 2.1; P, N, s = WAY, WAY_SIDE, WAY_S; h = Heap()
    def cut(q): return np.array([np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])]), unit(np.array([np.interp(q, s, N[:, 0]), np.interp(q, s, N[:, 1])]))
    q = 0.; k = 0
    while q < s[-1] - .01:      # steps first, then slabs
        e = FIRST if q < FIRST - .01 else q + TREAD if k <= STEPS and q < FIRST + STEPS * TREAD - .01 else min(q + 1.15, s[-1]); z = float(way_z(np.array(q + .001))); (a, na), (b, nb) = cut(q), cut(e - .008 if q > FIRST + STEPS * TREAD else e + .03); c = [a - na * hw, a + na * hw, b + nb * hw, b - nb * hw]; V = [(*p, z) for p in c] + [(*p, z - .30) for p in c]; h.add(V, np.array([[0, 1, 2, 3], [0, 4, 5, 1], [1, 5, 6, 2], [3, 2, 6, 7], [0, 3, 7, 4]])); q = e; k += 1
    h.put("path", M_step); h = Heap(); z = way_z(s); sm = np.convolve(np.pad(z, 12, mode="edge"), np.ones(25) / 25, "valid")
    for sd in (-1, 1):
        Q = P + N * sd * (hw + .02); a = np.array([(0, .02), (.24, .02), (.30, -.05), (.30, -.12), (.22, -.20), (.18, -.55), (.18, -1.1)]); n, m = len(Q), len(a); V = np.concatenate([Q[:, None] + (N * sd)[:, None] * a[None, :, :1], (sm[:, None] + a[None, :, 1])[..., None]], 2).reshape(-1, 3); f = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel(); h.add(V, np.stack([f, f + 1, f + m + 1, f + m], 1), .5)
        i0 = np.searchsorted(s, 1.2); rail(Q[i0:-6] + (N * sd)[i0:-6] * .10, sm[i0:-6] + .02, "wayrail", M_far, .29)
    # piers and arches, which lose themselves in the clouds
    L = s[-1]; at = np.arange(6., L, 7.2)
    for a, b in zip(at, at[1:]):
        for sd in (-1, 1):
            u = np.linspace(0, 1, 25); t = a + .7 + (b - a - 1.4) * u; ux = np.interp(t, s, P[:, 0]) + np.interp(t, s, N[:, 0]) * sd * (hw + .15); uy = np.interp(t, s, P[:, 1]) + np.interp(t, s, N[:, 1]) * sd * (hw + .15); zt = np.interp(t, s, sm) - 1.05; zb = zt - .25 - 2.9 * (1 - np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1))); V = np.concatenate([np.stack([ux, uy, zt], 1), np.stack([ux, uy, zb], 1)]); i = np.arange(24); h.add(V, np.stack([i, i + 1, i + 26, i + 25], 1), .5)
    for a in at: p, n = cut(a); z0 = float(np.interp(a, s, sm)); h.box((1.5, 2 * hw + .5, 40.), (p[0], p[1], z0 - 21.05), (0, 0, math.atan2(n[1], n[0]) - PI / 2), .03, .5)
    h.put("arches", M_far); g = Heap()
    for a in np.arange(FIRST + STEPS * TREAD + 1.2, L - 2, 7.2):      # lamps of gold and pearl along the way
        for sd in (-1, 1):
            p, n = cut(a); x, y = p + n * sd * (hw + .12); h2 = Heap(); pedestal(h2, x, y, LOW, math.atan2(n[1], n[0]), .52, 1.12); h2.put("waypost", M_far); g.lathe([(.12, 1.12), (.13, 1.16), (.05, 1.22), (.035, 1.6), (.035, 2.3), (.07, 2.36), (.11, 2.40), (.06, 2.44)], (x, y, LOW), 16); b = Heap(); t = np.linspace(.02, PI - .02, 12); b.lathe([(math.sin(q) * .17, 2.60 + math.cos(PI - q) * .17) for q in t], (x, y, LOW), 20); b.put("wayglobe", M_pearl, True)
    g.put("wayposts", M_gold, True)

# ================================================================== the gate
def gate():
    M = np.array(Matrix.Rotation(-TURN, 3, "Z")); O = (*GATE, GATE_Z); h, g, d = Heap(), Heap(), Heap(); h.xf = g.xf = d.xf = (M, O); W = lambda p: M @ np.array(p, float) + np.array(O)
    for i in range(5): h.box((24 - i * .9, 9.6 - i * .9, .17), (0, 0, .085 + i * .17), bev=.02, var=.4)      # steps all round
    z = .85; H = 8.4; open_ = 3.1; h.box((21., 7., 30), (0, 0, -15.), bev=.05, var=.4)
    # four piers with paired columns, a wide arch in the middle and a narrow one on each side
    for x, w in ((-7.6, 1.9), (-4.15, 2.1), (4.15, 2.1), (7.6, 1.9)): h.box((w, 2.6, H), (x, 0, z + H / 2), bev=.03, var=.5); h.box((w + .25, 2.9, .55), (x, 0, z + .28), bev=.04, var=.4); h.box((w + .2, 2.8, .22), (x, 0, z + 5.0 - .11), bev=.04, var=.4) if abs(x) > 5 else None
    def arch(cx, r, spring, top, dep=2.6):      # the wall over an opening, cut out in a half circle, with a moulding round it
        a = np.linspace(PI, 0, 41); X, Z = cx + np.cos(a) * r, z + spring + np.sin(a) * r
        for y, s in ((-dep / 2, 1), (dep / 2, -1)): V = np.concatenate([np.stack([X, np.full(41, y), Z], 1), np.stack([X, np.full(41, y), np.full(41, z + top)], 1)]); i = np.arange(40); f = np.stack([i, i + 1, i + 42, i + 41], 1); h.add(V, f if s > 0 else f[:, ::-1], .5)
        V = np.concatenate([np.stack([X, np.full(41, -dep / 2), Z], 1), np.stack([X, np.full(41, dep / 2), Z], 1)]); i = np.arange(40); h.add(V, np.stack([i, i + 41, i + 42, i + 1], 1), .5)
        for k, (o, t) in enumerate(((.10, .055), (.26, .035), (.36, .06))): b = np.linspace(PI, 0, 50); (g if k == 1 else h).tube(np.stack([cx + np.cos(b) * (r + o), np.full(50, -dep / 2 - .05), z + spring + np.sin(b) * (r + o)], 1), t, 8)
        h.box((.55, .5, .95), (cx, -dep / 2 - .10, z + spring + r + .42), bev=.05, var=.3)
    arch(0, open_, 5.0, H); arch(-5.9, .85, 3.9, 5.0 + .0); arch(5.9, .85, 3.9, 5.0 + .0)
    for x in (-5.9, 5.9): h.box((1.7, 2.6, H - 5.0), (x, 0, z + 5.0 + (H - 5.0) / 2), bev=.03, var=.5); g.lathe([(.0, -.06), (.50, -.06), (.56, 0), (.50, .06), (.40, .04), (.36, .0), (.0, .05)], k=36) if 0 else None
    for x in (-8.15, -7.05, -4.75, -3.55, 3.55, 4.75, 7.05, 8.15):      # columns in front
        h.box((.98, .98, 1.1), (x, -1.95, z + .55), bev=.03, var=.4); base(h, .36, (x, -1.95, z + 1.1)); shaft(h, .36, z + 1.46, z + H - .82, (x, -1.95, 0), 20, 6, 14); capital(g, .304, .82, (x, -1.95, z + H - .82), PI / 4)
    e = z + H      # architrave, frieze with garlands, cornice with teeth
    for wd, dp, z0, z1, m in ((18.6, 4.9, 0, .34, h), (18.75, 5.05, .34, .42, g), (18.6, 4.9, .42, 1.08, h), (18.9, 5.2, 1.08, 1.2, h), (19.5, 5.8, 1.42, 1.62, h), (19.75, 6.05, 1.62, 1.72, g)): m.box((wd, dp, z1 - z0), (0, 0, e + (z0 + z1) / 2), bev=.025, var=.4)
    for x in np.arange(-9.5, 9.51, .38): h.box((.2, .22, .22), (x, -2.68, e + 1.31), bev=.01, var=.4)
    for x in np.arange(-8.1, 8.2, 1.8): u = np.linspace(-.72, .72, 15); g.tube(np.stack([x + u, np.full(15, -2.50), e + .92 - .30 * (1 - (u / .72) ** 2)], 1), .045 + .035 * np.cos(u / .72 * 1.4), 7)
    a0 = e + 1.72; h.box((11.2, 3.6, 2.0), (0, .2, a0 + 1.0), bev=.03, var=.4); h.box((11.7, 4.1, .28), (0, .2, a0 + 2.14), bev=.05, var=.4); h.box((12.0, 4.3, .10), (0, .2, a0 + 2.33), bev=.03, var=.4); [g.box((w, .05, .06), (x, -1.62, a0 + q), bev=.01) for x, w in ((-3.65, 2.9), (0, 3.7), (3.65, 2.9)) for q in (.32, 1.68)]; [g.box((.06, .05, 1.36), (x + e_ * w / 2, -1.62, a0 + 1.), bev=.01) for x, w in ((-3.65, 2.9), (0, 3.7), (3.65, 2.9)) for e_ in (-1, 1)]
    for x, w in ((-3.65, 2.4), (0, 3.1), (3.65, 2.4)):      # leaves in scrolls between them
        for e_ in (-1, 1):
            for q, r_ in ((.18, .40), (.62, .30)): t = np.linspace(0, 1, 26); a = t * PI * 3.2 + (0 if e_ > 0 else PI); u = r_ * (1 - .8 * t); h.tube(np.stack([x + e_ * w * q * .72 + np.cos(a) * u, np.full(26, -1.60), a0 + 1. + np.sin(a) * u * e_], 1), .055 * (1.15 - t), 6)
    # letters of gold would be too much: a sunburst instead, and in it the reason why we are here
    cz = a0 + 3.95; at = W((0, .1, cz)); 
    for i in range(48): a = i * 2 * PI / 48; r1 = 2.35 if i % 2 == 0 else 1.75; g.tube([(math.cos(a) * 1.02, .25, cz + math.sin(a) * 1.02), (math.cos(a) * r1, .25, cz + math.sin(a) * r1)], [.075, .012], 6)
    g.tube(np.stack([np.cos(np.linspace(0, 2 * PI, 60)) * 1.05, np.full(60, .25), cz + np.sin(np.linspace(0, 2 * PI, 60)) * 1.05], 1), .09, 10); h.box((2.2, 1.9, .55), (0, .1, a0 + 2.65), bev=.05, var=.4); g.lathe([(.55, 0), (.60, .08), (.34, .2), (.30, .3), (.46, .4)], (0, .1, a0 + 2.9), 32); spud(at, .92, M_gold, 4)
    for x in (-8.3, -6.9, 6.9, 8.3): h.box((.9, .9, .5), (x, -1.3, e + 1.97), bev=.04, var=.4); h.lathe([(.18, 0), (.22, .05), (.10, .16), (.22, .34), (.34, .62), (.33, .85), (.20, 1.02), (.12, 1.08), (.16, 1.14), (.10, 1.24), (.0, 1.5)], (x, -1.3, e + 2.22), 28)
    # the doors stand open: bars, scrolls and leaves of wrought and gilded iron
    for sd in (-1, 1):
        th = math.radians(64) * sd; R2 = np.array(Matrix.Rotation(-th if sd > 0 else -th, 3, "Z")); d.xf = (M @ R2, tuple(W((sd * open_, .2, z)))); w = -sd * open_
        d.tube([(0, 0, 0), (0, 0, 5.1)], .075, 8); d.tube([(w, 0, 0), (w, 0, 7.9)], .06, 8); top = lambda q: 5.0 + math.sqrt(max(0., open_ ** 2 - (open_ - abs(q)) ** 2)) * .96
        for zz in (.12, 1.55, 1.75, 4.6, 4.8): d.tube([(0, 0, zz), (w, 0, zz)], .045, 6)
        for q in np.linspace(0, 1, 13)[1:-1]: d.tube([(w * q, 0, .12), (w * q, 0, top(w * q))], .026, 6)
        d.tube([(w * q, 0, top(w * q)) for q in np.linspace(0, 1, 24)], .06, 8)
        def scroll(cx, cz_, r, flip, turns=1.6): t = np.linspace(0, 1, 34); a = t * 2 * PI * turns; q = r * (1 - .82 * t); d.tube(np.stack([cx + flip * np.cos(a) * q, np.full(34, -.05), cz_ + np.sin(a) * q], 1), np.linspace(.036, .02, 34), 6)
        for zz, r in ((.85, .52), (3.2, .60), (2.35, .34), (4.05, .34), (5.7, .50)):
            for q in (.25, .72): scroll(w * q, zz, r, 1, 1.7); scroll(w * q, zz, r * .62, -1, 1.3)
    h.xf = g.xf = d.xf = None; h.put("gate", M_far); g.put("gate_gold", M_goldf, True); d.put("gate_doors", M_goldf, True)
    for sd in (-1, 1):      # walls that run off into the clouds on both sides
        a = W((sd * 9.6, 0, 0)); b = W((sd * 34, 9, 0)); P = np.linspace(a[:2], b[:2], 40); rail(P, GATE_Z + .8, "gaterail", M_far, .30); h = Heap(); h.box((26.5, .9, 22), tuple((a[:2] + b[:2]) / 2) + (GATE_Z - 10.2,), (0, 0, math.atan2(b[1] - a[1], b[0] - a[0])), .04, .5); h.put("gatewall", M_far)
        for q in (.0, .33, .66): p = a[:2] * (1 - q) + b[:2] * q; bouquet((p[0], p[1] - .4, GATE_Z + 1.9), .9, 420, int(q * 10) + 3 + (sd > 0) * 5)

def cypress(x, y, z, high, seed):
    r = np.random.default_rng(seed); n = int(5200 * high / 9); t = r.random(n) ** .8; a = r.uniform(0, 2 * PI, n); w = high * .105 * np.sin(np.clip(t * .93 + .07, 0, 1) * PI) ** .6 * (1.12 - t * .62) * (1 + .18 * np.sin(a * 5 + t * 21)); q = w * r.uniform(.72, 1.05, n); P = np.stack([x + np.cos(a) * q, y + np.sin(a) * q, z + t * high], 1); d = unit(np.stack([np.cos(a) * .35, np.sin(a) * .35, np.ones(n)], 1) + r.normal(0, .14, (n, 3))); scatter("cypress", T_cyp, P, rot_to_euler(frame(d, up=(.3, .2, .1))), r.uniform(.8, 1.4, n) * high / 9); h = Heap(); h.tube([(x, y, z - .5), (x, y, z + high * .8)], [.16, .03], 8); h.put("cyptrunk", M_bark2, True)
L_cyp = leaf_mat("l_cyp", "3a5a30", "6d8c4c", "b4c860", .5, .5, light=.38); T_cyp = tw("cyp", "long", L_cyp, 4, n=60, size=(.07, .13), length=.62, spread=.55, droop=.0, tip=8)
def trees():
    M = np.array(Matrix.Rotation(-TURN, 3, "Z")); 
    for x, y, hg, s in ((-12.6, 1.2, 9.5, 1), (12.6, 1.2, 9.5, 2), (-17., 2.8, 8.2, 3), (17., 2.8, 8.2, 4), (-21.5, 4.4, 7.4, 5), (21.5, 4.4, 7.4, 6)): p = M @ np.array([x, y, 0.]); cypress(GATE[0] + p[0], GATE[1] + p[1], GATE_Z + .4, hg, s)

def mist():
    """Clouds that rest against the terrace, the arches and the foot of the gate."""
    m = Mat("puff"); v = m.n("VolumePrincipled", Color=(1., .9985, .996), Density=.62, Anisotropy=.35); v.inputs["Density Attribute"].default_value = "density"; m.t.links.new(v.outputs[0], m.out.inputs["Volume"]); vol = {}
    def puff(k, x, y, z, s, turn, flat=1.):
        if k not in vol: vol[k] = bpy.data.volumes.new("puff_" + k); vol[k].filepath = os.path.abspath("%s/puff_%s.vdb" % (ARG["clouds"], k)); vol[k].materials.append(m.m)
        o = link(bpy.data.objects.new("puff", vol[k])); o.location = (x, y, z); o.rotation_euler.z = turn; o.scale = (s, s, s * flat)
    M = np.array(Matrix.Rotation(-TURN, 3, "Z")); G = lambda x, y: tuple(GATE + (M @ np.array([x, y, 0.]))[:2])
    # metres: they are some seventy long, forty wide and fifteen high; z is where they begin
    for (x, y), z, s, k, t, f in ((G(-24, -2), -9.6, .40, "a", -.4, .95), (G(-15, -6), -9.4, .22, "b", .3, 1.2), (G(-35, 5), -9.4, .48, "b", .5, 1.1), (G(24, -1.5), -9.4, .40, "b", .35, 1.25), (G(15.5, -7), -9.6, .23, "a", 2.4, 1.), (G(36, 6), -10., .50, "a", 2., 1.), (G(0, 36), -13., .60, "a", .3, 1.)): puff(k, x, y, z, s, t, f)
    for q, sd, z, s, k, t in ((15, 9., -12.8, .30, "b", 1.), (24, -9.5, -13.2, .32, "a", 2.), (33, 9.5, -13.4, .34, "a", .2), (41, -9., -13., .28, "b", 3.3)): i = np.searchsorted(WAY_S, q); p = WAY[i] + WAY_SIDE[i] * sd; puff(k, p[0], p[1], z, s, t)
    for a, r, z, s, k, t in ((170, 25, -11.5, .42, "b", 1.2), (146, 27, -12.4, .46, "a", .3), (120, 28, -12.2, .44, "b", 0.), (92, 28, -12.4, .46, "a", 2.), (68, 27, -12.6, .40, "b", 5.6), (196, 25, -11.5, .40, "a", 3.), (-10, 26, -12.2, .40, "b", .5)): p = on_rim(math.radians(a), r); puff(k, p[0], p[1], z, s, t)

def landing():
    """A small round terrace of its own beyond the balustrade, where the stage with the machines stands (World.HEAVEN_STAGE), seen just over the rail."""
    slabs(LAND, [0., 1.5, 3.0, 4.5, 5.05, 6.4, 7.9, LAND_RIM + .31], LAND_RIM); h = Heap(); h.box((3.2, 2.6, .30), (LAND[0], (MID[1] + RIM + LAND[1] - LAND_RIM) / 2, -.17), bev=.03, var=.4); h.put("landing_step", M_step); h = Heap(); at = lambda a: LAND + np.array([math.cos(a), math.sin(a)]) * (LAND_RIM - .10)
    for lo, hi in ((-26, 56), (124, 206)):
        t = np.linspace(math.radians(lo + 3), math.radians(hi - 3), 60); rail(np.stack([LAND[0] + np.cos(t) * (LAND_RIM - .10), LAND[1] + np.sin(t) * (LAND_RIM - .10)], 1), 0., "landrail", M_wall)
        for a in (lo, hi): x, y = at(math.radians(a)); pedestal(h, x, y, 0, math.radians(a), .62, 1.12); urn(x, y, 1.12, .80)
    h.put("landing_posts", M_wall)

def standin():      # what the game puts here itself: it keeps some of the sky off the floor. The camera does not see it, and it throws no shadow of the sun, because the game does that
    h = Heap(); h.box((10, .55, .12), (0, -.72, .26)); h.box((20, 4.4, .5), (0, -4.25, .25)); h.box((9.7, 2.15, .8), (STAGE[0], STAGE[1] + .9, .4)); o = h.put("stand", plain("standin", "5a4a40", .8)); o.visible_camera = False; o.visible_glossy = False; return o

for g in ("sun", "sky", "glory"): S.view_layers[0].lightgroups.add(name=g)
SKIP = ARG.get("skip", "").split(",")
for f in (terrace, edge, causeway, gate, trees, mist, landing, standin):
    if f.__name__ not in SKIP: r_ = f(); print("built", f.__name__, flush=True)
so = sunlight(S, "sun")
if "standin" not in SKIP:      # the sun passes through it
    c_ = bpy.data.collections.new("nosun"); c_.objects.link(r_); so.light_linking.blocker_collection = c_; c_.collection_objects[0].light_linking.link_state = "EXCLUDE"
W_ = bpy.data.worlds.new("sky"); S.world = W_; W_.use_nodes = True; W_.lightgroup = "sky"; t = W_.node_tree; t.nodes.clear(); e = t.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(os.path.abspath(ARG["pano"])); e.image.colorspace_settings.name = "Linear Rec.709"; mp = t.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = PI / 2 * float(ARG.get("quarter", 1)); tc = t.nodes.new("ShaderNodeTexCoord"); bg = t.nodes.new("ShaderNodeBackground"); o_ = t.nodes.new("ShaderNodeOutputWorld"); t.links.new(tc.outputs["Generated"], mp.inputs[0]); t.links.new(mp.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], bg.inputs[0]); t.links.new(bg.outputs[0], o_.inputs[0]); W_.cycles.sampling_method = "MANUAL"; W_.cycles.sample_map_resolution = 1024
# what waits behind the gate shines through it
M = np.array(Matrix.Rotation(-TURN, 3, "Z")); p = GATE + (M @ np.array([0, 15., 0]))[:2]; l = bpy.data.lights.new("glory", "AREA"); l.shape = "DISK"; l.size = 9.; l.energy = 9000; l.color = (1., .80, .50); l.spread = math.radians(110); lo = link(bpy.data.objects.new("glory", l)); lo.location = (*p, GATE_Z + 6.); lo.rotation_euler = (Vector((*GATE, GATE_Z + 3.)) - lo.location).to_track_quat("-Z", "Y").to_euler(); lo.lightgroup = "glory"; lo.visible_camera = False
bpy.ops.wm.save_as_mainfile(filepath=ARG["save"], compress=True); print("saved", ARG["save"], len(S.objects), "objects")
