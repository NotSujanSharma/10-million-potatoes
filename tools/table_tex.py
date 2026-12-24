"""Paints the surfaces of everything on the counter into shaders/table/.
usage: table_tex.py [terrazzo] [board] [crate] [linen] [carton] [fry] [badge]      (no name = all, about a minute)
Colour maps carry roughness in alpha. Normal maps: RG slope (0.5 = flat), B cavity, A free. Lengths are world units; one is roughly ten centimetres."""
import numpy as np, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from scipy.spatial import cKDTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "shaders", "table")
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lerp = lambda a, b, t: a + (b - a) * t
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def field(h, w, fy, fx, seed):
    """tileable smooth noise with about fx wiggles across and fy down, unit variance"""
    F = np.fft.rfft2(np.random.default_rng(seed).standard_normal((h, w)).astype(np.float32)); ky = np.fft.fftfreq(h) * h; kx = np.fft.rfftfreq(w) * w
    F *= np.exp(-.5 * ((ky[:, None] / fy) ** 2 + (kx[None] / fx) ** 2)); F[0, 0] = 0; o = np.fft.irfft2(F, (h, w)).astype(np.float32); return o / o.std()
def cloud(h, w, fy, fx, seed, o=4): s = sum(field(h, w, fy * 2 ** k, fx * 2 ** k, seed + k * 97) * .55 ** k for k in range(o)); return s / s.std()
def slope(hgt, k, sy=1., sx=1.):   # hgt in pixels; k scales what is stored
    gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * .5 * sx; gy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * .5 * sy; return np.clip(.5 + .5 * k * np.stack([gx, gy], -1), 0, 1)
def save(name, *ch):
    a = np.concatenate([c[..., None] if c.ndim == 2 else c for c in ch], -1); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, name + ".png"), optimize=True); print(name, a.shape, flush=True)

# ------------------------------------------------------------------ wood
def plank(h, w, scale, seed, ring=.045, early="D9A868", late="A86B34", pores=1., knots=0, flat=None):
    """One board sawn from a tree: distance to the pith gives the growth rings, so flat-sawn faces show cathedrals and quarter-sawn ones straight lines.
    scale = pixels per unit. Returns colour, height (pixels), darkness of the late wood."""
    r = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype(np.float32) / scale; H = h / scale; L = w / scale
    if flat is None: flat = r.random()
    pz = lerp(1.1, .10, flat) * r.uniform(.8, 1.3); py = H * r.uniform(-.2, 1.2) if flat > .4 else -r.uniform(.3, 1.2)
    bow = np.interp(x, np.linspace(0, L, 6), r.normal(0, .035, 6) * (1 + flat)); dep = pz + np.interp(x, np.linspace(0, L, 5), r.normal(0, .10, 5)) * flat
    wob = field(h, w, 2.5, 3, seed + 1) * .012 + field(h, w, 7, 5, seed + 2) * .004
    yy = y - py + bow; pit = np.zeros_like(x); kd = np.zeros_like(x)
    for _ in range(knots):
        kx, ky, kr = r.uniform(.06, .94) * L, r.uniform(.25, .75) * H, r.uniform(.016, .036); q = np.hypot((x - kx) / 1.5, y - ky); yy = yy + np.sign(y - ky) * kr * 1.6 * np.exp(-(q / (kr * 2.2)) ** 2); kd = np.maximum(kd, sm(kr * 1.15, kr * .8, q)); pit = np.maximum(pit, sm(kr * 1.6, kr, q) * sm(kr * .7, kr, q))
    rho = np.hypot(yy, dep) + wob; k = rho / ring; n = np.arange(400); jit = np.cumsum(r.uniform(.45, 1.6, 400)); k = np.interp(k, jit - jit[0], n); fr = k - np.floor(k); yr = r.uniform(.5, 1., 400)[np.floor(k).astype(int) % 400]
    lw = sm(.25, .92, fr) ** 1.6 * sm(1., .955, fr) * yr
    fib = field(h, w, h / 3.2, w / 260, seed + 3); fib2 = field(h, w, h / 9., w / 420, seed + 4); por = sm(1.55, 2.5, field(h, w, h / 2.6, w / 34, seed + 5) + .5 * (1 - lw)) * pores
    fleck = sm(1.7, 2.6, field(h, w, h / 5, w / 30, seed + 6)); tone = cloud(h, w, 1.2, 1.5, seed + 7, 3)
    c = lerp(rgb(early), rgb(late), np.clip(lw * .80 + fib * .055 + fib2 * .05, 0, 1)[..., None]); c = c * (1 + .045 * tone + .030 * fib2)[..., None]
    c = lerp(c, rgb(late) * .66, (por * .46)[..., None]); c = lerp(c, rgb(early) * 1.12, (fleck * .16)[..., None])
    c = lerp(c, rgb(late) * (.62 - .25 * sm(.3, .9, np.sin(np.hypot(x * 90, y * 130)) * .5 + .5))[..., None], (kd * .55)[..., None]); c = lerp(c, rgb(late) * .52, (pit * .30)[..., None])
    return c, -.55 * por - .22 * lw + .10 * fib - .5 * pit, lw

