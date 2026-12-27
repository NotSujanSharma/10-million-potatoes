"""The light at Timmy's corner of the yard (or Grandma's, with WHO=grandma, or where the frying pan stands, with WHO=pan, or the Tray Kid's, with WHO=kid), so that he can be photographed without loading the whole garden: what is all around him as a panorama,
and the pattern of sun the trees let through, hung as a card across its rays. Baked from yard.blend (tools/backyard.py):
blender -b yard.blend -P tools/timmy_light.py -- out=/tmp/timmy
With NIGHT=road.blend (tools/roadside.py) they are at the roadside instead: open that one. Its lamps come along themselves, there are no leaves, and
tools/roadside_crew.sh is the recipe. MOON=moon.blend (tools/moon.py) and HEAVEN=heaven.blend (tools/heaven.py) work the same way: one sun, nothing in
its way, and tools/far_crew.sh is the recipe. DEVICE=OPTIX, CUDA, HIP or ONEAPI does everything on a graphics card."""
import bpy, math, sys, os
NIGHT, MOON, HEAVEN = (os.environ.get(k) for k in ("NIGHT", "MOON", "HEAVEN")); FAR = MOON or HEAVEN
from mathutils import Vector, Matrix
PLACES = {"timmy": ((-4.2, 2.2, 0), .061, (.6, -.2, 1.)), "grandma": ((2.75, 2.25, 0), -.42, (.3, -.1, 1.1)), "pan": ((-1.5, 6.0, 0), 0., (.2, 0., .9)), "kid": ((4.2, .12, 0), 0., (.6, -.2, 1.3)), "deepfryer": ((7.70, 3.62, 0), .02, (.3, 0., 1.))};
if NIGHT: PLACES["pan"] = ((-1.5, 5.0, 0), 0., (.2, 0., .9))      # the grass begins behind it
PLACES["cart"] = ((5.85, 6.15, 0) if NIGHT else (5.60, 6.60, 0) if MOON else (6.25, 7.90, 0) if HEAVEN else (6.55, 9.30, 0), .12, (0., 0., 1.))      # the Fry Cart stands further back, in the gap behind the Tray Kid: on the lawn, on the edge of the gravel, clear of a crater, before the balustrade
WHO = os.environ.get("WHO", "timmy"); AT, TURN, OFF = PLACES[WHO]; AT = Vector(AT); BIG = {"kid": 1.85, "cart": 1.80}.get(WHO, 1.35 * 1.5)                     # where his stool stands, which way he looks, and how big: people here are bigger than life
# how much of the picture each of them takes up out there: left, top (in tangents), width, height (in dots at full size). The sun stands low, so shadows are long: to the right on the Moon, to the left in heaven
CORNERS = {"timmy": (-.690, .170, 1808, 864), "grandma": (-.095, .175, 1680, 704), "pan": (-.300, .200, 848, 608), "deepfryer": (.240, .325, 1480, 1116)} if MOON else {"timmy": (-1.150, .170, 2488, 864), "grandma": (-.560, .175, 2088, 848), "pan": (-.460, .200, 1032, 608), "deepfryer": (-.060, .325, 1784, 1116)} if HEAVEN else {}
EL, AZ = (math.radians(a) for a in ((24, -79) if MOON else (23, 114) if HEAVEN else (36, -70))); T = Vector((-math.sin(AZ) * math.cos(EL), math.cos(AZ) * math.cos(EL), -math.sin(EL)))     # the way the sun's rays go, as in backyard.py
U = Vector((T.y, -T.x, 0)).normalized(); V = U.cross(T); V = V if V.z > 0 else -V; X = V.cross(-T); SIZE = 14.; MID = AT + Vector(OFF); CARD = MID - T * 3.4
SUN = (5.8, (1., .965, .915), math.radians(.53)) if MOON else (7., (.67, .4484, .2233), math.radians(.8)) if HEAVEN else (4.6, (1., .865, .69), math.radians(.6))      # as in moon.py; as in heaven_light.py, times LIGHT["sun"] of heaven_grade.py
def cycles(S, spp, w, h, bounces=6, threads=11):
    r, c = S.render, S.cycles; r.engine = "CYCLES"; c.device = "CPU"; r.threads_mode = "FIXED"; r.threads = threads; c.samples = spp; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = bounces; c.diffuse_bounces = min(4, bounces); c.sample_clamp_indirect = 6; c.caustics_reflective = c.caustics_refractive = False; c.use_auto_tile = False; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    if os.environ.get("DEVICE"): sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import roadside_device; roadside_device.use(S, threads); c.use_light_tree = True; c.denoising_use_gpu = True
