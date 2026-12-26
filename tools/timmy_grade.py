"""Makes what the game loads out of the photographs of Timmy: his corner of the yard as one see-through picture, and his film as sheets of frames.
Both are negatives like the yard itself (tools/film.py). python3 tools/timmy_grade.py /tmp/timmy out_folder
Needs <dir>/plate/empty.exr and plate.exr, <dir>/layer/station.exr and <dir>/layer/000.exr ... from tools/timmy_render.py."""
import sys, os, glob, numpy as np
from PIL import Image
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import film, timmy_act as act; from exr import exr, rgb
D, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
def bits(n, seed=1): return np.clip((n + (np.random.default_rng(seed).random(n.shape[:2] + (1,), np.float32) - .5) / 255) * 255 + .5, 0, 255).astype(np.uint8)
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
# his corner: everything that is different from the empty yard, with a soft edge
c = rgb(exr(D + "/plate/plate.exr")); yard = rgb(exr(D + "/plate/empty.exr")); H, W = c.shape[:2]; n, y = film.negative(c), film.negative(yard); print("corner", c.shape, yard.shape)
diff = np.abs(nd.gaussian_filter(n, (2.2, 2.2, 0)) - nd.gaussian_filter(y, (2.2, 2.2, 0))).max(2); print("noise between the two %.4f, change %.3f" % (np.median(diff), diff.max())); s = exr(D + "/layer/station.exr")["A"]
m = smooth(nd.gaussian_filter(nd.grey_dilation(diff, 9), 3.), .020, .050); keepers, k = nd.label(m > .5); near = nd.binary_dilation(s > .5, iterations=8); keep = np.isin(keepers, np.unique(keepers[near & (keepers > 0)])) & (keepers > 0); m *= nd.gaussian_filter(nd.binary_dilation(keep, iterations=6).astype(np.float32), 2.) ; m = np.maximum(m, smooth(nd.gaussian_filter(nd.grey_dilation(s, 5), 1.), .1, .7))
e = np.minimum.outer(np.minimum(np.arange(H), np.arange(H)[::-1]), np.full(W, 999)); e = np.minimum(e, np.minimum(np.arange(W), np.arange(W)[::-1])[None]); m *= smooth(e.astype(np.float32), 1, 14)
Image.fromarray(np.dstack([bits(n), (m * 255 + .5).astype(np.uint8)]), "RGBA").save(OUT + "/station.webp", quality=95, method=4, exact=True); print("covers %.0f%% of the window" % (100 * m.mean()))
# the film
fs = sorted(f for f in glob.glob(D + "/layer/[0-9]*.exr")); N = len(fs); first = exr(fs[0]); h, w = first["A"].shape; COLS = 16; rows = -(-N // COLS); sheet = np.zeros((rows * h, COLS * w, 4), np.uint8)
def glass(q, a, c): l = np.dstack([np.maximum(q[k], 0) for k in "RGB"]); a = np.maximum(a, np.clip(l.max(2) / 3.2, 0, 1) * .85); return a, l / np.maximum(a, 1e-3)[..., None]
def develop(f):
    q = exr(f); a = np.clip(q["A"], 0, 1); c = np.dstack([q[k] for k in "RGB"]) / np.maximum(a, 1e-3)[..., None]; good = a > .35
    if os.environ.get("MOON"): a, c = glass(q, a, c); good = a > .02      # what a helmet mirrors is light on hardly anything
    i = nd.distance_transform_edt(~good, return_distances=False, return_indices=True); c = np.where(good[..., None], c, c[i[0], i[1]])      # colour goes on past the edge
    return np.dstack([bits(film.negative(c.astype(np.float32))), (a * 255 + .5).astype(np.uint8)])
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(6) as t:
    for k, p in enumerate(t.map(develop, fs)): sheet[k // COLS * h:(k // COLS + 1) * h, k % COLS * w:(k % COLS + 1) * w] = p
Image.fromarray(sheet, "RGBA").save(OUT + "/film.webp", quality=92, method=4, exact=True); print("film: %d frames of %dx%d, %d across, %d down" % (N, w, h, COLS, rows), {f: os.path.getsize(OUT + "/" + f) // 1024 for f in ("station.webp", "film.webp")}, "KB")