def board():
    """3.3 x 1.9 butcher's board, seven staves glued edge to edge. Below the top lies a strip with the end grain (left half) and the long edge (right half)."""
    W, HT, HE = 2048, 1184, 96; s = W / 3.3; r = np.random.default_rng(5); cuts = np.cumsum(r.uniform(.8, 1.25, 7)); cuts = np.round(np.concatenate([[0], cuts / cuts[-1]]) * HT).astype(int)
    col = np.zeros((HT, W, 3)); hgt = np.zeros((HT, W)); tint = [("D8A566", "A96F39"), ("CF9857", "9A602F"), ("DDAF72", "B27A42"), ("C78C4C", "8F5729"), ("DBAA6A", "AB7039"), ("D3A05E", "A0662F"), ("DEB176", "B47C44")]
    end = np.zeros((HE, W, 3)); eh = np.zeros((HE, W))
    for i in range(7):
        a, b = cuts[i], cuts[i + 1]; c, h, _ = plank(b - a, W, s, 40 + i, ring=r.uniform(.026, .052), early=tint[i][0], late=tint[i][1], pores=.9, flat=[.85, .2, .7, .35, .95, .15, .6][i]); col[a:b] = c; hgt[a:b] = h
        # the same stave seen from its end: arcs of rings, darker because end grain drinks oil
        x0, x1 = a * (W // 2) // HT, b * (W // 2) // HT; yy, xx = np.mgrid[0:HE, x0:x1].astype(np.float32); sx = 1.9 / (W // 2); px, py = r.uniform(x0 - 60, x1 + 60), HE * r.uniform(1.6, 4.)
        q = np.hypot((xx - px) * sx, (yy - py) * .13 / HE) + field(HE, x1 - x0, 2, 2, 90 + i) * .002; f = q / r.uniform(.010, .017); f -= np.floor(f); e = lerp(rgb(tint[i][0]) * .80, rgb(tint[i][1]) * .66, np.clip(sm(.2, .95, f) * sm(1, .93, f) * .85 + .10 * field(HE, x1 - x0, HE / 3, (x1 - x0) / 3, 120 + i), 0, 1)[..., None]); end[:, x0:x1] = e; eh[:, x0:x1] = -.4 * sm(.2, .95, f); end[:, max(0, x0 - 1):x0 + 1] *= .55
    c, h, _ = plank(HE, W - W // 2, s, 77, ring=.03, flat=.3); end[:, W // 2:] = c * .93; eh[:, W // 2:] = h
    y, x = np.mgrid[0:HT, 0:W].astype(np.float32) / s; X = x - 1.65; Y = y - .95
    joint = np.min([np.abs(np.arange(HT) - b) for b in cuts[1:-1]], 0)[:, None] + field(1, W, 1, 30, 3)[0][None] * .25; j = np.exp(-(joint / 1.1) ** 2); col *= (1 - .42 * j)[..., None]; hgt -= 1.0 * j
    # juice groove: a round-cornered channel that stops short of the hanging hole
    gx = np.maximum(np.abs(X + .14) - (1.36 - .22), 0); gy = np.maximum(np.abs(Y) - (.80 - .22), 0); d = np.hypot(gx, gy) - .22 + np.minimum(np.maximum(np.abs(X + .14) - 1.14, np.abs(Y) - .58), 0); gr = np.abs(d) / .040; cup = np.sqrt(np.clip(1 - gr ** 2, 0, 1)); hgt -= cup * .030 * s; lip = np.exp(-((gr - 1.08) / .10) ** 2)
    col *= (1 - .14 * sm(0, .8, cup))[..., None]; col = lerp(col, col * np.array([.86, .74, .62]), (.28 * sm(.4, 1, cup) * (.6 + .4 * sm(-1, 1, field(HT, W, 6, 9, 8))))[..., None]); col *= (1 + .08 * lip)[..., None]
    # years of use: knife marks, a worn pale middle, a wet ring, spots of oil
    im = Image.new("L", (W * 2, HT * 2), 0); dr = ImageDraw.Draw(im)
    for _ in range(420):
        cx, cy = r.normal(-.12, .52), r.normal(.05, .33); a = r.normal(1.50, .20) if r.random() < .8 else r.uniform(0, 3.14); ln = r.gamma(3., .055); dx, dy = np.cos(a) * ln, np.sin(a) * ln; p = [((cx + 1.65 + t * dx + .010 * ln * np.sin(3 * t)) * s * 2, (cy + .95 + t * dy) * s * 2) for t in (-1, -.5, 0, .5, 1)]; dr.line(p, fill=int(r.uniform(60, 255)), width=int(r.choice([1, 1, 2, 2, 3])))
    kn = np.asarray(im.resize((W, HT), Image.LANCZOS), np.float32) / 255 * (cup < .05); fade = sm(-1.2, 1, field(HT, W, 9, 14, 21)); kn *= .45 + .55 * fade
    worn = np.exp(-((X + .1) / 1.0) ** 2 - (Y / .55) ** 2) * (.7 + .3 * fade); col = lerp(col, col ** .92 * np.array([1.05, 1.045, 1.03]), (worn * .75)[..., None]); col = lerp(col, col * np.array([.50, .42, .34]), (kn * .62)[..., None]); hi = np.clip(np.roll(kn, 1, 1) - kn, 0, 1); col = col + (hi * .10)[..., None]; hgt -= kn * .9
    q = np.hypot(X - .95, Y + .52); ang = np.arctan2(Y + .52, X - .95); ringd = np.exp(-((q - .185) / .008) ** 2) * sm(-.6, .9, np.sin(ang * 1 + .8) + .5 * field(HT, W, 20, 30, 31)); col *= (1 - .20 * ringd)[..., None]
    oil = sm(.7, 2.0, cloud(HT, W, 3, 5, 51, 4)); col = lerp(col, col * np.array([.86, .80, .72]), (oil * .55)[..., None]); edge = np.minimum(np.minimum(x, 3.3 - x), np.minimum(y, 1.9 - y)); col *= (1 - .13 * sm(.09, 0, edge))[..., None]; col *= (1 + .06 * sm(.028, 0, edge))[..., None]
    rough = np.clip(.50 + .07 * worn - .15 * oil + .10 * kn - .05 * cup + .035 * field(HT, W, 60, 90, 61), .2, .9)
    ce = np.concatenate([col, np.roll(end, 0, 0)], 0); hh = np.concatenate([hgt, eh], 0); save("board_c", ce * [.94, .925, .90], np.concatenate([rough, np.full((HE, W), .66)], 0)); save("board_n", slope(hh, .8), np.concatenate([1 - .55 * sm(0, 1, cup) - .25 * kn, np.ones((HE, W))], 0))

def crate():
    """sixteen rough-sawn pine slats, one per row; the last carries the grower's stencil"""
    W, R = 1024, 64; C, HH, RO = [], [], []; r = np.random.default_rng(9)
    for i in range(16):
        e, l = [("D9B27C", "A9763F"), ("CDA36C", "9A6936"), ("DCBB8C", "B08350"), ("C39A66", "8E6236")][i % 4]; big, h, lw = plank(R * 2, W * 2, 1500, 200 + i, ring=r.uniform(.022, .05), early=e, late=l, pores=.35, knots=int(r.choice([0, 0, 0, 1, 1])), flat=r.uniform(.3, 1)); c = big.reshape(R, 2, W, 2, 3).mean((1, 3)); h = h.reshape(R, 2, W, 2).mean((1, 3))
        saw = np.sin(np.arange(W)[None] * .42 + 1.5 * field(R, W, 1.5, 6, 300 + i) + np.arange(R)[:, None] * .05); saw *= sm(-.4, 1.2, field(R, W, 2, 5, 330 + i)); fuzz = field(R, W, R / 2.4, W / 22, 360 + i); h = h * .8 + .16 * saw + .22 * fuzz
        grey = sm(-.2, 1.9, cloud(R, W, 1.4, 4, 390 + i, 4)); g = c.mean(-1, keepdims=True); c = lerp(c, g * np.array([.98, .94, .87]), (grey * .62)[..., None]); c *= (1 + .035 * saw + .045 * fuzz)[..., None]; dirt = sm(.6, 2.1, cloud(R, W, 2, 6, 420 + i, 4)); c = lerp(c, c * np.array([.62, .52, .42]), (dirt * .6)[..., None])
        y = np.arange(R)[:, None]; ed = np.minimum(y, R - 1 - y) + 1.2 * field(1, W, 1, 40, 450 + i); c *= (1 - .22 * sm(4, 0, ed))[..., None]
        for nx in (.045, .955):                                                                       # rust weeping from the nails
            q = np.hypot((np.arange(W)[None] / W - nx) * 14, (y / R - .5) * 1.3); c = lerp(c, c * np.array([.55, .36, .24]), (.55 * np.exp(-(q / .10) ** 2) + .22 * np.exp(-((np.arange(W)[None] / W - nx) * 14 / .10) ** 2) * sm(.45, .6, y / R))[..., None])
        if i == 15:
            im = Image.new("L", (W * 2, R * 2), 0); d = ImageDraw.Draw(im); f = ImageFont.truetype(os.path.join(ROOT, "fonts", "FiraSansCondensed-Bold.ttf") if os.path.exists(os.path.join(ROOT, "fonts", "FiraSansCondensed-Bold.ttf")) else sorted(__import__("glob").glob(os.path.join(ROOT, "fonts", "*ondensed*.*tf")))[-1], 92); d.text((W, R), "FARM   POTATOES   No.1", 255, f, "mm"); t = np.asarray(im.resize((W, R), Image.LANCZOS), np.float32) / 255
            for gx in range(0, W, 13): pass
            t = gaussian_filter(t, .7) * sm(-1.6, .2, cloud(R, W, 12, 60, 77, 3) + .3 * fuzz); c = lerp(c, np.array([.13, .12, .12]) + c * .16, (t * .80)[..., None])
        C.append(c * .88); HH.append(h); RO.append(np.full((R, W), .82) + .06 * fuzz)
    hh = np.concatenate(HH, 0); save("crate_c", np.concatenate(C, 0), np.concatenate(RO, 0)); save("crate_n", slope(hh, .9), 1 - .5 * sm(0, -1.2, hh))

# ------------------------------------------------------------------ stone
def terrazzo():
    """Five units square, tileable: marble chips of every size in tinted cement, ground flat and polished."""
    N = 2048; r = np.random.default_rng(3); s = N / 5.; py, px = np.mgrid[0:N, 0:N].astype(np.float32); warp = np.stack([field(N, N, 60, 60, 11), field(N, N, 60, 60, 12)], -1) * .9
    base = rgb("9FAE A3".replace(" ", "")); col = np.ones((N, N, 3)) * base * (1 + .030 * cloud(N, N, 5, 5, 20, 5) + .030 * field(N, N, 420, 420, 21))[..., None]; taken = np.zeros((N, N), bool); hgt = np.zeros((N, N)); chip = np.zeros((N, N))
    kinds = [("E9E4D6", .34), ("D3D0C2", .17), ("F3EFE4", .11), ("55645D", .13), ("7C8C84", .10), ("A57A55", .05), ("C2A27A", .05), ("38423E", .05)]; pal = np.array([rgb(k) for k, _ in kinds]); pr = np.array([p for _, p in kinds]); pr /= pr.sum(); pal = lerp(pal, base, .36)
    v1 = cloud(N, N, 26, 26, 31, 4); v2 = np.abs(field(N, N, 14, 14, 41)); 
    for size, dens, gap in ((.100, .13, 1.6), (.056, .34, 1.3), (.030, .50, 1.0), (.014, .50, .7)):
        n = int(round(5. / (size * 1.05))); g = np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2) + r.uniform(.0, 1., (n * n, 2)); g = g * N / n; keep = r.random(n * n) < dens; k = r.choice(len(pal), n * n, p=pr); tone = r.normal(1, .07, n * n); ang = r.uniform(0, 6.28, n * n); st = r.uniform(.72, 1.4, n * n)
        P = np.concatenate([g + np.array([a, b]) * N for a in (-1, 0, 1) for b in (-1, 0, 1)]); ids = np.tile(np.arange(n * n), 9); m = np.all((P > -N * .1) & (P < N * 1.1), 1); P, ids = P[m], ids[m]; q = np.stack([px, py], -1) + warp * min(1., size / .05); d, ix = cKDTree(P).query(q.reshape(-1, 2), k=2, workers=6); a, b = P[ix[:, 0]], P[ix[:, 1]]
        edge = (np.einsum("ij,ij->i", b - a, (a + b) / 2 - q.reshape(-1, 2)) / np.linalg.norm(b - a, axis=1)).reshape(N, N)      # straight cell walls make angular, broken-looking chips
        i0 = ids[ix[:, 0]].reshape(N, N); shr = size * s * r.uniform(.03, .20, n * n)[i0]; rad = np.hypot(*(q - a.reshape(N, N, 2)).transpose(2, 0, 1)) - size * s * .72 * st[i0]; e = np.minimum(edge - shr, -rad) / gap; ok = keep[i0] & ~taken; al = np.clip(e + .5, 0, 1) * ok
        c = pal[k[i0]] * tone[i0][..., None]; c = c * (1 + .055 * v1)[..., None]; vein = np.exp(-(np.abs(np.sin((px * np.cos(ang[i0]) + py * np.sin(ang[i0])) * .10 / (size / .06) + v1 * 1.6)) / .10) ** 2) * (size > .025); c = lerp(c, c * np.array([.80, .79, .77]), (vein * .55)[..., None])
        rim = np.exp(-((e - .2) / 1.0) ** 2) * ok; col = lerp(col, c, al[..., None]); col *= (1 - .16 * rim * (al < .95))[..., None]; chip = np.maximum(chip, al); taken |= (e > -1.4) & keep[i0]
    pin = sm(2.9, 3.5, field(N, N, 300, 300, 51)) * (1 - chip); col *= (1 - .35 * pin)[..., None]
    scr = Image.new("L", (N, N), 0); d = ImageDraw.Draw(scr)
    for _ in range(700): x, y, a, l = r.uniform(0, N), r.uniform(0, N), r.uniform(0, 6.28), r.gamma(2, 45); d.line([(x, y), (x + np.cos(a) * l, y + np.sin(a) * l)], fill=int(r.uniform(20, 110)), width=1)
    scr = np.asarray(scr, np.float32) / 255; rough = np.clip(.23 - .06 * chip + .05 * cloud(N, N, 4, 4, 61, 5) * .8 + .22 * scr + .3 * pin, .06, 1); save("terrazzo_c", col, rough)

# ------------------------------------------------------------------ cloth, card, crust
def linen():
    """a tileable patch of plain weave: over-and-under yarns with slubs. RG slope, B yarn tone, A open gaps between yarns"""
    N, T = 512, 48; y, x = np.mgrid[0:N, 0:N].astype(np.float32); p = N / T; wx = x + field(N, N, 8, 3, 1) * 1.1; wy = y + field(N, N, 3, 8, 2) * 1.1; u, v = wx / p, wy / p; iu, iv = np.floor(u).astype(int) % T, np.floor(v).astype(int) % T; fu, fv = u - np.floor(u) - .5, v - np.floor(v) - .5; r = np.random.default_rng(4); tu, tv = r.uniform(.78, 1.18, T), r.uniform(.78, 1.18, T); tu[r.integers(0, T, 4)] = 1.5; tv[r.integers(0, T, 4)] = 1.5
    over = (iu + iv) % 2; ww, wv = .40 * tu[iu], .40 * tv[iv]; hw = np.sqrt(np.clip(1 - (fu / ww) ** 2, 0, 1)); hv = np.sqrt(np.clip(1 - (fv / wv) ** 2, 0, 1)); a = np.cos(fv * np.pi) * .5 * np.where(over, 1, -1) + hw * .9; b = np.cos(fu * np.pi) * .5 * np.where(over, -1, 1) + hv * .9; h = np.maximum(np.where(hw > 0, a, -.7), np.where(hv > 0, b, -.7)); top = a > b
    tw = np.sin(np.where(top, fv * 9 + fu * 7, fu * 9 + fv * 7) * 2.2) * .10; h = gaussian_filter(h + tw, .8, mode="wrap") + .05 * field(N, N, 150, 150, 5); tone = np.where(top, tu[iu], tv[iv]) * .5 + .06 * field(N, N, 120, 120, 6) + .12 * h; save("linen_n", slope(h * 2.2, .55), np.clip(tone, 0, 1), sm(-.75, .35, h))

def carton():
    """fries box, one panel: 0..1 across the front, 0 at the foot. Printed card with fold wear and grease creeping up from the bottom"""
    N = 1024; y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N; u = x - .5; red, cream = rgb("C4321F"), rgb("F0E6CF"); im = Image.new("L", (N * 2, N * 2), 0); d = ImageDraw.Draw(im); w = N * 2 / 9
    for k in (1, 3, 5, 7): d.rectangle([w * k, 0, w * (k + 1), N * 2], fill=255)
    cx, cy, R = N, N * 1.44, N * .49; d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=0); R *= .93; d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=255); R *= .93; d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=0, width=9)
    f = ImageFont.truetype(os.path.join(ROOT, "fonts", "texgyrebonum-bold.otf"), 235); d.text((cx, cy + 105), "FRIES", 0, f, "mm"); f2 = ImageFont.truetype(os.path.join(ROOT, "fonts", "texgyrebonum-bold.otf"), 70); d.text((cx, cy + 275), "HOT & SALTED", 0, f2, "mm")
    for i, a in enumerate((-.34, -.17, 0, .17, .34)):                                                     # a little sheaf of fries over the lettering
        L = 250 - abs(i - 2) * 28; q = np.array([[-23, 0], [23, 0], [23, -L], [-23, -L]]); c, s = np.cos(a), np.sin(a); q = q @ np.array([[c, s], [-s, c]]) + np.array([cx + a * 210, cy - 45]); d.polygon([tuple(p) for p in q], fill=0)
    m = np.asarray(im.resize((N, N), Image.LANCZOS), np.float32) / 255; reg = np.roll(m, 1, 1)[::-1]; m = m[::-1]
    fib = cloud(N, N, 90, 160, 1, 3); c = lerp(red, cream, m[..., None]); c *= (1 + .018 * fib + .02 * cloud(N, N, 3, 3, 5, 4))[..., None]; c = lerp(c, rgb("E9DCC2"), (.55 * sm(2.0, 3.2, field(N, N, 200, 260, 9)))[..., None])
    gr = sm(.35, -.15, y + .10 * cloud(N, N, 4, 5, 13, 4)) + .8 * sm(1.35, 1.9, cloud(N, N, 7, 7, 15, 3)) * sm(.8, .3, y); gr = np.clip(gr, 0, 1); c = lerp(c, c * np.array([.80, .70, .56]), (gr * .55)[..., None])
    ed = np.minimum(np.minimum(x, 1 - x), 1 - y); wear = sm(.020, 0, ed + .010 * field(N, N, 60, 60, 23)); c = lerp(c, rgb("EADFC8"), (wear * .6)[..., None]); save("carton_c", c, np.clip(.56 - .22 * gr + .05 * fib * .5 + .2 * wear, 0, 1))

