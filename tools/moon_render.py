"""Photographs the place that tools/moon.py built.
blender -b moon.blend -P tools/moon_render.py -- out=/tmp/a win=-1,1,-.56,.56 px=800 spp=128 [show=1] [light=all|sun|direct|lamps|blink] [eye=x,y,z,tx,ty,tz,fov]
show=1 makes a picture to look at. Otherwise <out>.exr comes out, cleaned of noise, with light, coverage, distance and colour.
light: all of the sun's (sun), only what it does without a bounce (direct), only the lamps, only those that blink. `win` is in tangents, `px` dots per tangent."""
import bpy, sys, math, time, os
from mathutils import Vector
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); S = bpy.context.scene; r = S.render; c = S.cycles; cam = S.camera.data; vl = S.view_layers[0]; show = A.get("show"); what = A.get("light", "all")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import roadside_device; roadside_device.use(S); c.samples = int(A.get("spp", 128)); c.use_adaptive_sampling = True; c.adaptive_threshold = float(A.get("noise", .015)); c.use_light_tree = True
c.max_bounces = 6; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transmission_bounces = 6; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False; c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.3; c.use_auto_tile = True; c.tile_size = 2048
px = float(A.get("px", 800)); cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36
if "eye" in A: e = list(map(float, A["eye"].split(","))); S.camera.location = e[:3]; S.camera.rotation_euler = (Vector(e[3:6]) - Vector(e[:3])).to_track_quat("-Z", "Y").to_euler(); t = math.tan(math.radians(e[6]) / 2); win = (-t, t, -t * .5625, t * .5625); px = float(A.get("wide", 960)) / (2 * t)
else: win = list(map(float, A.get("win", "-1,1,-.5625,.5625").split(",")))
def frame(win): u0, u1, v0, v1 = win; cam.lens = 36 / (u1 - u0); cam.shift_x = (u0 + u1) / 2 / (u1 - u0); cam.shift_y = (v0 + v1) / 2 / (u1 - u0); r.resolution_x, r.resolution_y = round((u1 - u0) * px), round((v1 - v0) * px); r.resolution_percentage = 100
# lamps are materials and lights whose name begins with "lamp" or "blink"
sun = bpy.data.objects["sun"]; sky = S.world.node_tree.nodes["Background"].inputs[1]; KEEP = sky.default_value; GLOW = [(m.name, n.inputs[1], n.inputs[1].default_value) for m in bpy.data.materials if m.name.startswith(("lamp", "blink")) and m.node_tree for n in m.node_tree.nodes if n.type == "EMISSION"]
def burn(what):
    on = {"all": ("lamp", "blink"), "lamps": ("lamp",), "blink": ("blink",)}.get(what, ()); lit = what in ("all", "sun", "direct")
    for n, i, v in GLOW: i.default_value = v if on and n.startswith(on) else 0.
    sun.hide_render = not lit; sky.default_value = KEEP if what in ("all", "sun") else 0.; sun.data.cycles.max_bounces = 0 if what == "direct" else 1024
c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_prefilter = "ACCURATE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
try: c.denoising_use_gpu = c.device == "GPU"
except Exception: pass
f = r.image_settings
if show: S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = float(A.get("ev", .6)); f.file_format = "PNG"
else:
    r.film_transparent = True; vl.use_pass_z = True; vl.cycles.denoising_store_passes = True
    try: f.media_type = "MULTI_LAYER_IMAGE"
    except Exception: pass
    f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"; f.exr_codec = "ZIP"
def go(path): t = time.time(); r.filepath = path + "_part" if not show else path; bpy.ops.render.render(write_still=True); done = r.filepath + ("" if show else ".exr"); show or os.replace(done, path + ".exr"); print("RENDER %s %dx%d %.0fs" % (os.path.basename(path), r.resolution_x, r.resolution_y, time.time() - t), flush=True)
if "strips" in A:            # everything the game needs, in one go: strips that overlap a little, for every kind of light. What is there already is kept.
    v0, v1 = win[2:]; E = [win[0] + (win[1] - win[0]) * i / int(A["strips"]) for i in range(int(A["strips"]) + 1)]; spp = c.samples
    for w in ("sun", "direct", "lamps", "blink"):
        for i in range(len(E) - 1):
            u = (max(win[0], E[i] - .015), min(win[1], E[i + 1] + .015)); p = "%s/%s_%.4f_%.4f_%s_%s" % (A["out"], w, *u, v0, v1)
            if not os.path.exists(p + ".exr"): frame((*u, v0, v1)); burn(w); c.samples = spp if w != "direct" else spp // 2; go(p)
else: frame(win); burn(what); go(A["out"])
