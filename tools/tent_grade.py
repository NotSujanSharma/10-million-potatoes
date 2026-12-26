"""Turns the light tools/tent.py baked into the pictures the game loads: takes the grain out of the light, never out of the paint, and packs it as half the light in sRGB.
python3 tools/tent_grade.py in=/tmp/tent root=."""
import sys, os, numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
A = dict(a.split("=", 1) for a in sys.argv[1:]); IN, ROOT = A["in"], A["root"]; OUT = ROOT + "/shaders/yard/tent"; os.makedirs(OUT, exist_ok=True)
def blur(a, s):
    r = int(s * 3) + 1; k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum()
    for ax in (0, 1): p = [(0, 0)] * 3; p[ax] = (r, r); b = np.pad(a, p, "edge"); a = sum(k[i] * (b[i:i + a.shape[0]] if ax == 0 else b[:, i:i + a.shape[1]]) for i in range(2 * r + 1)).astype(np.float32)
    return a
def one(k):
    z = np.load(IN + "/light_%s.npz" % k); c = np.maximum(z["paint"][..., :3].astype(np.float32), .004); t = z["paint"][..., 3:].astype(np.float32); s = {"wood": .8, "valance": 1.2}.get(k, 2.2)
    for n in ("sky", "sun"):
        by = c if n == "sky" else c ** .8 * (t if k != "wood" else 1)      # straight sun only comes through the cloth
        l = blur(z[n].astype(np.float32) / by, s) * by; v = np.clip(l / 2, 0, 1); v = np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
        v = v * 255 + np.random.default_rng(1).uniform(0, 1, v.shape[:2] + (1,)); Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)).save("%s/%s_%s.webp" % (OUT, k, n), quality=93, method=4); print("GRADED", k, n, v.shape[:2], "light", l.mean((0, 1)).round(3))
with ThreadPoolExecutor(2) as ex: list(ex.map(one, [f[6:-4] for f in sorted(os.listdir(IN)) if f.startswith("light_")]))
