"""What the main menu loads, from the photographs of tools/menu.py: fries and their shadows, the carton, the peeler, the words that are
burnt into the fries, the sticker, and a small picture of each place for the save slots.
python3 tools/menu_grade.py /tmp/menu ui/menu [folder with yard.png road.png moon.png heaven.png, 16:9 photographs without the interface]"""
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
RAW, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BOWLBY = ROOT + "/fonts/BowlbyOne-Regular.ttf"
def load(n): return np.asarray(Image.open(f"{RAW}/{n}.png").convert("RGBA")).astype(np.float32) / 255
def save(a, n, w, q=92):
    i = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)) if isinstance(a, np.ndarray) else a
    i = i.resize((w, round(i.height * w / i.width)), Image.LANCZOS); i.save(f"{OUT}/{n}.webp", quality=q, method=6, exact=True); print("MENU", n, i.size)
def warm(a, mul, gam): a = a.copy(); a[..., :3] = np.clip(a[..., :3] ** gam * np.array(mul), 0, 1); return a
def shadow(a, blur):      # alpha only, small and soft
    i = Image.fromarray((a[..., 3] * 255).astype(np.uint8)); i = i.resize((i.width // 5, i.height // 5), Image.BOX); p = 24; b = Image.new("L", (i.width + 2 * p, i.height + 2 * p)); b.paste(i, (p, p)); b = b.filter(ImageFilter.GaussianBlur(blur)); return Image.merge("LA", (Image.new("L", b.size, 255), b))
for i in range(8):
    a = load(f"fry{i}"); a = a[30:390, 50:2250]; save(warm(a, (1.05, .965, .80), 1.06), f"fry{i}", 2000); shadow(a, 5).save(f"{OUT}/fry{i}_shade.png", optimize=True)      # 2200 x 360 of the photograph, 480 x 120 of the shadow
for n in ("carton", "carton_front"): save(warm(load(n), (1., .97, .93), 1.12), n, 1700)
shadow(load("carton_front"), 7).save(f"{OUT}/carton_shade.png", optimize=True)
a = load("peeler"); ys, xs = np.nonzero(a[..., 3] > .02); box = (xs.min() - 6, ys.min() - 6, xs.max() + 7, ys.max() + 7); a = a[box[1]:box[3], box[0]:box[2]]; row = np.nonzero(a[-60:-10, a.shape[1] // 2, 3] > .5)[0].mean() + a.shape[0] - 60; save(a, "peeler", a.shape[1]); print("blade at", round(row), "of", a.shape[:2])

# the branding irons: red is the letter, green the scorch around it. 960 x 200 for 480 x 100 on the screen
for n, t in (("continue", "Continue"), ("new", "New game"), ("load", "Load game"), ("settings", "Settings"), ("quit", "Quit")):
    f = ImageFont.truetype(BOWLBY, 106); m = Image.new("L", (960, 200)); ImageDraw.Draw(m).text((40, 146), t, font=f, fill=255, anchor="ls"); print(n, m.getbbox())
    Image.merge("RGB", (m.filter(ImageFilter.GaussianBlur(.8)), m.filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, int(v * 1.25))), m.filter(ImageFilter.GaussianBlur(3)))).save(f"{OUT}/word_{n}.png", optimize=True)
# the sticker: red is ink, on a disc that fills the square
S = 1536; m = Image.new("L", (S, S)); d = ImageDraw.Draw(m); c = S / 2
for r, w in ((.925, .030),): d.ellipse([c - c * r, c - c * r, c + c * r, c + c * r], outline=255, width=round(c * w))
for t, size, y in (("One", 300, 505), ("More", 356, 850), ("Peel", 356, 1200)): d.text((c, y), t, font=ImageFont.truetype(BOWLBY, size), fill=255, anchor="ms")
m.resize((768, 768), Image.LANCZOS).save(f"{OUT}/sticker.png", optimize=True)
if len(sys.argv) > 3:
    for n in ("yard", "road", "moon", "heaven"):
        i = Image.open(f"{sys.argv[3]}/{n}.png").convert("RGB"); w, h = i.size; hh = w * 9 // 16; i = i.crop((0, (h - hh) // 2, w, (h + hh) // 2)) if hh <= h else i.crop(((w - h * 16 // 9) // 2, 0, (w + h * 16 // 9) // 2, h)); save(i, "at_" + n, 480, 88)
