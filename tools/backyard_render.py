"""Photographs the yard that tools/backyard.py built.
blender -b yard.blend -P tools/backyard_render.py -- out=/tmp/a win=-0.82,0.82,-0.461,0.461 px=600 spp=32 [sun=0] [png=1] [pano=1] [eye=x,y,z,tx,ty,tz,fov]
`win` is the part of the picture in tangents from the middle of the game's view (left, right, bottom, top), `px` the dots per tangent."""
import bpy, sys, math, time
from mathutils import Vector
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); S = bpy.context.scene; r = S.render; c = S.cycles; cam = S.camera.data
r.engine = "CYCLES"; c.device = "CPU"; r.threads_mode = "FIXED"; r.threads = int(A.get("threads", 11)); c.samples = int(A.get("spp", 32)); c.use_adaptive_sampling = True; c.adaptive_threshold = float(A.get("noise", .03)); c.adaptive_min_samples = min(16, c.samples)
c.use_denoising = A.get("dn", "1") == "1"; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "ACCURATE" if c.samples > 40 else "FAST"
c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 5; c.transparent_max_bounces = 8; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False; c.use_auto_tile = False; c.debug_use_spatial_splits = False; r.use_persistent_data = False; c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.3
px = float(A.get("px", 600)); cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36
if "eye" in A:        # look around freely
    e = list(map(float, A["eye"].split(","))); S.camera.location = e[:3]; S.camera.rotation_euler = (Vector(e[3:6]) - Vector(e[:3])).to_track_quat("-Z", "Y").to_euler(); t = math.tan(math.radians(e[6]) / 2); win = (-t, t, -t * .5625, t * .5625); px = float(A.get("wide", 960)) / (2 * t)
else: win = list(map(float, A.get("win", "-0.82,0.82,-0.461,0.461").split(",")))
if "pano" in A: cam.type = "PANO"; cam.panorama_type = "EQUIRECTANGULAR"; S.camera.rotation_euler = (math.pi / 2, 0, 0); r.resolution_x, r.resolution_y = int(px), int(px / 2)
else: u0, u1, v0, v1 = win; cam.lens = 36 / (u1 - u0); cam.shift_x = (u0 + u1) / 2 / (u1 - u0); cam.shift_y = (v0 + v1) / 2 / (u1 - u0); r.resolution_x, r.resolution_y = round((u1 - u0) * px), round((v1 - v0) * px)
r.resolution_percentage = 100
if A.get("sun", "1") == "0": bpy.data.objects["sun"].hide_render = True
vl = S.view_layers[0]; vl.use_pass_z = True
if A.get("wind") == "1": a = vl.aovs.add(); a.name = "wind"; a.type = "VALUE"
S.view_settings.view_transform = "AgX"; S.view_settings.look = A.get("look", "AgX - Medium High Contrast"); S.view_settings.exposure = float(A.get("ev", .6)); f = r.image_settings
if A.get("png") == "1": f.file_format = "PNG"; f.color_depth = "8"
else:
    try: f.media_type = "MULTI_LAYER_IMAGE"
    except Exception: pass
    f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"; f.exr_codec = "ZIP"
r.filepath = A["out"]; t = time.time(); bpy.ops.render.render(write_still=True); print("RENDER %dx%d %.0fs" % (r.resolution_x, r.resolution_y, time.time() - t))
