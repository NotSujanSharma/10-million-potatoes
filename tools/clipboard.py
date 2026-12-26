"""The clipboard: the shop. It leans on the fryer or hangs from a thread, and picked up it fills the screen.
usage: python3 tools/clipboard.py                                       draws its surfaces: hardboard, paper, steel, the thread (shaders/table/hard_*, sheet_*, plate_n.png, ui/twine.png)
       blender -b --factory-startup -P tools/clipboard.py [-- quick] [model] [photo]
                                                                        models/clipboard.glb with its light, traced once as it leans and once as it hangs (shaders/table/light_print_*, light_hard_*), and ui/clipboard.webp, the photograph of the big one
It lies flat here, y up, its middle at the origin; src/world/clipboard.gd knows the same measures and puts it where it belongs.
tools/table.py borrows its shape, because it takes light from the fryer and the counter."""
import math, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PI2 = 2 * math.pi
SIZE = (3.20, 1.98, .036); LEAF = (2.96, 1.70); LEAF_Z = .085       # board; sheets; how far their middle lies below the middle of the board
LEAN, TURN, AT_X = math.radians(32), math.radians(-2.5), 3.46        # how far back it leans, how far it turns to the player, where its middle stands
LIGHT_HUNG = (-.42, .50, -.75); LIGHT_LEAN = (-.42, .80, -.38)        # where most of the light comes from: beside the board (x right, y towards you, z down), and in the world. src/world/clipboard.gd has them too
BRIGHT = 1.5                                                         # the light pictures hold this much and less

# It must not stand higher than the fryer: the baskets hang behind it, and their handles reach out over its edge.
def pose(rot):
    """rotation and place of the board: its lower edge on the counter, its back on the corner of the fryer"""
    from fryer import FRYER
    R = rot((0, 1, 0), TURN) @ rot((1, 0, 0), LEAN); n = R @ np.array([0, 1., 0]); C = FRYER + [-1.95 / 2 + .022, .930, 1.45 / 2 - .012]; t = SIZE[2] / 2
    T = np.array([AT_X, math.sin(LEAN) * SIZE[1] / 2 + math.cos(LEAN) * t, 0.]); T[2] = C[2] + (t + n[0] * (C[0] - T[0]) + n[1] * (C[1] - T[1])) / n[2]; return R, T

# ------------------------------------------------------------------ shapes
def sheet(nu, nv, much, lift, curl, leaf=LEAF, dz=LEAF_Z, fold=.007, half=.575):
    """a sheet of paper: held flat by the clip, restless towards its free corners, and once folded down the middle. Those below have less of that (much), so that none comes through another"""
    u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv)); free = np.clip((v + .80) / 1.80, 0, 1); loose = free ** 2
    y = loose * (.004 * np.sin(u * 2.3 + 5.2) + .004) + curl[0] * np.clip((-u * .62 + v - .98) / .62, 0, 1) ** 1.8 + curl[1] * np.clip((u * .62 + v - .98) / .62, 0, 1) ** 1.8 + .010 * np.clip((v - .86) / .14, 0, 1) ** 2
    # strain that fans out from the ends of the jaw, damp-and-dry waves, the fold
    a = np.arctan2(u * leaf[0] / 2, (v + 1.35) * leaf[1] / 2); y = y + .0040 * np.sin(a * 11 + 1.1) * np.clip(1 - free * .75, 0, 1) * np.clip(free * 4, 0, 1) + .0045 * free * np.sin(u * 5.1 + v * 1.9 + .6) * np.sin(v * 3.3 - u * 1.2 + .4) + fold * np.exp(-np.abs(u) * leaf[0] / 2 / .30) * np.clip(free * 1.6, 0, 1)
    y = lift + much * (y + .0035 * np.exp(-((np.abs(u) * leaf[0] / 2 - half - .06) / .07) ** 2) * np.exp(-((v + 1) / .12) ** 2))      # it swells beside the jaw
    P = np.stack([u * leaf[0] / 2, y, v * leaf[1] / 2 + dz], -1).reshape(-1, 3); return P, np.stack([(u + 1) / 2, (v + 1) / 2], -1).reshape(-1, 2)

def pad(pp, n, top, leaf, dz, curl, fold=.007, size=1.):
    """the sheets below: knocked square once, and a few that slipped since. Two are the coloured copies of an order form"""
    from table import grid, rot
    for i in range(n):
        r = np.random.default_rng(70 + i); stray = i in (2, 5, 9); nu, nv = 65, 41; P, U = sheet(nu, nv, (i + 1) / (n + 1), top + .0010 + i * .0165 / n, curl, leaf, dz, fold)
        a = r.normal(0, .0100 if stray else .0016); d = [r.normal(0, .014 if stray else .004), 0, abs(r.normal(0, .010)) if stray else r.normal(.001, .003)]
        pp.add(P @ rot((0, 1, 0), a * size).T + np.array(d) * size, [f[::-1] for f in grid(nu, nv)], U, (1. if i == 7 else 2. if i == 4 else 0., 0.))

