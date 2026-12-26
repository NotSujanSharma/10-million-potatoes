"""Photographs the frying pan in the light measured by tools/timmy_light.py (WHO=pan), from where the game looks.
blender -b --factory-startup -P tools/pan_render.py -- dir=/tmp/pan out=/tmp/pan/layer/ mode=layer frames=0:96 [spp=48] [px=2343] [gas=gas]      the film: pan, fries, fire and steam with nothing behind them
... mode=all frames=0,110 [view=game|close|top|low]      everything, for looking at.      Frames 0..WORK-1 are the round, the toss follows it.
blender -b yard.blend -P tools/pan_render.py -- dir=/tmp/pan out=/tmp/pan/plate/ mode=yard      its corner of the yard: empty, with stones and shadow, and the light of the fire alone"""
import bpy, sys, os, math, time, numpy as np
os.environ["WHO"] = "pan"
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import pan_act as act, pan_set as ps, timmy_light as tl, timmy_render as tr
S = bpy.context.scene; PX = tr.PX; WARM = 50; GAS_AT = Vector((-.64, -.60, .04))      # where the box of tools/pan_sim.py begins
CORNER = (-.300, .200, 640, 608)               # its corner of the yard: left and top in tangents, and how many dots at full size; room for its shadow
if tl.NIGHT: CORNER = (-.460, .220, 1200, 900)      # at night its light reaches further
BOX = (-.655, 1.010, .0, 1.33)                 # what the film has to hold, in its own space: left, right, bottom, top
def where(p): return tr.spot(p)
def box():
    U0, V1, _, _ = CORNER; q = np.array([where((x, y, z)) for x, y in ((BOX[0], 0), (BOX[1], -.42), (0, -.42), (0, .4)) for z in (BOX[2], BOX[3])] + [where((BOX[0], 0, .1))]); lo, hi = q.min(0), q.max(0); hi[1] = where((0, 0, BOX[3]))[1]; lo[1] = where((0, -.40, .02))[1]
    x0, x1, y0, y1 = int((lo[0] - U0) * PX), int((hi[0] - U0) * PX) + 1, int((V1 - hi[1]) * PX), int((V1 - lo[1]) * PX) + 1; x1 += -(x1 - x0) % 4; y1 += -(y1 - y0) % 4; return x0, y0, x1, y1
