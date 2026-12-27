"""Draws ui/logo.png: sign-painted lettering from the font outlines, warped, with a block shade and a ribbon of peel. An O in the big word would become a potato.
Run: python3 tools/logo.py"""
import math, os
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from PIL import Image, ImageDraw, ImageChops, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SS = 3; W, H = 1500, 760
CHIP, CHIP_HI, VERM, VERM_LO, CREAM, DARK = "#ffc845", "#ffe08a", "#e2512f", "#8f2c15", "#f6f0dc", "#0e241f"
SKIN, SKIN_LO, FLESH, FLESH_LO = "#a8713a", "#7d4e24", "#f8e6a4", "#e2c878"
font = TTFont(os.path.join(ROOT, "fonts", "texgyrebonum-bold.otf")); gs = font.getGlyphSet(); cmap = font.getBestCmap()

def contours(ch):
    pen = DecomposingRecordingPen(gs); gs[cmap[ord(ch)]].draw(pen); out, cur = [], []
    def line(a, b, n=6): return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    for op, a in pen.value:
        if op == "moveTo": cur = [a[0]]
        elif op == "lineTo": cur += line(cur[-1], a[0])
        elif op == "curveTo":
            p0 = cur[-1]; p1, p2, p3 = a
            for i in range(1, 13):
                t = i / 12; u = 1 - t; cur.append(tuple(u**3 * p0[k] + 3 * u * u * t * p1[k] + 3 * u * t * t * p2[k] + t**3 * p3[k] for k in (0, 1)))
        elif op in ("closePath", "endPath"): cur += line(cur[-1], cur[0]); out.append(cur)
    return out
def adv(ch): return gs[cmap[ord(ch)]].width
def mask(polys):
    m = Image.new("1", (W * SS, H * SS), 0)
    for p in polys:
        q = Image.new("1", m.size, 0); ImageDraw.Draw(q).polygon([(x * SS, y * SS) for x, y in p], fill=1); m = ImageChops.logical_xor(m, q)
    return m.convert("L")
def grow(m, r): return m.filter(ImageFilter.GaussianBlur(r * SS * .6)).point(lambda v: 255 if v > 18 else 0).filter(ImageFilter.GaussianBlur(SS * .5))
def shift(m, x, y): return ImageChops.offset(m, int(x * SS), int(y * SS))
def extrude(m, n, dx, dy):
    out = m
    for i in range(1, n + 1): out = ImageChops.lighter(out, shift(m, dx * i, dy * i))
    return out
img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
def lay(m, col): img.paste(Image.new("RGBA", img.size, col), (0, 0), m)

# ---- PEEL: tall in the middle, tight at the ends
S = .36; SX = .40; cx, base = W / 2, 560; track = 3
word = "PEEL"; total = sum(adv(c) * SX + track for c in word) - track; FW = total; cap = 681 * S
def warp(x, y):
    k = math.cos(math.pi * x / FW * .92); y = y - cap / 2; y *= 1 + .42 * k; return cx + x, base - cap / 2 - y - 26 * k
letters, spuds, x = [], [], -total / 2
for i, c in enumerate(word):
    a = adv(c) * SX
    if c == "O": spuds.append((x + a / 2, a * .5))
    else: letters += [[warp(x + px * SX, py * S) for px, py in p] for p in contours(c)]
    x += a + track
big = mask(letters)
def spud(cx_, r, seed):
    pts = []
    for i in range(120):
        t = i / 120 * 2 * math.pi; k = 1 + .055 * math.sin(2 * t + seed) + .045 * math.sin(3 * t + seed * 2.3) + .015 * math.sin(7 * t + seed)
        pts.append(warp(cx_ + math.cos(t) * r * 1.03 * k, cap / 2 + math.sin(t) * cap * .545 * k))
    return pts
shapes = [spud(a, r, 1.3 + i * 2.1) for i, (a, r) in enumerate(spuds)]
sm = mask(shapes); every = ImageChops.lighter(big, sm)

# ---- ONE MORE on an arc above
T = "ONE MORE"; s2 = .165; tr = 15; wid = sum(adv(c) * s2 + tr for c in T) - tr; R = 1500.; small = []; x = -wid / 2; top = 178
for c in T:
    a = adv(c) * s2; mid = x + a / 2; th = mid / R
    if c != " ":
        for p in contours(c):
            q = []
            for px, py in p:
                lx, ly = px * s2 - a / 2, py * s2; q.append((cx + math.sin(th) * (R + ly) + math.cos(th) * lx, top + R - math.cos(th) * (R + ly) + math.sin(th) * lx))
            small.append(q)
    x += a + tr
sl = mask(small)
# rules either side of the small line
d = ImageDraw.Draw(sl)
for s in (-1, 1):
    for off, w in ((0, 5), (13, 2)):
        d.line([((cx + s * (wid / 2 + 34 + i * 6)) * SS, (top - 27 + off + R - math.sqrt(R * R - (wid / 2 + 34 + i * 6) ** 2)) * SS) for i in range(24)], fill=255, width=w * SS)