# What the game prints comes as one picture, PRINT dots large: the page on top, under it the four tabs and the strip of tape. src/world/clipboard.gd draws it.
PRINT = (1242, 870); PAGE = (1242, 713); TABS = [(1200, 44 + k * 158, 156, 140, k * 160, 724) for k in range(4)]; TAPE = (884, -84, 300, 66, 650, 724)       # x, y, width and height in dots of the page; where in the picture
def label(m, q, y, round_, turn=0., thick=.004, dots=LEAF[0] / PAGE[0], at=(-LEAF[0] / 2, LEAF_Z - LEAF[1] / 2)):
    """a piece of card or tape; round_ says how much its right corners are rounded off, 0 tears its ends instead"""
    x, z, w, h, u, v = q; a = np.linspace(0, math.pi / 2, 9)
    if round_: E = [(0, 0)] + [(w - round_ + round_ * math.sin(b), round_ - round_ * math.cos(b)) for b in a] + [(w - round_ + round_ * math.cos(b), h - round_ + round_ * math.sin(b)) for b in a] + [(0, h)]
    else: r = np.random.default_rng(3); n = 22; j = lambda s: np.cumsum(r.normal(0, 1.5, n + 1)) * .7 + r.uniform(0, 3, n + 1); p, o = j(0), j(1); p -= p.min(); o -= o.min(); E = [(p[i], h * i / n) for i in range(n, -1, -1)] + [(w - o[i], h * i / n) for i in range(n + 1)]
    E = np.array(E); E = np.concatenate([E, [[w / 2, h / 2]]]); U = np.stack([(u + np.clip(E[:, 0], 1, w - 1)) / PRINT[0], (v + np.clip(E[:, 1], 1, h - 1)) / PRINT[1]], 1); c, s = math.cos(turn), math.sin(turn); D = E - [w / 2, h / 2]; E = np.stack([c * D[:, 0] - s * D[:, 1], s * D[:, 0] + c * D[:, 1]], 1) + [x + w / 2, z + h / 2]
    P = np.stack([E[:, 0] * dots + at[0], 0 * E[:, 0] + y, E[:, 1] * dots + at[1]], 1); n = len(P) - 1; m.add(P, [((i + 1) % n, i, n) for i in range(n)], U)
    R = P[:n]; m.add(np.concatenate([R, R - [0, thick, 0]]), [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], np.concatenate([U[:n], U[:n]]))