def smoke():                    # the fire and the steam: what the flame grid glows, what the density grid scatters
    m = bpy.data.materials.new("gas"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    def attr(n): a = N("ShaderNodeAttribute"); a.attribute_name = n; return a.outputs["Fac"]
    def math_(op, a, b=0., c=0., clamp=False):
        n = N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)): L(v, n.inputs[i]) if hasattr(v, "node") else setattr(n.inputs[i], "default_value", v)
        return n.outputs[0]
    fl, de = attr("flame"), attr("density"); co = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(co.outputs["Object"], sp.inputs[0]); top = N("ShaderNodeMapRange"); top.interpolation_type = "SMOOTHSTEP"; top.inputs[1].default_value = 1.28; top.inputs[2].default_value = .82; L(sp.outputs[2], top.inputs[0])
    # the fire tears into licks as it climbs: rags of noise that run with it, up from the logs, out along the bottom of the pan and up its side
    x, y = (math_("SUBTRACT", sp.outputs[i], -GAS_AT[i]) for i in (0, 1)); r_ = math_("SQRT", math_("ADD", math_("MULTIPLY", x, x), math_("MULTIPLY", y, y))); way = math_("ADD", sp.outputs[2], math_("MULTIPLY", r_, .8)); clock = N("ShaderNodeValue")
    def rags(across, along, speed, seed):
        c = N("ShaderNodeCombineXYZ"); k = math_("DIVIDE", across, math_("ADD", r_, .16)); L(math_("MULTIPLY", x, k), c.inputs[0]); L(math_("MULTIPLY", y, k), c.inputs[1]); L(math_("MULTIPLY", math_("SUBTRACT", way, math_("MULTIPLY", clock.outputs[0], speed)), along), c.inputs[2])
        n = N("ShaderNodeTexNoise"); n.noise_dimensions = "4D"; n.inputs["Scale"].default_value = 1.; n.inputs["Detail"].default_value = 2.5; n.inputs["Roughness"].default_value = .55; n.inputs["Distortion"].default_value = .7; L(c.outputs[0], n.inputs["Vector"]); L(math_("ADD", math_("MULTIPLY", clock.outputs[0], .045), seed), n.inputs["W"]); return n.outputs[0]
    torn = N("ShaderNodeMapRange"); torn.interpolation_type = "SMOOTHSTEP"; torn.inputs[1].default_value = .41; torn.inputs[2].default_value = .60; L(math_("ADD", math_("MULTIPLY", rags(3.6, 5.5, .036, 0.), .68), math_("MULTIPLY", rags(8.5, 11., .046, 7.), .32)), torn.inputs[0])
    wild = N("ShaderNodeMapRange"); wild.interpolation_type = "SMOOTHSTEP"; wild.inputs[1].default_value = .12; wild.inputs[2].default_value = .42; wild.inputs[3].default_value = .35; wild.inputs[4].default_value = 1.; L(way, wild.inputs[0]); fl = math_("MULTIPLY", fl, math_("ADD", math_("SUBTRACT", 1., wild.outputs[0]), math_("MULTIPLY", wild.outputs[0], torn.outputs[0])))
    r = N("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position = .0; e[0].color = (.60, .018, .0005, 1); e[1].position = 1.; e[1].color = (1., .30, .022, 1); x = e.new(.35); x.color = (1., .085, .0025, 1); x = e.new(.7); x.color = (1., .175, .008, 1); L(fl, r.inputs[0]); em = N("ShaderNodeEmission"); L(r.outputs[0], em.inputs[0]); f0 = math_("MULTIPLY", math_("SUBTRACT", fl, .07, 0., True), 1.075); body = math_("ADD", math_("MULTIPLY", math_("MULTIPLY", f0, math_("SUBTRACT", 1.02, f0, 0., True)), 12.), math_("MULTIPLY", math_("POWER", f0, 2.), 1.1)); L(body, em.inputs[1])      # a flame burns on its skin, not in its middle
    sc = N("ShaderNodeVolumeScatter"); sc.inputs["Color"].default_value = (.97, .97, .97, 1); sc.inputs["Anisotropy"].default_value = .45; L(math_("MULTIPLY", math_("MULTIPLY", math_("MAXIMUM", math_("SUBTRACT", de, .012), 0.), top.outputs[0]), 4.4), sc.inputs["Density"]); ad = N("ShaderNodeAddShader"); L(em.outputs[0], ad.inputs[0]); L(sc.outputs[0], ad.inputs[1]); L(ad.outputs[0], N("ShaderNodeOutputMaterial").inputs["Volume"]); return m, clock.outputs[0]
class Kitchen:
    def __init__(s, A):
        D = A["dir"]; s.M = tl.place(); s.gas = D + "/" + A.get("gas", "gas"); s.slosh = act.slosh(); s.pan = ps.pan(); s.oil = ps.oil(); s.foam = ps.Foam(); s.fries = ps.Fries(D); s.drops = ps.Drops(); bed, clocks = ps.fire_bed(); s.bed = bed + [ps.trivet()]; s.clocks = clocks; s.still = [ps.stones(), ps.burned()] + ps.sign(); s.rides = s.pan + [s.oil.o, s.foam.o]; s.gasmat, s.gust = smoke(); s.vol = None; s.moving = s.rides + s.fries.o + [s.drops.o] + s.bed
        for o in s.bed + s.still + [s.drops.o]: o.matrix_world = s.M @ o.matrix_world
        s.lamps = []           # the glow of the fire on the things round it: the flames are too thin for the photograph to find it by itself
        for x, y, z, k in ((.05, -.10, .20, .4), (-.08, .10, .24, .4), (0, 0, .11, .5)): l = bpy.data.lights.new("fire", "POINT"); l.color = (1., .33, .075); l.shadow_soft_size = .09 * tl.BIG; o = bpy.data.objects.new("fire", l); o.location = s.M @ Vector((x, y, z)); S.collection.objects.link(o); s.lamps.append((l, k)); o.visible_camera = o.visible_glossy = False
        for o in s.rides + s.fries.o: o.rotation_mode = "QUATERNION"
    def burn(s, clip, k):       # how high the fire is
        t = act.when(clip, k); return 1. + .16 * math.sin(t * .83) + .12 * math.sin(t * 1.71 + 1) + .09 * math.sin(t * 2.9 + 2) + (1.5 * float(act.ease(k, 11, 17) * act.ease(k, 42, 24)) if clip == "look" else 0.)
    def show(s, clip, k, gas=True, light=1.):
        S.frame_set(100); sl = s.slosh[clip][k]; t = act.when(clip, k); s.fries.show(clip, k); s.drops.show(clip, k); s.oil.show(sl, t); P = act.pan(clip, k); at = s.fries.at(clip, k); inv = np.linalg.inv(P); near = (at[:, :3, 3] @ inv[:3, :3].T + inv[:3, 3]); low = near[near[:, 2] < act.OIL + .030]; s.foam.show(t, sl, low if len(low) > 8 else near, 1.); [setattr(c, "default_value", t * .035) for c in s.clocks]; s.gust.default_value = t + 100.
        def key(o, m, f): m = s.M @ Matrix(m.tolist()); l, q, sc = m.decompose(); o.location, o.scale = l, sc; q = -q if o.rotation_quaternion.dot(q) < 0 else q; o.rotation_quaternion = q; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
        for f, e in ((99, -1.), (100, 0.), (101, 1.)):          # the camera's shutter is open for a moment: what flies is blurred
            p, a = act.pan(clip, k + e), s.fries.at(clip, k + e); [key(o, p, f) for o in s.rides]; [key(o, a[i], f) for i, o in enumerate(s.fries.o)]
        for l, w in s.lamps: l.energy = 34. * w * s.burn(clip, k) * light
        if s.vol: d = s.vol.data; bpy.data.objects.remove(s.vol); bpy.data.volumes.remove(d); s.vol = None
        path = s.gas + "/data/fluid_data_%04d.vdb" % (1 + WARM + act.LOOK + t)
        if gas: v = bpy.data.volumes.new("gas"); v.filepath = path; v.grids.load(); v.materials.append(s.gasmat); v.render.space = "OBJECT"; s.vol = bpy.data.objects.new("gas", v); S.collection.objects.link(s.vol); s.vol.matrix_world = s.M @ Matrix.Translation(GAS_AT)
def clip_of(n): return ("work", n) if n < act.WORK else ("look", n - act.WORK)
VIEWS = {"close": ((.75, -2.3, 1.35), (.10, 0, .42), 30), "top": ((.25, -1.3, 1.75), (.05, 0, .42), 32), "low": ((-.8, -2.4, .55), (.05, 0, .36), 30), "rim": ((.25, -1.05, .95), (0, 0, .43), 30)}
def run():
    A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); mode = A.get("mode", "all"); t0 = time.time(); U0, V1, W, H = CORNER; win = (U0, U0 + W / PX, V1 - H / PX, V1); px = float(A.get("px", PX)); spp = int(A.get("spp", 48)); out = A["out"]
    if mode != "yard": [bpy.data.objects.remove(o) for o in list(S.objects)]; tl.hang(S, A["dir"] + "/raw", (.085, .115, .040))
    k = Kitchen(A); x0, y0, x1, y1 = box(); print("AT box", x0, y0, x1 - x0, y1 - y0, "sign", tuple(round(q, 4) for q in where(ps.SIGN)))
    if mode == "yard":
        if tl.NIGHT: tl.mixed(S, [o for o in S.objects if o.type == "LIGHT" and o.name[:4] != "fire"]); next(n for n in S.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = tl.MIX["sky"]
        clear(); tr.aim(S, win); tr.film(S, spp, px, win); S.cycles.denoising_prefilter = "ACCURATE"; S.render.use_persistent_data = False; k.show("work", 0, gas=False, light=0.); every = k.moving
        for name in A.get("only", "empty,plate,glow").split(","):
            if os.path.exists(out + name + ".exr"): continue
            [setattr(o, "hide_render", name == "empty") for o in k.still + every]; [setattr(o, "visible_camera", False) for o in every]; mow(name != "empty")
            if name == "glow": k.show("work", 0, gas=False); [setattr(o, "hide_render", True) for o in S.objects if o.type == "LIGHT" and o.name[:4] != "fire" or tl.NIGHT and o.type != "LIGHT" and o.lightgroup]; b = next(n for n in S.world.node_tree.nodes if n.type == "BACKGROUND"); [S.world.node_tree.links.remove(l) for l in list(b.inputs[1].links)]; b.inputs[1].default_value = 0.
            t1 = time.time(); tl.exr(S, out + name + ".exr", True); bpy.ops.render.render(write_still=True); print("picture %s in %.0f s" % (name, time.time() - t1), flush=True)
        return
    S.render.use_motion_blur = True; S.render.motion_blur_shutter = .24; S.cycles.volume_max_steps = 256
    if mode == "layer":
        w = (U0 + x0 / PX, U0 + x1 / PX, V1 - y1 / PX, V1 - y0 / PX); tr.aim(S, w); tr.film(S, spp, px, w, float(A.get("noise", .02))); S.render.film_transparent = True; [setattr(o, "is_holdout", True) for o in k.still]
    elif A.get("view", "game") == "game": tr.aim(S, win); tr.film(S, spp, px, win); S.objects["patio"].visible_camera = True
    else: e, t, fov = VIEWS[A["view"]]; cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); S.collection.objects.link(co); S.camera = co; e, t = k.M @ Vector(e), k.M @ Vector(t); co.location = e; co.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler(); cam.angle = math.radians(fov); tr.film(S, spp, px, (0, 1, 0, .75)); S.objects["patio"].visible_camera = True
    S.cycles.max_bounces = 8; S.cycles.transmission_bounces = 6; S.cycles.volume_bounces = 1; S.render.threads = int(A.get("threads", 11)); a, _, b = A["frames"].partition(":"); todo = range(int(a), int(b)) if b else [int(q) for q in a.split(",")]
    for n in todo[::int(A.get("step", 1))]:
        if b and os.path.exists(out + "%03d.exr" % n): continue            # so that it can be stopped and started again
        t1 = time.time(); k.show(*clip_of(n), gas=A.get("gas") != "none"); print("posed in %.1f s" % (time.time() - t1))
        if mode == "layer": tl.exr(S, out + "part%s.exr" % a); S.render.image_settings.color_mode = "RGBA"; bpy.ops.render.render(write_still=True); os.replace(out + "part%s.exr" % a, out + "%03d.exr" % n)
        else: S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = .6; f = S.render.image_settings; f.media_type = "IMAGE"; f.file_format = "PNG"; S.render.filepath = out + "%03d.png" % n; bpy.ops.render.render(write_still=True)
        print("picture %d in %.1f s (%.0f s in all)" % (n, time.time() - t1, time.time() - t0), flush=True)