def fry():
    """eight fries, one per row: length runs across, the four sides follow each other down the row"""
    W, R = 1024, 128; C, HH, A = [], [], []
    for i in range(8):
        r = np.random.default_rng(60 + i); y, x = np.mgrid[0:R, 0:W].astype(np.float32); u = x / W; v = y / R * 4; edge = np.abs(v - np.round(v)); tip = np.minimum(u, 1 - u); done = [.30, .42, .36, .62, .34, .48, .40, .75][i]
        lo, md, sp = cloud(R, W, 2, 7, 10 * i, 4), cloud(R, W, 7, 50, 10 * i + 1, 3), field(R, W, 40, 300, 10 * i + 2)
        b = done * .50 + .42 * sm(.20, .0, edge + .035 * md) * sm(-1.6, 1.2, lo) + .42 * sm(.07, .0, tip + .02 * md) + .15 * lo + .07 * md; b = np.clip(b, 0, 1.25)
        pal = [rgb("F6D684"), rgb("F0C052"), rgb("E2A038"), rgb("BE7426"), rgb("83481A")]; t = np.clip(b * 3.1, 0, 3.999); k = t.astype(int); f = (t - k)[..., None]; P = np.array(pal); c = P[k] * (1 - f) + P[k + 1] * f
        pts = r.uniform(0, 1, (520, 2)) * [W, R]; rad = r.gamma(3.2, 1.25, 520); pp = np.concatenate([pts + [0, o] for o in (-R, 0, R)]); dd, ii = cKDTree(pp).query(np.stack([x, y], -1).reshape(-1, 2), workers=6); q = (dd / rad[ii % 520]).reshape(R, W); bl = np.sqrt(np.clip(1 - q * q, 0, 1)) * (r.random(520) < .8)[(ii % 520).reshape(R, W)]; ring = np.exp(-((q - 1.05) / .22) ** 2)
        c = lerp(c, c * np.array([1.10, 1.06, .98]), (bl * .30)[..., None]); c = lerp(c, c * np.array([.80, .66, .48]), (ring * .20)[..., None]); c *= (1 + .035 * sp)[..., None]
        salt = np.zeros((R, W)); n = 90; sx, sy = r.integers(2, W - 3, n), r.integers(2, R - 3, n)
        for a_, b_ in zip(sx, sy): salt[b_:b_ + r.integers(1, 4), a_:a_ + r.integers(2, 5)] = 1
        c = lerp(c, np.array([.98, .97, .94]), (salt * .85)[..., None]); C.append(c); HH.append(bl * .8 + .5 * md + .30 * sp - .25 * ring + salt * 1.5); A.append(np.clip(.44 - .14 * sm(-.5, 1.5, lo) + .10 * ring - .1 * salt, .1, 1))
    hh = np.concatenate(HH, 0); save("fry_c", np.concatenate(C, 0), np.concatenate(A, 0)); save("fry_n", slope(hh, .5), 1 - .4 * sm(.4, -1.2, hh))