def exr(S, path, layers=False):
    f = S.render.image_settings
    try: f.media_type = "MULTI_LAYER_IMAGE" if layers else "IMAGE"
    except Exception: pass
    f.file_format = "OPEN_EXR_MULTILAYER" if layers else "OPEN_EXR"; f.color_depth = "16"; f.exr_codec = "ZIP"; S.render.filepath = path
def block(S, name, col, at, size):
    me = bpy.data.meshes.new(name); me.from_pydata([[at[k] + s[k] * size[k] / 2 for k in range(3)] for s in [(i, j, k) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); m = bpy.data.materials.new(name); next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*col, 1); me.materials.append(m); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o
def stage(S):     # what the game puts next to him, in its own colours
    s = bpy.data.objects.get("stand"); s and setattr(s, "hide_render", True); return [block(S, "top", (.29, .29, .22), (0, -4.25, .25), (20, 4.4, .5)), block(S, "belt", (.04, .09, .08), (0, -.72, .26), (10, .55, .12))]      # the stage with the machines is at the far end: World.YARD_STAGE

MIX = dict(sky=2.6, lamps=1.45, neon=1., arrow=1., bulbs=1.5, station=1., far=1., moon=1.25)       # as in tools/roadside_grade.py
def mixed(S, lights):      # the lamps of the road, as bright against each other as in the finished picture
    for l in {o.data.name: (o.data, o.lightgroup) for o in lights}.values(): l[0].energy *= MIX.get(l[1], 1.)
def bake_night(out):
    S = bpy.context.scene; mixed(S, [o for o in S.objects if o.type == "LIGHT"]); next(n for n in S.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = MIX["sky"]; S.objects["stand"].visible_camera = True
    cam = bpy.data.cameras.new("spot"); co = bpy.data.objects.new("spot", cam); S.collection.objects.link(co); S.camera = co; cam.clip_end = 6000; S.view_settings.view_transform = "Standard"; cycles(S, 256, 1024, 512); S.cycles.use_denoising = True; S.cycles.denoiser = "OPENIMAGEDENOISE"; cam.type = "PANO"; cam.panorama_type = "EQUIRECTANGULAR"
    co.location = AT + Vector((0, 0, .78 * BIG)); co.rotation_euler = (math.pi / 2, 0, 0); exr(S, out + "/pano.exr"); bpy.ops.render.render(write_still=True); print("panorama", flush=True)
def hang_night(S, folder, ground):
    """The road as a panorama, and its lamps where they really are."""
    w = bpy.data.worlds.new("pano"); S.world = w; nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; e = N("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(folder + "/pano.exr"); e.image.colorspace_settings.name = "Linear Rec.709"; m = N("ShaderNodeMapping"); m.inputs["Rotation"].default_value = (0, 0, -math.pi / 2); L(N("ShaderNodeTexCoord").outputs["Generated"], m.inputs[0]); L(m.outputs[0], e.inputs[0])
    k = N("ShaderNodeVectorMath"); k.operation = "MINIMUM"; k.inputs[1].default_value = (2.5,) * 3; L(e.outputs[0], k.inputs[0]); b = N("ShaderNodeBackground"); L(k.outputs[0], b.inputs[0]); L(b.outputs[0], N("ShaderNodeOutputWorld").inputs[0])      # what shines is only seen: its light comes from the lamp
    with bpy.data.libraries.load(NIGHT) as (a, b): b.objects = [n for n in a.objects if n.split(".")[0] in ("moon", "lamps", "neon", "arrow", "bulbs")]
    lights = [o for o in b.objects if o and o.type == "LIGHT"]; [S.collection.objects.link(o) for o in lights]; mixed(S, lights)
    if ground: g = block(S, "patio", (.105, .092, .078), (AT.x, AT.y, -.25), (11, 11, .5)); g.visible_camera = False
def balance(S):      # the open place, its lamps as bright against each other as in the finished picture
    if NIGHT: mixed(S, [o for o in S.objects if o.type == "LIGHT" and o.name[:4] != "fire"]); next(n for n in S.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = MIX["sky"]
    if HEAVEN:       # LIGHT in tools/heaven_grade.py
        for o in S.objects:
            if o.type == "LIGHT" and o.lightgroup in ("sun", "glory"): k = {"sun": (.67, .59, .475), "glory": (.72, .62, .48)}[o.lightgroup]; o.data.color = [a * b for a, b in zip(o.data.color, k)]
        t = S.world.node_tree; b = next(n for n in t.nodes if n.type == "BACKGROUND"); l = b.inputs[0].links[0]; m = t.nodes.new("ShaderNodeVectorMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = (.80, .665, .545); q = l.from_socket; t.links.remove(l); t.links.new(q, m.inputs[0]); t.links.new(m.outputs[0], b.inputs[0])
def glows(o): return bool(o.type != "LIGHT" and (NIGHT and o.lightgroup or MOON and any(m and m.name.startswith(("lamp", "blink")) for m in getattr(o.data, "materials", None) or ())))      # things that shine by themselves
def bake_far(out):
    """What is all round them on the Moon or in heaven, but for the sun, which comes along by itself."""
    S = bpy.context.scene; balance(S); s = S.objects.get("stand")
    if s: s.visible_camera = True
    else: stage(S)
    cam = bpy.data.cameras.new("spot"); co = bpy.data.objects.new("spot", cam); S.collection.objects.link(co); S.camera = co; cam.clip_end = 90000; cam.clip_start = .05; S.view_settings.view_transform = "Standard"; cycles(S, 256, 1024, 512); S.render.film_transparent = False; S.cycles.use_denoising = True; S.cycles.denoiser = "OPENIMAGEDENOISE"; cam.type = "PANO"; cam.panorama_type = "EQUIRECTANGULAR"
    co.location = AT + Vector((0, 0, .78 * BIG)); co.rotation_euler = (math.pi / 2, 0, 0); exr(S, out + "/pano.exr"); bpy.ops.render.render(write_still=True); print("panorama", flush=True)
def hang_far(S, folder, ground):
    w = bpy.data.worlds.new("pano"); S.world = w; nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; e = N("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(folder + "/pano.exr"); e.image.colorspace_settings.name = "Linear Rec.709"; m = N("ShaderNodeMapping"); m.inputs["Rotation"].default_value = (0, 0, -math.pi / 2); L(N("ShaderNodeTexCoord").outputs["Generated"], m.inputs[0]); L(m.outputs[0], e.inputs[0]); b = N("ShaderNodeBackground"); L(e.outputs[0], b.inputs[0]); L(b.outputs[0], N("ShaderNodeOutputWorld").inputs[0])
    l = bpy.data.lights.new("sun", "SUN"); l.energy, l.color, l.angle = SUN; o = bpy.data.objects.new("sun", l); o.rotation_euler = T.to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
    if ground: g = block(S, "patio", (.42, .40, .37) if MOON else (.80, .75, .66), (AT.x, AT.y, -.25), (11, 11, .5)); g.visible_camera = False
    if MOON and WHO == "timmy":      # the oxygen bottles next to him keep the sun off his feet
        with bpy.data.libraries.load(MOON) as (a, b): b.objects = [n for n in a.objects if n.startswith("tanks")]
        for q in b.objects: S.collection.objects.link(q); [setattr(q, "visible_" + v, False) for v in ("camera", "diffuse", "glossy")]
def helmet(at, r, low):
    """On the Moon everybody wears a bowl of glass: its middle, how big it is, and how far down it reaches, in the space of the figure. A ring of steel closes it."""
    import timmy_set as ts
    m = bpy.data.materials.new("bowl"); t = m.node_tree; t.nodes.clear(); N = t.nodes.new; tr = N("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (.965, .98, .985, 1); gl = N("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .015; f = N("ShaderNodeFresnel"); mx = N("ShaderNodeMixShader"); t.links.new(f.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(gl.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], N("ShaderNodeOutputMaterial").inputs[0])
    i = N("ShaderNodeMapRange"); i.inputs[3].default_value = 1.33; i.inputs[4].default_value = 1 / 1.33; t.links.new(N("ShaderNodeNewGeometry").outputs["Backfacing"], i.inputs[0]); t.links.new(i.outputs[0], f.inputs[0])      # thin glass: seen from inside it is no thicker than from outside
    end = math.acos(max(-1., (low - at[2]) / r)); bowl = ts.Shape().lathe([(max(1e-4, r * math.sin(a)), r * math.cos(a)) for a in [end * i / 40 for i in range(41)]], 72, at).make("bowl", m, True, 180); k = r * math.sin(end); ring = ts.Shape().lathe([(k + .010 * math.cos(a), low - at[2] + .013 * math.sin(a)) for a in [2 * math.pi * i / 14 for i in range(15)]], 64, at).make("ring", ts.metal("ring", (.72, .73, .75), .22, .15)); return [bowl, ring]
def bake(out):
    if NIGHT: return bake_night(out)
    if FAR: return bake_far(out)
    S = bpy.context.scene; stage(S); cam = bpy.data.cameras.new("spot"); co = bpy.data.objects.new("spot", cam); S.collection.objects.link(co); S.camera = co; cam.clip_end = 400; S.view_settings.view_transform = "Standard"
    cycles(S, 80, 1024, 512); S.cycles.use_denoising = True; S.cycles.denoiser = "OPENIMAGEDENOISE"; cam.type = "PANO"; cam.panorama_type = "EQUIRECTANGULAR"; co.location = AT + Vector((0, 0, .78 * BIG)); co.rotation_euler = (math.pi / 2, 0, 0); exr(S, out + "/pano.exr"); bpy.ops.render.render(write_still=True); print("panorama", flush=True)
    tree = {q.name for q in bpy.data.collections} & {"linden", "oak", "maple", "birch", "spruce"}
    for o in S.objects: o.hide_render = not (o.type == "LIGHT" or o == co or (o.instance_collection and o.instance_collection.name in tree))
    me = bpy.data.meshes.new("card"); me.from_pydata([CARD + X * i * SIZE + V * j * SIZE for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new("card"); m.node_tree.nodes.clear(); q = m.node_tree.nodes.new("ShaderNodeBsdfDiffuse"); q.inputs[0].default_value = (1, 1, 1, 1); m.node_tree.links.new(q.outputs[0], m.node_tree.nodes.new("ShaderNodeOutputMaterial").inputs[0]); me.materials.append(m); S.collection.objects.link(bpy.data.objects.new("card", me))
    nt = S.world.node_tree; [nt.links.remove(l) for l in list(nt.links) if l.to_node.type == "BACKGROUND"]; nt.nodes["Background"].inputs[1].default_value = 0.
    R = -T; co.matrix_world = Matrix(((X.x, V.x, R.x, 0), (X.y, V.y, R.y, 0), (X.z, V.z, R.z, 0), (0, 0, 0, 1))); co.location = CARD - T * .02; cam.type = "ORTHO"; cam.ortho_scale = SIZE; cam.clip_start = .001; cycles(S, 48, 1536, 1536, 0); exr(S, out + "/gobo.exr"); bpy.ops.render.render(write_still=True); print("sun through the trees", flush=True)

def hang(S, folder, ground=(.27, .25, .21)):
    """The same light in an empty scene."""
    if NIGHT: return hang_night(S, folder, ground)
    if FAR: return hang_far(S, folder, ground)
    w = bpy.data.worlds.new("pano"); S.world = w; nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; e = N("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(folder + "/pano.exr"); e.image.colorspace_settings.name = "Linear Rec.709"; m = N("ShaderNodeMapping"); m.inputs["Rotation"].default_value = (0, 0, -math.pi / 2); L(N("ShaderNodeTexCoord").outputs["Generated"], m.inputs[0]); L(m.outputs[0], e.inputs[0]); b = N("ShaderNodeBackground"); L(e.outputs[0], b.inputs[0]); L(b.outputs[0], N("ShaderNodeOutputWorld").inputs[0])
    l = bpy.data.lights.new("sun", "SUN"); l.energy, l.color, l.angle = SUN; o = bpy.data.objects.new("sun", l); o.rotation_euler = T.to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
    me = bpy.data.meshes.new("leaves"); me.from_pydata([CARD + X * i * SIZE / 2 + V * j * SIZE / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; m = bpy.data.materials.new("leaves"); nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    i = N("ShaderNodeTexImage"); i.image = bpy.data.images.load(folder + "/gobo.exr"); i.image.colorspace_settings.name = "Non-Color"; i.extension = "EXTEND"; q = N("ShaderNodeSeparateColor"); L(i.outputs[0], q.inputs[0]); k = N("ShaderNodeMath"); k.operation = "DIVIDE"; k.inputs[1].default_value = SUN[0] / math.pi; L(q.outputs[0], k.inputs[0]); t = N("ShaderNodeBsdfTransparent"); L(k.outputs[0], t.inputs[0]); L(t.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); me.materials.append(m); o = bpy.data.objects.new("leaves", me); S.collection.objects.link(o)
    for a in ("camera", "diffuse", "glossy", "transmission", "volume_scatter"): setattr(o, "visible_" + a, False)
    if ground: g = block(S, "patio", ground, (AT.x, AT.y, -.25), (11, 11, .5)); g.visible_camera = False
def place(): return Matrix.LocRotScale(AT, Matrix.Rotation(TURN, 3, "Z"), Vector((BIG,) * 3))
if __name__ == "__main__" and "timmy_light" in " ".join(sys.argv): bake(dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:])["out"])
