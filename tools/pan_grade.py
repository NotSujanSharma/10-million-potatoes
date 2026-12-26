"""Makes what the game loads out of the photographs of the frying pan. python3 tools/pan_grade.py /tmp/pan out_folder
Needs <dir>/plate/{empty,plate,glow}.exr and <dir>/layer/000.exr ... from tools/pan_render.py. All of it negatives like the yard (tools/film.py)."""
import sys, os, glob, numpy as np
from PIL import Image
from scipy import ndimage as nd
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import film, pan_act as act; from exr import exr, rgb
D, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); COLS = 16
def bits(n, seed=1): return np.clip((n + (np.random.default_rng(seed).random(n.shape[:2] + (1,), np.float32) - .5) / 255) * 255 + .5, 0, 255).astype(np.uint8)
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
# the ground: everything that is different from the empty yard, with a soft edge
if os.path.exists(D + "/plate/plate.exr"):
    n, y = (film.negative(rgb(exr(D + "/plate/%s.exr" % f))) for f in ("plate", "empty")); H, W = n.shape[:2]; diff = np.abs(nd.gaussian_filter(n, (2.2, 2.2, 0)) - nd.gaussian_filter(y, (2.2, 2.2, 0))).max(2); print("noise between the two %.4f, change %.3f" % (np.median(diff), diff.max()))
    m = smooth(nd.gaussian_filter(nd.grey_dilation(diff, 9), 3.), .020, .050); lab, k = nd.label(m > .5); big = np.bincount(lab.ravel())[1:].argmax() + 1; keep = nd.binary_dilation(nd.binary_fill_holes(lab == big), iterations=6); m = np.maximum(m, nd.binary_fill_holes(lab == big)) * nd.gaussian_filter(keep.astype(np.float32), 2.); e = np.minimum.outer(np.minimum(np.arange(H), np.arange(H)[::-1]), np.full(W, 999)); e = np.minimum(e, np.minimum(np.arange(W), np.arange(W)[::-1])[None]); m *= smooth(e.astype(np.float32), 1, 14)
    Image.fromarray(np.dstack([bits(n), (m * 255 + .5).astype(np.uint8)]), "RGBA").save(OUT + "/station.webp", quality=95, method=4, exact=True)
    g = np.maximum(rgb(exr(D + "/plate/glow.exr")), 0) * (smooth(e.astype(np.float32), 1, 90) if os.environ.get("NIGHT") else m)[..., None]; Image.fromarray(bits(film.negative(g.astype(np.float32)) * (g.max(2, keepdims=True) > 1e-4))).save(OUT + "/glow.webp", quality=92, method=4); print("covers %.0f%% of the window, glow up to %.2f" % (100 * m.mean(), g.max()))
# the film. The last frames of the round melt into the end of the toss, which is where the round begins
def load(k): q = exr(D + "/layer/%03d.exr" % k); a = np.clip(q["A"], 0, 1); return np.dstack([np.maximum(q[c], 0) for c in "RGB"]), a
def develop(k):
    c, a = load(k); i = k - (act.WORK - act.MIX)
    if 0 <= i < act.MIX and os.path.exists(D + "/layer/%03d.exr" % (act.WORK + act.LOOK - act.MIX + i)): t = float(smooth((i + 1) / (act.MIX + 1), 0, 1)); c2, a2 = load(act.WORK + act.LOOK - act.MIX + i); c, a = c * (1 - t) + c2 * t, a * (1 - t) + a2 * t
    lum = c.max(2); a = np.maximum(a, np.clip(lum / 3.2, 0, 1) * .85); h, w = a.shape; e = np.minimum.outer(np.minimum(np.arange(h), 999), np.full(w, 999)); e = np.minimum(e, np.minimum(np.arange(w), np.arange(w)[::-1])[None]); e = smooth(e.astype(np.float32), 0, 10); c, a = c * e[..., None], a * e       # a flame hides a little of what is behind it: then it needs no light beyond white
    good = a > .02; u = c / np.maximum(a, 1e-3)[..., None]; i = nd.distance_transform_edt(~good, return_distances=False, return_indices=True); u = np.where(good[..., None], u, u[i[0], i[1]]); return np.dstack([bits(film.negative(u.astype(np.float32))), (a * 255 + .5).astype(np.uint8)])
fs = [k for k in range(act.WORK + act.LOOK) if os.path.exists(D + "/layer/%03d.exr" % k)]; N = act.WORK + act.LOOK; h, w = load(fs[0])[1].shape; rows = -(-N // COLS); sheet = np.zeros((rows * h, COLS * w, 4), np.uint8); near = lambda k: min(fs, key=lambda f: abs(f - k))      # missing frames (a rough run) repeat their neighbours
with ThreadPoolExecutor(4) as t:
    for k, p in zip(range(N), t.map(develop, [near(k) for k in range(N)])): sheet[k // COLS * h:(k // COLS + 1) * h, k % COLS * w:(k % COLS + 1) * w] = p
Image.fromarray(sheet, "RGBA").save(OUT + "/film.webp", quality=92, method=4, exact=True); print("film: %d of %d frames of %dx%d, %d across, %d down" % (len(fs), N, w, h, COLS, rows), {f: os.path.getsize(OUT + "/" + f) // 1024 for f in os.listdir(OUT) if f.endswith(".webp")}, "KB")
