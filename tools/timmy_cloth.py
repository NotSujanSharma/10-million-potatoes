"""The cloth of Timmy's clothes, of Grandma's and of the Tray Kid's. Blender's own cloth takes seconds a picture against a moving body, so this is a small solver made for the job
(projective dynamics: springs are solved all at once, and wherever cloth lies on skin the skin is part of the same equations). Reads what `timmy.py stage=dress` wrote.
python3 tools/timmy_cloth.py /tmp/timmy tee|dungarees [last], or /tmp/grandma skirt|cardigan, or /tmp/kid tee|shorts|bib|panel"""
import sys, time, numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
D, name = sys.argv[1], sys.argv[2]; z = np.load(D + "/skin_%s.npz" % name); w = np.load(D + "/skin_suit.npz")
goal, tri, edge, rest, pin = z["skin"], z["tri"], z["edge"], z["rest"].astype(float), z["pin"].astype(float); suit, stri, srest = w["skin"], w["tri"], w["rest"].astype(float); last = min(int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 6, len(goal) - 1)
P = {"tee": dict(rho=.17, stretch=30., shear=9., bend=.016, ample=1.10, gap=.0045, hug=.004, slack=.03, worn=.9, seat=False), "dungarees": dict(rho=.38, stretch=60., shear=18., bend=.10, ample=1.07, gap=.0100, hug=.010, slack=.02, worn=.85, seat=True),
    "skirt": dict(rho=.20, stretch=40., shear=10., bend=.030, ample=1.03, gap=.0080, hug=.0015, slack=.03, worn=.45, seat=True), "cardigan": dict(rho=.36, stretch=36., shear=9., bend=.070, ample=1.04, gap=.0170, hug=.010, slack=.03, worn=.75, seat=True),
    "shorts": dict(rho=.30, stretch=50., shear=14., bend=.060, ample=1.05, gap=.0075, hug=.006, slack=.02, worn=.80, seat=False), "bib": dict(rho=.24, stretch=60., shear=20., bend=.050, ample=1.01, gap=.0150, hug=.004, slack=.02, worn=.40, seat=False), "panel": dict(rho=.24, stretch=60., shear=16., bend=.035, ample=1.01, gap=.0170, hug=.0004, slack=.02, worn=.10, seat=False)}[name]; HERS = name in ("skirt", "cardigan")
GAP = P["gap"] + (.0055 * np.clip((np.abs(rest[:, 0]) - .165) / .03, 0, 1) if name == "tee" else 0.)      # sleeves stand off a little
SUB, ITER, G, SEAT, RUB = 2, 9, 9.81, .405 if HERS else .300, .5; h = 1 / 24 / SUB; n = len(rest)
def normals(v, t):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); m = np.zeros_like(v)
    for k in range(3): m[:, k] = sum(np.bincount(t[:, j], f[:, k], len(v)) for j in range(3))
    return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
