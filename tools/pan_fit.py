"""Makes loops out of the physics of the fries: python3 tools/pan_fit.py /tmp/pan
A heap that has been tossed never comes down the way it lay. So every fry is given the nearest place in the heap as it was before, rolls over into it while
the oil boils, and turns into the fry that lay there (`into`, `morph`; tools/pan_set.py does the shapes). Writes fries.npz: for both clips where each fry is, in the yard's space."""
import sys, os, numpy as np
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import pan_act as act
D = sys.argv[1]; z = np.load(D + "/fries_raw.npz"); rest, size = z["rest"], z["size"]; N = len(rest); rng = np.random.default_rng(3)
def mul(a, b): w, x, y, z_ = np.moveaxis(a, -1, 0); W, X, Y, Z = np.moveaxis(b, -1, 0); return np.stack([w * W - x * X - y * Y - z_ * Z, w * X + x * W + y * Z - z_ * Y, w * Y - x * Z + y * W + z_ * X, w * Z + x * Y - y * X + z_ * W], -1)
def slerp(a, b, t):
    d = (a * b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); d = np.clip(np.abs(d), 0, 1); o = np.arccos(d); s = np.sin(o); t = np.asarray(t)[..., None]; near = s < 1e-4; s = np.where(near, 1, s); q = np.where(near, a + (b - a) * t, np.sin((1 - t) * o) / s * a + np.sin(t * o) / s * b); return q / np.linalg.norm(q, axis=-1, keepdims=True)
h = np.sqrt(.5); SYM = np.array([(1, 0, 0, 0), (h, h, 0, 0), (0, 1, 0, 0), (h, -h, 0, 0)]); SYM = np.concatenate([SYM, mul(np.broadcast_to([0, 0, 1., 0], (4, 4)), SYM)])      # a square stick looks the same eight ways round
def matrices(p, q): w, x, y, z_ = np.moveaxis(q, -1, 0); m = np.zeros(q.shape[:-1] + (4, 4)); m[..., 0, 0], m[..., 0, 1], m[..., 0, 2] = 1 - 2 * (y * y + z_ * z_), 2 * (x * y - z_ * w), 2 * (x * z_ + y * w); m[..., 1, 0], m[..., 1, 1], m[..., 1, 2] = 2 * (x * y + z_ * w), 1 - 2 * (x * x + z_ * z_), 2 * (y * z_ - x * w); m[..., 2, 0], m[..., 2, 1], m[..., 2, 2] = 2 * (x * z_ - y * w), 2 * (y * z_ + x * w), 1 - 2 * (x * x + y * y); m[..., :3, 3] = p; m[..., 3, 3] = 1; return m
def clip(raw, n, first, back, name):       # raw physics from frame `first` on; from `back` to `back[1]` they find their places
    end = raw[-1]; dp = np.linalg.norm(end[:, None, :3] - rest[None, :, :3], axis=2); tq = mul(rest[None, :, None, 3:], SYM[None, None]); dot = np.abs((end[:, None, None, 3:] * tq).sum(-1)); s = dot.argmax(2); ang = 2 * np.arccos(np.clip(dot.max(2), 0, 1)); i, into = linear_sum_assignment(dp + .055 * ang); sym = s[i, into]
    goal = np.c_[rest[into, :3], tq[0, into, sym]]; print(name, "moves %.3f on average, at most %.2f; turns %.2f; %d keep their place" % (dp[i, into].mean(), dp[i, into].max(), ang[i, into].mean(), (into == i).sum()))
    P, Q, M = np.zeros((n, N, 3)), np.zeros((n, N, 4)), np.zeros((n, N)); start = back[0] + rng.uniform(0, .45, N) * (back[1] - back[0]); far = dp[i, into]
    for k in range(n):
        j = k - first; free = j < 0; r = rest if free else raw[min(j, len(raw) - 1)]; t = np.zeros(N) if free else act.ease(k, start, start + .55 * (back[1] - back[0])); P[k] = r[:, :3] + (goal[:, :3] - r[:, :3]) * t[:, None]; P[k, :, 2] += .10 * np.minimum(far, .12) * np.sin(t * np.pi); Q[k] = slerp(r[:, 3:], goal[:, 3:], t); M[k] = t
        calm = 1. if free else np.clip(1 - j / 3., 0, 1) + t * (j >= 3); w = act.when(name, k); P[k] += act.boil(np.where((t > .5)[:, None], goal[:, :3], rest[:, :3]) if not free else rest[:, :3], w) * np.broadcast_to(calm, N)[:, None]; P[k, :, 2] += 0
    return matrices(P, Q), into, sym, M
look = clip(z["toss"], act.LOOK, 0, (44, 80), "look"); work = clip(z["wag"], act.WORK, act.SHAKE, (act.SHAKE + 22, act.SHAKE + 70), "work")
np.savez_compressed(D + "/fries.npz", size=size, sym=SYM, **{n + "_" + a: v.astype(np.float32) if v.dtype.kind == "f" else v for n, c in (("look", look), ("work", work)) for a, v in zip(("at", "into", "sym", "morph"), c)})
# does the round close, and does the toss end where the round begins?
def corners(c, k, f): m, into, sym, M = c; return m[k] if not f else m[k][np.argsort(into)]
for n, c in (("round", work), ("toss", look)): a, b = c[0][-1][np.argsort(c[1])], work[0][0]; ax = np.abs((a[:, :3, 0] * b[:, :3, 0]).sum(1)); print(n, "ends %.1f mm and %.1f degrees from where the round begins (at most)" % (1000 * np.linalg.norm(a[:, :3, 3] - b[:, :3, 3], axis=1).max(), np.degrees(np.arccos(np.clip(ax, 0, 1))).max()))
