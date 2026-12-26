"""Last touches on the Tray Kid's solved clothes: every clip begins and ends with them hanging the same way, so that the game can cut from any to any, and they lie over one another in the right order.
python3 tools/kid_fit.py /tmp/kid"""
import sys, os, multiprocessing, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import kid_act as act
from timmy_act import unit
D = sys.argv[1]; WEAR = ("shorts", "tee", "bib", "panel"); T = {n: np.load(D + "/skin_%s.npz" % n)["tri"] for n in WEAR}; out = {}; SOFT = 12
def normals(v, t):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); m = np.stack([sum(np.bincount(t[:, j], f[:, k], len(v)) for j in range(3)) for k in range(3)], 1); return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
for n in WEAR:
    o = np.load(D + "/cloth_%s.npy" % n)[act.LEAD:act.LEAD + act.ALL].astype(float); far = 0.; pose = {"home": o[act.START["idle"]].copy(), "post": o[act.START["wait"]].copy()}
    for c, L in act.CLIPS:
        s = act.START[c]; a = o[s] - pose["post" if c in ("wait", "give", "take", "back") else "home"]; b = o[s + L - 1] - pose["post" if c in ("go", "wait", "give", "take") else "home"]; far = max(far, np.abs(a).max(), np.abs(b).max()); f = np.arange(L)[:, None, None]
        o[s:s + L] -= (1 - act.ease(f / SOFT)) * a + act.ease((f - (L - 1) + SOFT) / SOFT) * b
    out[n] = o; print(n, o.shape, "ends were apart by at most %.3f" % far)
def dense(v, t): a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; return np.concatenate([v, (a + b) / 2, (b + c) / 2, (c + a) / 2, (a + b + c) / 3])
def over(x, d, t, gap):      # what lies on top stays on top: thread by thread, and between the threads
    N = normals(d, t); M = dense(N, t); P = dense(d, t); i = cKDTree(P).query(x)[1]; r = x - P[i]; n = M[i] / np.linalg.norm(M[i], axis=1, keepdims=True); s = (r * n).sum(1); side = np.linalg.norm(r - n * s[:, None], axis=1); w = np.clip(1 - (side - .012) / .010, 0, 1) * (np.abs(s) < .050); x += n * (np.maximum(gap - s, 0) * w)[:, None]
for f in range(act.ALL):
    for top, under, gap in (("tee", "shorts", .0050), ("bib", "tee", .0065), ("panel", "shorts", .0085), ("panel", "tee", .0085), ("panel", "bib", .0055)): over(out[top][f], out[under][f], T[under], gap)
def tuck(x, d, t, gap):      # and what lies underneath does not come through between the threads of it; says how many points did
    N = normals(d, t); M = dense(N, t); P = dense(d, t); i = cKDTree(P).query(x)[1]; r = x - P[i]; n = M[i] / np.linalg.norm(M[i], axis=1, keepdims=True); s = (r * n).sum(1); side = np.linalg.norm(r - n * s[:, None], axis=1); on = (side < .010) & (np.abs(s) < .045); x -= n * (np.maximum(s + gap, 0) * on)[:, None]; return int(((s > -.0012) & on).sum())
through = np.array([sum(tuck(out[u][f], out[t][f], T[t], .0045) for u, t in (("shorts", "panel"), ("tee", "panel"), ("tee", "bib"))) for f in range(act.ALL)]); np.save(D + "/through.npy", through); print("came through in %d pictures" % (through > 0).sum())
BIG = 1.85; AT = np.array([4.2, .12, 0]); EYE = np.array([1.65, -9.75, 5.35]); LOOK = unit(np.array([1.65, 0, 1.72]) - EYE); CAM = np.stack([[1., 0, 0], np.cross([1., 0, 0], LOOK), LOOK])      # where he is filmed from, as in timmy_light.py and kid_render.py
def broad(v, t, r=.030):      # which way the cloth looks on the whole, whatever its small folds do
    q = (v * v).sum(1); return np.exp(-(q[:, None] + q - 2 * v @ v.T) / (2 * r * r)) @ normals(v, t)