def clip(st, top, z0, k=1.):
    """one sheet of steel, bent and pressed, held down on the paper by a spring; k makes it smaller. Its foot stands at z0"""
    from table import Mesh, grid, rot, unit, curve, PI
    from fryer import rbox, tube, turned
    m = Mesh(); smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    # seen from the side as (z, y): a rolled lip on the paper, up the jaw, over the back, and the lever you press
    S = np.array(curve([(.152, .055), (.156, .043), (.150, .034), (.138, .031), (.122, .035), (.085, .052), (.045, .092), (.0, .112), (-.045, .104), (-.085, .108), (-.135, .134), (-.185, .166), (-.215, .180)], 9)); n = len(S); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(S, axis=0).T))]); L = s[-1]; s /= L
    half = np.interp(s, [0, .10, .43, .58, .73, .93, 1], [.570, .575, .575, .47, .335, .325, .322]); half = np.convolve(np.pad(half, 7, "edge"), np.ones(15) / 15, "valid")
    e = np.clip((s - (1 - .055 / L)) * L, 0, .055); half = half - (.055 - np.sqrt(np.maximum(.055 ** 2 - e ** 2, 0))); e = np.clip(.018 - s * L, 0, .018); half = half - (.018 - np.sqrt(np.maximum(.018 ** 2 - e ** 2, 0)))      # corners rounded off
    d = unit(np.gradient(S, axis=0)); nn = np.stack([d[:, 1], -d[:, 0]], 1); nn *= np.sign(nn[n // 2, 1]); c = 73; V = []
    for side in (1, -1):
        for i in range(n):
            x = np.sin(np.linspace(-1, 1, c) * PI / 2 * .92) / math.sin(PI / 2 * .92); X = x * half[i]
            rib = .0075 * smooth(.255, .285, s[i]) * smooth(.375, .345, s[i]) * smooth(.485, .455, np.abs(X)) - .0060 * smooth(.735, .77, s[i]) * smooth(.945, .91, s[i]) * smooth(.255, .225, np.abs(X))      # a stiffening bead on the jaw, a thumb rest on the lever
            edge = -.010 * smooth(.030, 0, half[i] - np.abs(X)) * smooth(.12, .2, s[i]); w = .0055 * side + rib + edge; e = S[i] + nn[i] * w[:, None]
            V.append(np.stack([X, e[:, 1] + .006 * (1 - x * x) * (s[i] > .16), e[:, 0]], 1))
    V = np.concatenate(V); F = grid(c, n); q = c * n; F = [f[::-1] for f in F] + [tuple(i + q for i in f) for f in F]; rim = [i for i in range(c)] + [c * j + c - 1 for j in range(1, n)] + [q - 1 - i for i in range(1, c)] + [c * j for j in range(n - 2, 0, -1)]; F += [(a, b, b + q, a + q) for a, b in zip(rim, rim[1:] + rim[:1])]; m.add(V, F, None, (0, 0), True)
    rbox(m, (1.02, .010, .20), .004, (0, .005, -.020), None, 0, .03, None, 6)                                      # its foot, riveted to the board
    for x in (-1, 1):
        rbox(m, (.012, .085, .115), .005, (x * .490, .048, -.004), None, 0, .03); turned(m, [(0, .010), (.033, .010), (.033, .014), (.030, .021), (.022, .027), (.010, .030), (0, .031)], 28, np.array([x * .43, 0, -.080]))
        a = np.arange(0, 11 * 2 * PI, PI / 10); tube(m, np.stack([x * (.16 + .235 * a / a[-1]), .066 + .030 * np.cos(a), -.002 + .030 * np.sin(a)], 1), .0075, 8)      # the spring
    tube(m, np.array([(-.50, .066, -.002), (0, .066, -.002), (.50, .066, -.002)]), .013, 14)
    e = np.array([0, .159, -.148]); a = np.linspace(0, 2 * PI, 41)[:-1]; Q = rot((1, 0, 0), .56); ring = np.stack([np.cos(a) * .043, 0 * a, np.sin(a) * .043], 1) @ Q.T + e; tube(m, ring, .008, 10, 0, True); m.add(np.concatenate([ring + Q @ [0, .001, 0], [e + Q @ np.array([0, .001, 0])]]), [((i + 1) % 40, i, 40) for i in range(40)], None, (1, 0))      # the hole it hangs from
    for v, u2 in zip(m.v, m.uv2): st.add(v * k + [0, top + .0255 * (1 - k), z0], [], np.stack([v[:, 0], v[:, 2]], 1), u2)
    st.f = [tuple(q) for q in m.f]

def parts():
    """hardboard, steel, the sheets below, the page on top, and the tabs with the strip of tape"""
    from table import Mesh, grid
    from fryer import rbox
    hb, st, pp, pg, lb = Mesh(), Mesh(), Mesh(), Mesh(), Mesh(); W, L, t = SIZE; top = t / 2
    rbox(hb, (W, t, L), .012, (0, 0, 0), None, 0, .13, lambda V: np.stack([V[:, 0] / W + .5, V[:, 2] / L + .5], 1), 9); pad(pp, 11, top, LEAF, LEAF_Z, (.030, .075))
    P, U = sheet(129, 81, 1, top + .022, (.030, .075)); pg.add(P, [f[::-1] for f in grid(129, 81)], U * [1, PAGE[1] / PRINT[1]])
    for i, q in enumerate(TABS): label(lb, q, top + .0150 + .0008 * i, 20, (.010, -.006, .004, -.011)[i])
    label(lb, TAPE, top + .0025, 0, -.012, .002); clip(st, top, -L / 2 + .165); return {"hardboard": hb, "clip": st, "sheets": pp, "page": pg, "labels": lb}
def body():
    """the same, leaning on the fryer"""
    from table import rot
    R, T = pose(rot); P = list(parts().values())
    for m in P: m.v = [v @ R.T + T for v in m.v]
    return P

# ------------------------------------------------------------------ the big one: S dots large, as src/ui/shop.gd has it, and photographed with WIDE dots of air round it
S = (1420, 836); SHEET = (26, 40, 1368, 774); DIV = [(1360, 120 + i * 128, 92, 118) for i in range(4)]; DOT = 3.2 / S[0]; WIDE = (70, 60); SHARP = 1.6
def big():
    from table import Mesh, grid
    from fryer import rbox
    hb, st, pp, pg, lb = Mesh(), Mesh(), Mesh(), Mesh(), Mesh(); W, L, t = 3.2, S[1] * DOT, .036; top = t / 2; leaf = (SHEET[2] * DOT, SHEET[3] * DOT); dz = (SHEET[1] + SHEET[3] / 2 - S[1] / 2) * DOT
    rbox(hb, (W, t, L), .010, (0, 0, 0), None, 0, .055, lambda V: np.stack([V[:, 0] / W + .5, V[:, 2] / L + .5], 1), 9); pad(pp, 11, top, leaf, dz, (.012, .030), .004, .55)
    P, U = sheet(161, 101, 1, top + .022, (.012, .030), leaf, dz, .004, .31); pg.add(P, [f[::-1] for f in grid(161, 101)], U)
    for m in (pg, pp): m.v = [v + np.stack([np.interp(v[:, 0], [-leaf[0] / 2, 0, leaf[0] / 2], [0, 42 * DOT, 0]), 0 * v[:, 0], 0 * v[:, 0]], 1) for v in m.v]      # folded where the print has its dividing line
    for i, (x, y, w, h) in enumerate(DIV): label(lb, (x, y, w, h, 0, 0), top + .0150 + .0008 * i, 12, (.004, -.003, .002, -.004)[i], .004, DOT, (-1.6, -L / 2))
    clip(st, top, -L / 2 + 14 * DOT, .54); return {"hardboard": hb, "clip": st, "sheets": pp, "page": pg, "labels": lb}

# ------------------------------------------------------------------ surfaces
def draw():
    from PIL import Image, ImageDraw
    enc = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); norm = lambda a: (a - a.mean()) / a.std(); save = lambda a, *n: Image.fromarray(enc(a)).save(os.path.join(ROOT, *n))
    def tools(w, h):
        fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]; return lambda a, s: np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (math.pi * s) ** 2 * (fx * fx + fy * fy)), s=(h, w))
    def strokes(w, h, n, r, long, wide, turn=None, pale=(60, 220)):
        im = Image.new("L", (w * 2, h * 2), 0); d = ImageDraw.Draw(im)
        for i in range(n):
            x, y, a, l = r.uniform(0, w * 2), r.uniform(0, h * 2), r.uniform(0, PI2) if turn is None else r.normal(*turn), r.gamma(1.6, long); b = a + r.normal(0, .5); m = (x + l * math.cos(a), y + l * math.sin(a)); d.line((x, y, *m, m[0] + l * .7 * math.cos(b), m[1] + l * .7 * math.sin(b)), fill=int(r.uniform(*pale)), width=int(r.choice(wide)))
        return np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255
    slope = lambda H: (np.gradient(H, axis=1), np.gradient(H, axis=0))

    def hardboard():
        # tempered hardboard: ground wood pressed to a hard, dark, slightly glossy skin; paler and woolly only where the very edge is rubbed
        w, h = 2048, 1267; r = np.random.default_rng(5); blur = tools(w, h); fib = norm(strokes(w, h, 90000, r, 7, [1, 1, 2]) - strokes(w, h, 90000, r, 7, [1, 1, 2])); cloud = norm(sum(blur(r.standard_normal((h, w)), s) * s * k for s, k in ((8, .5), (30, .8), (100, 1.2))))
        fleck = np.clip(strokes(w, h, 5200, r, 4, [1, 2, 3], None, (90, 255)), 0, 1); c = np.array([.158, .078, .036]) * (1 + .10 * fib[..., None] + .045 * cloud[..., None]) * (1 - .45 * fleck[..., None])
        X, Y = np.meshgrid((np.arange(w) + .5) / w * SIZE[0], (np.arange(h) + .5) / h * SIZE[1]); q = np.maximum(np.stack([np.abs(X - SIZE[0] / 2) - SIZE[0] / 2 + .13, np.abs(Y - SIZE[1] / 2) - SIZE[1] / 2 + .13]), 0); edge = .13 - np.hypot(*q)
        rub = norm(blur(r.standard_normal((h, w)), 14)); wear = np.clip(np.exp(-np.clip(edge, 0, 1) / .0075) * np.clip(.62 + .30 * rub + .10 * fib, 0, 1.2), 0, 1); c = c * (1 - wear[..., None] * .62) + np.array([.33, .20, .11]) * wear[..., None] * .62
        hand = np.exp(-(((X - 3.10) / .16) ** 2 + ((Y - 1.35) / .50) ** 2)) + .8 * np.exp(-(((X - .10) / .16) ** 2 + ((Y - 1.25) / .45) ** 2)); c *= 1 - .22 * np.clip(hand, 0, 1)[..., None]
        sc = strokes(w, h, 110, r, 60, [1, 1, 2], (.3, .8), (40, 170)); c = c + sc[..., None] * np.array([.10, .07, .045]); gx, gy = slope(blur(fib * .30 + cloud * .10 - sc * 2.2 + rub * wear * 1.2, .7))
        save(np.clip(c, 0, 1) ** (1 / 2.2), "shaders", "table", "hard_c.png"); save(np.stack([.5 - gx * .16, .5 - gy * .16, np.clip(.36 + .05 * fib + .10 * cloud * .5 + .45 * wear - .10 * np.clip(hand, 0, 1) + .25 * sc, 0, 1)], -1), "shaders", "table", "hard_n.png")

    def paper():
        # office paper that has been through a kitchen: fibres, a cloudy look-through, creases, thumbs, a few drops of frying oil, the fold down the middle
        w, h = 2048, 1176; r = np.random.default_rng(12); blur = tools(w, h); X, Y = np.meshgrid((np.arange(w) + .5) / w * LEAF[0], (np.arange(h) + .5) / h * LEAF[1]); fib = norm(strokes(w, h, 70000, r, 9, [1, 1, 2]) - strokes(w, h, 70000, r, 9, [1, 1, 2])); cloud = norm(sum(blur(r.standard_normal((h, w)), s) * s * k for s, k in ((5, .7), (14, 1.), (60, 1.)))); slow = norm(blur(r.standard_normal((h, w)), 90))
        H = .11 * fib + .22 * norm(blur(r.standard_normal((h, w)), 1.6)); crease = np.zeros((h, w))
        for i in range(34):                                                # creases: each a line where the slope changes, for a while
            a, x, y, l = r.uniform(0, math.pi), r.uniform(0, LEAF[0]), r.uniform(.1, LEAF[1]), r.uniform(.10, .42); d = (X - x) * math.sin(a) - (Y - y) * math.cos(a) + .010 * np.sin(((X - x) * math.cos(a) + (Y - y) * math.sin(a)) * 21 + i); t = (X - x) * math.cos(a) + (Y - y) * math.sin(a); on = np.exp(-(t / l) ** 4) * np.exp(-np.abs(d) / .12); k = r.uniform(.4, 1.) * r.choice([-1, 1]); H = H + on * np.abs(d) * 150 * k; crease = np.maximum(crease, np.exp(-(d / .0028) ** 2) * np.exp(-(t / l) ** 4) * abs(k) * .6)
        mid = X - LEAF[0] / 2 + .0012 * np.sin(Y * 19); H = H - np.exp(-np.abs(mid) / .016) * 3.0; worn = np.exp(-(mid / .0035) ** 2) * np.clip(.7 + .35 * norm(blur(r.standard_normal((h, w)), 9)), 0, 1.3); crease = np.maximum(crease, worn)
        edge = np.minimum(np.minimum(X, LEAF[0] - X), np.minimum(Y, LEAF[1] - Y)); c = np.ones((h, w, 3)) * (1 + .011 * fib + .014 * cloud + .012 * slow)[..., None]; dirt = lambda k, col: k[..., None] * (1 - np.array(col))
        c *= 1 - dirt(.55 * np.exp(-edge / .10) * np.clip(.5 + .35 * slow + .15 * cloud, 0, 1.2) + .5 * np.exp(-edge / .012), (.93, .87, .76)); c *= 1 - dirt(crease * .8, (.90, .86, .79)); c *= 1 - dirt(np.clip(strokes(w, h, 260, r, 5, [1, 2], None, (60, 230)), 0, 1), (.62, .52, .42))
        def thumb(x, y, s, a, k):
            u, v = (X - x) * math.cos(a) + (Y - y) * math.sin(a), -(X - x) * math.sin(a) + (Y - y) * math.cos(a); e = np.exp(-((u / s) ** 2 + (v / s / 1.45) ** 2) ** 1.6); g = .5 + .5 * np.sin(np.hypot(u * 1.1, v * .8 + .035) * 620 + 2.2 * np.sin(u * 40) + slow); return e * np.clip(.35 + .65 * g * (.7 + .3 * norm(cloud)), 0, 1) * k
        c *= 1 - dirt(np.clip(thumb(2.80, 1.48, .060, .5, .8) + thumb(2.66, 1.60, .056, .9, .5) + thumb(.11, 1.30, .058, -.5, .6) + thumb(1.62, 1.60, .055, .2, .45), 0, 1), (.74, .64, .52)); oil = np.zeros((h, w))
        for x, y, s in ((2.44, 1.55, .030), (2.52, 1.49, .013), (2.35, 1.62, .010), (.42, 1.63, .022), (.50, 1.58, .008), (1.30, 1.64, .012)):
            b = np.arctan2(Y - y, X - x); d = np.hypot(X - x, Y - y) / (s * (1 + .08 * np.sin(b * 3 + x) + .05 * np.sin(b * 7 + y))); oil = np.maximum(oil, np.clip((1.10 - d) / .14, 0, 1) * (.72 + .28 * np.clip((d - .6) / .4, 0, 1)))
        c *= 1 - dirt(oil, (.86, .77, .58)); gx, gy = slope(blur(H, .8)); save(np.clip(c * .97, 0, 1) ** (1 / 2.2), "shaders", "table", "sheet_c.png"); save(np.stack([.5 - gx * .22, .5 - gy * .22, np.clip(oil, 0, 1)], -1), "shaders", "table", "sheet_n.png")

    def nickel():
        # nickel plate: polished once, then ten years of thumbs, scratches and steam. Blue is how dull, alpha would be too much: rust sits in the shader's corners
        w = h = 1024; r = np.random.default_rng(8); blur = tools(w, h); fine = strokes(w, h, 900, r, 60, [1], (.1, .5), (20, 90)); deep = strokes(w, h, 46, r, 70, [1, 2], None, (90, 255)); dent = norm(blur(r.standard_normal((h, w)), 60)); haze = norm(blur(r.standard_normal((h, w)), 34)); spot = np.clip(norm(blur(r.standard_normal((h, w)), 5)) - 1.9, 0, 1)
        gx, gy = slope(blur(dent * 2.6 - fine * .5 - deep * 1.6, .7)); save(np.stack([.5 - gx * .5, .5 - gy * .5, np.clip(.30 + .16 * haze + .30 * fine + .35 * deep + .5 * spot, 0, 1)], -1), "shaders", "table", "plate_n.png")

    def jute():
        # two strands of jute, twisted: one turn, to be laid end to end
        w, h = 48, 96; x, y = np.meshgrid((np.arange(w) + .5) / w * 2.4 - 1.2, np.arange(h) / h); c = np.zeros((h, w, 3)); z = np.full((h, w), -9.); a = np.zeros((h, w)); r = np.random.default_rng(2)
        for k in (0, 1):
            t = PI2 * (y + k / 2); cx, cz = .47 * np.cos(t), .47 * np.sin(t); u = (x - cx) / .56; on = np.clip((1 - np.abs(u)) / .10, 0, 1); up = cz + .56 * np.sqrt(np.clip(1 - u * u, 0, 1)); n = np.clip(.50 - .42 * u + .25 * np.sqrt(np.clip(1 - u * u, 0, 1)), 0, 1.2) * np.clip(.62 + .55 * up, .25, 1.15); hair = .86 + .14 * np.sin((u * 2.2 + y * 7) * PI2) + r.normal(0, .05, (h, w)); s = np.array([.80, .68, .50]) * (n * hair)[..., None]; f = (on * (up > z))[..., None]; c = c * (1 - f) + s * f; z = np.where((up > z) & (on > .5), up, z); a = np.maximum(a, on)
        Image.fromarray(enc(np.concatenate([np.clip(c, 0, 1), a[..., None]], -1)), "RGBA").save(os.path.join(ROOT, "ui", "twine.png"))
    run = [os.fork() or (part(), os._exit(0)) for part in (hardboard, paper, nickel, jute)]      # side by side
    if any(os.waitpid(p, 0)[1] for p in run): sys.exit("a surface failed")
    print("surfaces drawn")

