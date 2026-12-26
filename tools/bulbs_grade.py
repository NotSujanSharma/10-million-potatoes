"""Makes the pictures of the bulbs for the game out of the photographs of tools/bulbs.py: bulb_<kind>.png is the lamp switched off, see-through where the glass is;
bulb_<kind>_lit.png is its light alone, with the glow a camera sees around it, to be added on top. It is wider by PAD on every side. python3 tools/bulbs_grade.py /tmp/bulbs ui"""
import sys, os, numpy as np; from PIL import Image; from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from exr import exr
D, OUT = sys.argv[1:3]; PAD = 220
srgb = lambda x: np.where(x < .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055)
for kind in ("big", "small"):
    q = exr("%s/%s_off.exr" % (D, kind)); a = np.clip(q["A"], 0, 1); c = np.dstack([q[k] for k in "RGB"]); shine = c.max(2); a2 = np.maximum(a, np.clip(shine, 0, 1) * .9)      # a reflection hides what is behind it
    c = np.clip(c / np.maximum(a2, 1e-3)[..., None], 0, 1); Image.fromarray((np.dstack([srgb(c), a2]) * 255 + .5).astype(np.uint8), "RGBA").save("%s/bulb_%s.png" % (OUT, kind), optimize=True)
    q = exr("%s/%s_on.exr" % (D, kind)); c = np.pad(np.dstack([q[k] for k in "RGB"]), ((PAD, PAD), (PAD, PAD), (0, 0))); h, w = c.shape[:2]; near = np.minimum(c, 40.); s = 1. if kind == "big" else .66
    for r, k in ((3, .10), (9, .10), (26, .11), (62, .10)): c = c + nd.gaussian_filter(near, (r * s, r * s, 0), truncate=3.4) * k * np.array([1., .86, .62])
    y, x = np.mgrid[:h, :w]; e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / 90.; c *= np.clip(e, 0, 1)[..., None] ** 1.5
    c = srgb(1 - np.exp(-c * 1.25)); n = np.random.default_rng(1).random((h, w, 1)); c = np.where(c.max(2, keepdims=True) > .004, c + (n - .5) / 255, 0)
    Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8), "RGB").save("%s/bulb_%s_lit.png" % (OUT, kind), optimize=True); print(kind, (w, h), a.shape)
