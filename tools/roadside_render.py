"""Photographs the road that tools/roadside.py built.
blender -b road.blend -P tools/roadside_render.py -- out=/tmp/a win=-0.82,0.82,-0.461,0.461 px=600 spp=64 [png=1] [only=neon,bulbs] [eye=x,y,z,tx,ty,tz,fov] [front=1]
png=1 is a quick look with all the lights on. Otherwise one file per kind of lamp comes out, <out>_<group>.exr, each cleaned of noise by itself,
and <out>_info.exr with colour, distance and wind. `win` is the part of the picture in tangents, `px` the dots per tangent."""
import bpy, sys, math, time, os
from mathutils import Vector
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); S = bpy.context.scene; r = S.render; c = S.cycles; cam = S.camera.data; vl = S.view_layers[0]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import roadside_device; roadside_device.use(S, A.get("threads")); c.samples = int(A.get("spp", 64)); c.use_adaptive_sampling = True; c.adaptive_threshold = float(A.get("noise", .02)); c.adaptive_min_samples = min(32, c.samples); c.use_light_tree = True
c.max_bounces = 7; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 4; c.transparent_max_bounces = 8; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 0; c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = .3; c.use_auto_tile = False; r.use_persistent_data = False; c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.3
px = float(A.get("px", 600)); cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36
if "eye" in A: e = list(map(float, A["eye"].split(","))); S.camera.location = e[:3]; S.camera.rotation_euler = (Vector(e[3:6]) - Vector(e[:3])).to_track_quat("-Z", "Y").to_euler(); t = math.tan(math.radians(e[6]) / 2); win = (-t, t, -t * .5625, t * .5625); px = float(A.get("wide", 960)) / (2 * t)
else: win = list(map(float, A.get("win", "-0.82,0.82,-0.461,0.461").split(",")))
u0, u1, v0, v1 = win; cam.lens = 36 / (u1 - u0); cam.shift_x = (u0 + u1) / 2 / (u1 - u0); cam.shift_y = (v0 + v1) / 2 / (u1 - u0); r.resolution_x, r.resolution_y = round((u1 - u0) * px), round((v1 - v0) * px); r.resolution_percentage = 100
S.view_settings.view_transform = "AgX"; S.view_settings.look = A.get("look", "AgX - Medium High Contrast"); S.view_settings.exposure = float(A.get("ev", 0.)); f = r.image_settings; t = time.time()
GROUPS = [g.name for g in vl.lightgroups]
if A.get("png") == "1":
    if "only" in A:
        for o in S.objects:
            if o.lightgroup and o.lightgroup not in A["only"].split(","): o.hide_render = True
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_prefilter = "FAST"; f.file_format = "PNG"; f.color_depth = "8"; r.filepath = A["out"]; bpy.ops.render.render(write_still=True); print("RENDER %dx%d %.0fs" % (r.resolution_x, r.resolution_y, time.time() - t)); sys.exit()
# all lamps at once, but every group in a layer of its own; the noise is taken out of each of them afterwards
c.use_denoising = False; vl.cycles.denoising_store_passes = True; vl.use_pass_z = True; r.film_transparent = True; a = vl.aovs.add(); a.name = "wind"; a.type = "VALUE"
def many():
    try: f.media_type = "MULTI_LAYER_IMAGE"
    except Exception: pass
    f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"; f.exr_codec = "ZIP"
many(); r.filepath = A["out"] + "_raw.exr"; bpy.ops.render.render(write_still=True); print("RENDER %dx%d %.0fs" % (r.resolution_x, r.resolution_y, time.time() - t))
