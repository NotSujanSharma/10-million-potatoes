"""Last touches on Grandma's solved clothes: the film must end as it began, the dress stays under the cardigan, the cardigan off the seat's edge.
python3 tools/grandma_fit.py /tmp/grandma"""
import sys, os, numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import grandma_act as act
D = sys.argv[1]; out = {}; Z = {n: np.load(D + "/skin_%s.npz" % n) for n in ("skirt", "bodice", "cardigan")}; T = {n: z["tri"] for n, z in Z.items()}; W, L = act.WORK, act.LOOK
for n in T:
    o, g = (np.load(D + "/cloth_%s.npy" % n) if n != "bodice" else Z[n]["skin"])[act.LEAD:].astype(float), Z[n]["skin"][act.LEAD:].astype(float); o = g + gaussian_filter1d(o - g, 1.6, axis=0, mode="nearest")          # threads tremble, cloth does not
    first = o[0].copy(); a, b = o[W] - first, o[W + L] - first
    for f in range(W): o[f] -= act.ease((f - W + 60) / 60.) * a
    for f in range(L + 1): o[W + f] -= (1 - act.ease(f / 40.)) * a + act.ease((f - L + 40) / 40.) * b
    out[n] = o
def normals(v, t):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); m = np.stack([sum(np.bincount(t[:, j], f[:, k], len(v)) for j in range(3)) for k in range(3)], 1); return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
def edges(t, n):
    import scipy.sparse as sp
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); a = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); a = ((a + a.T) > 0).astype(float); return sp.diags(1 / np.asarray(a.sum(1)).ravel()) @ a
AV = edges(T["cardigan"], out["cardigan"].shape[1]); worst = 0.
C = out["cardigan"]
for turn in range(3):        # where the dress is further out than the wool, the wool gives way, and its neighbours with it; slowly, or it would twitch
    P = np.zeros_like(C)
    for f in range(len(C)):
        c = C[f]; push = np.zeros_like(c)
        for n, gap in (("bodice", .0085), ("skirt", .0095)):
            u = out[n][f]; N = normals(u, T[n]); i = cKDTree(u).query(c, k=3)[1]; nn = N[i].mean(1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); r = c - u[i].mean(1); s = (r * nn).sum(1); side = np.linalg.norm(r - nn * s[:, None], axis=1); need = np.where((side < .016) & (s > -.07), np.maximum(gap - s, 0), 0); push = np.where((need > np.linalg.norm(push, axis=1))[:, None], nn * need[:, None], push)
        worst = max(worst, float(np.linalg.norm(push, axis=1).max())); far = np.linalg.norm(push, axis=1, keepdims=True) > 1e-4; soft = AV @ (AV @ push); P[f] = np.where(far, push, soft)
    for a, b in ((0, W), (W, W + L + 1)): P[a:b] = gaussian_filter1d(P[a:b], 2.5, axis=0, mode="wrap")
    C += P
np.savez(D + "/clothes.npz", **{k: v.astype(np.float32) for k, v in out.items()}); step = {k: np.abs(np.diff(v, axis=0)).max((1, 2)) for k, v in out.items()}; print("largest step", {k: (round(float(s.max()), 4), int(s.argmax())) for k, s in step.items()}, "usual", {k: round(float(np.median(s)), 4) for k, s in step.items()}); print("ends meet to", {k: float(np.abs(v[W - 1] - v[0]).max().round(4)) for k, v in out.items()}, "wool pushed out by at most %.3f" % worst)
