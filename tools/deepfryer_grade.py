"""Makes what the game loads out of the photographs of the deep fryer. python3 tools/deepfryer_grade.py /tmp/deepfryer out_folder yard|road
Needs <dir>/yard/plate/{empty,plate,still,flame}.exr (and glow.exr at night) and <dir>/yard/layer/000.exr ... from tools/deepfryer_render.py. All of it negatives like the yard, or light as it is by the road (NIGHT, tools/film.py)."""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as nd
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import film, deepfryer_act as act; from exr import exr, rgb
D, OUT, W_ = sys.argv[1:4]; D += "/" + W_; os.makedirs(OUT, exist_ok=True); COLS = 16; SMALL = int(os.environ.get("SMALL", 1));      # SMALL=4: a film a quarter the size, for a quick look
NIGHT = bool(os.environ.get("NIGHT"))
def bits(n, seed=1): return np.clip((n + (np.random.default_rng(seed).random(n.shape[:2] + (1,), np.float32) - .5) / 255) * 255 + .5, 0, 255).astype(np.uint8)
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rgba(p): q = exr(p); return np.dstack([np.maximum(q[c], 0) for c in "RGB"]), np.clip(q["A"], 0, 1)
def rim(h, w, bottom=True): r = np.arange(h); r = np.minimum(r, r[::-1]) if bottom else r; c = np.minimum(np.arange(w), np.arange(w)[::-1]); return np.minimum(r[:, None], c[None]).astype(np.float32)
P = D + "/plate/"
if os.path.exists(P + "still.exr"):
    # the ground: everything that is different from the empty place, with a soft edge; on it the fryer itself
    p, y = rgb(exr(P + "plate.exr")), rgb(exr(P + "empty.exr")); n, q = film.negative(p), film.negative(y); H, W = n.shape[:2]; diff = np.abs(nd.gaussian_filter(n, (3, 3, 0)) - nd.gaussian_filter(q, (3, 3, 0))).max(2); print("noise between the two %.4f, change %.3f" % (np.median(diff), diff.max()))
    G = 7. if NIGHT else 1.5; lo, hi = (.004, .016) if NIGHT else (.012, .040); m = smooth(nd.gaussian_filter(nd.grey_dilation(diff, 7), 4.), lo, hi); lab, k = nd.label(m > .4); c, a = rgba(P + "still.exr"); own = nd.binary_dilation(a > .02, iterations=3); keep = np.isin(lab, np.unique(lab[own & (m > .4)])[np.unique(lab[own & (m > .4)]) > 0]); m = np.where(nd.binary_dilation(keep, iterations=8), m, 0); m = np.maximum(nd.gaussian_filter(m, 1.5), own) * smooth(rim(H, W), 1, 26)
    # one picture with alpha: the fryer, beside it the shaded ground. Where the ground is only a little darker it is no picture but a grey veil, so that a shadow from elsewhere (Grandma's chair) goes on under it
    dn, dq = film.dec(n), film.dec(q); sn, sq = (nd.gaussian_filter(x, (G, G, 0)) for x in (dn, dq)); ratio = sn / np.maximum(sq, .004); lum = ratio.mean(2); odd = np.abs(ratio - lum[..., None]).max(2); veil = smooth(lum, .62, .80) * (1 - smooth(odd, .06, .14)); ga = m * (1 - veil) + m * veil * np.clip(1 - lum, 0, 1); gc = dn * (m * (1 - veil))[..., None]
    al = a + ga * (1 - a); u = np.where(a[..., None] > .004, film.dec(film.negative((c / np.maximum(a, .004)[..., None]).astype(np.float32))), 0); total = u * a[..., None] + gc * (1 - a[..., None]); near = nd.distance_transform_edt(al < .01, return_distances=False, return_indices=True); u = total / np.maximum(al, .01)[..., None]; u = np.where(al[..., None] < .01, u[near[0], near[1]], u); Image.fromarray(np.dstack([bits(film.enc(u).astype(np.float32)), (al * 255 + .5).astype(np.uint8)]), "RGBA").save(OUT + "/station.webp", quality=95, method=4, exact=True)
    e = smooth(rim(H, W), 1, 90)[..., None]; f, _ = rgba(P + "flame.exr"); f = f.mean(2, keepdims=True) * np.array([1.9, .85, .25], np.float32);      # from this far away blue flames with orange tips would add up to white
    g = np.maximum(rgb(exr(P + "glow.exr")), 0) * e * (1 - a[..., None]) if NIGHT else np.zeros_like(f)
    for name, v in (("flame", f), ("glow", g)):
        if v.max() > 0: Image.fromarray(bits(film.negative(v.astype(np.float32)) * (v.max(2, keepdims=True) > 2e-4))).save(OUT + "/%s.webp" % name, quality=93, method=4)
    print("covers %.0f%% of the window; flames up to %.2f, lamp on the ground up to %.2f" % (100 * al.mean(), f.max(), g.max()))
