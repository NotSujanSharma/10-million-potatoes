"""Packs the films of the cars that pass by at night. python3 tools/roadside_film.py <folder with the frames> <folder with the place> <out> [px=1875]
Writes <car>.webp (the car with the glow of its lamps, premultiplied; alpha is its shape, its reflection in the wet road and its shadow), <car>_beam.webp (what its headlights add, divided
by the colour of what they fall on, so that the full-size colours can be put back) and src/world/road_film.gd, the numbers that go with them."""
import sys, os, glob, json, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exr import exr, rgb; from roadside_grade import *
FILM, PLACE, OUT = sys.argv[1:4]; A = dict(a.split("=", 1) for a in sys.argv[4:]); PX = float(A.get("px", 1875)); CARS = ("pickup", "van"); GAIN = 8.; HEAD = 3.2
def ground():         # colour and distance of the place, small
    c, win = join(PLACE, PX); w, h = round((win[1] - win[0]) * 560), round((win[3] - win[2]) * 560); return resize(np.clip(layer(c, "albedo"), 0, 1), w, h, Image.BOX), resize(np.clip(single(c, "dist"), 0, 400), w, h, Image.NEAREST), win
def cut(a, win, w, h, u0, u1, v0, v1): x, y = win[0] + (np.arange(w) + .5) / w * (win[1] - win[0]), win[3] - (np.arange(h) + .5) / h * (win[3] - win[2]); H, W = a.shape[:2]; return a[np.clip(((v1 - y) / (v1 - v0) * H).astype(int), 0, H - 1)][:, np.clip(((x - u0) / (u1 - u0) * W).astype(int), 0, W - 1)]
def shape(w, a): h_, w_ = a.shape[:2]; return [w[0], w[1], w[2], w[2] + h_ / w_ * (w[1] - w[0])]      # what the picture really covers: whole dots
def shelves(ims, width):      # rows of pictures, tallest first
    at, x, y, row = {}, 1, 1, 0
    for i in sorted(range(len(ims)), key=lambda i: -ims[i].shape[0]):
        h, w = ims[i].shape[:2]
        if x + w + 1 > width: x, y, row = 1, y + row + 2, 0
        at[i] = (x, y); x += w + 2; row = max(row, h)
    H = (y + row + 4) // 4 * 4; o = np.zeros((H, width, ims[0].shape[2]), np.float32); [o.__setitem__((slice(at[i][1], at[i][1] + a.shape[0]), slice(at[i][0], at[i][0] + a.shape[1])), a) for i, a in enumerate(ims)]; return o, [(at[i][0] / width, at[i][1] / H, a.shape[1] / width, a.shape[0] / H) for i, a in enumerate(ims)]
def save(name, a): a = a + (np.random.default_rng(1).random(a.shape[:2] + (1,), np.float32) - .5) / 255; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save("%s/%s.webp" % (OUT, name), quality=92, method=4, exact=True); print("packed", name, a.shape)
v4 = lambda q: "Vector4(%.5f, %.5f, %.5f, %.5f)" % tuple(q); game = lambda p: "Vector3(%.3f, %.3f, %.3f)" % (p[0], p[2], -p[1]); lst = lambda q: "[" + ", ".join(q) + "]"

