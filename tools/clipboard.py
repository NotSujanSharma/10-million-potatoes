"""The clipboard that leans on the fryer: the shop. Built into models/table.glb by tools/table.py, so its shadow falls on the fryer and the counter.
Run by itself it draws the surface of the board:  python3 tools/clipboard.py   (writes shaders/table/hard_c.png and hard_n.png)
Same coordinates as tools/table.py. src/world/clipboard.gd knows the same measures."""
import math, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
SIZE = (3.20, 1.98, .036); LEAF = (2.96, 1.70); LEAF_Z = .085       # board; sheets; how far their middle lies below the middle of the board
LEAN, TURN, AT_X = math.radians(32), math.radians(-2.5), 3.46        # how far back it leans, how far it turns to the player, where its middle stands

# It must not stand higher than the fryer: the baskets hang behind it, and their handles reach out over its edge.
def pose(rot):
    """rotation and place of the board: its lower edge on the counter, its back on the corner of the fryer"""
    from fryer import FRYER
    R = rot((0, 1, 0), TURN) @ rot((1, 0, 0), LEAN); n = R @ np.array([0, 1., 0]); C = FRYER + [-1.95 / 2 + .022, .930, 1.45 / 2 - .012]; t = SIZE[2] / 2
    T = np.array([AT_X, math.sin(LEAN) * SIZE[1] / 2 + math.cos(LEAN) * t, 0.]); T[2] = C[2] + (t + n[0] * (C[0] - T[0]) + n[1] * (C[1] - T[1])) / n[2]; return R, T

def sheet(nu, nv, seed, lift, curl):
    """a sheet of paper: flat under the clip, a little restless towards its free corners"""
    r = np.random.default_rng(seed); u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv)); free = np.clip((v + .55) / 1.55, 0, 1) ** 2
    y = lift + free * (.004 * np.sin(u * 2.3 + r.uniform(0, 6)) + .004) + curl[0] * np.clip((-u * .62 + v - .98) / .62, 0, 1) ** 1.8 + curl[1] * np.clip((u * .62 + v - .98) / .62, 0, 1) ** 1.8 + .010 * np.clip((v - .86) / .14, 0, 1) ** 2
    P = np.stack([u * LEAF[0] / 2, y, v * LEAF[1] / 2 + LEAF_Z], -1).reshape(-1, 3); return P, np.stack([(u + 1) / 2, (v + 1) / 2], -1).reshape(-1, 2)

# What the game prints comes as one picture, PRINT dots large: the page on top, under it the four tabs and the strip of tape. src/world/clipboard.gd draws it.
PRINT = (1242, 870); PAGE = (1242, 713); TABS = [(1200, 44 + k * 158, 156, 140, k * 160, 724) for k in range(4)]; TAPE = (884, -84, 300, 66, 650, 724)       # x, y, width and height in dots of the page; where in the picture
def label(m, q, y, round_, turn=0.):
    """a flat piece of paper; round_ says how much its right corners are rounded off, 0 tears its ends instead"""
    x, z, w, h, u, v = q; a = np.linspace(0, math.pi / 2, 7)
    if round_: E = [(0, 0)] + [(w - round_ + round_ * math.sin(b), round_ - round_ * math.cos(b)) for b in a] + [(w - round_ + round_ * math.cos(b), h - round_ + round_ * math.sin(b)) for b in a] + [(0, h)]
    else: r = np.random.default_rng(3); n = 9; E = [(r.uniform(0, 5), h * i / n) for i in range(n, -1, -1)] + [(w - r.uniform(0, 5), h * i / n) for i in range(n + 1)]
    E = np.array(E); E = np.concatenate([E, [[w / 2, h / 2]]]); U = np.stack([(u + E[:, 0]) / PRINT[0], (v + E[:, 1]) / PRINT[1]], 1); c, s = math.cos(turn), math.sin(turn); D = E - [w / 2, h / 2]; E = np.stack([c * D[:, 0] - s * D[:, 1], s * D[:, 0] + c * D[:, 1]], 1) + [x + w / 2, z + h / 2]
    P = np.stack([(E[:, 0] / PAGE[0] - .5) * LEAF[0], 0 * E[:, 0] + y, (E[:, 1] / PAGE[1] - .5) * LEAF[1] + LEAF_Z], 1); n = len(P) - 1; m.add(P, [((i + 1) % n, i, n) for i in range(n)], U)

