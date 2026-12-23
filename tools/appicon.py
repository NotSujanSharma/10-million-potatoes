"""Draws icon.png, the window and app icon, from the big potato that tests/icons.gd renders. Run: python3 tools/appicon.py"""
import os
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); N = 1024
def square(pad, r, col):
    im = Image.new("RGBA", (N, N)); ImageDraw.Draw(im).rounded_rectangle((pad, pad, N - pad, N - pad), r, fill=col); return im
out = square(24, 210, "#0e241f"); out.alpha_composite(square(44, 192, "#f6f0dc")); out.alpha_composite(square(80, 160, "#e2512f"))
rays = Image.new("RGBA", (N, N)); d = ImageDraw.Draw(rays)   # chip-box stripes
for i in range(8): d.rectangle((80 + i * 124 + 62, 0, 80 + i * 124 + 124, N), fill="#f6f0dc")
out.paste(rays, (0, 0), Image.composite(rays.getchannel("A"), Image.new("L", (N, N)), square(80, 160, "white").getchannel("A")))
p = Image.open(f"{ROOT}/tools/icon_models/spud_russet_big.png").convert("RGBA"); p = p.crop(p.getbbox()); k = 860 / max(p.size); p = p.resize((int(p.width * k), int(p.height * k)), Image.LANCZOS).rotate(-14, expand=True, resample=Image.BICUBIC)
at = ((N - p.width) // 2, (N - p.height) // 2)
a = Image.new("L", (N, N)); a.paste(p.getchannel("A"), at)
line = a.filter(ImageFilter.GaussianBlur(16)).point(lambda v: min(255, v * 9)); out.paste("#0e241f", (0, 0), line)
layer = Image.new("RGBA", (N, N)); layer.paste(p, at); out.alpha_composite(layer)
out.resize((256, 256), Image.LANCZOS).save(f"{ROOT}/icon.png")
