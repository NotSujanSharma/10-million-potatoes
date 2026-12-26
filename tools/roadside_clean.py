"""Takes the noise out of the raw pictures of tools/roadside_render.py, one kind of lamp at a time, with the help of colour and shape.
blender -b --factory-startup -P tools/roadside_clean.py -- in=/tmp/a_raw.exr out=/tmp/a      writes /tmp/a_clean.exr, a layer for every group"""
import bpy, sys, time, struct
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); S = bpy.context.scene; t = time.time()
d_ = open(A["in"], "rb").read(4000); k_ = d_.index(b"dataWindow\0box2i\0") + 21; x0, y0, x1, y1 = struct.unpack_from("<4i", d_, k_); SIZE = (x1 - x0 + 1, y1 - y0 + 1)
im = bpy.data.images.load(A["in"]); g = bpy.data.node_groups.new("clean", "CompositorNodeTree"); S.compositing_node_group = g; N = g.nodes.new; L = g.links.new
src = N("CompositorNodeImage"); src.image = im; O = {o.name: o for o in src.outputs if o.enabled}
if A.get("list"): print("PASSES", SIZE, list(O))
out = N("CompositorNodeOutputFile"); out.directory = A["out"].rsplit("/", 1)[0]; out.file_name = A["out"].rsplit("/", 1)[1] + "_clean"; f = out.format
try: f.media_type = "MULTI_LAYER_IMAGE"
except Exception: pass
f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"; f.exr_codec = "ZIP"
def keep(name, kind, sock): out.file_output_items.new(kind, name); L(sock, next(i for i in out.inputs if i.name == name))
for n, o in O.items():
    if n.startswith("Combined_"):
        d = N("CompositorNodeDenoise"); L(o, d.inputs["Image"]); L(O["Denoising Albedo"], d.inputs["Albedo"]); L(O["Denoising Normal"], d.inputs["Normal"]); d.inputs["HDR"].default_value = True; keep(n[9:], "RGBA", d.outputs[0])
keep("albedo", "RGBA", O["Denoising Albedo"]); soft = O["Alpha"]
if A.get("alpha"):      # clouds are see-through in all degrees, and that is noisy as well (tools/heaven.sh)
    d = N("CompositorNodeDenoise"); L(O["Alpha"], d.inputs["Image"]); d.inputs["HDR"].default_value = False; soft = d.outputs[0]
keep("alpha", "FLOAT", soft); keep("dist", "FLOAT", O["Depth"]); keep("wind", "FLOAT", O["wind"])
r = S.render; r.resolution_x, r.resolution_y = SIZE; r.resolution_percentage = 100; r.use_compositing = True; c = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", c); S.collection.objects.link(o); S.camera = o; S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 1; S.cycles.use_denoising = False      # an empty picture; the other engines want a screen
bpy.ops.render.render(write_still=False); print("CLEAN %.0fs" % (time.time() - t))
