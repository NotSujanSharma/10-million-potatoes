"""Turns the raw pictures into what the game loads: joins the strips, adds air, writes them down as negatives (the game develops
them together with everything else, see tools/film.py), and keeps distance and wind as small maps. blender -b --factory-startup -P tools/backyard_grade.py -- in=/tmp/yard out=/tmp/dev win=...
Expects <in>/sun_*.exr and <in>/shade_*.exr (strips from left to right, each named with its window)."""
import bpy, sys, glob, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import film; from exr import exr, pick, rgb, blur
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); IN, OUT = A["in"], A["out"]; os.makedirs(OUT, exist_ok=True)

def shrink(a, h, w, f):
    ys, xs = np.linspace(0, a.shape[0], h + 1).astype(int), np.linspace(0, a.shape[1], w + 1).astype(int); return np.array([[f(a[ys[j]:max(ys[j + 1], ys[j] + 1), xs[i]:max(xs[i + 1], xs[i] + 1)]) for i in range(w)] for j in range(h)], np.float32)

def finer(a, k, h, w):
    y, x = np.clip((np.arange(h) + .5) / h * a.shape[0] - .5, 0, a.shape[0] - 1), np.clip((np.arange(w) + .5) / w * a.shape[1] - .5, 0, a.shape[1] - 1); i, j = np.minimum(y.astype(int), a.shape[0] - 2), np.minimum(x.astype(int), a.shape[1] - 2); fy, fx = (y - i)[:, None].astype(np.float32), (x - j)[None].astype(np.float32)
    return (a[i][:, j] * (1 - fx) + a[i][:, j + 1] * fx) * (1 - fy) + (a[i + 1][:, j] * (1 - fx) + a[i + 1][:, j + 1] * fx) * fy
def join(kind):
    """Strips overlap a little; the seam fades from one to the next so that nothing shows."""
    fs = sorted(glob.glob("%s/%s_*.exr" % (IN, kind)), key=lambda f: float(os.path.basename(f).split("_")[1])); W = [tuple(map(float, os.path.basename(f)[:-4].split("_")[1:5])) for f in fs]; px = float(A["px"]); u0, u1 = W[0][0], max(w[1] for w in W); v0, v1 = W[0][2:]; n = round((u1 - u0) * px); acc = {}; wt = None
    for f, w in zip(fs, W):
        c = exr(f); k = round((w[1] - w[0]) * px / next(iter(c.values())).shape[1])
        if k > 1: c = {a: finer(v, k, round((v1 - v0) * px), round((w[1] - w[0]) * px)) for a, v in c.items()}       # the far sides are taken at half the size: only very wide screens show them
        hh, ww = next(iter(c.values())).shape; x = round((w[0] - u0) * px); ramp = np.ones(ww, np.float32); ov = round(.04 * px)
        if x > 0: ramp[:ov] = np.linspace(.001, 1, ov)
        if x + ww < n - 2: ramp[-ov:] = np.minimum(ramp[-ov:], np.linspace(1, .001, ov))
        if wt is None: wt = np.zeros(n, np.float32)
        ww = min(ww, n - x); wt[x:x + ww] += ramp[:ww]
        for k, v in (("rgb", rgb(c)), ("mist", pick(c, "Mist")), ("z", pick(c, "Depth"))) + ((("wind", pick(c, "wind")),) if any("wind" in q for q in c) else ()):
            if k not in acc: acc[k] = np.zeros((hh, n) + v.shape[2:], np.float32)
            r = ramp[:ww].reshape(1, -1, *([1] * (v.ndim - 2)))
            if k == "z": acc[k][:, x:x + ww] = np.where(r > .5, v[:, :ww], acc[k][:, x:x + ww])
            else: acc[k][:, x:x + ww] += v[:, :ww] * r
        del c
    for k in acc:
        if k != "z": acc[k] /= wt.reshape(1, -1, *([1] * (acc[k].ndim - 2)))
    return acc, (u0, u1, v0, v1)

def keep(img, name):         # the negative, and a print of it to look at
    h, w = img.shape[:2]; film.develop(img, "%s/%s_print.png" % (OUT, name)); n = film.negative(img); n += (np.random.default_rng(1).random((h, w, 1), np.float32) - .5) / 255
    im = bpy.data.images.new(name, w, h, is_data=True); im.pixels.foreach_set(np.concatenate([np.clip(n[::-1], 0, 1), np.ones((h, w, 1), np.float32)], 2).astype(np.float32).ravel()); im.filepath_raw = "%s/%s.png" % (OUT, name); im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
def air(c, m):       # distance turns pale and blue
    d = 25 + 400 * m; k = np.where(m > .995, 0, 1 - np.exp(-np.maximum(d - 40, 0) / 620.))[..., None]; return c * (1 - k) + np.array([.56, .65, .76], np.float32) * k

day, win = join("sun"); keep(air(day["rgb"], day["mist"]), "day"); print("window", win, day["rgb"].shape)
z = day["z"]; H, W_ = z.shape; gh, gw = 161, 513; u0, u1, v0, v1 = win; pitch = np.arctan2(5.35 - 1.72, 9.75); r = 1 / np.clip(z, 3., 100.)          # one dot for every corner of the relief
cy, cx = np.linspace(0, H, gh), np.linspace(0, W_, gw); hy, hx = H / (gh - 1) / 2, W_ / (gw - 1) / 2; inv = np.array([[np.median(r[int(max(0, y - hy)):int(y + hy) + 1, int(max(0, x - hx)):int(x + hx) + 1]) for x in cx] for y in cy], np.float32)
v = v1 - np.linspace(0, 1, gh) * (v1 - v0); plane = np.maximum((np.sin(pitch) - v * np.cos(pitch)) / 5.35, 0)[:, None]             # where the flat ground would be: 1 / distance
flat = np.abs(1 / np.maximum(inv, 1e-4) - 1 / np.maximum(plane, 1e-4)) < .9; near = np.broadcast_to(plane > 1 / 17., inv.shape); inv = np.where((flat & near) | (np.broadcast_to(plane, inv.shape) > 1 / 11.5), plane, inv); print("on the ground", round(float((inv == plane).mean()), 3))
im = bpy.data.images.new("depth", gw, gh, float_buffer=True, is_data=True); im.pixels.foreach_set(np.repeat(inv[::-1, :, None], 4, 2).astype(np.float32).ravel()); S = bpy.context.scene; im.filepath_raw = OUT + "/depth.exr"; im.file_format = "OPEN_EXR"; im.save()
if "wind" in day:
    w = shrink(np.clip(day["wind"], 0, 1), 260, 860, np.mean); w = np.clip(blur(w, 3), 0, 1); im = bpy.data.images.new("wind", 860, 260, is_data=True); im.pixels.foreach_set(np.concatenate([np.repeat(w[::-1, :, None], 3, 2), np.ones((260, 860, 1), np.float32)], 2).astype(np.float32).ravel()); im.filepath_raw = OUT + "/wind.png"; im.file_format = "PNG"; im.save()
m = day["mist"]; del day; sh, _ = join("shade"); keep(air(sh["rgb"], m), "shade")
print("developed")