# ------------------------------------------------------------------ light and photograph
COL = {"hardboard": (.17, .09, .045), "clip": (.6, .6, .6), "sheets": (.80, .76, .67), "page": (.80, .76, .67), "labels": (.70, .60, .42)}; SMOOTH = {"hardboard": 40, "clip": 46}
def studio(bpy, L, up, key=15., fill=.85, below=.45, picture=None):
    """a soft sky, a large lamp in direction L, less from below; directions in Godot's axes"""
    from table import B
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); co = nt.nodes.new("ShaderNodeTexCoord"); link = nt.links.new
    def lobe(d, a, b, lo, hi):
        v = nt.nodes.new("ShaderNodeVectorMath"); v.operation = "DOT_PRODUCT"; link(co.outputs["Generated"], v.inputs[0]); d = np.array(d, float); v.inputs[1].default_value = tuple(B @ (d / np.linalg.norm(d))); m = nt.nodes.new("ShaderNodeMapRange"); m.interpolation_type = "SMOOTHSTEP"; link(v.outputs["Value"], m.inputs["Value"])
        for k, x in (("From Min", a), ("From Max", b), ("To Min", lo), ("To Max", hi)): m.inputs[k].default_value = x
        return m.outputs["Result"]
    s = nt.nodes.new("ShaderNodeMath"); s.operation = "ADD"; link(lobe(L, math.cos(.50), math.cos(.16), 0, key), s.inputs[0]); link(lobe(up, -.5, .5, below * fill, fill), s.inputs[1]); bg.inputs[0].default_value = (1, 1, 1, 1); link(s.outputs[0], bg.inputs[1]); return w
