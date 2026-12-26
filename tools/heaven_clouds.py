"""Grows the clouds of heaven, the last location, as volumes of water droplets. Needs numpy and numba.
python3 tools/heaven_clouds.py <folder> [names]
A cumulus is heaps on heaps: a few big ones rise, smaller ones grow on whatever stands out, five times over. Then the outline is
pushed about by warped cellular noise, which gives it its cauliflower skin, and worn thin where it dries out.
Writes <name>.npy (half floats, 0 to 1) and <name>.json (metres for each voxel, where the base is); tools/heaven_vdb.py packs them for Blender."""
import sys, os, json, time, math, numpy as np
from numba import njit, prange, set_num_threads; set_num_threads(min(int(os.environ.get("THREADS", 7)), os.cpu_count()))

@njit(cache=True)
def h3(x, y, z, s):
    n = (x * 374761393 + y * 668265263 + z * 2147483647 + s * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; n = ((n ^ (n >> 16)) * 2246822519) & 0xffffffff; n ^= n >> 13
    return n
@njit(cache=True)
def wrap(i, p): return i % p if p > 0 else i
@njit(fastmath=True, cache=True)
def value(x, y, z, s, p):
    """Smooth noise from 0 to 1. p: after how many cells it repeats in x and y (0: never)."""
    i, j, k = math.floor(x), math.floor(y), math.floor(z); f, g, h = x - i, y - j, z - k
    u, v, w = f * f * f * (f * (f * 6 - 15) + 10), g * g * g * (g * (g * 6 - 15) + 10), h * h * h * (h * (h * 6 - 15) + 10); r = 0.
    for c in range(8):
        a, b, d = c & 1, (c >> 1) & 1, c >> 2
        r += (u if a else 1 - u) * (v if b else 1 - v) * (w if d else 1 - w) * (h3(wrap(int(i) + a, p), wrap(int(j) + b, p), int(k) + d, s) / 4294967295.)
    return r
@njit(fastmath=True, cache=True)
def cells(x, y, z, s, p):
    """Round bumps with sharp creases between them: 1 in the middle of a cell, 0 where they meet."""
    i, j, k = math.floor(x), math.floor(y), math.floor(z); best = 9.
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                q = h3(wrap(int(i) + a, p), wrap(int(j) + b, p), int(k) + c, s)
                dx = i + a + .08 + .84 * ((q & 1023) / 1023.) - x; dy = j + b + .08 + .84 * (((q >> 10) & 1023) / 1023.) - y; dz = k + c + .08 + .84 * (((q >> 20) & 1023) / 1023.) - z
                d = dx * dx + dy * dy + dz * dz
                if d < best: best = d
    return max(0., 1. - best * 1.15)

@njit(parallel=True, fastmath=True, cache=True)
def splat(g, S, per):
    """Distance to the nearest of the balls S (x, y, z, r), in voxels, negative inside. One slab of the grid for each thread."""
    nx, ny, nz = g.shape; B = 24
    for t in prange((nx + B - 1) // B):
        a, b = t * B, min(nx, t * B + B)
        for n in range(len(S)):
            x, y, z, r = S[n]; m = max(3., r * .30) + r
            for sx in range(-1 if per else 0, 2 if per else 1):
                X = x + sx * nx
                if X + m < a or X - m > b: continue
                for sy in range(-1 if per else 0, 2 if per else 1):
                    Y = y + sy * ny
                    if Y + m < 0 or Y - m > ny: continue
                    for i in range(max(a, int(X - m)), min(b, int(X + m) + 2)):
                        for j in range(max(0, int(Y - m)), min(ny, int(Y + m) + 2)):
                            q = (i - X) ** 2 + (j - Y) ** 2
                            if q > m * m: continue
                            e = math.sqrt(m * m - q)
                            for k in range(max(0, int(z - e)), min(nz, int(z + e) + 2)):
                                d = math.sqrt(q + (k - z) ** 2) - r
                                if d < g[i, j, k]: g[i, j, k] = d

@njit(parallel=True, fastmath=True, cache=True)
def carve(g, out, L, A, W, per, seed, soft, wear, base, nb_):
    """From distances to droplets. L: how wide the bumps of each octave are, A: how high, both in voxels; W: how far the warp pushes."""
    nx, ny, nz = g.shape; reach = 0.
    for a in A: reach += a
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                d = g[i, j, k]
                if d > soft * 3: continue
                if d < -reach - soft * 3: out[i, j, k] = 1.; continue
                x, y, z = float(i), float(j), float(k)
                if W > 0.:                                 # the air folds what it carries
                    w = L[0] * .75; pw = int(round(nx / w)) if per else 0; q = nx / pw if per else w
                    a, b, c = value(x / q, y / q, z / q, seed + 11, pw) - .5, value(x / q, y / q, z / q, seed + 12, pw) - .5, value(x / q, y / q, z / q, seed + 13, pw) - .5
                    w2 = L[1] * .9; p2 = int(round(nx / w2)) if per else 0; q2 = nx / p2 if per else w2
                    a2, b2, c2 = value(x / q2, y / q2, z / q2, seed + 14, p2) - .5, value(x / q2, y / q2, z / q2, seed + 15, p2) - .5, value(x / q2, y / q2, z / q2, seed + 16, p2) - .5
                    x += W * (a * L[0] + a2 * L[1]); y += W * (b * L[0] + b2 * L[1]); z += W * (c * L[0] + c2 * L[1])
                for o in range(len(L)):
                    p = int(round(nx / L[o])) if per else 0; l = nx / p if per else L[o]
                    d += A[o] * (1. - cells(x / l, y / l, z / l, seed + o, p) * 1.35)
                    if d > soft * 3: break
                if d > soft * 3: continue
                dry = value(i / (L[0] * 1.6), j / (L[0] * 1.6), k / (L[0] * 1.6), seed + 31, 0) if not per else .5      # here and there the skin is ragged, elsewhere it is crisp
                s = soft * (1. + 2.2 * wear * max(0., dry - .45) * 2.)
                v = min(1., max(0., .5 - d / (2 * s))); v = v * v * (3 - 2 * v)
                f = value(i / 3.1, j / 3.1, k / 3.1, seed + 41, 0); v *= .72 + .5 * f if v < .98 else 1.
                if base > 0.: b = (k - base) / nb_ + (value(i / 26., j / 26., 0., seed + 51, 0) - .5) * 1.2; v *= min(1., max(0., b))
                out[i, j, k] = min(1., v)

@njit(parallel=True, cache=True)
def buried(P, big):
    o = np.zeros(len(P), np.bool_)
    for i in prange(len(P)):
        for j in range(len(big)):
            m = big[j, 3] - P[i, 3]
            if m > 0 and (P[i, 0] - big[j, 0]) ** 2 + (P[i, 1] - big[j, 1]) ** 2 + (P[i, 2] - big[j, 2]) ** 2 < m * m: o[i] = True; break
    return o

def heap(rng, roots, levels, kids, shrink=(.34, .62), up=.35, least=1.6, spread=1.):
    """Balls on balls. up: how much more grows on top than on the sides."""
    all_ = [np.array(roots, float)]; now = all_[0]
    for l in range(levels):
        n = kids[min(l, len(kids) - 1)]; P = np.repeat(now, n, 0); d = rng.normal(size=(len(P), 3)); d[:, 2] = d[:, 2] + up * 1.6; d /= np.linalg.norm(d, axis=1, keepdims=True); d[:, 2] = np.where(d[:, 2] < -.35, -d[:, 2], d[:, 2])
        r = P[:, 3] * rng.uniform(*shrink, len(P)) * (1 if l else 1.12); q = P[:, :3] + d * (P[:, 3] * rng.uniform(.72, 1.0, len(P)) * spread)[:, None]; now = np.column_stack([q, r]); now = now[now[:, 3] > least]
        # what is buried in a bigger one need not grow on
        big = np.vstack(all_); now = now[~buried(now, big[np.argsort(-big[:, 3])][:3000].copy())]; all_.append(now)
        if not len(now): break
    return np.vstack(all_)

def cumulus(name, seed, size, voxel, towers, soft=1.5, wear=.6, levels=4, kids=(16, 14, 11, 8), lean=.12, L=None, amp=.36, base_at=.05):
    """One cloud that stands alone. size: metres wide, deep and high; towers: (x, y, how wide, how high), as parts of that."""
    t = time.time(); rng = np.random.default_rng(seed); n = [int(s / voxel) for s in size]; g = np.full(n, 99., np.float32); roots = []; z0 = n[2] * base_at
    for x, y, w, h in towers:                              # a tower is a pile of balls, narrower above, leaning with the wind
        R0 = w * n[0] / 2; top = h * n[2] * .84; u = 0.; m = max(3, round(top / (R0 * .62)))
        for k in range(m): u = k / (m - 1); R = R0 * (1 - .36 * u ** 1.6) * rng.uniform(.86, 1.1); z = z0 + R0 * .3 + (top - z0 - R0 * .3 - R0 * .45) * u; roots.append((x * n[0] + lean * z + rng.normal(0, R0 * .18), y * n[1] + rng.normal(0, R0 * .18), z, R))
    S = heap(rng, roots, levels, kids); S = S[S[:, 2] > z0 - S[:, 3]]; S = S[np.argsort(-S[:, 3])].copy(); splat(g, S, False); out = np.zeros(n, np.float32); m = min(n[0], n[1]); L = np.array(L or [m * .085, m * .040, m * .019, 9., 4.6]); L = L[L > 3.]
    carve(g, out, L, L * amp, .85, False, seed, soft, wear, z0, 9.); save(name, out, voxel, z0, t, len(S))

def deck(name, seed, width, high, voxel, count, soft=1.3, amp=.36, big=(.012, .040), flat=.45):
    """A sea of clouds that can be laid out like tiles: it goes on at the far edge where it began."""
    t = time.time(); rng = np.random.default_rng(seed); n = (int(width / voxel),) * 2 + (int(high / voxel),); g = np.full(n, 99., np.float32); roots = []
    for i in range(count):
        x, y = rng.uniform(0, n[0], 2); a = value(x / n[0] * 4, y / n[0] * 4, .5, seed, 4) * .65 + value(x / n[0] * 9, y / n[0] * 9, 2.5, seed + 1, 9) * .35      # higher here, lower there
        r = n[0] * rng.uniform(*big) * (.45 + 1.0 * a); z = n[2] * .10 + n[2] * .75 * np.clip((a - .30) * 1.9, 0, 1) ** 1.3 * rng.uniform(.45, 1.) - r * flat; roots.append((x, y, max(z, 2.), r))
    S = heap(rng, roots, 3, (14, 12, 9), up=.6); S = S[(S[:, 2] + S[:, 3] > 0)]; S[:, 0] %= n[0]; S[:, 1] %= n[1]; S = S[np.argsort(-S[:, 3])].copy(); splat(g, S, True)
    fl = np.arange(n[2], dtype=np.float32)[None, None] - n[2] * .10; np.minimum(g, fl, out=g)                 # nowhere does it tear open all the way down
    out = np.zeros(n, np.float32); L = np.array([n[0] * .034, n[0] * .017, n[0] * .0085, 6.]); L = L[L > 3.]; carve(g, out, L, L * amp, .85, True, seed, soft, .5, 0., 1.); save(name, out, voxel, 0., t, len(S))

def save(name, a, voxel, base, t, balls):
    np.save("%s/%s.npy" % (OUT, name), np.where(a < .004, 0, a).astype(np.float16)); json.dump(dict(voxel=voxel, base=base * voxel, size=[q * voxel for q in a.shape]), open("%s/%s.json" % (OUT, name), "w")); print("grown %s %s, %d balls, %.0f%% full, %.0fs" % (name, a.shape, balls, 100 * (a > .004).mean(), time.time() - t), flush=True)

CLOUDS = {
    # towers for the horizon, a kilometre and more across
    "tower_a": lambda: cumulus("tower_a", 5, (2300, 1700, 1500), 3.8, [(.42, .50, .34, .80), (.60, .46, .36, .99), (.26, .55, .24, .55), (.76, .56, .26, .70), (.89, .48, .16, .36), (.50, .26, .24, .50), (.11, .48, .16, .32), (.70, .28, .18, .40), (.34, .28, .18, .36)], lean=.10),
    "tower_b": lambda: cumulus("tower_b", 23, (3600, 1500, 1150), 4.6, [(.08, .5, .09, .26), (.17, .50, .13, .46), (.28, .55, .16, .74), (.38, .46, .18, .99), (.49, .52, .15, .70), (.58, .46, .17, .88), (.70, .55, .16, .62), (.80, .48, .12, .44), (.90, .52, .09, .28), (.44, .26, .12, .42), (.64, .24, .11, .36), (.24, .28, .10, .32)], lean=.14),
    # what floats near by, finer
    "heap_a": lambda: cumulus("heap_a", 41, (1000, 860, 520), 2.0, [(.28, .50, .26, .62), (.50, .52, .30, .97), (.70, .46, .24, .70), (.86, .52, .14, .40), (.13, .52, .14, .34), (.48, .26, .20, .48), (.62, .76, .18, .44)], lean=.05),
    "heap_b": lambda: cumulus("heap_b", 67, (1240, 800, 420), 2.1, [(.16, .50, .17, .56), (.32, .46, .20, .92), (.50, .55, .22, .70), (.67, .48, .20, .98), (.83, .52, .15, .60), (.93, .50, .09, .32), (.40, .24, .15, .46), (.60, .78, .15, .40)], lean=.05),
    # small and soft, what lies against the terrace and the gate
    "puff_a": lambda: cumulus("puff_a", 91, (64, 50, 22), .17, [(.22, .5, .24, .50), (.42, .52, .30, .86), (.62, .46, .26, .98), (.80, .54, .20, .55), (.50, .24, .22, .46)], soft=7., wear=1.3, levels=3, kids=(12, 9, 7), amp=.44, base_at=.12),
    "puff_b": lambda: cumulus("puff_b", 97, (80, 44, 17), .19, [(.14, .5, .16, .50), (.30, .46, .22, .90), (.48, .55, .22, .66), (.64, .47, .22, .98), (.82, .52, .17, .60), (.40, .24, .16, .40)], soft=7., wear=1.3, levels=3, kids=(12, 9, 7), amp=.44, base_at=.12),
    # and the sea they all rise from
    "sea": lambda: deck("sea", 3, 6000, 660, 6., 1150, big=(.014, .050), flat=.50),
}
if __name__ == "__main__":
    OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
    for k in sys.argv[2:] or CLOUDS: CLOUDS[k]()
