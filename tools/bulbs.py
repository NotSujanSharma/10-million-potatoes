"""The bulbs of the counter at the top of the screen (Parts.Lights): a big pear-shaped lamp with a hairpin filament for every location and a small round one for the way
between two of them. Real glass, photographed twice: switched off by daylight with everything see-through, and in the dark by nothing but its own filament.
blender -b --factory-startup -P tools/bulbs.py -- /tmp/bulbs [OPTIX]   then   python3 tools/bulbs_grade.py /tmp/bulbs ui"""
import bpy, sys, math, os
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; OUT = A[0]; os.makedirs(OUT, exist_ok=True); PX = 100
KINDS = {"big": dict(glass=[(.40, .10), (.41, -.12), (.47, -.42), (.68, -.86), (.92, -1.32), (1., -1.74), (.92, -2.16), (.64, -2.50), (.28, -2.66), (0, -2.69)], cap=.50, high=.86, wide=2.6, top=1.3, low=-2.9, coil=(.34, -.95, -1.95, 5, .024)),
         "small": dict(glass=[(.27, .08), (.28, -.08), (.36, -.24), (.56, -.50), (.66, -.84), (.58, -1.18), (.34, -1.42), (0, -1.50)], cap=.35, high=.62, wide=1.8, top=1.0, low=-1.7, coil=(.20, -.62, -1.02, 3, .026))}
def mat(name, color, rough=.4, metal=0., **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    for n, v in k.items(): b.inputs[n.replace("_", " ")].default_value = v
    return m
def spline(p, n=10):
    p = [Vector((*q, 0)) for q in p]; p = [p[0] * 2 - p[1]] + p + [Vector((-p[-2].x, p[-2].y, 0))]; o = []
    for i in range(1, len(p) - 2):
        for j in range(n): t = j / n; a, b, c, d = p[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [(max(v.x, 0), v.y) for v in o] + [(p[-2].x, p[-2].y)]
def turn(name, prof, m, n=96):
    v = [(r * math.cos(a), r * math.sin(a), z) for r, z in prof for a in [math.tau * k / n for k in range(n)]]; f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(prof) - 1) for k in range(n)]
    d = bpy.data.meshes.new(name); d.from_pydata(v, [], f); o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); d.materials.append(m); d.polygons.foreach_set("use_smooth", [True] * len(d.polygons))
    s = bpy.context.view_layer.objects; s.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.mesh.normals_make_consistent(); bpy.ops.object.mode_set(mode="OBJECT"); o.select_set(False); return o
def wire(name, pts, r, m):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 4; s = c.splines.new("POLY"); s.points.add(len(pts) - 1)
    for q, p in zip(s.points, pts): q.co = (*p, 1)
    c.materials.append(m); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return o
def panel(at, size, power, color):
    l = bpy.data.lights.new("panel", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = power; l.color = color; o = bpy.data.objects.new("panel", l); o.location = at; o.rotation_euler = (Vector((0, 0, -.8)) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o); return o
for kind, K in KINDS.items():
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "CYCLES"; c = S.cycles; c.samples = 768; c.use_denoising = True; c.max_bounces = 24; c.transmission_bounces = 20; c.transparent_max_bounces = 20; c.sample_clamp_indirect = 0; c.blur_glossy = .3
    if len(A) > 1:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = A[1]; p.get_devices()
        for d in p.devices: d.use = d.type == A[1]
        c.device = "GPU"
    glass = bpy.data.materials.new("glass"); glass.use_nodes = True; t = glass.node_tree; t.nodes.clear(); g = t.nodes.new("ShaderNodeBsdfGlass"); g.inputs["Color"].default_value = (1., .955, .87, 1); g.inputs["Roughness"].default_value = 0; g.inputs["IOR"].default_value = 1.46; t.links.new(g.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    o = turn("glass", spline(K["glass"]), glass); s = o.modifiers.new("wall", "SOLIDIFY"); s.thickness = .030; s.offset = -1
    R, H = K["cap"], K["high"]; rib = [(R * (1. if j % 2 else .955), H * (.10 + .55 * j / 12)) for j in range(13)]
    turn("socket", [(R * .80, -.02), (R * 1.03, 0), (R * 1.05, H * .05), (R * 1.03, H * .09)] + rib + [(R * .98, H * .70), (R * .90, H * .84), (R * .62, H * .95), (R * .40, H), (R * .34, H * 1.16), (0, H * 1.18)], mat("bakelite", (.018, .015, .013), .34, Coat_Weight=.4))
    turn("collar", [(R * .84, -.09), (R * .90, -.10), (R * .93, -.05), (R * .90, .0), (R * .80, .01)], mat("brass", (.72, .47, .19), .28, 1.))
    r, z0, z1, n, th = K["coil"]; steel = mat("steel", (.55, .52, .48), .3, 1.); hot = bpy.data.materials.new("filament"); hot.use_nodes = True; b = hot.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.10, .085, .07, 1); b.inputs["Roughness"].default_value = .5; b.inputs["Emission Color"].default_value = (1., .46, .125, 1)
    pts = []       # up and down around the glass rod in the middle, like the lamps of 1900
    for i in range(2 * n + 1):
        a = math.pi * (i / n) - math.pi * .5; hi = z0 if i % 2 == 0 else z1; q = r * (1. if hi == z0 else 1.25); pts.append(Vector((q * math.sin(a) * 1.05, q * math.cos(a) * .8, hi)))
    way = []
    for a, b2 in zip(pts, pts[1:]):
        for j in range(14): u = j / 14; w = u * u * (3 - 2 * u) if .12 < u < .88 else u; way.append(a.lerp(b2, u) + Vector((0, 0, 0)))
    wire("filament", way + [pts[-1]], th, hot); stem = turn("stem", [(.13, .1), (.12, -.2), (.06, -.42), (.045, z1 * .98), (.07, z1 * 1.02), (0, z1 * 1.05)], glass); 
    for p, x in ((pts[0], -.07), (pts[-1], .07)): wire("lead", [Vector((x, 0, .1)), Vector((x, 0, -.35)), p], .014, steel)
    cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.ortho_scale = max(K["wide"], K["top"] - K["low"]); co = bpy.data.objects.new("cam", cam); co.location = (0, -12, (K["top"] + K["low"]) / 2); co.rotation_euler = (math.pi / 2, 0, 0); S.collection.objects.link(co); S.camera = co
    S.render.resolution_x = round(K["wide"] * PX); S.render.resolution_y = round((K["top"] - K["low"]) * PX); S.render.film_transparent = True; c.film_transparent_glass = True; S.render.image_settings.file_format = "OPEN_EXR"; S.render.image_settings.color_mode = "RGBA"; S.view_settings.view_transform = "Raw"
    W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; bg = W.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.55, .62, .75, 1); bg.inputs[1].default_value = .35
    lamps = [panel((-5, -5, 3), (1.4, 4.5), 330, (1, .93, .82)), panel((5.5, -3, 0), (.8, 4), 130, (.75, .85, 1)), panel((0, 5, 5), (5, 2), 160, (1, .9, .8))]
    S.render.filepath = "%s/%s_off.exr" % (OUT, kind); bpy.ops.render.render(write_still=True); print("BULB", kind, "off", flush=True)
    for l in lamps: l.hide_render = True
    bg.inputs[1].default_value = 0.; hot.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 42.; S.render.film_transparent = False; S.render.filepath = "%s/%s_on.exr" % (OUT, kind); bpy.ops.render.render(write_still=True); print("BULB", kind, "on", flush=True)