def badge():
    """the enamel plate on the fryer: red, cream lettering, a little chipped at the screws"""
    W, H = 1024, 350; k = 2; im = Image.new("RGB", (W * k, H * k), (150, 28, 18)); d = ImageDraw.Draw(im); font = lambda f, s: ImageFont.truetype(os.path.join(ROOT, "fonts", f), int(s * k)); cream = (244, 232, 204)
    d.rounded_rectangle([14 * k, 14 * k, (W - 14) * k, (H - 14) * k], 46 * k, outline=cream, width=7 * k); d.rounded_rectangle([30 * k, 30 * k, (W - 30) * k, (H - 30) * k], 34 * k, outline=(214, 160, 62), width=3 * k)
    f = font("texgyrebonum-bolditalic.otf", 164); t = "Bubbler"; x = (W * k - d.textlength(t, f)) / 2; d.text((x + 7 * k, 40 * k + 7 * k), t, (86, 12, 8), f); d.text((x, 40 * k), t, cream, f)
    f = font("FiraSansCondensed-Bold.otf", 48); t = "TWIN FRYER  \u00b7  190 \u00b0C"; x = (W * k - d.textlength(t, f)) / 2; d.text((x, 246 * k), t, (232, 180, 78), f); a = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); chip = np.zeros((H, W), np.float32); n = cloud(H, W, 9, 26, 5) * 7
    for cx in (52, W - 52): q = np.hypot(x - cx, y - H / 2); chip = np.maximum(chip, sm(31, 25, q + n)); a = lerp(a, rgb("B9BDBB") * (.8 + .3 * sm(-12, 12, y - H / 2 - (x - cx))[..., None]), sm(15, 13, q)[..., None])
    a = lerp(a, rgb("2A211C"), (chip * sm(13, 15, np.minimum(np.hypot(x - 52, y - H / 2), np.hypot(x - W + 52, y - H / 2))) * .85)[..., None]); a *= (1 - .10 * sm(.6, 2.2, cloud(H, W, 5, 9, 8)))[..., None]; save("badge_c", a)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[1:] or ["terrazzo", "board", "crate", "linen", "carton", "fry", "badge"]: globals()[n]()
