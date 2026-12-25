"""Reads the raw pictures Blender writes, with nothing but numpy."""
import zlib, struct, numpy as np
def exr(path):
    """All channels of a scanline EXR (one part or several, ZIP or no compression), as {name: (h, w) array}."""
    d = open(path, "rb").read(); many = struct.unpack_from("<I", d, 4)[0] & 0x1000; p = 8; parts = []; out = {}; size = {1: 2, 2: 4, 0: 4}; tp = {1: "<f2", 2: "<f4", 0: "<u4"}
    while d[p]:
        H = {}
        while d[p]: e = d.index(b"\0", p); n = d[p:e].decode(); p = d.index(b"\0", e + 1) + 1; k, = struct.unpack_from("<i", d, p); H[n] = d[p + 4:p + 4 + k]; p += 4 + k
        p += 1; parts.append(H)
        if not many: break
    if many: p += 1
    tables = []
    for H in parts: x0, y0, x1, y1 = struct.unpack("<4i", H["dataWindow"]); step = {0: 1, 2: 1, 3: 16}[H["compression"][0]]; n = (y1 - y0 + step) // step; tables.append((H, x1 - x0 + 1, y1 - y0 + 1, y0, step, struct.unpack_from("<%dQ" % n, d, p))); p += 8 * n
    for H, w, h, y0, step, off in tables:
        ch, q, c = [], 0, H["channels"]
        while c[q]: e = c.index(b"\0", q); ch.append((c[q:e].decode(), struct.unpack_from("<i", c, e + 1)[0])); q = e + 17
        if "Noisy" in ch[0][0]: continue
        for a, _ in ch: out[a] = np.empty((h, w), np.float32)
        for o in off:
            o += 4 if many else 0; y, k = struct.unpack_from("<2i", d, o); y -= y0; rows = min(step, h - y); raw = d[o + 8:o + 8 + k]; want = rows * w * sum(size[t] for _, t in ch)
            if H["compression"][0] and k < want: b = np.frombuffer(zlib.decompress(raw), np.uint8); b = (np.cumsum(b.astype(np.int64)) - 128 * np.arange(len(b))).astype(np.uint8); m = (len(b) + 1) // 2; r = np.empty(len(b), np.uint8); r[0::2] = b[:m]; r[1::2] = b[m:]; raw = r.tobytes()
            q = 0
            for l in range(rows):
                for a, t in ch: out[a][y + l] = np.frombuffer(raw, tp[t], w, q); q += w * size[t]
    return out
def pick(c, *names):
    for n in names:
        for k in c:
            if n in k: return c[k]
    raise KeyError(names, list(c))
def rgb(c): return np.stack([pick(c, "Combined." + k) for k in "RGB"], 2)
def blur(a, r):
    k = np.exp(-np.linspace(-2, 2, 2 * r + 1) ** 2); k /= k.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="edge"), k, "valid"), ax, a)
    return a
