"""Turns the raw pictures of heaven into what the game loads. python3 tools/heaven_grade.py <folder with *_clean.exr> <out> px=1875 [pano=/tmp/pano.exr] [print=/tmp/a.png]
Joins the strips, puts air between the ranges of clouds, balances sun and sky, and writes
  clouds.webp  the sea of clouds and the sky behind everything
  place.webp   terrace, causeway and gate in the light of the sky, premultiplied; alpha is 0 where the clouds show
  sun.webp     what the sun adds to that, so that whatever stands in front can throw a shadow on it
  depth.exr, wind.png as for the backyard; view.exr all that can be seen from the terrace, for what shines
Light is written as (light / 3) ^ (1 / 2.4); the game's own ACES film develops it with everything else."""
import sys, os, glob, struct, zlib, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exr import exr; from roadside_grade import layer, single, resize, gauss, write_exr, aces, PITCH; from PIL import Image
Image.MAX_IMAGE_PIXELS = None; TOP, GAMMA = 3., 2.4; RIGHT = .895       # RIGHT: which way the sun is, to the right of straight ahead over the distance
LIGHT = dict(sun=np.array([.67, .59, .475], np.float32), sky=np.array([.53, .56, .62], np.float32), shade=np.array([.80, .665, .545], np.float32), glory=np.array([.72, .62, .48], np.float32))
AIR = dict(near=.045, mid=.16, far=.46)                                   # how much of the light of each range is air
enc = lambda a: np.clip(a / TOP, 0, 1) ** (1 / GAMMA)
def join(folder, kind, px):
    """The strips of one kind side by side, each layer blended where they overlap; the outer ones are half the size."""
    fs = sorted(glob.glob("%s/%s_*_clean.exr" % (folder, kind)), key=lambda f: float(os.path.basename(f).split("_")[1])); W = [tuple(map(float, os.path.basename(f).split("_")[1:5])) for f in fs]; u0, u1, v0, v1 = W[0][0], W[-1][1], W[0][2], W[0][3]; n, h = round((u1 - u0) * px), round((v1 - v0) * px); out, wt, top = {}, np.zeros(n, np.float32), np.zeros(n, np.float32)
    for f, w in zip(fs, W):
        c = exr(f); ww, x = round((w[1] - w[0]) * px), round((w[0] - u0) * px); ww = min(ww, n - x); ramp = np.ones(ww, np.float32); ov = max(2, round(.03 * px))
        if x > 0: ramp[:ov] = np.linspace(.001, 1, ov)
        if x + ww < n - 2: ramp[-ov:] = np.linspace(1, .001, ov)
        wt[x:x + ww] += ramp
        for k, v in c.items():
            if k.startswith("albedo"): continue
            v = np.nan_to_num(v.astype(np.float32), posinf=1e10); far = k.startswith("dist"); v = v if v.shape == (h, ww) else resize(v, ww, h, Image.NEAREST if far else Image.BICUBIC)
            if k not in out: out[k] = np.zeros((h, n), np.float32)
            if far: out[k][:, x:x + ww] = np.where(ramp > top[x:x + ww], v, out[k][:, x:x + ww])
            else: out[k][:, x:x + ww] += v * ramp
        top[x:x + ww] = np.maximum(top[x:x + ww], ramp)
    for k in out: out[k] = out[k] if k.startswith("dist") else out[k] / wt
    return out, (u0, u1, v0, v1)
def lit(c, *names, **own): return sum(np.maximum(layer(c, k), 0) * LIGHT[own.get(k, k)] for k in names)      # shade: the sky's light on the marble, warmer than the sky itself
def write_view(path, a):      # half floats, three colours, packed in blocks of 16 lines
    h, w = a.shape[:2]; at = lambda n, t, d: n.encode() + b"\0" + t.encode() + b"\0" + struct.pack("<i", len(d)) + d; ch = b"".join(c + b"\0" + struct.pack("<iiii", 1, 0, 1, 1) for c in (b"B", b"G", b"R")) + b"\0"; box = struct.pack("<4i", 0, 0, w - 1, h - 1)
    H = struct.pack("<ii", 20000630, 2) + at("channels", "chlist", ch) + at("compression", "compression", b"\3") + at("dataWindow", "box2i", box) + at("displayWindow", "box2i", box) + at("lineOrder", "lineOrder", b"\0") + at("pixelAspectRatio", "float", struct.pack("<f", 1)) + at("screenWindowCenter", "v2f", struct.pack("<2f", 0, 0)) + at("screenWindowWidth", "float", struct.pack("<f", 1)) + b"\0"; B = []
    for y in range(0, h, 16):
        raw = np.frombuffer(a[y:y + 16, :, ::-1].transpose(0, 2, 1).astype("<f2").tobytes(), np.uint8); r = np.r_[raw[0::2], raw[1::2]].astype(np.int16); r[1:] = (np.diff(r) + 128) & 255; z = zlib.compress(r.astype(np.uint8).tobytes(), 9); z = z if len(z) < len(raw) else raw.tobytes(); B.append(struct.pack("<ii", y, len(z)) + z)
    off = len(H) + 8 * len(B); T = []
    for b in B: T.append(off); off += len(b)
    open(path, "wb").write(H + struct.pack("<%dQ" % len(T), *T) + b"".join(B))

