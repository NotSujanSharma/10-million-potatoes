"""The sea of clouds round heaven, the last location, at its true size: forty kilometres of it, seen from exactly where the game's camera stands.
blender -b --factory-startup -P tools/heaven_sky.py -- clouds=<folder of tools/heaven_clouds.py> out=/tmp/a win=-1.,1.,-0.26,0.78 px=300 spp=64 [pano=1024] [png=1]
strips=... (see heaven_light.py) takes four pictures of each: near, mid, far and the sky alone. Only what lies in that range is seen, though everything goes on throwing
light and shadow; tools/heaven_grade.py puts air between the ranges.
pano: a view all round from the terrace instead, which lights everything that stands on it (tools/heaven.py) and is mirrored in the game."""
import bpy, sys, os, math, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from yard_lib import *; import roadside_device; from heaven_light import *
A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:]); D = A["clouds"]; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; rng = np.random.default_rng(12)
BANDS = dict(near=(0, 3600), mid=(3600, 11000), far=(11000, 1e9), sky=(-1, -1)); THINGS = []; PANO = "pano" in A

# ------------------------------------------------------------------ clouds
def droplets(name, k, g):
    m = Mat(name); v = m.n("VolumePrincipled", Color=(1., .9985, .996), Density=k, Anisotropy=g); v.inputs["Density Attribute"].default_value = "density"; m.t.links.new(v.outputs[0], m.out.inputs["Volume"]); return m.m
M_sea, M_tower, M_heap = droplets("sea", .050, .35), droplets("tower", .055, .35), droplets("heap", .075, .35); VOL = {}
def cloud(n, mat, x, y, z, turn=0., s=1.):
    if n not in VOL: VOL[n] = bpy.data.volumes.new(n); VOL[n].filepath = os.path.abspath("%s/%s.vdb" % (D, n)); VOL[n].materials.append(mat)
    o = link(bpy.data.objects.new(n, VOL[n])); o.location = (x, y, z); o.rotation_euler.z = turn; o.scale = (s, s, s) if np.ndim(s) == 0 else s; d = math.hypot(x - EYE[0], y - EYE[1]); THINGS.append((d, o)); return o
def polar(az, d): return EYE[0] + math.sin(math.radians(az)) * d, EYE[1] + math.cos(math.radians(az)) * d
SEA, W = -760., 6000.
for i in range(-6, 7):
    for j in range(-2, 7):
        x, y = i * W + 700, j * W + 2600; az = math.degrees(math.atan2(x, y)); d = math.hypot(x, y)
        if d < 9500 or (abs(az) < 74 and d < 40000 and not PANO): cloud("sea", M_sea, x, y, SEA)
# az, km, which, how big, turned, how deep it stands
TOWERS = [(31, 7.4, "a", 1.05, .3, -640), (43, 10.5, "b", 1.35, .3, -640), (20, 13., "b", 1.3, 2.9, -660), (-38, 7.6, "b", 1.0, .2, -640), (-25, 11.5, "a", 1.35, 2.2, -660), (-9, 9.5, "b", 1.1, 3.4, -680), (4, 14.5, "a", 1.6, 1.1, -700), (-53, 10., "a", 1.3, 4., -660), (57, 9., "a", 1.15, 5., -660),
    (12, 19., "b", 1.7, .2, -700), (-32, 20., "b", 1.8, 3.0, -700), (36, 19., "a", 1.9, 2.6, -700), (-16, 22., "a", 2.1, 5.2, -700), (27, 27., "b", 2.2, 3.3, -700), (-2, 27., "b", 2.3, .2, -700), (-45, 23., "a", 2., 3.1, -700), (49, 25., "b", 2.2, 3.3, -700), (-23, 31., "b", 2.6, .1, -700), (18, 33., "a", 2.8, 1.9, -700), (41, 34., "b", 2.6, 3., -700), (-38, 34., "b", 2.7, .3, -700), (6, 36., "b", 2.7, 3.2, -700)]
for az, km, k, s, t, z in TOWERS: x, y = polar(az, km * 1000); cloud("tower_" + k, M_tower, x, y, z, t, s)
if PANO:
    for az, km, k, s, t in ((100, 7, "a", 1., 1.), (140, 9, "b", 1.2, 2.), (180, 8, "a", 1.1, 3.), (-140, 8, "b", 1.1, 4.), (-95, 7.5, "a", 1.1, 5.)): x, y = polar(az, km * 1000); cloud("tower_" + k, M_tower, x, y, -600, t, s)
