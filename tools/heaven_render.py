"""Photographs the terrace that tools/heaven.py built. blender -b heaven.blend -P tools/heaven_render.py -- out=/tmp/a win=-1,1,-0.26,0.6 px=400 spp=64 [png=1]"""
import bpy, sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from heaven_light import *
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); S = bpy.context.scene; r, c = S.render, S.cycles; roadside_device.use(S)
c.max_bounces = 24; c.volume_bounces = 24; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transmission_bounces = 4; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 6; c.blur_glossy = .3; c.caustics_reflective = c.caustics_refractive = False; r.film_transparent = True
if "strips" in A: strips(S, A, ["place"]); sys.exit()
camera(S, list(map(float, A.get("win", "-1,1,-0.26,0.6").split(","))), float(A.get("px", 400))); shoot(S, A, A["out"])