if __name__ == "__main__":
    alb, dist, win = ground(); films = []
    for car in CARS:
        J = json.load(open("%s/%s.json" % (FILM, car))); F = J["frames"]; bodies, beams, wb, wl, ms = [], [], [], [], []
        for k, f in enumerate(F):
            c = exr("%s/%s_body_%03d.exr" % (FILM, car, k)); a = np.maximum(rgb(c), 0); m = rgb(exr("%s/%s_mask_%03d.exr" % (FILM, car, k))).max(2); w = shape(f["body"], a); t = float(air(np.array(f["at"][2]))); m = np.clip((m - .035) / .30, 0, 1); m = m * m * (3 - 2 * m); e = np.minimum(np.minimum(*np.meshgrid(*(np.minimum(np.arange(n), n - 1 - np.arange(n)) for n in (a.shape[1], a.shape[0])))) / 5., 1); m *= e
            px = a.shape[1] / (w[1] - w[0]); hot = a * m[..., None]; hot = hot * np.clip(hot.max(2, keepdims=True) / 1.5 - 1, 0, 1); hot = hot * np.minimum(1, 6 / np.maximum(hot.max(2, keepdims=True), 1e-6)); glow = (.10 * gauss(hot, .010 * px) + .07 * gauss(hot, .030 * px)) * np.minimum(e * .3, 1)[..., None]
            a = (olive(a) * t + HAZE * .5 * (1 - t)) * m[..., None] + glow; bodies.append(np.dstack([enc(clip2(a)), m])); wb.append(w); ms.append((m, w))
        for k in sorted({*range(0, len(F), 2), len(F) - 1}):
            a = np.maximum(rgb(exr("%s/%s_beam_%03d.exr" % (FILM, car, k))), 0); w = shape(F[k]["light"], a); h_, w_ = a.shape[:2]; px = w_ / (w[1] - w[0]); q = cut(alb, w, w_, h_, *win); t = air(cut(dist, w, w_, h_, *win))[..., None]; m, mw = ms[k]; u, v = np.meshgrid(w[0] + (np.arange(w_) + .5) / px, w[3] - (np.arange(h_) + .5) / px); on = (u > mw[0]) & (u < mw[1]) & (v > mw[2]) & (v < mw[3]); H, W = m.shape; car_ = np.where(on, m[np.clip(((mw[3] - v) / (mw[3] - mw[2]) * H).astype(int), 0, H - 1), np.clip(((u - mw[0]) / (mw[1] - mw[0]) * W).astype(int), 0, W - 1)], 0)
            # the car itself belongs to the other picture: behind it goes what is next to it
            keep = (1 - np.clip(gauss(car_.astype(np.float32), .006 * px) * 6, 0, 1))[..., None] * (a.max(2, keepdims=True) < 1.5); g = np.minimum(a, .5) * HEAD * t / (q + .03); f = 0; n = 1e-4
            for s_, k_ in ((.012, 1.), (.04, .03), (.15, .0005)): f, n = f + k_ * gauss(g * keep, s_ * px), n + k_ * gauss(keep.astype(np.float32), s_ * px).reshape(h_, w_, 1)
            g = np.where(keep > .99, g, g * keep + f / n * (1 - keep)); beams.append(enc(clip2(g / GAIN))); wl.append(w)
        B, ub = shelves(bodies, 4096); L, ul = shelves(beams, 2048); save(car, B); save(car + "_beam", L)
        films.append("\t{s = %s,\n\tat = %s,\n\tplace = %s,\n\tahead = %s,\n\twin = %s,\n\tuv = %s,\n\tbeam_win = %s,\n\tbeam_uv = %s}" % (lst("%.2f" % f["s"] for f in F), lst("Vector3(%.5f, %.5f, %.3f)" % tuple(f["at"]) for f in F), lst(game(f["place"]) for f in F), lst(game(f["ahead"]) for f in F), lst(map(v4, wb)), lst(map(v4, ub)), lst(map(v4, wl)), lst(map(v4, ul))))
    D, G = np.array(J["dots"]).reshape(-1, 3), np.array(J["globes"]).reshape(-1, 3)
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "world", "road_film.gd"), "w").write("class_name RoadFilm\n## Written by tools/roadside_film.py: where the bulbs of the arrow and the globes of the lamps are, and for every frame of each car (the pickup, the van)\n## how far along the road it is, where in the picture (and how far away), where in the world, which way it goes, and where its pictures are.\nconst DOTS := %s\nconst GLOBES := %s\nconst FILMS := [\n%s]\n" % (lst(game(p) for p in D), lst(game(p) for p in G), ",\n".join(films)))