def body():
    """returns hardboard, steel, the sheets below, the page on top, and the tabs with the strip of tape"""
    from table import Mesh, grid, rot, unit, curve, PI
    from fryer import rbox, tube, turned
    hb, st, pp, pg, lb = Mesh(), Mesh(), Mesh(), Mesh(), Mesh(); W, L, t = SIZE; top = t / 2; R, T = pose(rot)
    rbox(hb, (W, t, L), .011, (0, 0, 0), None, 0, .13, lambda V: np.stack([V[:, 0] / W + .5, V[:, 2] / L + .5], 1))
    for i in range(5):                                                              # the sheets below, none of them quite straight
        r = np.random.default_rng(40 + i); P, U = sheet(20, 16, i, top + .003 + i * .0035, (.004 * i, .006 * i)); a = r.normal(0, .0075); pp.add(P @ rot((0, 1, 0), a).T + [r.normal(0, .010), 0, r.normal(0, .007)], [f[::-1] for f in grid(20, 16)], U)
    P, U = sheet(57, 41, 9, top + .022, (.030, .075)); pg.add(P, [f[::-1] for f in grid(57, 41)], U * [1, PAGE[1] / PRINT[1]])
    for i, q in enumerate(TABS): label(lb, q, top + .0150 + .0008 * i, 20)
    label(lb, TAPE, top + .0025, 0, -.012)
    # the clip: one bent sheet of steel, pressed on the paper by a spring; seen from the side as (z, y)
    z0 = -L / 2 + .165; S = np.array(curve([(.150, .062), (.142, .040), (.120, .031), (.085, .048), (.045, .092), (.0, .112), (-.045, .104), (-.085, .108), (-.135, .134), (-.185, .166), (-.215, .180)], 5)); n = len(S); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(S, axis=0).T))]); s /= s[-1]
    half = np.interp(s, [0, .06, .40, .56, .72, .93, 1], [.555, .575, .575, .47, .335, .325, .285]); half = np.convolve(np.pad(half, 3, "edge"), np.ones(7) / 7, "valid"); d = unit(np.gradient(S, axis=0)); nn = np.stack([d[:, 1], -d[:, 0]], 1); nn *= np.sign(nn[n // 2, 1]); k = 31; V = []
    for side in (1, -1):
        for i in range(n):
            for x in np.linspace(-1, 1, k): e = S[i] + nn[i] * .0065 * side; V.append((x * half[i], top + e[1] + .006 * (1 - x * x) * (s[i] > .1), z0 + e[0]))
    F = grid(k, n); m = k * n; F = [f[::-1] for f in F] + [tuple(i + m for i in f) for f in F]; rim = [i for i in range(k)] + [k * j + k - 1 for j in range(1, n)] + [m - 1 - i for i in range(1, k)] + [k * j for j in range(n - 2, 0, -1)]; F += [(a, b, b + m, a + m) for a, b in zip(rim, rim[1:] + rim[:1])]; st.add(np.array(V), F, None, (0, 0), True)
    rbox(st, (1.02, .010, .20), .004, (0, top + .005, z0 - .020), None, 0, .03)                                   # its foot, screwed to the board
    for x in (-1, 1):
        rbox(st, (.012, .085, .115), .005, (x * .490, top + .048, z0 - .004), None, 0, .03); turned(st, [(0, .010), (.030, .010), (.029, .017), (.018, .023), (0, .025)], 20, np.array([x * .43, top, z0 - .080]))
        c = np.arange(0, 11 * 2 * PI, PI / 7); tube(st, np.stack([x * (.16 + .235 * c / c[-1]), top + .066 + .030 * np.cos(c), z0 - .002 + .030 * np.sin(c)], 1), .0075, 6)      # the spring
    tube(st, np.array([(-.50, top + .066, z0 - .002), (0, top + .066, z0 - .002), (.50, top + .066, z0 - .002)]), .013, 10)
    e = np.array([0, top + .150 + .009, z0 - .148]); a = np.linspace(0, 2 * PI, 25)[:-1]; Q = rot((1, 0, 0), .56); ring = np.stack([np.cos(a) * .043, 0 * a, np.sin(a) * .043], 1) @ Q.T + e; tube(st, ring, .008, 8, 0, True); st.add(np.concatenate([ring + Q @ [0, .001, 0], [e + Q @ np.array([0, .001, 0])]]), [((i + 1) % 24, i, 24) for i in range(24)], None, (1, 0))      # the hole it hangs from
    for m_ in (hb, st, pp, pg, lb): m_.v = [v @ R.T + T for v in m_.v]
    return hb, st, pp, pg, lb

def draw():
    """tempered hardboard: brown fibres pressed flat, dark with years of greasy hands, paler where the edges are worn, a ring from a cup, scratches"""
    from PIL import Image, ImageDraw
    w, h = 1536, 1096; r = np.random.default_rng(5); fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]; blur = lambda a, s: np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (math.pi * s) ** 2 * (fx * fx + fy * fy)), s=(h, w)); norm = lambda a: (a - a.mean()) / a.std()
    im = Image.new("L", (w * 2, h * 2), 128); d = ImageDraw.Draw(im)
    for i in range(52000): x, y, a, l = r.uniform(0, w * 2), r.uniform(0, h * 2), r.uniform(0, PI2), r.uniform(6, 34); d.line((x, y, x + l * math.cos(a), y + l * math.sin(a)), fill=int(np.clip(r.normal(128, 46), 0, 255)), width=int(r.choice([1, 2, 2, 3])))
    fib = norm(np.asarray(im.resize((w, h), Image.LANCZOS), float)); cloud = norm(sum(blur(r.standard_normal((h, w)), s) * s * k for s, k in ((6, .5), (22, .8), (75, 1.2)))); c = np.array([.205, .108, .052]) * (1 + .13 * fib[..., None] + .10 * cloud[..., None])
    X, Y = np.meshgrid((np.arange(w) + .5) / w * SIZE[0], (np.arange(h) + .5) / h * SIZE[1]); edge = np.minimum(np.minimum(X, SIZE[0] - X), np.minimum(Y, SIZE[1] - Y)); wear = np.exp(-edge / .030) * np.clip(.55 + .45 * cloud, 0, 1.3); c = c * (1 - wear[..., None] * .55) + np.array([.42, .27, .155]) * wear[..., None] * .55
    hand = np.exp(-(((X - 2.86) / .22) ** 2 + ((Y - 1.45) / .50) ** 2)) + .8 * np.exp(-(((X - .10) / .20) ** 2 + ((Y - 1.35) / .45) ** 2)); c *= 1 - .30 * np.clip(hand, 0, 1)[..., None]
    ring = np.hypot(X - 2.72, Y - .17); cup = np.exp(-((ring - .30) / .012) ** 2) * np.clip(.7 + .5 * np.sin(np.arctan2(Y - .17, X - 2.72) * 2 + 1), 0, 1); c *= 1 - .38 * cup[..., None]
    sc = Image.new("L", (w * 2, h * 2), 0); d = ImageDraw.Draw(sc)
    for i in range(70): x, y, a, l = r.uniform(0, w * 2), r.uniform(0, h * 2), r.normal(.3, .7), r.gamma(1.6, 70); d.line((x, y, x + l * math.cos(a), y + l * math.sin(a)), fill=int(r.uniform(60, 220)), width=int(r.choice([1, 2])))
    sc = np.asarray(sc.resize((w, h), Image.LANCZOS), float) / 255; c = c + sc[..., None] * np.array([.12, .085, .055]); H = fib * .35 + cloud * .15 - sc * 3.0; gx, gy = np.gradient(blur(H, .8), axis=1), np.gradient(blur(H, .8), axis=0)
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shaders", "table"); enc = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(enc(np.clip(c, 0, 1) ** (1 / 2.2))).save(os.path.join(out, "hard_c.png")); Image.fromarray(enc(np.stack([.5 - gx * .16, .5 - gy * .16, 1 - .25 * np.clip(-fib, 0, 1)], -1))).save(os.path.join(out, "hard_n.png"))
PI2 = 2 * math.pi
if __name__ == "__main__": draw()
