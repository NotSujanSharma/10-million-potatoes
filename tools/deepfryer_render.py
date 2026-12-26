"""Photographs the deep fryer where it stands: in the whole yard, or by the road at night with NIGHT=road.blend, from where the game looks. So the steel mirrors the
real house, sky and paving. DEVICE=OPTIX (or CUDA, HIP, ONEAPI) renders on a graphics card, a few seconds a picture.
blender -b yard.blend -P tools/deepfryer_render.py -- dir=/tmp/deepfryer out=/tmp/deepfryer/plate/ mode=plate      its corner: empty, with its shadow, itself with everything that stands still, the light of its burners and (at night) of its lamp
... out=/tmp/deepfryer/layer/ mode=layer frames=0:96 [spp=64]      the film: from the control panel up, with nothing behind it
... mode=all frames=0,280 [view=game|close|top|left] [px=2343]      everything, for looking at.      Frames 0..WORK-1 are the round, LOOK follows it."""
import bpy, sys, os, math, time, numpy as np
os.environ["WHO"] = "deepfryer"
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import deepfryer_act as act, deepfryer_set as ds, deepfryer_sim as sim, timmy_light as tl, timmy_render as tr
S = bpy.context.scene; PX = tr.PX; NIGHT = bool(tl.NIGHT)
CORNER = (.240, .325, 1080, 1116)               # its corner of the picture: left and top in tangents, and how many dots at full size; room for its shadow
if NIGHT: CORNER = (.080, .325, 1240, 1256)    # at night the light of its lamp reaches further
FILM = (-.50, .92, .690, 2.24)                 # what the film has to hold, in its own space: left, right, bottom at its front, top of the steam
def box():
    U0, V1, _, _ = CORNER; p = [tr.spot(q) for q in ((FILM[0], act.BACK, 1.3), (FILM[0], act.FRONT, .9), (FILM[1], 0, 1.6), (0, act.BACK, FILM[3]), (-act.W / 2, act.FRONT, FILM[2]), (act.W / 2, act.FRONT, FILM[2]))]; q = np.array(p); lo, hi = q.min(0), q.max(0); x0, x1, y0, y1 = int((lo[0] - U0) * PX), int((hi[0] - U0) * PX) + 1, int((V1 - hi[1]) * PX), int((V1 - lo[1]) * PX) + 1; x1 += -(x1 - x0) % 4; y1 += -(y1 - y0) % 4; return x0, y0, x1, y1
