"""Turns the raw pictures of the road into what the game loads. python3 tools/roadside_grade.py <folder with *_clean.exr> <out> px=1875 [print=/tmp/a.png]
Joins the strips, balances the kinds of lamps against each other, puts damp air between the things (haze far away, a halo round every lamp) and writes
  lit.webp     everything but the moon, with all lamps burning; alpha is 0 where the sky shows, which the game paints itself
  moon.webp    the moonlight alone, so that whatever stands in front can throw a shadow on it
  live.webp    the neon (rgb) and the bulbs of the arrow (alpha) alone, half the size: taken away again when they flicker
  bulbs.webp   the string lights over the stand, likewise; colour.webp what colour things are, for the headlights that sweep over them, and in alpha
               how near whatever stands up from the ground is (8 / metres), because a car can go behind it
  depth.exr, wind.png as for the backyard
Light is written as (light / 2) ^ (1 / 2.6), because most of a night is dark; the game's own ACES film develops it with everything else."""
import sys, os, glob, struct, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from exr import exr; import PIL; from PIL import Image
if int(PIL.__version__.split(".")[0]) < 10: raise SystemExit("Error: Pillow 10 or newer is needed (this is %s): older ones spoil the colours next to what is see-through" % PIL.__version__)
Image.MAX_IMAGE_PIXELS = None; GAMMA = 2.6; PITCH = np.arctan2(3.63, 9.75)
MIX = dict(sky=2.6, lamps=1.45, neon=1., arrow=1., bulbs=1.5, station=1., far=1., moon=1.25); LIVE = ("neon", "arrow", "bulbs")
lin = lambda x: np.array([(int(x[i:i + 2], 16) / 255 + .055) ** 2.4 / 1.055 ** 2.4 if int(x[i:i + 2], 16) > 10 else int(x[i:i + 2], 16) / 255 / 12.92 for i in (0, 2, 4)], np.float32)
HAZE = lin("4b3568")

