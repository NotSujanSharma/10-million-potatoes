"""Makes what the game loads out of the photographs of the Tray Kid: for every clip a sheet of pictures (negatives like the yard, tools/film.py) and one of how far away every dot is,
and in numbers where the window was, his tray, his hand and the front of his apron. python3 tools/kid_grade.py /tmp/kid out_folder [clip,clip | numbers]
tools/kid_pack.gd puts the numbers and his shadow into one file."""
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage as nd
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import film, kid_act as act, kid_pose as kp; from exr import exr, pick
D, OUT = sys.argv[1:3]; ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else [c for c, _ in act.CLIPS] + ["numbers"]; os.makedirs(OUT, exist_ok=True); COLS = 12; DEEP = 2.6      # metres of the yard from black to white in the depth sheet
T = np.load(D + "/track.npz"); W, H = int(T["w"]), int(T["h"]); PX = float(T["px"]); EYE = np.array([1.65, -9.75, 5.35]); AT = np.array([4.2, .12, 0]); f = np.array([1.65, 0, 1.72]) - EYE; f /= np.linalg.norm(f)
def middle(k): d = act.at(k); return float((np.array([d["x"], d["y"], .72 + act.UP]) * act.BIG + AT - EYE) @ f)          # how far away he is himself
def bits(n, seed=1): return np.clip((n + (np.random.default_rng(seed).random(n.shape[:2] + (1,), np.float32) - .5) / 255) * 255 + .5, 0, 255).astype(np.uint8)
def develop(k):
    q = exr(D + "/layer/%03d.exr" % k); a = np.clip(pick(q, "Combined.A"), 0, 1); c = np.dstack([pick(q, "Combined." + x) for x in "RGB"]) / np.maximum(a, 1e-3)[..., None]; z = pick(q, "Depth"); good = a > .35; i = nd.distance_transform_edt(~good, return_distances=False, return_indices=True); c = np.where(good[..., None], c, c[i[0], i[1]])      # colour goes on past the edge
    ok = (a > .5) & (z < 100); i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); z = z[i[0], i[1]]; z = np.clip((z - middle(k)) / DEEP + .5, 0, 1); z = nd.median_filter(z, 3)[::2, ::2]
    return np.dstack([bits(film.negative(c.astype(np.float32))), (a * 255 + .5).astype(np.uint8)]), (z * 255 + .5).astype(np.uint8)
for c, n in act.CLIPS:
    if c not in ONLY: continue
    rows = -(-n // COLS); sheet = np.zeros((rows * H, COLS * W, 4), np.uint8); deep = np.full((rows * H // 2, COLS * W // 2), 128, np.uint8); s = act.START[c]
    with ThreadPoolExecutor(3) as t:
        for i, (p, z) in enumerate(t.map(develop, range(s, s + n))): y, x = divmod(i, COLS); sheet[y * H:(y + 1) * H, x * W:(x + 1) * W] = p; deep[y * H // 2:(y + 1) * H // 2, x * W // 2:(x + 1) * W // 2] = z
    Image.fromarray(sheet, "RGBA").save(OUT + "/%s.webp" % c, quality=91, method=4, exact=True); Image.fromarray(deep, "L").save(OUT + "/%s_z.png" % c, optimize=True); print(c, "%d pictures of %d x %d" % (n, W, H), [os.path.getsize(OUT + "/" + c + e) // 1024 for e in (".webp", "_z.png")], "KB", flush=True)
    for e, mode, q, mip in ((".webp", 2, "true", "true"), ("_z.png", 0, "false", "false")):       # how the game takes them in
        g = OUT + "/" + c + e + ".import"
        if not os.path.exists(g): open(g, "w").write('[remap]\n\nimporter="2d_array_texture"\ntype="CompressedTexture2DArray"\n\n[params]\n\ncompress/mode=%d\ncompress/high_quality=%s\ncompress/lossy_quality=0.7\ncompress/hdr_compression=1\ncompress/channel_pack=0\nmipmaps/generate=%s\nmipmaps/limit=-1\nslices/horizontal=%d\nslices/vertical=%d\n' % (mode, q, mip, COLS, rows))
if "numbers" in ONLY:
    def godot(m): m = np.asarray(m, float).copy(); m[:3, 3] = m[:3, 3] * act.BIG + AT; C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]]); r = C @ m[:3, :3] @ C.T; return np.r_[r[:, 0], r[:, 1], r[:, 2], C @ m[:3, 3]]       # three columns and a place, y up
    cl = np.load(D + "/clothes.npz")["bib"]; rest = np.load(D + "/skin_bib.npz")["rest"]; near = np.nonzero((np.abs(rest[:, 0]) < .085) & (rest[:, 1] < 0) & (rest[:, 2] > .90) & (rest[:, 2] < 1.015))[0]; R0 = rest[near]; c0 = R0.mean(0); out = {k: [] for k in ("tray", "hand", "bib", "deep")}
    for k in range(act.ALL):
        d = act.at(k); p = cl[k][near].astype(float); c = p.mean(0); U, _, V = np.linalg.svd((R0 - c0).T @ (p - c)); r = V.T @ np.diag([1, 1, np.sign(np.linalg.det(V.T @ U.T))]) @ U.T; m = np.eye(4); m[:3, :3] = r; m[:3, 3] = c + r @ (np.array([0, R0[:, 1].min() - .003, .958]) - c0)
        out["bib"].append(godot(m)); out["tray"].append(godot(kp.tray(d))); out["hand"].append(godot(kp.held(d))); out["deep"].append(middle(k))
    s = np.load(D + "/shadow.npz"); P = s["pos"].astype(np.float32) * act.BIG + AT; P = np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1); print("shadow", P.shape, len(s["tri"]))
    P.astype(np.float16).tofile(D + "/shadow.bin"); json.dump(dict(clips=[[c, act.START[c], n] for c, n in act.CLIPS], marks=act.MARKS, cols=COLS, wide=W / PX, high=H / PX, range=DEEP, x=(T["x0"] / PX).tolist(), y=(T["y1"] / PX).tolist(), tri=s["tri"].ravel().tolist(), points=int(P.shape[1]), all=act.ALL, **{k: np.array(v).ravel().round(5).tolist() for k, v in out.items()}), open(D + "/numbers.json", "w"))
