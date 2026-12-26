"""What the two scenes of heaven have in common: the camera of src/world/world.gd, the sun and the sky. The sun stands where LOOK[3].dir puts it."""
import bpy, os, math, numpy as np
from mathutils import Vector
from yard_lib import Mat, link, rgb
import roadside_device, time
EYE = np.array([1.65, -9.75, 5.35]); _s = os.environ.get('SUN', '66,23').split(','); AZ, EL = math.radians(float(_s[0])), math.radians(float(_s[1]))                 # to the right of straight ahead, and up
TO_SUN = Vector((math.sin(AZ) * math.cos(EL), math.cos(AZ) * math.cos(EL), math.sin(EL))); SUN = (1., .76, .47); POWER = 7.0
def camera(S, win, px):
    u0, u1, v0, v1 = win; cam = bpy.data.cameras.new("eye"); o = link(bpy.data.objects.new("eye", cam)); S.camera = o; o.location = EYE; o.rotation_euler = Vector((0, 9.75, 1.72 - 5.35)).to_track_quat("-Z", "Y").to_euler()
    cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36; cam.lens = 36 / (u1 - u0); cam.shift_x = (u0 + u1) / 2 / (u1 - u0); cam.shift_y = (v0 + v1) / 2 / (u1 - u0); cam.clip_start = .1; cam.clip_end = 1e5
    r = S.render; r.resolution_x, r.resolution_y = round((u1 - u0) * px), round((v1 - v0) * px); r.resolution_percentage = 100; return cam
def sunlight(S, group=None):
    l = bpy.data.lights.new("sun", "SUN"); l.energy = POWER; l.color = SUN; l.angle = math.radians(.8); o = link(bpy.data.objects.new("sun", l)); o.rotation_euler = (-TO_SUN).to_track_quat("-Z", "Y").to_euler()
    if group: o.lightgroup = group
    return o
def sky_world(S):
    """Clear air high above the weather: deep blue overhead, cream along the horizon, gold towards the sun, and a few feathers of ice."""
    W = bpy.data.worlds.new("sky"); S.world = W; W.use_nodes = True; m = Mat.__new__(Mat); m.t = W.node_tree; m.t.nodes.clear(); m.m = None; m.out = m.t.nodes.new("ShaderNodeOutputWorld"); d = m.n("VectorMath", {"operation": "SCALE"}, i0=m.n("NewGeometry").outputs["Incoming"], Scale=-1.).outputs[0]; q = m.n("SeparateXYZ", Vector=d).outputs; z = m.math("MAXIMUM", q[2], 0.)
    c = m.mix((1.22, .80, .46), (1.02, .76, .66), m.fit(z, .0, .075)); c = m.mix(c, (.44, .58, .98), m.fit(z, .05, .22)); c = m.mix(c, (.12, .27, .74), m.fit(z, .16, .85))
    s = m.n("VectorMath", {"operation": "DOT_PRODUCT"}, i0=d, i1=tuple(TO_SUN)).outputs[1]; s = m.math("MAXIMUM", s, 0.); glow = m.math("ADD", m.math("MULTIPLY", m.math("POWER", s, 5.), .55), m.math("MULTIPLY", m.math("POWER", s, 60.), 1.6)); c = m.mix(c, m.mix(c, (1., .80, .52), 1., "ADD"), glow)
    flat = m.n("CombineXYZ", X=m.math("DIVIDE", q[0], m.math("ADD", z, .07)), Y=m.math("DIVIDE", q[1], m.math("ADD", z, .07)), Z=0.).outputs[0]; f = m.noise(m.scale(flat, (.35, 1.1, 1.)), .55, 9., .62, 1.6); g = m.noise(flat, .16, 3.); ice = m.math("MULTIPLY", m.math("MULTIPLY", m.fit(f, .46, .74), m.fit(g, .42, .62)), m.fit(z, .02, .10)); c = m.mix(c, (1.25, 1.12, .98), m.math("MULTIPLY", ice, .62))
    m.t.links.new(m.n("Background", Color=c, Strength=.95).outputs[0], m.out.inputs[0]); W.cycles.sampling_method = "MANUAL"; W.cycles.sample_map_resolution = 512; return W
def shoot(S, A, out):
    """Takes the picture. png=1: a quick look. Otherwise <out>_raw.exr, a layer for each group of lights, for tools/roadside_clean.py to take the noise out of."""
    r, c, vl, f = S.render, S.cycles, S.view_layers[0], S.render.image_settings; t = time.time(); c.samples = int(A.get("spp", 64)); c.use_adaptive_sampling = True; c.adaptive_threshold = float(A.get("noise", .01)); c.adaptive_min_samples = min(32, c.samples); c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.3; c.use_light_tree = True; c.use_auto_tile = False
    r.use_persistent_data = True
    if A.get("png"): c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; f.file_format = "OPEN_EXR"; f.color_depth = "16"; f.exr_codec = "ZIP"; f.color_mode = "RGBA"; r.filepath = out + ".exr"
    else:
        c.use_denoising = False; vl.cycles.denoising_store_passes = True; vl.use_pass_z = True
        if "wind" not in vl.aovs: a = vl.aovs.add(); a.name = "wind"; a.type = "VALUE"
        try: f.media_type = "MULTI_LAYER_IMAGE"
        except Exception: pass
        f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"; f.exr_codec = "ZIP"; r.filepath = out + "_raw.exr"
    bpy.ops.render.render(write_still=True); print("RENDER %s %dx%d %.0fs" % (out.rsplit("/", 1)[-1], r.resolution_x, r.resolution_y, time.time() - t), flush=True)
def strips(S, A, kinds, before=None):
    """All the strips in one go, because loading takes longer than looking: strips="left right smaller;..." folder=<where to>. What is there already is not taken again."""
    todo = [w.split() for w in A["strips"].split(";")]; px, spp = float(A["px"]), A.get("spp", "64")
    for k in kinds:
        for u0, u1, less in todo:
            n = "%s/%s_%s_%s_-0.26_0.78" % (A["folder"], k, u0, u1)
            if any(os.path.exists(n + e) for e in ("_clean.exr", "_raw.exr")): continue
            old = S.camera
            if old: bpy.data.objects.remove(old)
            camera(S, (float(u0), float(u1), -.26, .78), px / float(less))
            if before: before(k)
            shoot(S, dict(A, spp="16" if k == "sky" else spp), n); os.rename(n + "_raw.exr", n + "_raw.exr.part"); os.rename(n + "_raw.exr.part", n + "_raw.exr"); open(n + ".ok", "w").close()
