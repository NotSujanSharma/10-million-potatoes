"""Grows the potato skin: two cubemaps shared by every variety and by the peel that comes off it.
usage: skin.py [face size, default 512]
  shaders/skin_n.png  RG slope of eyes, lenticels and scars   BA slope of the russet netting   (tangent frame around X, see spud.gdshaderinc)
  shaders/skin_c.png  R height (0.75 = level, pits are dark)  G netting tone  B lenticels and scabs  A blotches and dust
Faces are laid out 3x2: +X -X +Y / -Y +Z -Z. The potato's long axis is X, so the stem scar sits at -X and the eyes crowd towards +X."""
import numpy as np, os, sys
from PIL import Image
from scipy.spatial import cKDTree
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shaders")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 512
rng = np.random.default_rng(11)
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

PERM = rng.permutation(256).astype(np.int32); PERM = np.concatenate([PERM, PERM, PERM]); G3 = unit(rng.standard_normal((256, 3))).astype(np.float32)
def perlin(p):
    i = np.floor(p).astype(np.int32); f = (p - i).astype(np.float32); i &= 255; u = f * f * f * (f * (f * 6 - 15) + 10); out = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); g = G3[PERM[PERM[PERM[i[:, 0] + o[0]] + i[:, 1] + o[1]] + i[:, 2] + o[2]]]
        out = out + np.prod(np.where(o, u, 1 - u), axis=1) * np.einsum("ij,ij->i", g, f - o.astype(np.float32))
    return out * 1.6
def fbm(p, o=4): return sum(perlin(p * 2.03 ** k + k * 17.3) * .5 ** k for k in range(o))

# ---- where things grow. Eyes follow the 137.5 degree spiral a real tuber uses, closer together at the +X end.
EYES = []
for k in range(13):
    x = np.clip(-.80 + 1.74 * (k / 12) ** .78, -.9, .955); a = k * 2.39996 + rng.uniform(-.25, .25); r = np.sqrt(1 - x * x)
    EYES.append((unit(np.array([x, r * np.cos(a), r * np.sin(a)])), rng.uniform(.75, 1.2)))
def frame(c): t = unit(np.cross([1., 0, 0], c)); return t, np.cross(c, t)      # t runs round the potato, b towards the +X end
DOTS = unit(rng.standard_normal((1500, 3))); DOTR = rng.uniform(.0055, .0125, 1500) * (1 + .7 * (rng.random(1500) < .08))
SCARS = [(unit(rng.standard_normal(3)), rng.uniform(0, 6.28), rng.uniform(.10, .26), rng.uniform(.004, .008)) for _ in range(7)]
CELLS = unit(rng.standard_normal((21000, 3)) * np.array([1.0, 1.0, 1.0])); TREE_D = cKDTree(DOTS); TREE_C = cKDTree(CELLS)

