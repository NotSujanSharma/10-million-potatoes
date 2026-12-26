"""The light at Timmy's corner of the yard (or Grandma's, with WHO=grandma, or where the frying pan stands, with WHO=pan, or the Tray Kid's, with WHO=kid), so that he can be photographed without loading the whole garden: what is all around him as a panorama,
and the pattern of sun the trees let through, hung as a card across its rays. Baked from yard.blend (tools/backyard.py):
blender -b yard.blend -P tools/timmy_light.py -- out=/tmp/timmy
With NIGHT=road.blend (tools/roadside.py) they are at the roadside instead: open that one. Its lamps come along themselves, there are no leaves, and
tools/roadside_crew.sh is the recipe. DEVICE=OPTIX, CUDA, HIP or ONEAPI does everything on a graphics card."""
import bpy, math, sys, os
NIGHT = os.environ.get("NIGHT")
from mathutils import Vector, Matrix
PLACES = {"timmy": ((-4.2, 2.2, 0), .061, (.6, -.2, 1.)), "grandma": ((2.75, 2.25, 0), -.42, (.3, -.1, 1.1)), "pan": ((-1.5, 6.0, 0), 0., (.2, 0., .9)), "kid": ((4.2, .12, 0), 0., (.6, -.2, 1.3)), "deepfryer": ((7.70, 3.62, 0), .02, (.3, 0., 1.))};
if NIGHT: PLACES["pan"] = ((-1.5, 5.0, 0), 0., (.2, 0., .9))      # the grass begins behind it
AT, TURN, OFF = PLACES[os.environ.get("WHO", "timmy")]; AT = Vector(AT); BIG = 1.85 if os.environ.get("WHO") == "kid" else 1.35 * 1.5                     # where his stool stands, which way he looks, and how big: people here are bigger than life
EL, AZ = math.radians(36), math.radians(-70); T = Vector((-math.sin(AZ) * math.cos(EL), math.cos(AZ) * math.cos(EL), -math.sin(EL)))     # the way the sun's rays go, as in backyard.py
U = Vector((T.y, -T.x, 0)).normalized(); V = U.cross(T); V = V if V.z > 0 else -V; X = V.cross(-T); SIZE = 14.; MID = AT + Vector(OFF); CARD = MID - T * 3.4
SUN = (4.6, (1., .865, .69), math.radians(.6))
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
    s = bpy.data.objects.get("stand"); s.hide_render = True; return [block(S, "top", (.29, .29, .22), (0, -4.25, .25), (20, 4.4, .5)), block(S, "belt", (.04, .09, .08), (0, -.72, .26), (10, .55, .12))]      # the stage with the machines is at the far end: World.YARD_STAGE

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
def bake(out):
    if NIGHT: return bake_night(out)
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
    w = bpy.data.worlds.new("pano"); S.world = w; nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; e = N("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(folder + "/pano.exr"); e.image.colorspace_settings.name = "Linear Rec.709"; m = N("ShaderNodeMapping"); m.inputs["Rotation"].default_value = (0, 0, -math.pi / 2); L(N("ShaderNodeTexCoord").outputs["Generated"], m.inputs[0]); L(m.outputs[0], e.inputs[0]); b = N("ShaderNodeBackground"); L(e.outputs[0], b.inputs[0]); L(b.outputs[0], N("ShaderNodeOutputWorld").inputs[0])
    l = bpy.data.lights.new("sun", "SUN"); l.energy, l.color, l.angle = SUN; o = bpy.data.objects.new("sun", l); o.rotation_euler = T.to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
    me = bpy.data.meshes.new("leaves"); me.from_pydata([CARD + X * i * SIZE / 2 + V * j * SIZE / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; m = bpy.data.materials.new("leaves"); nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    i = N("ShaderNodeTexImage"); i.image = bpy.data.images.load(folder + "/gobo.exr"); i.image.colorspace_settings.name = "Non-Color"; i.extension = "EXTEND"; q = N("ShaderNodeSeparateColor"); L(i.outputs[0], q.inputs[0]); k = N("ShaderNodeMath"); k.operation = "DIVIDE"; k.inputs[1].default_value = SUN[0] / math.pi; L(q.outputs[0], k.inputs[0]); t = N("ShaderNodeBsdfTransparent"); L(k.outputs[0], t.inputs[0]); L(t.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); me.materials.append(m); o = bpy.data.objects.new("leaves", me); S.collection.objects.link(o)
    for a in ("camera", "diffuse", "glossy", "transmission", "volume_scatter"): setattr(o, "visible_" + a, False)
    if ground: g = block(S, "patio", ground, (AT.x, AT.y, -.25), (11, 11, .5)); g.visible_camera = False
def place(): return Matrix.LocRotScale(AT, Matrix.Rotation(TURN, 3, "Z"), Vector((BIG,) * 3))
if __name__ == "__main__" and "timmy_light" in " ".join(sys.argv): bake(dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:])["out"])