area = np.linalg.norm(np.cross(rest[tri[:, 1]] - rest[tri[:, 0]], rest[tri[:, 2]] - rest[tri[:, 0]]), axis=1) / 2; mass = P["rho"] * np.maximum(sum(np.bincount(tri[:, j], area / 3, n) for j in range(3)), 1e-6)
# springs along the weave, and across it (the third side of every triangle, which the mesh does not have as an edge)
te = np.unique(np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1), axis=0); have = set(map(tuple, np.sort(edge, axis=1))); real = np.array([tuple(e) in have for e in te]); E = te; ke = np.where(real, P["stretch"], P["shear"]); L0 = np.linalg.norm(rest[E[:, 0]] - rest[E[:, 1]], axis=1)
# clothes that have been sat in for months have knees and a seat: let every thread be as long as sitting needs it, or they would ride up his legs
BEGIN = 40; sat = np.linalg.norm(goal[BEGIN][E[:, 0]] - goal[BEGIN][E[:, 1]], axis=1); L0 = L0 * np.clip(1 + (sat / L0 - 1) * P["worn"], 1, 1.7) * P["ample"]
m = len(E); A = sp.csr_matrix((np.r_[np.ones(m), -np.ones(m)], (np.r_[np.arange(m), np.arange(m)], np.r_[E[:, 0], E[:, 1]])), (m, n)); adj = abs(A.T) @ abs(A); adj.setdiag(0); adj.eliminate_zeros(); adj.data[:] = 1; deg = np.asarray(adj.sum(1)).ravel(); rim = np.zeros(n, bool); cnt = {}
for a, b in np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1): cnt[(a, b)] = cnt.get((a, b), 0) + 1
rim[[i for e, c in cnt.items() if c == 1 for i in e]] = True; Lap = sp.diags(np.where(rim, 0., 1.)) @ (sp.eye(n) - sp.diags(1 / np.maximum(deg, 1)) @ adj); kp = 400. * pin + P["hug"]
K = (sp.diags(mass / h ** 2 + kp) + A.T @ sp.diags(ke) @ A + P["bend"] * Lap.T @ Lap).tocsc(); K.sort_indices(); DIAG = np.array([K.indptr[j] + np.searchsorted(K.indices[K.indptr[j]:K.indptr[j + 1]], j) for j in range(n)]); HARD = 40.
"""Nearest skin, but never the wrong side of a fold: where a thread lay when he was fitted counts too."""
SAME = .35
def frame(a, i, u): return a[i] * (1 - u) + a[i + 1] * u if u < 1 else a[i + 1]
x = goal[BEGIN].astype(float); v = np.zeros_like(x); out = [x.astype(np.float32)] * (BEGIN + 1); b0 = suit[BEGIN].astype(float); t0 = time.time(); deep = 0.
for i in range(BEGIN, last):
    for s in range(SUB):
        u = (s + 1) / SUB; g = frame(goal, i, u).astype(float); b = frame(suit, i, u).astype(float); nb = normals(b, stri); vb = b - b0; tree = cKDTree(np.c_[b, srest * SAME]); near = tree.query(np.c_[x, rest * SAME], k=3, workers=3)[1]
        y = x + h * v; y[:, 2] -= G * h * h; q = y.copy(); nn = nb[near].mean(1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); pp = b[near].mean(1); drag = vb[near].mean(1)
        near_skin = (pin < .5) & (np.minimum(((x + drag - pp) * nn).sum(1), ((y - pp) * nn).sum(1)) < GAP + .003)
        if P["seat"]: bench = ((np.abs(x[:, 0]) < .25) & (x[:, 1] > -.215) & (x[:, 1] < .24) if HERS else (rest[:, 2] > .5) & (np.hypot(x[:, 0], x[:, 1] - .02) < .165)) & (x[:, 2] < SEAT + .012) & (x[:, 2] > SEAT - .06); near_skin |= bench
        kc = HARD * near_skin; M = K.copy(); M.data[DIAG] += kc; lu = splu(M, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0., options=dict(SymmetricMode=True)); stay = x + drag
        for it in range(ITER):
            d = A @ q; L = np.linalg.norm(d, axis=1); d *= (np.clip(L, L0 * (1 - P["slack"]), L0) / np.maximum(L, 1e-9))[:, None]
            c = q + nn * np.maximum(GAP - ((q - pp) * nn).sum(1), 0)[:, None]; slip = c - stay; slip -= nn * (slip * nn).sum(1, keepdims=True); c -= slip * RUB          # where the skin wants it
            if P["seat"]: c[bench, 2] = np.maximum(c[bench, 2], SEAT + .004)
            q = lu.solve(mass[:, None] / h ** 2 * y + kp[:, None] * g + A.T @ (ke[:, None] * d) + kc[:, None] * c)
        q += nn * (np.where(pin > .5, 0, np.maximum(GAP * .7 - ((q - pp) * nn).sum(1), 0)))[:, None]
        nv = (q - x) / h; air = drag / h; v = air + (nv - air) * .955; x = q; b0 = b; deep = max(deep, float(np.percentile(np.maximum(GAP - ((x - pp) * nn).sum(1), 0), 99)))
    out.append(x.astype(np.float32))
    if i % 100 == 99: print(name, i + 1, "%.0f s" % (time.time() - t0), flush=True)
o = np.array(out); d = A @ x; L = np.linalg.norm(d, axis=1) / L0; np.save(D + "/cloth_%s.npy" % name, o); print("cloth %s: %s in %.0f s, threads %.2f to %.2f of their length, sunk in at most %.4f, off the body by %.3f" % (name, o.shape, time.time() - t0, np.percentile(L, 1), np.percentile(L, 99), deep, np.linalg.norm(x - goal[last], axis=1).max()))