# ---- a ribbon of peel underneath
def ribbon():   # one long strip that keeps turning over: skin on one face, flesh on the other
    n = 420; P = []
    for i in range(n + 1):
        t = i / n; P.append((cx - 560 + 1120 * t + 30 * math.sin(t * math.pi * 9), 668 - 34 * math.sin(math.pi * t) + 17 * math.sin(t * math.pi * 9 + 1.2)))
    skin, flesh = [], []; m = 9
    for k in range(m):
        i0, i1 = n * k // m, n * (k + 1) // m; up, lo = [], []
        for i in range(i0, i1 + 1):
            u = (i - i0) / (i1 - i0); t = i / n; w = (5 + 21 * math.sin(math.pi * u)) * (.45 + .55 * math.sin(math.pi * t)); up.append((P[i][0] - 5 * math.sin(u * math.pi), P[i][1] - w)); lo.append((P[i][0] + 5 * math.sin(u * math.pi), P[i][1] + w * .8))
        (skin if k % 2 == 0 else flesh).append(up + lo[::-1])
    return skin, flesh
skin_, flesh_ = ribbon()
rs = mask([]); rf = mask([])
for q in skin_: rs = ImageChops.lighter(rs, mask([q]))
for q in flesh_: rf = ImageChops.lighter(rf, mask([q]))
rb = ImageChops.lighter(rs, rf)

solid = ImageChops.lighter(every, rb)
lay(extrude(grow(solid, 7), 22, .8, 1.0).filter(ImageFilter.GaussianBlur(SS * 1.2)).point(lambda v: int(v * .5)), DARK)
lay(extrude(grow(every, 6), 15, .85, 1.), DARK); lay(grow(every, 6), DARK)
lay(extrude(every, 13, .85, 1.), VERM_LO); lay(extrude(every, 9, .85, 1.), VERM)
lay(grow(every, 2.2), CREAM); lay(big, CHIP)
hi = ImageChops.multiply(big, ImageChops.invert(shift(big, 3.2, 4.0))); lay(hi, CHIP_HI)
g = Image.new("L", (1, H * SS), 0); g.putdata([int(max(0, min(1, (y / SS - 440) / 170)) * 90) for y in range(H * SS)]); lay(ImageChops.multiply(big, g.resize(img.size)), "#d98a1a")
# potatoes: skin, one peeled swathe, eyes
lay(sm, SKIN); lay(ImageChops.multiply(sm, ImageChops.invert(shift(sm, -7, -9))), SKIN_LO)
for i, (a, r) in enumerate(spuds):
    X, Y = warp(a, cap / 2); one = mask([shapes[i]])
    sw = Image.new("L", img.size, 0); dd = ImageDraw.Draw(sw); k = -.42 if i == 0 else .35; hh = 175
    band = [(X + k * yy + 34 * math.cos(yy / 95) + (-30 if j == 0 else 34) * (1 + .12 * math.sin(yy / 23 + j)), Y + yy) for j in (0, 1) for yy in (range(-hh, hh, 6) if j == 0 else range(hh, -hh, -6))]
    dd.polygon([(p[0] * SS, p[1] * SS) for p in band], fill=255); sw = sw.filter(ImageFilter.GaussianBlur(SS)); sw = ImageChops.multiply(sw, one)
    lay(sw, FLESH); lay(ImageChops.multiply(sw, ImageChops.invert(shift(sw, -4, 0))), FLESH_LO)
    e = Image.new("L", img.size, 0); dd = ImageDraw.Draw(e)
    for ex, ey, er in ((-52, -50, 6), (-60, 38, 5), (62, -62, 5), (58, 40, 6), (-30, 92, 4), (38, 96, 5)): dd.ellipse([(X + ex - er * 1.4) * SS, (Y + ey - er) * SS, (X + ex + er * 1.4) * SS, (Y + ey + er) * SS], fill=255)
    lay(ImageChops.multiply(ImageChops.multiply(e, one), ImageChops.invert(sw)), SKIN_LO)
lay(extrude(grow(sl, 2), 5, .8, 1.), DARK); lay(sl, CREAM)
lay(grow(rb, 5), DARK); lay(rs, SKIN); lay(ImageChops.multiply(rs, ImageChops.invert(shift(rs, 0, -7))), SKIN_LO); lay(rf, FLESH); lay(ImageChops.multiply(rf, ImageChops.invert(shift(rf, 0, -7))), FLESH_LO)
out = img.resize((W, H), Image.LANCZOS); bb = out.getbbox(); out = out.crop(bb); out.save(os.path.join(ROOT, "ui", "logo.png")); print("LOGO", out.size)