def layer(c, n): return np.stack([next(v for k, v in c.items() if k.startswith(n + ".") and k.endswith(q)) for q in "RGB"], 2).astype(np.float32)
def single(c, n): return next(v for k, v in c.items() if k.split(".")[0] == n).astype(np.float32)
def resize(a, w, h, how=Image.BILINEAR): a = np.asarray(a, np.float32); return np.asarray(Image.fromarray(a).resize((w, h), how)) if a.ndim == 2 else np.stack([resize(a[..., i], w, h, how) for i in range(a.shape[2])], 2)
def gauss(a, s):      # wide blurs on a small copy
    k = max(1, int(s / 3)); h, w = a.shape[:2]; b = resize(a, max(2, w // k), max(2, h // k), Image.BOX); s = s / k; r = int(3 * s) + 1; g = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); g /= g.sum()
    for ax in (0, 1): p = [(0, 0)] * b.ndim; p[ax] = (r, r); q = np.pad(b, p, mode="edge"); b = sum(g[i] * np.take(q, np.arange(i, i + b.shape[ax]), ax) for i in range(2 * r + 1))
    return resize(b, w, h).astype(np.float32)
def halo(a, px):      # damp air glows round whatever shines
    m = a.max(2, keepdims=True); hot = a * np.clip((m - .55) / .6, 0, 1) * np.minimum(1, 7 / np.maximum(m, 1e-6)); return a + .055 * gauss(hot, .0045 * px) + .040 * gauss(hot, .016 * px) + .030 * gauss(hot, .055 * px)
def olive(a):         # grass under a warm lamp is not lime
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; k = np.clip((g / np.maximum(r, 1e-6) - .74) / .5, 0, 1) * np.clip((g - b) / np.maximum(g, 1e-6) * 1.6, 0, 1); o = a.copy(); o[..., 1] = g * (1 - .20 * k); o[..., 2] = b + (g - b) * .10 * k; return o
def clip2(a): m = a.max(2, keepdims=True); return a * np.minimum(1, 2 / np.maximum(m, 1e-6))
def enc(a): return np.clip(a / 2, 0, 1) ** (1 / GAMMA)
def air(d): return np.exp(-np.clip(d - 16, 0, 300) / 330.)
def grade(c, px, glow=True):
    """All layers of one picture, balanced and seen through the air: {name: light}, coverage, distance."""
    d = np.where(single(c, "dist") > 1e5, 1e5, single(c, "dist")); al = np.clip(single(c, "alpha"), 0, 1); t = air(d)[..., None]; L = {}
    for k, v in MIX.items(): a = olive(np.maximum(layer(c, k), 0)) * v; L[k] = halo(a, px) * t if glow else a * t
    L["sky"] += HAZE * .50 * (1 - t) * al[..., None]; return L, al, d
def join(folder, px):
    fs = sorted(glob.glob(folder + "/c*_clean.exr"), key=lambda f: float(os.path.basename(f).split("_")[1])); W = [tuple(map(float, os.path.basename(f).split("_")[1:5])) for f in fs]; u0, u1, v0, v1 = W[0][0], W[-1][1], W[0][2], W[0][3]; n, h = round((u1 - u0) * px), round((v1 - v0) * px); out, wt, top = {}, np.zeros(n, np.float32), np.zeros(n, np.float32)
    for f, w in zip(fs, W):
        c = exr(f); ww, x = round((w[1] - w[0]) * px), round((w[0] - u0) * px); ww = min(ww, n - x); ramp = np.ones(ww, np.float32); ov = round(.03 * px)
        if x > 0: ramp[:ov] = np.linspace(.001, 1, ov)
        if x + ww < n - 2: ramp[-ov:] = np.linspace(1, .001, ov)
        wt[x:x + ww] += ramp
        for k, v in c.items():
            v = v if v.shape == (h, ww) else resize(v, ww, h, Image.NEAREST if k.startswith("dist") else Image.BICUBIC)
            if k not in out: out[k] = np.zeros((h, n), np.float32)
            if k.startswith("dist"): out[k][:, x:x + ww] = np.where(ramp > top[x:x + ww], v, out[k][:, x:x + ww])
            else: out[k][:, x:x + ww] += v * ramp
        top[x:x + ww] = np.maximum(top[x:x + ww], ramp)      # distances are not mixed: the strip that counts most gives them
    for k in out:
        if not k.startswith("dist"): out[k] /= wt
    return out, (u0, u1, v0, v1)
def write_exr(path, a):      # one grey picture, plain floats
    h, w = a.shape; at = lambda n, t, d: n.encode() + b"\0" + t.encode() + b"\0" + struct.pack("<i", len(d)) + d; ch = b"".join(c + b"\0" + struct.pack("<iiii", 2, 0, 1, 1) for c in (b"B", b"G", b"R")) + b"\0"; box = struct.pack("<4i", 0, 0, w - 1, h - 1)
    H = struct.pack("<ii", 20000630, 2) + at("channels", "chlist", ch) + at("compression", "compression", b"\0") + at("dataWindow", "box2i", box) + at("displayWindow", "box2i", box) + at("lineOrder", "lineOrder", b"\0") + at("pixelAspectRatio", "float", struct.pack("<f", 1)) + at("screenWindowCenter", "v2f", struct.pack("<2f", 0, 0)) + at("screenWindowWidth", "float", struct.pack("<f", 1)) + b"\0"; n = 8 + w * 12
    with open(path, "wb") as f: f.write(H + struct.pack("<%dQ" % h, *(len(H) + 8 * h + i * n for i in range(h)))); [f.write(struct.pack("<ii", y, w * 12) + np.tile(a[y].astype("<f4"), 3).tobytes()) for y in range(h)]
def aces(x):          # the game's film: World._build_light()
    M = np.array([[.59719, .35458, .04823], [.07600, .90834, .01566], [.02840, .13383, .83777]]); O = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]]); f = lambda v: (v * (v + .0245786) - .000090537) / (v * (.983729 * v + .4329510) + .238081)
    y = np.clip(f((x * 1.8 * 1.02) @ M.T) @ O.T / f(9.), 0, 1); s = np.where(y < .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055); s = (s - .5) * 1.03 + .5; g = s.mean(2, keepdims=True); return np.clip(g + (s - g) * .94, 0, 1)