def vapour():
    m = bpy.data.materials.new("gas"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; a = N("ShaderNodeAttribute"); a.attribute_name = "density"; co = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(co.outputs["Object"], sp.inputs[0])
    def ramp(v, x0, x1): r = N("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs[1].default_value, r.inputs[2].default_value = x0, x1; L(v, r.inputs[0]); return r.outputs[0]
    def mul(x, y):
        n = N("ShaderNodeMath"); n.operation = "MULTIPLY"
        for i, v in enumerate((x, y)): L(v, n.inputs[i]) if hasattr(v, "node") else setattr(n.inputs[i], "default_value", v)
        return n.outputs[0]
    k = N("ShaderNodeMath"); k.operation = "SUBTRACT"; k.use_clamp = False; L(a.outputs["Fac"], k.inputs[0]); k.inputs[1].default_value = .010; z = N("ShaderNodeMath"); z.operation = "MAXIMUM"; L(k.outputs[0], z.inputs[0]); z.inputs[1].default_value = 0.
    x, y, h = sp.outputs; fade = mul(mul(ramp(h, sim.HI[2] - .10, 1.55), ramp(x, sim.HI[0] - .06, .62)), ramp(x, sim.LO[0] + .04, -.40)); v = N("ShaderNodeVolumeScatter"); v.inputs["Color"].default_value = (.985, .985, .985, 1); v.inputs["Anisotropy"].default_value = .35; L(mul(mul(z.outputs[0], fade), 5.5), v.inputs["Density"]); L(v.outputs[0], N("ShaderNodeOutputMaterial").inputs["Volume"]); return m
class Fryer:
    def __init__(s, A):
        D = A["dir"]; s.gas = A.get("gas", D + "/gas"); s.M = tl.place(); s.body = ds.Body(NIGHT); s.clocks = ds.Clocks(s.body); s.baskets = [ds.Basket(i, D) for i in (0, 1)]; s.oil = [ds.Oil(i) for i in (0, 1)]; s.drops = ds.Drops(); s.fallen = ds.fallen(); s.fog = vapour(); s.vol = None; s.still = s.body.o + s.fallen; s.moving = [o for b in s.baskets for o in b.all] + [q for o in s.oil for q in (o.o, o.foam.o)] + [s.drops.o]
        for o in s.still + [q for o in s.oil for q in (o.o, o.foam.o)] + [s.drops.o]: o.matrix_world = s.M @ o.matrix_world
        for b in s.baskets: [setattr(o, "rotation_mode", "QUATERNION") for o in b.all]
        l = bpy.data.lights.new("lamp", "SPOT"); l.color = (1., .66, .33); l.energy = 330. if NIGHT else 5.; l.shadow_soft_size = .032 * tl.BIG; l.spot_size = math.radians(118); l.spot_blend = .55; s.lamp = bpy.data.objects.new("lamp", l); S.collection.objects.link(s.lamp); s.lamp.location = s.M @ Vector((s.body.bulb_at + [0, 0, -.034]).tolist()); s.lamp.visible_camera = False
    def show(s, clip, k, gas=True):
        S.frame_set(100); [o.show(clip, k) for o in s.oil]; s.drops.show(clip, k)
        for o in s.clocks.show(None, clip, k): o.matrix_world = s.M
        for b in s.baskets:
            for f, e in ((99, -1.), (100, 0.), (101, 1.)):      # the camera's shutter is open for a moment
                for o, m in zip(b.all, b.at(clip, k + e)):
                    l, q, sc = (s.M @ Matrix(m.tolist())).decompose(); o.location, o.scale = l, sc; q = -q if o.rotation_quaternion.dot(q) < 0 else q; o.rotation_quaternion = q; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
        if s.vol: d = s.vol.data; bpy.data.objects.remove(s.vol); bpy.data.volumes.remove(d); s.vol = None
        path = s.gas + "/data/fluid_data_%04d.vdb" % (1 + sim.WARM + act.LOOK + act.when(clip, k))
        if gas and os.path.exists(path): v = bpy.data.volumes.new("gas"); v.filepath = path; v.grids.load(); v.materials.append(s.fog); v.render.space = "OBJECT"; s.vol = bpy.data.objects.new("gas", v); S.collection.objects.link(s.vol); s.vol.matrix_world = s.M @ Matrix.Translation(Vector(sim.LO.tolist()))
def clip_of(n): return ("work", n) if n < act.WORK else ("look", n - act.WORK)
VIEWS = {"close": ((-.75, -2.1, 1.75), (.02, -.05, .90), 34), "top": ((-.25, -1.15, 1.75), (0, -.02, .90), 40), "left": ((-1.9, -1.9, 1.5), (-.10, 0, .62), 38), "front": ((-.3, -2.9, 1.3), (-.05, 0, .62), 32), "basket": ((-.10, -.95, 1.50), (.17, 0, .95), 34)}
def run():
    A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); mode = A.get("mode", "all"); t0 = time.time(); U0, V1, W, H = CORNER; win = (U0, U0 + W / PX, V1 - H / PX, V1); px = float(A.get("px", PX)); spp = int(A.get("spp", 64)); out = A["out"]; yard = [o for o in S.objects]
    if NIGHT: tl.mixed(S, [o for o in yard if o.type == "LIGHT"]); next(n for n in S.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = tl.MIX["sky"]
    k = Fryer(A); x0, y0, x1, y1 = box(); print("AT box", x0, y0, x1 - x0, y1 - y0, "window", win, "feet", tr.spot((0, act.FRONT, 0)), "sign", tr.spot(ds.SIGN.tolist()), flush=True)
    def finish(): S.cycles.max_bounces = 10; S.cycles.glossy_bounces = 6; S.cycles.transmission_bounces = 6; S.cycles.volume_bounces = 1; S.cycles.diffuse_bounces = 3; S.cycles.volume_max_steps = 256; S.render.use_persistent_data = True
    if mode == "plate":
        tr.aim(S, win); tr.film(S, spp, px, win, .006); finish(); S.cycles.denoising_prefilter = "ACCURATE"; k.show("work", 0, gas=False); every = k.still + k.moving + k.clocks.o; lamps = [o for o in S.objects if o.type == "LIGHT"]; ground = k.fallen; b = next(n for n in S.world.node_tree.nodes if n.type == "BACKGROUND"); [setattr(m, "location", m.location) for m in []]
        def dark(): [setattr(o, "hide_render", True) for o in lamps if o is not k.lamp]; [S.world.node_tree.links.remove(l) for l in list(b.inputs[1].links)]; b.inputs[1].default_value = 0.; [setattr(o, "hide_render", True) for o in yard if o.type != "LIGHT" and getattr(o, "lightgroup", "")]
        for name in A.get("only", "empty,plate,still,flame,glow").split(","):
            if os.path.exists(out + name + ".exr") or name == "glow" and not NIGHT: continue
            [setattr(o, "hide_render", name == "empty") for o in every]; k.lamp.hide_render = name in ("empty", "plate", "flame"); S.render.film_transparent = name in ("still", "flame"); [setattr(o, "visible_camera", name not in ("still", "flame") and o.name not in ("stand", "standin")) for o in yard]; [setattr(o, "visible_camera", name in ("still", "flame") and o not in k.moving or name in ("plate", "glow") and o in ground) for o in every]; [setattr(o, "hide_render", name == "still") for o in k.body.flames]
            if name in ("flame", "glow"): dark()
            for m, e in ((k.body.bulb.data.materials[0], 26. if NIGHT else 2.2), *((l.m, None) for l in k.body.leds)):
                q = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]; m["was"] = m.get("was", q.default_value); q.default_value = m["was"] if name in ("still", "glow") else 0.
            t1 = time.time(); tl.exr(S, out + name + ".exr", name not in ("still", "flame"))
            if name in ("still", "flame"): S.render.image_settings.color_mode = "RGBA"
            bpy.ops.render.render(write_still=True); print("picture %s in %.0f s" % (name, time.time() - t1), flush=True)
        return
    S.render.use_motion_blur = True; S.render.motion_blur_shutter = .30
    if mode == "layer":
        w = (U0 + x0 / PX, U0 + x1 / PX, V1 - y1 / PX, V1 - y0 / PX); tr.aim(S, w); tr.film(S, spp, px, w, float(A.get("noise", .012))); S.render.film_transparent = True; [setattr(o, "visible_camera", False) for o in yard]
    elif A.get("view", "game") == "game": tr.aim(S, win); tr.film(S, spp, px, win)
    else: e, t, fov = VIEWS[A["view"]]; cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); S.collection.objects.link(co); S.camera = co; e, t = k.M @ Vector(e), k.M @ Vector(t); co.location = e; co.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler(); cam.angle = math.radians(fov); tr.film(S, spp, px, (0, 1, 0, .9))
    finish(); a, _, b = A["frames"].partition(":"); todo = range(int(a), int(b)) if b else [int(q) for q in a.split(",")]
    for n in todo[::int(A.get("step", 1))]:
        if b and os.path.exists(out + "%03d.exr" % n): continue            # so that it can be stopped and started again
        t1 = time.time(); k.show(*clip_of(n), gas=A.get("gas") != "none"); t2 = time.time()
        if mode == "layer": tl.exr(S, out + "part%s.exr" % a); S.render.image_settings.color_mode = "RGBA"; bpy.ops.render.render(write_still=True); os.replace(out + "part%s.exr" % a, out + "%03d.exr" % n)
        else: S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = 0. if NIGHT else .6; f = S.render.image_settings; f.media_type = "IMAGE"; f.file_format = "PNG"; S.render.filepath = out + "%s%03d.png" % (A.get("name", ""), n); bpy.ops.render.render(write_still=True)
        print("picture %d in %.1f s, %.1f of it posing (%.0f s in all)" % (n, time.time() - t1, t2 - t1, time.time() - t0), flush=True)
if __name__ == "__main__" and "deepfryer_render" in " ".join(sys.argv): run()
