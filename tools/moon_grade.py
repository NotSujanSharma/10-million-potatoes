"""Turns the raw pictures of the Moon into what the game loads. python3 tools/moon_grade.py <folder of tools/moon_render.py strips=..> <out> ground=<folder of tools/moon_ground.py> px=1875
  day.webp    all the light there is, with every lamp but the beacons
  shade.webp  the same where the sun does not reach directly: what is left inside a shadow
  blink.webp  the beacons alone, half the size; alpha is 0 in the sky, which the game paints itself
  depth.exr   1 / distance of the ground, one dot for every corner of the relief; front.png: 6 / distance of whatever stands on it
Written as negatives (tools/film.py), like the backyard: the game develops them together with everything it draws in front."""
import sys, os, glob, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from exr import exr, pick; import film; from roadside_grade import write_exr, resize, gauss; from PIL import Image; from concurrent.futures import ThreadPoolExecutor
IN, OUT = sys.argv[1:3]; A = dict(a.split("=", 1) for a in sys.argv[3:]); PX = float(A.get("px", 1875)); os.makedirs(OUT, exist_ok=True); F = np.float32
def join(kind, more=False):
    fs = sorted(glob.glob("%s/%s_*.exr" % (IN, kind)), key=lambda f: float(os.path.basename(f).split("_")[1])); fs = [f for f in fs if "_part" not in f]; W = [tuple(map(float, os.path.basename(f)[:-4].split("_")[1:5])) for f in fs]; u0, u1, v0, v1 = W[0][0], W[-1][1], W[0][2], W[0][3]; n, h = round((u1 - u0) * PX), round((v1 - v0) * PX); out = {}; wt = np.zeros(n, F)
    for f, w in zip(fs, W):
        c = exr(f); a = {"rgb": np.stack([pick(c, "Combined." + k) for k in "RGB"], 2)}
        if more: a["alpha"] = pick(c, "Combined.A"); a["z"] = pick(c, "Depth")
        hh, ww = a["rgb"].shape[:2]; x = round((w[0] - u0) * PX); ww = min(ww, n - x); hh = min(hh, h); ramp = np.ones(ww, F); ov = round(.026 * PX)
        if x > 0: ramp[:ov] = np.linspace(.001, 1, ov)
        if x + ww < n - 2: ramp[-ov:] = np.linspace(1, .001, ov)
        wt[x:x + ww] += ramp
        for k, v in a.items():
            if k not in out: out[k] = np.zeros((h, n) + v.shape[2:], F)
            if k == "z": out[k][:hh, x:x + ww] = np.where(ramp > .5, v[:hh, :ww], out[k][:hh, x:x + ww])
            else: out[k][:hh, x:x + ww] += v[:hh, :ww] * ramp.reshape((1, -1) + (1,) * (v.ndim - 2))
        del c, a
    for k in out:
        if k != "z": out[k] /= wt.reshape((1, -1) + (1,) * (out[k].ndim - 2))
    return out, (u0, u1, v0, v1)
rng = np.random.default_rng(1); POOL, SAVED = ThreadPoolExecutor(3), []                 # writing a webp takes longer than making it: three at a time
def put(name, a, alpha=None, q=95):
    n = film.negative(np.maximum(a, 0)).astype(F); n += (rng.random(n.shape[:2] + (1,), F) - .5) / 255; n = n if alpha is None else np.dstack([n, alpha]); im = Image.fromarray((np.clip(n, 0, 1) * 255 + .5).astype(np.uint8)); SAVED.append(POOL.submit(im.save, "%s/%s.webp" % (OUT, name), quality=q, method=2, exact=True))