def sky(win, h, w):   # as in shaders/road/road.gdshader, without stars and clouds
    u, v = np.meshgrid(np.linspace(win[0], win[1], w, dtype=np.float32), np.linspace(win[3], win[2], h, dtype=np.float32)); y = (v * np.cos(PITCH) - np.sin(PITCH)) / np.sqrt(1 + u * u + v * v); az = u / (np.cos(PITCH) + v * np.sin(PITCH)) + .34; c = lin("46305f") + (lin("0d0f24") - lin("46305f")) * (np.clip(y * 1.7, 0, 1) ** .65)[..., None]; k = np.exp(-14 * az * az) * np.exp(-9 * np.maximum(y, 0)); return c + (lin("7a456c") - c) * (.42 * k)[..., None]

if __name__ == "__main__":
    IN, OUT = sys.argv[1:3]; A = dict(a.split("=", 1) for a in sys.argv[3:]); px = float(A.get("px", 1875)); os.makedirs(OUT, exist_ok=True); c, win = join(IN, px); L, al, d = grade(c, px); h, w = al.shape; rng = np.random.default_rng(1); print("window", win, w, h)
    def put(name, a, q=94, size=None):
        if size: a = resize(a, *size, Image.BOX)
        a = a + (rng.random(a.shape[:2] + (1,), np.float32) - .5) / 255; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8).squeeze()).save("%s/%s.webp" % (OUT, name), quality=q, method=4, exact=True)
    lit = clip2(sum(v for k, v in L.items() if k != "moon")); put("lit", np.dstack([enc(lit), al])); put("moon", enc(clip2(L["moon"]))); half = (w // 2, h // 2); put("live", np.dstack([enc(clip2(L["neon"])), enc(L["arrow"].max(2))]), 92, half); put("bulbs", enc(np.repeat(L["bulbs"].max(2)[..., None], 3, 2)), 92, half); v = np.linspace(win[3], win[2], h, dtype=np.float32)[:, None]; tall = 5.35 + d * (v * np.cos(PITCH) - np.sin(PITCH)); front = np.where((d < 100) & (tall > .35), np.clip(8 / d, 0, 1), 0)
    put("colour", np.dstack([np.clip(layer(c, "albedo"), 0, 1) ** .4545, front]), 90, half)
    # the relief: one dot for every corner; where the lot and the road are, exactly the ground
    gh, gw = 161, 513; r = 1 / np.clip(d, 3., 100.); cy, cx = np.linspace(0, h, gh), np.linspace(0, w, gw); hy, hx = h / (gh - 1) / 2, w / (gw - 1) / 2; inv = np.array([[np.median(r[int(max(0, y - hy)):int(y + hy) + 1, int(max(0, x - hx)):int(x + hx) + 1]) for x in cx] for y in cy], np.float32)
    v = win[3] - np.linspace(0, 1, gh) * (win[3] - win[2]); plane = np.maximum((np.sin(PITCH) - v * np.cos(PITCH)) / 5.35, 0)[:, None]; flat = np.abs(1 / np.maximum(inv, 1e-4) - 1 / np.maximum(plane, 1e-4)) < 1.3; P = np.broadcast_to(plane, inv.shape); inv = np.where((flat & (P > 1 / 28.)) | (P > 1 / 13.), P, inv); write_exr(OUT + "/depth.exr", inv)
    ww = resize(np.clip(single(c, "wind"), 0, 1), 860, 260, Image.BOX); Image.fromarray((np.clip(gauss(ww, 1.2), 0, 1) * 255).astype(np.uint8)).save(OUT + "/wind.png")
    if "print" in A: k = al[..., None]; Image.fromarray((aces(clip2(lit + clip2(L["moon"]) + sky(win, h, w) * (1 - k))) * 255).astype(np.uint8)).save(A["print"])