if __name__ == "__main__":
    IN, OUT = sys.argv[1:3]; A = dict(a.split("=", 1) for a in sys.argv[3:]); px = float(A.get("px", 1875)); os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(1)
    def put(name, a, q): a = a + (rng.random(a.shape[:2] + (1,), np.float32) - .5) / 255 if a.shape[2] == 3 else np.dstack([a[..., :3] + (rng.random(a.shape[:2] + (1,), np.float32) - .5) / 255 * (a[..., 3:] > .01), a[..., 3]]); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save("%s/%s.webp" % (OUT, name), quality=q, method=4, exact=True)
    # the sky, then range after range in front of it, each seen through more air the farther away it is
    c, win = join(IN, "sky", px); h, w = next(iter(c.values())).shape; far = lit(c, "sun", "sky"); u, v = np.meshgrid(np.linspace(win[0], win[1], w, dtype=np.float32), np.linspace(win[3], win[2], h, dtype=np.float32)); l = np.sqrt(1 + u * u + v * v); up = (v * np.cos(PITCH) - np.sin(PITCH)) / l; ahead = (np.cos(PITCH) + v * np.sin(PITCH)) / l; az = np.arctan2(u / l, ahead); g = np.clip(.5 + .5 * np.sin(az * .95 + .15), 0, 1)[..., None]
    # the window ends nine degrees above the horizon: the blue of the sky comes down to there
    haze = (np.array([.80, .66, .62], np.float32) * (1 - g) + np.array([1.22, .88, .56], np.float32) * g) * .86; low = np.exp(-np.maximum(up, 0) * 15.)[..., None]; blue = np.clip((up - .015) / .165, 0, 1)[..., None]; blue = blue * blue * (3 - 2 * blue); far = far * (1 - blue + blue * np.array([.70, .92, 1.24], np.float32)); far = far * (1 - .35 * low) + haze * .35 * low; print("window", win, w, h)
    for k in ("far", "mid", "near"):
        c, _ = join(IN, k, px); al = np.clip(single(c, "alpha"), 0, 1)[..., None]; a = AIR[k] * (1 if k != "near" else np.clip(1.6 + up[..., None] * 5., .2, 1.4)); L = lit(c, "sun", "sky"); far = far * (1 - al) + L * (1 - a) + haze * a * al
    far = far * .93; put("clouds", enc(far), 95); c, _ = join(IN, "place", px); al = np.clip(single(c, "alpha"), 0, 1); d = np.where(single(c, "dist") > 1e4, 1e5, single(c, "dist")); a = (1 - np.exp(-np.clip(d - 26, 0, 90) / 520.))[..., None]; a = np.where(d[..., None] > 1e4, .08, a); k = al[..., None]; soft = gauss(a * k, .006 * px) / np.maximum(gauss(k, .006 * px), 1e-3); a = np.where(d[..., None] > 38, soft, a);      # how far away mist is, is noisy
    sky, sun = lit(c, "sky", "glory", sky="shade") * (1 - a) + haze * a * al[..., None], lit(c, "sun") * (1 - a); put("place", np.dstack([enc(sky), al]), 95); put("sun", enc(sun), 95)
    # the relief: one dot for every corner. The terrace is exactly the ground; the clouds are far away
    gh, gw = 161, 513; r = 1 / np.clip(np.where(al > .5, d, 1e5), 3., 100.); cy, cx = np.linspace(0, h, gh), np.linspace(0, w, gw); hy, hx = h / (gh - 1) / 2, w / (gw - 1) / 2; inv = np.array([[np.median(r[int(max(0, y - hy)):int(y + hy) + 1, int(max(0, x - hx)):int(x + hx) + 1]) for x in cx] for y in cy], np.float32)
    v = win[3] - np.linspace(0, 1, gh) * (win[3] - win[2]); plane = np.maximum((np.sin(PITCH) - v * np.cos(PITCH)) / 5.35, 0)[:, None]; flat = np.abs(1 / np.maximum(inv, 1e-4) - 1 / np.maximum(plane, 1e-4)) < .9; P = np.broadcast_to(plane, inv.shape); write_exr(OUT + "/depth.exr", np.where(flat | (P > 1 / 11.), P, inv).astype(np.float32))
    ww = resize(np.clip(single(c, "wind") * al, 0, 1), 860, 260, Image.BOX); Image.fromarray((np.clip(gauss(ww, 1.), 0, 1) * 255).astype(np.uint8)).save(OUT + "/wind.png")
    if "pano" in A: c = exr(A["pano"]); a = np.nan_to_num(np.stack([next(v for k, v in c.items() if k == q or k.endswith("." + q)) for q in "RGB"], 2)) * LIGHT["sky"] * 1.02; write_view(OUT + "/view.exr", np.clip(resize(a, 768, 384, Image.BOX), 0, 12))
    if "print" in A: Image.fromarray((aces(np.minimum(far, TOP) * (1 - al[..., None]) + sky + sun) * 255).astype(np.uint8)).save(A["print"])
