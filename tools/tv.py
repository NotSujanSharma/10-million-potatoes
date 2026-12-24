"""The flat television at the back that shows the news (src/world/tv.gd). The picture is W x H around the origin, facing -Y.
blender -b --factory-startup -P tools/tv.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
W, H, T = 4.0, 2.25, .055      # as in tv.gd; T is the rim
m = Model("tv")
for s in (-1, 1):
    m.box((W + 2 * T, .12, T), (0, .03, s * (H + T) / 2), "black", bevel=.012); m.box((T, .12, H + 2 * T), (s * (W + T) / 2, .03, 0), "black", bevel=.012)
m.box((W + .06, .09, H + .06), (0, .07, 0), "black", bevel=.02); m.box((W * .6, .12, H * .55), (0, .16, -.1), "black", bevel=.04)
m.box((.5, .06, .035), (0, .01, -H / 2 - T - .015), "dgrey", bevel=.008)
# only one of these shows, depending on the place
m.box((1.0, .16, .8), (0, .26, 0), "dgrey", "wall", bevel=.02)
for s in (-1, 1): m.rod((s * 1.1, .2, .4), (s * 1.1, .2, 12), .035, "dsteel", "rods", v=10); m.box((.22, .08, .5), (s * 1.1, .2, .5), "dgrey", "rods", bevel=.01)
m.rod((0, .24, .3), (0, .24, -9), .075, "dsteel", "pole", v=14); m.box((.7, .08, .5), (0, .2, 0), "dgrey", "pole", bevel=.01)
m.export(step=.8, reach=.6, rays=14, floor=False, lift=.01)