def gpu(bpy, spp):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = spp; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 4
    try:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); on = [d for d in p.devices if d.type == "OPTIX"]
        for d in p.devices: d.use = d.type == "OPTIX"
        sc.cycles.device = "GPU" if on else "CPU"
    except Exception as e: print("no graphics card:", e); sc.cycles.device = "CPU"

def model(quick):
    import bpy
    from table import B, rot, say
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    objs = {n: m.build(n, COL[n], SMOOTH.get(n)) for n, m in parts().items()}; gpu(bpy, 64 if quick else 768); bk = bpy.context.scene.render.bake; bk.use_pass_direct = bk.use_pass_indirect = True; bk.use_pass_color = False; bk.margin = 6
    # what it leans among: everything on the counter, turned so that the board lies flat
    R, T = pose(rot); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "models", "table.glb")); from mathutils import Matrix
    M = np.eye(4); M[:3, :3] = B @ R.T @ B.T; M[:3, 3] = -B @ R.T @ T; world = [o for o in bpy.context.scene.objects if o.name not in objs]; tone = {"counter": (.42, .47, .43), "steel": (.6, .61, .61), "plain": (.1, .16, .13), "board": (.6, .4, .2), "ledge": (.6, .4, .2)}
    for o in world:
        n = o.name.split(".")[0]
        if n in objs or n == "glass": bpy.data.objects.remove(o, do_unlink=True); continue
        o.matrix_world = Matrix(M.tolist()) @ o.matrix_world
        if o.type == "MESH": m = bpy.data.materials.new(n); m.use_nodes = True; next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*tone.get(n, (.45, .40, .33)), 1); o.data.materials.clear(); o.data.materials.append(m)
    world = [o for o in bpy.context.scene.objects if o.name not in objs]
    def plane(name, y, w, d):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(B @ np.array(p)) for p in ((-w, y, -d), (-w, y, d), (w, y, d), (w, y, -d))], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 1, 0, 0, 1, 0, 1, 1]); q = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(q); m = bpy.data.materials.new(name); m.use_nodes = True; next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*COL["hardboard"], 1); me.materials.append(m); return q
    face = plane("face", SIZE[2] / 2 + .0004, SIZE[0] / 2, SIZE[1] / 2)
    def shoot(which, size, name=None, one=1.):
        im = bpy.data.images.new("b", size[0], size[1], float_buffer=True); bpy.ops.object.select_all(action="DESELECT")
        for o in which:
            nt = o.data.materials[0].node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; nt.nodes.active = t; o.select_set(True); o.data.uv_layers.active_index = 0; o.data.uv_layers[0].active_render = True
        bpy.context.view_layer.objects.active = which[0]; bpy.ops.object.bake(type="DIFFUSE", target="IMAGE_TEXTURES"); a = np.empty(size[0] * size[1] * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(size[1], size[0], 4).astype(float); bpy.data.images.remove(im)
        if name is None: return a[a.shape[0] // 2, a.shape[1] // 2, :3].mean()
        for ax in (0, 1): a = sum(k * np.roll(a, i, ax) for i, k in ((-1, .22), (0, .56), (1, .22)))
        a = np.sqrt(np.clip(a / one / BRIGHT, 0, 1)); a[..., 3] = 1; out = bpy.data.images.new(name, size[0], size[1]); out.colorspace_settings.name = "Non-Color"; out.pixels.foreach_set(a.astype(np.float32).ravel()); out.file_format = "PNG"; out.filepath_raw = os.path.join(ROOT, "shaders", "table", name + ".png"); out.save(); say(name, (a[..., 1] ** 2 * BRIGHT).min().round(2), (a[..., 1] ** 2 * BRIGHT).max().round(2))
    def corners(o):
        me = o.data; ca = me.color_attributes.get("Col") or me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); me.color_attributes.active_color = ca; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type="DIFFUSE", target="VERTEX_COLORS")
        n = len(me.loops); c = np.empty(n * 4, np.float32); ca.data.foreach_get("color", c); c = c.reshape(-1, 4).astype(float); v = np.empty(n, int); me.loops.foreach_get("vertex_index", v); k = np.empty(n * 3, np.float32); me.corner_normals.foreach_get("vector", k); k = np.round(k.reshape(-1, 3) * 6).astype(int)
        _, i = np.unique(np.concatenate([v[:, None], k], 1), axis=0, return_inverse=True); i = i.ravel(); s = np.zeros((i.max() + 1, 4)); np.add.at(s, i, c); return ca, (s / np.bincount(i)[:, None])[i]
    kept = {}; q = 2 if quick else 1
    for how, L, up in (("hung", LIGHT_HUNG, (0, 0, -1)), ("lean", R.T @ np.array(LIGHT_LEAN), R.T @ np.array([0, 1., 0]))):
        studio(bpy, L, up); lean = how == "lean"; hide = lambda f: [setattr(o, "hide_render", bool(f(o))) for o in bpy.context.scene.objects]
        hide(lambda o: o is not face); one = shoot([face], (32, 32)); say(how, "open", round(one, 3)); hide(lambda o: o in (face, objs["sheets"]) or not lean and o in world)      # nothing below the page may shade it
        shoot([objs["page"], objs["labels"]], (1656 // q, 1160 // q), "light_print_" + how, one); hide(lambda o: o is objs["hardboard"] or not lean and o in world); shoot([face], (1280 // q, 792 // q), "light_hard_" + how, one); hide(lambda o: o is face or not lean and o in world)
        for n, o in objs.items(): ca, c = corners(o); kept[n, how] = np.clip(c[:, :3] / one / BRIGHT, 0, 1), ca.name
    for n, o in objs.items():
        a, b = kept[n, "hung"][0], kept[n, "lean"][0]; y = np.array([.30, .59, .11]); c = np.concatenate([a, np.clip(b @ y / np.maximum(a @ y, .01), 0, 1)[:, None]], 1); o.data.color_attributes["Col"].data.foreach_set("color", c.astype(np.float32).ravel())
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in objs.values()]
    bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "models", "clipboard.glb"), export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False, export_texcoords=True, export_vertex_color="ACTIVE", export_materials="PLACEHOLDER"); say("written")