def sheet(v, t, n):      # a cloth as the camera sees it: each face as three planes over the picture (two of its corners' shares, and how far away), and which way it looks
    p = v[:, :2] / v[:, 2:]; a, b, c = (p[t[:, j]] for j in range(3)); e, f = b - a, c - a; A = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]; A = np.where(np.abs(A) < 1e-12, 1e-12, A); g1 = np.stack([f[:, 1], -f[:, 0]], 1) / A[:, None]; g2 = np.stack([-e[:, 1], e[:, 0]], 1) / A[:, None]
    P = np.stack([np.c_[g, -(g * a).sum(1)] for g in (g1, g2)], 1); z = v[t, 2]; far = z[:, 1:2] * P[:, 0] + z[:, 2:] * P[:, 1]; far += z[:, :1] * (np.array([0, 0, 1.]) - P[:, 0] - P[:, 1]); m = n[t].mean(1); return cKDTree((a + b + c) / 3), P[:, 0], P[:, 1], far, m / np.linalg.norm(m, axis=1, keepdims=True).clip(1e-12)
def hits(o, sh, k):      # the nearest place where the line of sight to each point goes through a cloth, a little over its edges too: how far away, and how squarely it looks back
    tree, P1, P2, F, m = sh; i = tree.query(o, k=k)[1]; x, y = o[:, :1], o[:, 1:]; at = lambda P: P[i, 0] * x + P[i, 1] * y + P[i, 2]; w1, w2 = at(P1), at(P2)
    z = np.where((w1 > -.12) & (w2 > -.12) & (w1 + w2 < 1.12), at(F), np.inf); r = np.arange(len(o)); b = z.argmin(1); q = m[i[r, b]]; return z[r, b], -(q[:, 0] * o[:, 0] + q[:, 1] * o[:, 1] + q[:, 2])
def front(o, sheets, k=16): (z, f), (y, g) = (hits(o, h, k) for h in sheets); return np.where(z < y, z, y), np.where(z < y, f, g)
INSIDE = np.array([(i, j, 4 - i - j) for i in range(5) for j in range(5 - i)]) / 4
def behind(xs, tops, gap=.006, reach=.024, go=4, cap=.040):      # seen from the camera, shirt and trousers stay behind the apron wherever it shows its front, also where a crease of it dips in between their points: they give way along the line of sight, so no outline changes
    eye = CAM @ (EYE - AT) / BIG; tree = cKDTree(np.concatenate([d for d, t in tops])); tops = [sheet(d @ CAM.T - eye, t, broad(d, t) @ CAM.T) for d, t in tops]; most = left = 0.
    for x, t in xs:
        t = t[np.isfinite(tree.query(x[t].mean(1), distance_upper_bound=.034)[0])]; q = x @ CAM.T - eye; q0 = q[:, 2].copy(); moved = np.ones(len(q), bool)
        for n in range(go + 1):
            t = t[moved[t].any(1)]
            if not len(t): break
            p = np.einsum("sj,fjk->sfk", INSIDE, q[t]).reshape(-1, 3); z, face = front(p[:, :2] / p[:, 2:], tops)
            on = np.isfinite(z) & (face > .10) & (p[:, 2] > z - reach); short = np.where(on, np.where(np.isfinite(z), z, 0) + gap - p[:, 2], 0.).reshape(len(INSIDE), -1).max(0)
            if n == go: left = max(left, float(short.max() - gap)); break
            if short.max() <= 1e-5: left = max(left, -gap); break
            by = np.zeros(len(q)); np.maximum.at(by, t.ravel(), np.repeat(short.clip(0), 3)); by = np.minimum(by, q0 + cap - q[:, 2]).clip(0); moved = by > 1e-5; q *= ((q[:, 2] + by) / q[:, 2])[:, None]
        most = max(most, float((q[:, 2] - q0).max())); x[:] = (q + eye) @ CAM
    return most, left
def one(f):
    a, b = (out[n][f].copy() for n in ("tee", "shorts")); g = behind(((a, T["tee"]), (b, T["shorts"])), ((out["bib"][f], T["bib"]), (out["panel"][f], T["panel"]))); return a, b, g
with multiprocessing.Pool(int(os.environ.get("JOBS", "4"))) as pool:
    gave = []
    for f, (a, b, g) in enumerate(pool.imap(one, range(act.ALL), 8)): out["tee"][f], out["shorts"][f] = a, b; gave.append(g)
gave = np.array(gave); print("gave way by at most %.3f, usually %.3f; still in front of the apron in %d pictures" % (gave[:, 0].max(), np.median(gave[:, 0]), (gave[:, 1] > 0).sum()), np.nonzero(gave[:, 1] > 0)[0][:20])
np.savez(D + "/clothes.npz", **{k: v.astype(np.float32) for k, v in out.items()})