sun, win = join("sun", True); al, z = np.clip(sun["alpha"], 0, 1), sun["z"]; S = sun["rgb"]; h, w = al.shape; print("window", win, w, h)
def crisp(a): return np.maximum(a + .38 * np.clip(a - resize(resize(a, w // 2, h // 2, Image.BOX), w, h, Image.BICUBIC), -.25 * a, .35 * a), 0)      # what a lens and the noise filter took from the edges
if A.get("only") != "blink":
    L = join("lamps")[0]["rgb"]; hot = np.maximum(L - 1., 0); L += .035 * gauss(hot, 6.) + .015 * gauss(hot, 24.)      # a lens spreads what is brighter than white, a little
    D = join("direct")[0]["rgb"]; D = np.minimum(D, S); shade = S - D
    # In the sun that is a small difference between two big numbers, so mostly noise. The light changes slowly there: take it from around, and the grain of the ground from the sunlit picture.
    m = (np.clip(D.sum(2, keepdims=True) / np.maximum(S.sum(2, keepdims=True), 1e-4) - .55, 0, .2) / .2).astype(F); calm = D * gauss(shade * m, 9.) / np.maximum(gauss(D * m, 9.), 1e-4); shade += (calm - shade) * m; del m, calm; shade += L; put("day", crisp(S + L)); del D, S; put("shade", crisp(shade)); del shade, L
B = join("blink")[0]["rgb"]; hot = np.maximum(B - .8, 0); B += .10 * gauss(hot, 5.) + .05 * gauss(hot, 18.) + .02 * gauss(hot, 55.); put("blink", resize(B, w // 2, h // 2, Image.BOX), resize(al, w // 2, h // 2, Image.BOX), q=90); del B
if A.get("only"): [f.result() for f in SAVED]; sys.exit()
# The relief is the ground alone, worked out from its heights: what stands on it is painted on what lies behind, and front.png says how near it is.
P = np.arctan2(3.63, 9.75); G = [np.load("%s/%s.npy" % (A["ground"], n), mmap_mode="r") for n in ("near", "far")]
def bare(us, vs):
    out = np.full((len(vs), len(us)), 1e5, F); dep = np.cos(P) + vs * np.sin(P); fall = (vs * np.cos(P) - np.sin(P)) / dep
    for g in G[::-1]:
        Y = np.asarray(g[1][:, 0]) + 9.75; s = (np.asarray(g[0][0]) - 1.65) / Y[0]; Z = np.asarray(g[2]).T
        for j, v in enumerate(vs):
            c = np.clip(np.searchsorted(s, us / dep[j]), 0, len(s) - 1); lo = 5.35 + Y * fall[j]; hit = Z[c] > lo; k = hit.argmax(1); ok = hit[np.arange(len(us)), k] & (k > 0); out[j] = np.where(ok, Y[k] / dep[j], out[j])
    return out
gh, gw = 161, 513; vs = np.linspace(win[3], win[2], gh); us = np.linspace(win[0], win[1], gw); g = bare(us, vs); plane = np.maximum((np.sin(P) - vs * np.cos(P)) / 5.35, 0)[:, None]; inv = 1 / np.clip(g, 3., 100.); pl = np.broadcast_to(plane, inv.shape).astype(F); inv = np.where((pl > 1 / 12.5) | (np.abs(1 / inv - 1 / np.maximum(pl, 1e-4)) < .12), pl, inv); write_exr(OUT + "/depth.exr", inv.astype(F)); print("on the plain", round(float((inv == pl).mean()), 3))
fh, fw = h // 3, w // 3; zz = np.asarray(Image.fromarray(np.where(np.isfinite(z), np.minimum(z, 1e4), 1e4).astype(F)).resize((fw, fh), Image.NEAREST)); gs = bare(np.linspace(win[0], win[1], fw // 2), np.linspace(win[3], win[2], fh // 2)); gs = np.asarray(Image.fromarray(gs).resize((fw, fh), Image.BILINEAR)); Image.fromarray((np.where((zz < gs * .965) & (zz < 90), np.clip(6 / zz, 0, 1), 0) * 255 + .5).astype(np.uint8)).save(OUT + "/front.png")
[f.result() for f in SAVED]