# the film. The last frames of the round melt into the end of LOOK, which is where the round begins
def load(k):
    c, a = rgba(D + "/layer/%03d.exr" % k); n = SMALL
    if n > 1: h, w = a.shape[0] // n, a.shape[1] // n; c = c[:h * n, :w * n].reshape(h, n, w, n, 3).mean((1, 3)); a = a[:h * n, :w * n].reshape(h, n, w, n).mean((1, 3))
    return c, a
def calm(c, a):                 # thin steam with nothing behind it is grainy: soften it there, but not the edges of what is solid
    solid = nd.binary_opening(a > .55, iterations=1); w = smooth(nd.distance_transform_edt(~solid), 1.5, 6.); free = (~nd.binary_dilation(solid, iterations=2)).astype(np.float32)
    if not free.any(): return c, a
    blur = lambda v: nd.gaussian_filter(v * free, G2) / n; G2 = 2.6 / SMALL; n = np.maximum(nd.gaussian_filter(free, G2), 1e-3); return c * (1 - w[..., None]) + np.dstack([blur(c[..., i]) for i in range(3)]) * w[..., None], a * (1 - w) + blur(a) * w
def develop(k):
    c, a = calm(*load(k)); i = k - (act.WORK - act.MIX); j = act.WORK + act.LOOK - act.MIX + i
    if 0 <= i < act.MIX and os.path.exists(D + "/layer/%03d.exr" % j): t = float(smooth((i + 1) / (act.MIX + 1), 0, 1)); c2, a2 = calm(*load(j)); c, a = c * (1 - t) + c2 * t, a * (1 - t) + a2 * t
    if NIGHT: a = np.maximum(a, np.clip(c.max(2) / .45, 0, 1) * (1 - smooth(a, .5, .9)) + a * smooth(a, .5, .9))      # bright light on hardly any steam: a number from 0 to 255 is too coarse for so little alpha. Dimmer and a little thicker looks the same against the dark
    h, w = a.shape; e = smooth(rim(h, w), 0, 12); c, a = c * e[..., None], a * e; good = a > .008; u = c / np.maximum(a, 1e-3)[..., None]; i = nd.distance_transform_edt(~good, return_distances=False, return_indices=True); u = np.where(good[..., None], u, u[i[0], i[1]]); return np.dstack([bits(film.negative(u.astype(np.float32))), bits(a[..., None], 2) * (a > 0)[..., None]])
N = act.WORK + act.LOOK; fs = [k for k in range(N) if os.path.exists(D + "/layer/%03d.exr" % k)]
if fs:
    h, w = load(fs[0])[1].shape; rows = -(-N // COLS); sheet = np.zeros((rows * h, COLS * w, 4), np.uint8); near = lambda k: min(fs, key=lambda f: abs(f - k))      # missing frames (a rough run) repeat their neighbours
    with ThreadPoolExecutor(3) as t:
        for k, p in zip(range(N), t.map(develop, [near(k) for k in range(N)])): sheet[k // COLS * h:(k // COLS + 1) * h, k % COLS * w:(k % COLS + 1) * w] = p
    Image.frombuffer("RGBA", (COLS * w, rows * h), sheet, "raw", "RGBA", 0, 1).save(OUT + "/film.webp", quality=93, method=4, exact=True); print("film: %d of %d frames of %dx%d, %d across, %d down" % (len(fs), N, w, h, COLS, rows), {f: os.path.getsize(OUT + "/" + f) // 1024 for f in os.listdir(OUT) if f.endswith(".webp")}, "KB")