def photo(quick):
    import bpy
    from table import B, say
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    objs = {n: m.build(n, COL[n], SMOOTH.get(n)) for n, m in big().items()}; gpu(bpy, 64 if quick else 512); sc = bpy.context.scene; studio(bpy, LIGHT_HUNG, (0, 0, -1), 10.5, .62, .25)
    def surface(n, tex, rough, metal=0., bump=1., tint=(1, 1, 1), spec=.5):
        nt = objs[n].data.materials[0].node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); link = nt.links.new; b.inputs["Metallic"].default_value = metal; b.inputs["Specular IOR Level"].default_value = spec; b.inputs["Roughness"].default_value = rough
        def pic(f, space): t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(ROOT, "shaders", "table", f)); t.image.colorspace_settings.name = space; t.interpolation = "Cubic"; return t
        if tex[0]: m = nt.nodes.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = "MULTIPLY"; m.inputs[0].default_value = 1; link(pic(tex[0], "sRGB").outputs[0], m.inputs[6]); m.inputs[7].default_value = (*tint, 1); link(m.outputs[2], b.inputs["Base Color"])
        else: b.inputs["Base Color"].default_value = (*tint, 1)
        t = pic(tex[1], "Non-Color"); s = nt.nodes.new("ShaderNodeSeparateColor"); link(t.outputs[0], s.inputs[0]); c = nt.nodes.new("ShaderNodeCombineXYZ"); link(s.outputs[0], c.inputs[0]); g = nt.nodes.new("ShaderNodeMath"); g.operation = "SUBTRACT"; g.inputs[0].default_value = 1; link(s.outputs[1], g.inputs[1]); link(g.outputs[0], c.inputs[1]); c.inputs[2].default_value = 1
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump; link(c.outputs[0], nm.inputs["Color"]); link(nm.outputs[0], b.inputs["Normal"])
        if n in ("clip", "hardboard"): m = nt.nodes.new("ShaderNodeMapRange"); link(s.outputs[2], m.inputs["Value"]); m.inputs["To Min"].default_value = rough * .5; m.inputs["To Max"].default_value = min(rough * 2.2, 1); link(m.outputs[0], b.inputs["Roughness"])
    surface("hardboard", ("hard_c.png", "hard_n.png"), .36, bump=.8); surface("page", ("sheet_c.png", "sheet_n.png"), .85, bump=.75, tint=(.87, .80, .665), spec=.25); surface("sheets", ("sheet_c.png", "sheet_n.png"), .9, bump=.3, tint=(.82, .75, .62), spec=.2); surface("labels", (None, "sheet_n.png"), .7, bump=.3, tint=(.76, .62, .40), spec=.3); surface("clip", (None, "plate_n.png"), .17, 1., .35, (.72, .73, .73))
    hole = bpy.data.materials.new("hole"); hole.use_nodes = True; next(q for q in hole.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.004, .003, .003, 1); me = objs["clip"].data; me.materials.append(hole); u2 = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["UV2"].data.foreach_get("uv", u2)
    for p in me.polygons: p.material_index = int(u2[p.loop_start * 2] > .5)
    cards = []                                                       # what the steel sees besides the lamp: a dark room with a window and a pale wall, or it would look like plastic
    for at, size, e in (((-2.6, 3.2, -3.4), (2.2, 1.3), 5.), ((3.8, 2.4, -1.0), (1.2, 3.), 1.1), ((.4, 1.6, -4.4), (7., .5), .02), ((0, 5.2, 1.2), (3., .7), 1.6)):
        me = bpy.data.meshes.new("card"); w, h = size; at = np.array(at, float); z = -at / np.linalg.norm(at); x = np.cross([0, 1., 0], z); x /= np.linalg.norm(x); y = np.cross(z, x); me.from_pydata([tuple(B @ (at + x * a * w / 2 + y * b * h / 2)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("card", me); bpy.context.collection.objects.link(o); m = bpy.data.materials.new("card"); m.use_nodes = True; nt = m.node_tree; em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (1, .97, .92, 1); em.inputs[1].default_value = e; nt.links.new(em.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs[0]); me.materials.append(m); o.visible_camera = False; o.visible_diffuse = False; o.visible_shadow = False
    W, H = S[0] + 2 * WIDE[0], S[1] + 2 * WIDE[1]; cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = W * DOT; c = bpy.data.objects.new("c", cam); c.location = (0, 0, 6); bpy.context.collection.objects.link(c); sc.camera = c      # looks straight down
    sc.render.resolution_x, sc.render.resolution_y = round(W * SHARP), round(H * SHARP); sc.render.film_transparent = True; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.40
    sc.render.image_settings.file_format = "WEBP"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.quality = 93; sc.render.filepath = os.path.join(ROOT, "ui", "clipboard.webp"); bpy.ops.render.render(write_still=True); say("photographed")

if __name__ == "__main__":
    try: import bpy; inside = True
    except ImportError: inside = False
    if not inside: draw()
    else:
        a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; both = not ("model" in a or "photo" in a)
        if both or "model" in a: model("quick" in a)
        if both or "photo" in a: photo("quick" in a)