GRASS = {}
def clear():                    # the whole yard's stand-ins for the game's own things stay; its grass is noted, to be mown under the fire
    for n in ("turf", "tufts", "weeds", "daisies", "dandelions", "fallen"):
        o = S.objects.get(n)
        if o: me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); GRASS[n] = v.reshape(-1, 3).copy()
def mow(on):
    at = tl.AT; r0 = ps.RING * tl.BIG
    for n, v in GRASS.items():
        w = v.copy(); d = np.hypot(v[:, 0] - at.x, v[:, 1] - at.y); sign = np.hypot(v[:, 0] - at.x - ps.SIGN[0] * tl.BIG, v[:, 1] - at.y - ps.SIGN[1] * tl.BIG); gone = d < r0 * .93 if n in ("turf", "tufts", "weeds") else d < r0 * 1.12
        if on: w[gone, 2] = -30.
        me = S.objects[n].data; me.vertices.foreach_set("co", w.ravel()); me.update(); a = me.attributes.get("tint"); s = me.attributes.get("scl")
        if n == "turf" and a:
            t = np.empty(len(v), np.float32); a.data.foreach_get("value", t); GRASS.setdefault; t0 = TINT.setdefault("t", t.copy()); near = np.clip(1 - (d - r0 * .9) / (r0 * .45), 0, 1); a.data.foreach_set("value", (t0 + (1. - t0) * near * .9 if on else t0).astype(np.float32)); q = np.empty(len(v) * 3, np.float32); s.data.foreach_get("vector", q); q0 = TINT.setdefault("s", q.copy()).reshape(-1, 3); s.data.foreach_set("vector", (q0 * [1, 1, 1] * (1 - .55 * near[:, None] * [0, 0, 1]) if on else q0).astype(np.float32).ravel())       # scorched and trodden round the stones
TINT = {}
if __name__ == "__main__" and "pan_render" in " ".join(sys.argv): run()
