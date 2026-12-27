"""Makes what the game loads out of the photographs of the Fry Cart. python3 tools/cart_grade.py /tmp/cart out_folder yard|road|moon|heaven
Needs <dir>/<place>/plate/{empty,plate0..}.exr and <dir>/<place>/layer/000.exr ... with at.txt from tools/cart_render.py. NIGHT and HEAVEN: light as it is, otherwise negatives like the yard (tools/film.py).
station.webp is the ground around it, once for every spot it rolls to (SLIDES), one below the other; film.webp the cart itself. python3 tools/cart_grade.py rock src/world/fry_cart_rock.gd writes down how the number on it moves along."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import cart_act as act
if sys.argv[1] == "rock":
    rows = []
    for name, still in (("WIND", False), ("STILL", True)):
        act.STILL = still; v = []
        for k in range(act.LOOK): m = act.body("look", k); v += ["%.4f" % act.roll("look", k), "%.4f" % np.arctan2(m[2, 0], np.hypot(m[2, 1], m[2, 2])), "%.4f" % np.arctan2(m[2, 1], m[2, 2])]
        rows.append("const %s := [%s]" % (name, ", ".join(q.rstrip("0").rstrip(".").replace("-0.0000", "0") or "0" for q in v)))
    open(sys.argv[2], "w").write("class_name FryCartRock\n## Written by tools/cart_grade.py from tools/cart_act.py: for every frame after a push how far the Fry Cart has rolled, how high its wobbly end hops and how it leans\n## (metres and radians), for its number, which the game writes on it. WIND on the ground, STILL on the Moon. SLIDES: where its shadow was photographed.\nconst SLIDES := %s\n%s\n" % (list(act.SLIDES), "\n".join(rows))); sys.exit()
from PIL import Image
from scipy import ndimage as nd
from concurrent.futures import ThreadPoolExecutor
import film; from exr import exr, rgb
D, OUT, W_ = sys.argv[1:4]; D += "/" + W_; os.makedirs(OUT, exist_ok=True); COLS = 18      # no more than 16383 dots high
NIGHT = bool(os.environ.get("NIGHT")); at = json.load(open(D + "/layer/at.txt"))
def bits(n, seed=1): return np.clip((n + (np.random.default_rng(seed).random(n.shape[:2] + (1,), np.float32) - .5) / 255) * 255 + .5, 0, 255).astype(np.uint8)
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rgba(p): q = exr(p); return np.dstack([np.maximum(q[c], 0) for c in "RGB"]), np.clip(q["A"], 0, 1)
def rim(h, w): r, c = (np.minimum(np.arange(n), np.arange(n)[::-1]) for n in (h, w)); return np.minimum(r[:, None], c[None]).astype(np.float32)
P = D + "/plate/"; x0, y0, bw, bh = at["box"]
def ground(i):
    """Everything on the ground that is different from the empty place, with a soft edge. Where it is only darker it is no picture but a grey veil, so that other shadows go on under it."""
    p, y = rgb(exr(P + "plate%d.exr" % i)), rgb(exr(P + "empty.exr")); n, q = film.negative(p), film.negative(y); H, W = n.shape[:2]; diff = np.abs(nd.gaussian_filter(n, (3, 3, 0)) - nd.gaussian_filter(q, (3, 3, 0))).max(2)
    lo, hi = (.006, .020) if NIGHT else (.014, .042); m = smooth(nd.gaussian_filter(nd.grey_dilation(diff, 5), 3.), lo, hi); lab, _ = nd.label(m > .35); near = np.zeros((H, W), bool); near[min(H - 2, y0 + bh * 6 // 10):, max(0, x0):x0 + bw] = True      # what hangs together with its feet; the rest is only noise
    ids = np.unique(lab[near & (m > .35)]); keep = np.isin(lab, ids[ids > 0]); size = nd.sum(np.ones_like(m), lab, np.arange(lab.max() + 1)); keep &= size[lab] > 400; m = np.where(nd.binary_dilation(keep, iterations=6), m, 0); m = nd.gaussian_filter(m, 1.5) * smooth(rim(H, W), 1, 26)
    dn, dq = film.dec(n), film.dec(q); G = 5. if NIGHT else 1.2; sn, sq = (nd.gaussian_filter(x, (G, G, 0)) for x in (dn, dq)); ratio = sn / np.maximum(sq, .003); lum = ratio.mean(2); lid = np.maximum(ratio.max(2), .02); odd = np.abs(ratio - lum[..., None]).max(2)
    veil = (1 - smooth(odd, .10, .24)) * (1 - smooth(lum, 1.0, 1.04)) * smooth(lum, .10, .30)      # a veil takes as much of every colour; what is left over is painted on
    ga = m * (1 - veil) + m * veil * np.clip(1 - lum, 0, 1); gc = dn * (m * (1 - veil))[..., None]; hue = np.maximum(dn - dq * lum[..., None], 0) * (m * veil)[..., None]; gc = gc + np.minimum(hue, ga[..., None]); i_ = nd.distance_transform_edt(ga < .01, return_distances=False, return_indices=True); u = gc / np.maximum(ga, .01)[..., None]; u = np.where(ga[..., None] < .01, u[i_[0], i_[1]], u)
    print("ground %d: noise %.4f, change %.2f, covers %.0f%%, %.0f%% of that as a veil" % (i, np.median(diff), diff.max(), 100 * (ga > .02).mean(), 100 * (veil * m).sum() / max(m.sum(), 1)), flush=True); return np.dstack([bits(film.enc(np.clip(u, 0, 1)).astype(np.float32)), (ga * 255 + .5).astype(np.uint8)])
if os.path.exists(P + "empty.exr") and "film" not in sys.argv[4:]:
    with ThreadPoolExecutor(3) as t: Image.fromarray(np.vstack(list(t.map(ground, range(len(act.SLIDES))))), "RGBA").save(OUT + "/station.webp", quality=94, method=4, exact=True)
# the film. The last frames of the round melt into the end of LOOK, which is where the round begins
load = lambda k: rgba(D + "/layer/%03d.exr" % k)
def develop(k):
    c, a = load(k); i = k - (act.WORK - act.MIX); j = act.WORK + act.LOOK - act.MIX + i
    if 0 <= i < act.MIX and os.path.exists(D + "/layer/%03d.exr" % j): t = float(smooth((i + 1) / (act.MIX + 1), 0, 1)); c2, a2 = load(j); c, a = c * (1 - t) + c2 * t, a * (1 - t) + a2 * t
    if NIGHT: a = np.maximum(a, np.clip(c.max(2) / .45, 0, 1) * (1 - smooth(a, .5, .9)) + a * smooth(a, .5, .9))      # bright light on hardly any steam: a number from 0 to 255 is too coarse for so little alpha
    h, w = a.shape; e = smooth(rim(h, w), 0, 6); c, a = c * e[..., None], a * e; good = a > .008; u = c / np.maximum(a, 1e-3)[..., None]; i = nd.distance_transform_edt(~good, return_distances=False, return_indices=True); u = np.where(good[..., None], u, u[i[0], i[1]]); return np.dstack([bits(film.negative(u.astype(np.float32))), bits(a[..., None], 2) * (a > .002)[..., None]])
N = act.WORK + act.LOOK; fs = [k for k in range(N) if os.path.exists(D + "/layer/%03d.exr" % k)] if "ground" not in sys.argv[4:] else []
if fs:
    h, w = load(fs[0])[1].shape; rows = -(-N // COLS); sheet = np.zeros((rows * h, COLS * w, 4), np.uint8); near = lambda k: min(fs, key=lambda f: abs(f - k))      # missing frames (a rough run) repeat their neighbours
    with ThreadPoolExecutor(4) as t:
        for k, p in zip(range(N), t.map(develop, [near(k) for k in range(N)])): sheet[k // COLS * h:(k // COLS + 1) * h, k % COLS * w:(k % COLS + 1) * w] = p
    Image.frombuffer("RGBA", (COLS * w, rows * h), sheet, "raw", "RGBA", 0, 1).save(OUT + "/film.webp", quality=93, method=3, exact=True); print("film: %d of %d frames of %dx%d, %d across, %d down, %d KB" % (len(fs), N, w, h, COLS, rows, os.path.getsize(OUT + "/film.webp") // 1024))
c = at["corner"]; C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]]); M = C @ np.array(at["stand"]).reshape(4, 4) @ C.T
print("fry_cart.gd: _sit(..., [%g, %g, %d, %d, %d, %d, %d, %d])" % (*c, *at["box"]), "Transform3D(Basis(" + ", ".join("Vector3(%.5f, %.5f, %.5f)" % tuple(M[:3, i]) for i in range(3)) + "), Vector3(%.4f, %.4f, %.4f))" % tuple(M[:3, 3]))
