"""The film the first location is shot on, as a table for the game (Environment.adjustment_color_correction), and its negative.
The photographs of the yard and everything the game draws in front of them are developed by this one table, so they belong together.
The game keeps light in 0..2; the last stretch of it stands for much more, so that a glint of sun still turns white.
blender -b --factory-startup -P tools/film.py -- out=shaders/yard/film.png"""
import os, numpy as np
N, TOP, KNEE, LIFT, EV, LOOK = 48, 2., 1.2, 7.8, .6, "AgX - Medium High Contrast"
def enc(x): return np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
def dec(s): return np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)
def stretch(m): return m + LIFT * np.maximum(m - KNEE, 0) ** 3
_m = np.linspace(0, TOP, 4001); _s = stretch(_m)
def scaled(x, f): m = np.maximum(x.max(-1, keepdims=True), 1e-7); return x * (f(m) / m)
def light(x): return scaled(x, stretch)                                                  # from what the game keeps to real light
def negative(y): return enc(np.clip(scaled(y, lambda m: np.interp(m, _s, _m).astype(np.float32)), 0, TOP) / TOP)      # real light -> 0..1 for a picture file

if os.environ.get("NIGHT") or os.environ.get("HEAVEN"):      # the road and heaven go through the game's own film: light from 0 to 2, as it is
    def negative(y): y = np.maximum(y, 0); return enc(y * np.minimum(1, TOP / np.maximum(y.max(-1, keepdims=True), 1e-6)) / TOP).astype(np.float32)

def develop(img, path):       # real light through Blender's film
    import bpy
    h, w = img.shape[:2]; im = bpy.data.images.new("film", w, h, float_buffer=True, is_data=False); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(np.concatenate([img[::-1], np.ones((h, w, 1), np.float32)], 2).astype(np.float32).ravel()); S = bpy.context.scene; S.view_settings.view_transform = "AgX"; S.view_settings.look = LOOK; S.view_settings.exposure = EV; f = S.render.image_settings; f.file_format = "PNG"; f.color_mode = "RGB"; f.color_depth = "8"; S.render.dither_intensity = 0.; im.save_render(path, scene=S); bpy.data.images.remove(im)

if __name__ == "__main__":
    import sys
    A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); k = dec((np.arange(N) + .5) / N) * TOP      # blue changes from tile to tile, green down, red across
    b, g, r = np.meshgrid(k, k, k, indexing="ij"); t = np.stack([r, g, b], -1); develop(light(np.concatenate(list(t), 1).astype(np.float32)), A["out"]); print("film", N)
