"""The signwriting on the Fry Cart: what is painted on its front and its ends, with a brush, by somebody who had a steady hand and a small budget.
python3 tools/cart_sign.py out_folder      (numpy and Pillow; tools/cart.sh does it)"""
import sys, os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts") + "/"; K = 2000      # dots for a metre
RED, DEEP, CREAM, GOLD, SHADE, LINE = (152, 22, 16), (92, 10, 9), (246, 229, 190), (240, 176, 44), (58, 8, 8), (238, 206, 140)
def font(n, s): return ImageFont.truetype(F + n, s)
def layer(size): return Image.new("L", size, 0)
def brush(img, mask, col, a=1.): img.paste(Image.new("RGB", img.size, col), (0, 0), mask.point(lambda v: int(v * a)))
def shift(m, dx, dy): q = Image.new("L", m.size, 0); q.paste(m, (dx, dy)); return q
def grow(m, r): return m.filter(ImageFilter.MaxFilter(2 * r + 1))
def curl(d, x, y, s, fx, fy, w):      # a signwriter's scroll in a corner
    def spiral(cx, cy, r0, r1, a0, a1, n=60): return [(cx + (r0 + (r1 - r0) * t) * math.cos(a0 + (a1 - a0) * t), cy + (r0 + (r1 - r0) * t) * math.sin(a0 + (a1 - a0) * t)) for t in np.linspace(0, 1, n)]
    for pts in (spiral(34, 34, 34, 6, math.pi, math.pi * 3.4), spiral(96, 22, 22, 4, math.pi * .9, -math.pi * 1.6), spiral(22, 96, 22, 4, -math.pi * .4, math.pi * 2.1), [(0, 150), (3, 110), (0, 34)], [(150, 0), (110, 3), (34, 0)]):
        q = [(x + fx * a * s, y + fy * b * s) for a, b in pts]
        for i, (a, b) in enumerate(q): r = w * (1. - .55 * abs(2 * i / max(1, len(q) - 1) - 1)); d.ellipse((a - r, b - r, a + r, b + r), fill=255)
        d.line(q, fill=255, width=int(w * 1.1), joint="curve")
def word(img, text, f, at, spread=0, depth=26, arch=0.):     # block letters with a gold edge, a thick shade down to the right, and a light along the top
    W, H = img.size; m = layer((W, H)); d = ImageDraw.Draw(m); wide = [d.textlength(c, font=f) + spread for c in text]; x = at[0] - (sum(wide) - spread) / 2; n = sum(wide)
    for c, w in zip(text, wide): t = (x + w / 2 - at[0]) / (n / 2); d.text((x, at[1] + arch * t * t), c, font=f, fill=255, anchor="ls"); x += w
    sh = layer((W, H))
    for i in range(depth, 0, -2): sh.paste(255, (0, 0), shift(grow(m, 5), i, i))
    brush(img, sh, SHADE); brush(img, grow(m, 5), GOLD); brush(img, m, CREAM); a = np.asarray(m, np.float32) / 255; y = np.arange(H)[:, None]; low = np.clip((y - (at[1] - f.size * .36)) / (f.size * .30), 0, 1); brush(img, Image.fromarray((a * low * 90).astype(np.uint8)), GOLD)
    inner = np.asarray(shift(m, -5, -5), np.float32) / 255; brush(img, Image.fromarray((np.clip(a - inner, 0, 1) * 110).astype(np.uint8)), (166, 104, 30)); return m