# az, metres, which, how big, turned, how deep
HEAPS = [(31, 1500, "a", .62, .6, -410), (43, 2100, "b", .80, 2.4, -440), (21, 2500, "b", .75, .3, -420), (-33, 1700, "b", .62, 3.4, -410), (-45, 1900, "a", .75, 1.9, -420), (-22, 2700, "a", .85, 5.1, -440), (-2, 2300, "b", .8, .8, -440), (9, 3100, "a", .9, 4., -440), (52, 1700, "a", .7, 3.1, -420), (-56, 2300, "b", .9, .4, -440), (35, 3300, "a", 1., 1.2, -440), (-36, 3300, "b", 1., 2.2, -440), (27, 4800, "a", 1.2, 2.9, -460), (40, 5600, "b", 1.35, 5.6, -460), (-28, 5200, "b", 1.3, 1.1, -460), (-14, 4600, "a", 1.2, .1, -460), (15, 6200, "b", 1.4, 4.4, -460), (48, 6800, "a", 1.5, .9, -480), (-48, 5600, "a", 1.4, 2.7, -480), (3, 7200, "a", 1.5, 3.7, -480)]
for az, d, k, s, t, z in HEAPS: x, y = polar(az, d); cloud("heap_" + k, M_heap, x, y, z, t, s)

# ------------------------------------------------------------------ and what stands on them
def city(at, turn, k, seed):
    """Domes, towers and colonnades of white marble and gold, some four hundred metres high: seen from so far away, only their shape counts."""
    r = np.random.default_rng(seed); h, g = Heap(), Heap(); h.xf = g.xf = (np.array(Matrix.Rotation(turn, 3, "Z")) * k, at)
    def ring(x, y, z, rad, high, n, th): a = np.arange(n) * 2 * PI / n; [h.tube([(x + math.cos(q) * rad, y + math.sin(q) * rad, z), (x + math.cos(q) * rad, y + math.sin(q) * rad, z + high)], th, 6, cap=False) for q in a]
    def dome(x, y, z, rad, drum, gold=False, n=20):
        h.lathe([(rad * 1.16, z), (rad * 1.16, z + drum * .08), (rad * .90, z + drum * .08), (rad * .90, z + drum * .84), (rad * 1.12, z + drum * .86), (rad * 1.14, z + drum), (rad * 1.0, z + drum * 1.03)], (x, y, 0), 48); ring(x, y, z + drum * .08, rad * 1.04, drum * .78, n, rad * .055); t = np.linspace(0, PI / 2 * .93, 14); z1 = z + drum * 1.03; (g if gold else h).lathe([(rad * .98 * math.cos(q), z1 + rad * 1.12 * math.sin(q)) for q in t], (x, y, 0), 48)
        for i in range(16): a = i * PI / 8; g.tube([(x + math.cos(a) * rad * 1.0 * math.cos(q), y + math.sin(a) * rad * 1.0 * math.cos(q), z1 + rad * 1.14 * math.sin(q)) for q in t], rad * .022, 5, cap=False)
        top = z1 + rad * 1.10; h.lathe([(rad * .17, 0), (rad * .17, rad * .34), (rad * .21, rad * .36), (rad * .21, rad * .40)], (x, y, top), 20); g.lathe([(rad * .19, rad * .40), (rad * .15, rad * .56), (rad * .05, rad * .68), (rad * .03, rad * 1.05), (0, rad * 1.1)], (x, y, top), 16); return top + rad * 1.1
    def tower(x, y, z, w, high): h.box((w, w, high), (x, y, z + high / 2), bev=1.); [h.box((w * 1.25, w * 1.25, w * .22), (x, y, z + high * q), bev=1.) for q in (.55, .78, 1.)]; ring(x, y, z + high, w * .46, w * 1.1, 8, w * .07); h.lathe([(w * .6, w * 1.1), (w * .6, w * 1.3)], (x, y, z + high), 16); g.lathe([(w * .56, w * 1.3), (w * .40, w * 1.9), (w * .12, w * 3.2), (0, w * 4.6)], (x, y, z + high), 16)
    for z, rad, high, n in ((-60, 290, 80, 72), (20, 215, 62, 56), (82, 150, 48, 40)): h.lathe([(rad * 1.03, z), (rad * 1.03, z + 5), (rad * .93, z + 5), (rad * .93, z + high * .84), (rad * 1.02, z + high * .86), (rad * 1.03, z + high), (rad * .3, z + high + 1)], (0, 0, 0), 96); ring(0, 0, z + 5, rad * .985, high * .80, n, 3.4)
    dome(0, 0, 130, 78, 74, n=28); [dome(math.cos(a) * 112, math.sin(a) * 112, 128, 28, 34, True, 14) for a in np.arange(4) * PI / 2 + PI / 4]; [dome(math.cos(a) * 182, math.sin(a) * 182, 80, 24, 28, i % 2 == 0, 12) for i, a in enumerate(np.arange(8) * PI / 4 + .2)]
    for i, a in enumerate(np.arange(6) * PI / 3 + .1): tower(math.cos(a) * 246, math.sin(a) * 246, 20, 20 + 4 * (i % 3), 120 + 46 * ((i * 2) % 3))
    for i in range(26): a, q = r.uniform(0, 2 * PI), r.uniform(300, 470); b, c_, d = r.uniform(26, 60, 3); hh = r.uniform(40, 120); x, y = math.cos(a) * q, math.sin(a) * q; h.box((b, c_, hh + 80), (x, y, -80 + hh / 2), (0, 0, a), 1.); [dome(x, y, hh - 42, min(b, c_) * .36, 14, i % 4 == 0, 10) if i % 2 else h.box((b * 1.1, c_ * 1.1, 5), (x, y, hh - 38), (0, 0, a), 1.)]
    d = math.hypot(at[0] - EYE[0], at[1] - EYE[1])
    THINGS.extend((d, o) for o in (h.put("city", CITY, False), g.put("citygold", GOLD, True)))
