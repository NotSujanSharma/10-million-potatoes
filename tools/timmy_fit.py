"""Last touches on the solved clothes: the film must end as it began, and the shirt stays under the bib. python3 tools/timmy_fit.py /tmp/timmy"""
import sys, os, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import timmy_act as act
D = sys.argv[1]; out = {}; T = {n: np.load(D + "/skin_%s.npz" % n)["tri"] for n in ("tee", "dungarees")}
for n in T:
    o = np.load(D + "/cloth_%s.npy" % n)[act.LEAD:].astype(float); W, L = act.WORK, act.LOOK; first = o[0].copy(); a, b = o[W] - first, o[W + L] - first
    for f in range(W): o[f] -= act.ease((f - W + 48) / 48.) * a
    for f in range(L + 1): o[W + f] -= (1 - act.ease(f / 30.)) * a + act.ease((f - L + 30) / 30.) * b
    out[n] = o
def normals(v, t):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); m = np.stack([sum(np.bincount(t[:, j], f[:, k], len(v)) for j in range(3)) for k in range(3)], 1); return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
for f in range(len(out["tee"])):
    x, d = out["tee"][f], out["dungarees"][f]; N = normals(d, T["dungarees"]); i = cKDTree(d).query(x)[1]; r = x - d[i]; s = (r * N[i]).sum(1); side = np.linalg.norm(r - N[i] * s[:, None], axis=1); w = np.clip(1 - (side - .014) / .008, 0, 1) * (np.abs(s) < .045); x -= N[i] * (np.maximum(s + .0045, 0) * w)[:, None]
np.savez(D + "/clothes.npz", **{k: v.astype(np.float32) for k, v in out.items()}); print("ends meet to", {k: float(np.abs(v[act.WORK - 1] - v[0]).max().round(4)) for k, v in out.items()})