def wear(img, seed, chips=-1.):      # strokes of the brush, sun, a few chips down to the primer
    r = np.random.default_rng(seed); W, H = img.size; a = np.asarray(img, np.float32) / 255
    def field(nx, ny): q = Image.fromarray((r.random((ny, nx)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC); return np.asarray(q, np.float32) / 255
    a *= (1 + .055 * (field(W // 160, H // 5) - .5) + .10 * (field(9, 5) - .5))[..., None]; n = .55 * field(W // 46, H // 46) + .45 * field(W // 14, H // 14); edge = np.minimum(np.minimum(np.arange(W), np.arange(W)[::-1])[None], np.minimum(np.arange(H), np.arange(H)[::-1])[:, None]) / K; c = np.clip((n + .20 * np.exp(-(edge / .016)) - .905 + .012 * chips) / .02, 0, 1)[..., None]; a = a * (1 - c) + np.array([.42, .36, .30]) * c; return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def lines(img, inset, w, col, r=60): m = layer(img.size); ImageDraw.Draw(m).rounded_rectangle((inset, inset, img.size[0] - inset, img.size[1] - inset), r, outline=255, width=w); brush(img, m, col)
def front():
    W, H = int(1.22 * K), int(.400 * K); img = Image.new("RGB", (W, H), RED); d = np.linspace(0, 1, H)[:, None]; v = Image.fromarray((np.repeat(np.clip(np.abs(d * 2 - 1) ** 3, 0, 1), W, 1) * 120).astype(np.uint8)); brush(img, v, DEEP); lines(img, 26, 9, LINE); lines(img, 46, 3, LINE, 44)
    split = int((.4585 - .150 + .61) * K); m = layer((W, H)); g = ImageDraw.Draw(m); g.line((split, 60, split, H - 60), fill=255, width=6)
    for x, fx in ((66, 1), (split - 22, -1)):
        for y, fy in ((66, 1), (H - 66, -1)): curl(g, x, y, .62, fx, fy, 6)
    brush(img, m, GOLD); cx = (46 + split) // 2; word(img, "FRIES", font("BowlbyOne-Regular.ttf", 468), (cx - 12, H // 2 + 160), 16, 30)
    s = layer((W, H)); g = ImageDraw.Draw(s); g.text((cx, H - 84), "hot  &  crispy,  mostly", font=font("texgyrechorus-mediumitalic.otf", 104), fill=255, anchor="ms"); g.text((cx, 124), "\u2022  FRESH  ALL  DAY  \u2022", font=font("FiraSansCondensed-SemiBold.otf", 64), fill=255, anchor="ms"); brush(img, shift(s, 5, 5), SHADE); brush(img, s, LINE); wear(img, 3).save(OUT + "/front.png")
def end():
    W, H = int(.540 * K), int(.400 * K); img = Image.new("RGB", (W, H), RED); lines(img, 26, 9, LINE); lines(img, 46, 3, LINE, 44); m = layer((W, H)); g = ImageDraw.Draw(m); [curl(g, x, y, .62, fx, fy, 6) for x, fx in ((66, 1), (W - 66, -1)) for y, fy in ((66, 1), (H - 66, -1))]; brush(img, m, GOLD)
    c = layer((W, H)); g = ImageDraw.Draw(c); x, y = W // 2, H // 2 + 20      # a carton of fries, in six strokes
    r = np.random.default_rng(5)
    for i in range(9): t = (i - 4) / 4; a = t * .30 + r.normal(0, .05); L = 250 - 60 * abs(t) + r.normal(0, 16); p = np.array([x + t * 105, y + 10]); u = np.array([math.sin(a), -math.cos(a)]); n = np.array([u[1], -u[0]]) * -17; g.polygon([tuple(p + n), tuple(p - n), tuple(p - n + u * L), tuple(p + n + u * L)], fill=255); s = layer((W, H)); brush(img, s, GOLD)
    brush(img, shift(c, 7, 7), SHADE); brush(img, c, GOLD); q = layer((W, H)); ImageDraw.Draw(q).polygon([(x - 150, y - 40), (x - 60, y + 10), (x + 60, y + 10), (x + 150, y - 40), (x + 112, y + 220), (x - 112, y + 220)], fill=255); brush(img, shift(q, 10, 10), SHADE); brush(img, q, CREAM); z = layer((W, H)); g = ImageDraw.Draw(z); [g.polygon([(x + k * 58 - 14, y - 60), (x + k * 58 + 14, y - 60), (x + k * 44 + 11, y + 240), (x + k * 44 - 11, y + 240)], fill=255) for k in (-2, -1, 0, 1, 2)]; brush(img, Image.fromarray(np.minimum(np.asarray(z), np.asarray(q))), RED); wear(img, 8).save(OUT + "/end.png")
def board():                        # the little menu on the warmer
    W, H = 760, 300; img = Image.new("RGB", (W, H), (250, 236, 204)); lines(img, 12, 8, RED, 26); s = layer((W, H)); g = ImageDraw.Draw(s); g.text((W // 2, 196), "FRESH & HOT", font=font("BowlbyOne-Regular.ttf", 96), fill=255, anchor="ms"); brush(img, s, RED); wear(img, 12, -2.).save(OUT + "/board.png")
front(); end(); board(); print("signs", OUT)