def grow(d):
    """height parts and colour masks for unit directions d (n, 3)"""
    d32 = d.astype(np.float32); warp = np.stack([perlin(d32 * 7 + 3.1 * k) for k in range(3)], 1)
    big = np.zeros(len(d)); eye = np.zeros(len(d)); bud = np.zeros(len(d))
    for c, s in EYES:
        m = np.nonzero(d @ c > .90)[0]
        if not len(m): continue
        t, b = frame(c); q = d[m] + warp[m] * .012; u = q @ t / s; v = q @ b / s
        lens = (u / .150) ** 2 + ((v + .30 * u * u / .15) / .062) ** 2                                   # crescent pit
        pit = np.exp(-lens * 1.25); brow = np.exp(-((v - .070 + 1.9 * u * u) / .024) ** 2) * np.exp(-(u / .125) ** 2)
        big[m] += (-.037 * pit + .0115 * brow) * s - .009 * np.exp(-(u * u + v * v) / .035); eye[m] = np.maximum(eye[m], sm(.18, .95, pit) + .25 * brow)
        for j in range(3):
            bu = (j - 1) * .034; bl = np.exp(-(((u - bu) / .013) ** 2 + ((v + .004) / .012) ** 2)); big[m] += .010 * bl; bud[m] = np.maximum(bud[m], bl)
    st = np.arccos(np.clip(-d[:, 0], -1, 1)) + warp[:, 0] * .03                                             # stem scar: a puckered navel
    big += -.042 * np.exp(-(st / .105) ** 2) + .012 * np.exp(-((st - .17) / .05) ** 2) + .010 * np.exp(-(st / .028) ** 2); eye = np.maximum(eye, sm(.13, .03, st))
    dist, idx = TREE_D.query(d + warp * .003, workers=2); r = dist / DOTR[idx]
    dot = np.exp(-r ** 2.6 * .9); big += .0026 * dot * (DOTR[idx] / .01) - .0021 * np.exp(-(r / .42) ** 2)
    scar = np.zeros(len(d))
    for c, a, ln, w in SCARS:
        m = np.nonzero(d @ c > np.cos(ln * 1.5))[0]; t, b = frame(c); q = d[m] + warp[m] * .035; u = q @ t * np.cos(a) + q @ b * np.sin(a); v = -(q @ t) * np.sin(a) + q @ b * np.cos(a)
        s = np.exp(-(v / w) ** 2) * sm(ln, ln * .5, np.abs(u)); big[m] += -.005 * s + .0022 * np.exp(-(v / w / 2.4) ** 2) * sm(ln, ln * .5, np.abs(u)); scar[m] = np.maximum(scar[m], s)
    big += .0028 * perlin(d32 * 8) + .0008 * perlin(d32 * 23)                                           # slight dimpling so highlights break up
    # russet net: corky plates that crack apart, stretched round the potato, with a finer flaking on top
    e = d + warp * .014 + .008 * np.stack([perlin(d32 * 44 + 5 * k) for k in range(3)], 1); (c2, _) = TREE_C.query(e, k=2, workers=2); gap = c2[:, 1] - c2[:, 0]
    crack = sm(.0062, .0, gap); ridge = 1 - np.abs(fbm(d32 * np.array([13, 26, 26], np.float32) + warp, 3)) * 2.6; ridge = np.clip(ridge, 0, 1) ** 3
    cover = sm(-.30, .34, fbm(d32 * 2.7 + 9, 3)); flake = fbm(d32 * 58, 2)
    patch = sm(-.45, .40, fbm(d32 * np.array([9, 15, 15], np.float32) + warp + 40, 3))                    # scurf lies in patches: thick and pale here, worn thin there
    net = np.clip((.30 + .42 * patch) * (1 - .62 * crack) + .20 * ridge * cover + .26 * flake + .10 * cover, 0, 1)
    hnet = .0030 * net + .0011 * flake - .0011 * crack * (.4 + .6 * patch)
    blot = np.clip(.5 + .62 * fbm(d32 * 1.9 + 31, 4), 0, 1); dust = np.clip(sm(.06, .62, fbm(d32 * 5.2 + 71, 4)) + .45 * eye, 0, 1)
    return big, hnet, net, np.clip(dot + .8 * scar + .45 * bud, 0, 1), np.clip(.68 * blot + .32 * (1 - dust), 0, 1), eye

def face(i):
    u, v = np.meshgrid((np.arange(N) + .5) / N * 2 - 1, (np.arange(N) + .5) / N * 2 - 1); o = np.ones_like(u)
    return unit(np.stack([(o, -v, -u), (-o, -v, u), (u, o, v), (u, -o, -v), (u, -v, o), (-u, -v, -o)][i], -1).reshape(-1, 3))
def bake(d):
    t = np.cross(np.array([1., 0, 0]), d); ln = np.linalg.norm(t, axis=1, keepdims=True); t /= np.maximum(ln, 1e-5); b = np.cross(d, t); h = .0022
    c = grow(d); x = grow(unit(d + t * h)); y = grow(unit(d + b * h))
    slope = np.stack([(x[0] - c[0]) / h, (y[0] - c[0]) / h, (x[1] - c[1]) / h, (y[1] - c[1]) / h], -1)
    nrm = np.clip(.5 + slope * np.array([.5, .5, .4, .4]), 0, 1); col = np.stack([np.clip(.75 + c[0] / .08 * .75, 0, 1), c[2], c[3], c[4]], -1)
    return nrm, col
if __name__ == "__main__":
    n = np.zeros((N * 2, N * 3, 4), np.uint8); k = np.zeros_like(n)
    for i in range(6):
        d = face(i); parts = [bake(q) for q in np.array_split(d, max(1, len(d) // 66000))]      # small bites keep memory low
        for dst, j in ((n, 0), (k, 1)): dst[(i // 3) * N:(i // 3 + 1) * N, (i % 3) * N:(i % 3 + 1) * N] = (np.concatenate([p[j] for p in parts]).reshape(N, N, 4) * 255 + .5).astype(np.uint8)
        print("face", i, flush=True)
    Image.fromarray(n).save(OUT + "/skin_n.png"); Image.fromarray(k).save(OUT + "/skin_c.png")