CITY = plain("city", "f3e9da", .55); GOLD = plain("citygold", "e2a840", .32, Metallic=1.)
if "nocity" not in A: x, y = polar(41.0, 4700); city((x, y, -165.), .3, 1.0, 1); x, y = polar(-25., 8600); city((x, y, -190.), 1., 1.35, 2)
for az, d, k, s, t, z in ((41, 4350, "b", 1.15, .9, -640), (44.5, 4700, "a", 1.1, 2., -660), (37.5, 4800, "b", 1.2, 3., -650), (-25, 8100, "b", 2.1, .5, -900)): x, y = polar(az, d); cloud("heap_" + k, M_heap, x, y, z, t, s)

if not PANO:      # nobody sees what lies behind the terrace of tools/heaven.py: no need to look there
    h = Heap(); h.lathe([(0, -.04), (13.2, -.04)], (.8, -.5, 0), 96); o = h.put("terrace", plain("terrace", "ffffff")); o.is_holdout = True; o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_volume_scatter = False
for g in ("sun", "sky"): S.view_layers[0].lightgroups.add(name=g)
sunlight(S, "sun"); sky_world(S).lightgroup = "sky"
# ------------------------------------------------------------------ picture
r, c = S.render, S.cycles; roadside_device.use(S); b = int(A.get("bounces", 40)); c.max_bounces = b; c.volume_bounces = b; c.diffuse_bounces = 3; c.transparent_max_bounces = 32; c.sample_clamp_indirect = 8
def only(band):
    r.film_transparent = band != "sky"; near, far = BANDS[band]
    for d, o in THINGS: o.visible_camera = near <= d < far
if "strips" in A: strips(S, A, A.get("bands", "near,mid,far,sky").split(","), only); sys.exit()
cam = camera(S, list(map(float, A.get("win", "-1.,1.,-0.26,0.78").split(","))), float(A.get("px", 300)))
if PANO: cam.type = "PANO"; cam.panorama_type = "EQUIRECTANGULAR"; r.resolution_x = int(A["pano"]); r.resolution_y = r.resolution_x // 2; S.camera.location = (1.6, 4., 2.); S.camera.rotation_euler = (PI / 2, 0, 0)
shoot(S, A, A["out"])
