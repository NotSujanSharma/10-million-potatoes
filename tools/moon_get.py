"""Fetches what the Moon is made of, and measures it. python3 tools/moon_get.py [folder, ~/.cache/moon-assets]
Poly Haven (CC0): scans of lunar soil, bootprints, wheel tracks and seven rocks. NASA 3D Resources (public domain): the lunar module, the Z-2 suit,
the ground at Hadley Rille. Solar System Scope (CC BY 4.0, made from NASA pictures): the map of the Earth and its clouds.
The heights of the scans are not to scale, but their normal maps are: comparing the two gives metres (np/*.npy)."""
import io, json, os, sys, urllib.request, numpy as np
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from PIL import Image
Image.MAX_IMAGE_PIXELS = None; OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.cache/moon-assets")); HERE = os.path.dirname(os.path.abspath(__file__))
SOIL = {"moon_01": ("4k", 3.1), "moon_02": ("4k", 3.1), "moon_04": ("4k", 0), "moon_meteor_01": ("4k", 3.2), "moon_meteor_02": ("4k", 3.2), "moon_footprints_01": ("4k", 1.55), "moon_footprints_02": ("4k", 1.55), "moon_track_01": ("2k", 2.), "moon_track_03": ("2k", 2.), "moon_track_04": ("2k", 2.), "moon_dusted_01": ("2k", 0), "moon_dusted_04": ("2k", 0), "moon_macro_01": ("2k", 0)}      # size, and metres across if its heights are wanted
NASA = "https://raw.githubusercontent.com/nasa/NASA-3D-Resources/master/"
REST = [(NASA + "3D%20Models/Apollo%20Lunar%20Module/Apollo%20Lunar%20Module.glb", "nasa/lm.glb"), (NASA + "3D%20Models/Z2%20Spacesuit/Z2%20Spacesuit.glb", "nasa/z2.glb"), (NASA + "3D%20Printing/Moon%20-%20Mount%20Hadley/Moon%20-%20Mount%20Hadley.stl", "nasa/hadley.stl"),
        ("https://www.solarsystemscope.com/textures/download/8k_earth_daymap.jpg", "earth/day.jpg"), ("https://www.solarsystemscope.com/textures/download/8k_earth_clouds.jpg", "earth/clouds.jpg")]
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (asset fetch)"}), timeout=120).read()
def soil(k):
    d = json.loads(get("https://api.polyhaven.com/files/" + k)); q = [d[m][SOIL[k][0]][f]["url"] for m, f in (("Diffuse", "jpg"), ("Displacement", "png"), ("nor_gl", "jpg"))]; return [(u, "tex/" + os.path.basename(u)) for u in q]
def rock(k):
    g = json.loads(get("https://api.polyhaven.com/files/" + k))["gltf"]["2k"]["gltf"]; o = [(g["url"], "rock/%s/%s.gltf" % (k, k))] + [(v["url"], "rock/%s/%s" % (k, p)) for p, v in g["include"].items()]; assert all(".." not in p for _, p in o); return o
def fetch(j):
    p = os.path.join(OUT, j[1])
    if not os.path.exists(p): b = get(j[0]); os.makedirs(os.path.dirname(p), exist_ok=True); open(p + ".part", "wb").write(b); os.replace(p + ".part", p)
def metres(k):
    r, width = SOIL[k]; d = np.asarray(Image.open("%s/tex/%s_disp_%s.png" % (OUT, k, r))); d = d.astype(np.float32) / (255. if d.dtype == np.uint8 else 65535.); d = d[..., 0] if d.ndim == 3 else d
    n = np.asarray(Image.open("%s/tex/%s_nor_gl_%s.jpg" % (OUT, k, r)).convert("RGB")).astype(np.float32) / 127.5 - 1; p = width / d.shape[1]; s = slice(None, None, 7); gx = ((np.roll(d, -2, 1) - np.roll(d, 2, 1)) / (4 * p))[s, s]; sx = (-n[..., 0] / np.maximum(n[..., 2], .2))[s, s]; scale = float((gx * sx).sum() / (gx ** 2).sum())
    if d.shape[0] >= 4000: d = d.reshape(d.shape[0] // 2, 2, d.shape[1] // 2, 2).mean((1, 3))
    h = ((d - np.median(d)) * scale).astype(np.float32); np.save("%s/np/%s.npy" % (OUT, k), h); return "%s: %.0f mm between low and high, agrees with its normals to %.2f" % (k, np.ptp(h) * 1000, np.corrcoef(gx.ravel(), sx.ravel())[0, 1])
def hadley():
    b = np.fromfile(OUT + "/nasa/hadley.stl", np.uint8)[84:]; t = b[:len(b) // 50 * 50].reshape(-1, 50)[:, 12:48].copy().view("<f4").reshape(-1, 3); n = 700; lo, hi = t[:, :2].min(0), t[:, :2].max(0); ij = np.round((t[:, :2] - lo) / (hi - lo) * (n - 1)).astype(int); H = np.full((n, n), -1e9, np.float32); np.maximum.at(H, (ij[:, 1], ij[:, 0]), t[:, 2])
    for _ in range(6): m = H < -1e8; q = np.max([np.roll(H, s, a) for s in (1, -1) for a in (0, 1)], 0); H[m] = q[m]
    np.save(OUT + "/np/hadley.npy", H)
def earth(): d, c = (Image.open("%s/earth/%s.jpg" % (OUT, n)).convert(m).resize((2048, 1024), Image.LANCZOS) for n, m in (("day", "RGB"), ("clouds", "L"))); Image.fromarray(np.dstack([np.asarray(d), np.asarray(c)])).save(HERE + "/../shaders/moon/earth.webp", quality=92, method=4, exact=True)
if __name__ == "__main__":
    with ThreadPoolExecutor(12) as t: jobs = sum(t.map(soil, SOIL), []) + sum(t.map(rock, ["moon_rock_%02d" % i for i in range(1, 8)]), []) + REST; list(t.map(fetch, jobs))
    os.makedirs(OUT + "/np", exist_ok=True); print(len(jobs), "files in", OUT); hadley(); "noearth" in sys.argv or earth()
    with ProcessPoolExecutor(3) as t: [print(x) for x in t.map(metres, [k for k in SOIL if SOIL[k][1]])]
