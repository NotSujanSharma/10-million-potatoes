"""Mare Frittatis, the sixth location: a place on the Moon, path-traced from exactly where the game's camera stands (tools/moon.sh is the recipe).
One hard sun, no air, black sky: whatever is not in the sun gets only what the ground throws back.
blender -b --factory-startup -P tools/moon.py -- in=<scans> ground=<folder of tools/moon_ground.py> save=/tmp/moon.blend [skip=rocks,lander]"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from yard_lib import *
ARG = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:] if "=" in a); IN = os.path.abspath(ARG["in"])
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
EYE = np.array([1.65, -9.75, 5.35]); V3 = lambda *a: np.array(a, float); U3 = lambda a, b, n: R.uniform(a, b, n)
LANDER, ROVER, GREEN = (-15.5, 24.), (-7.6, 6.6), (20.7, 20.4)                          # as in tools/moon_ground.py
NEARS, FARS = (np.load("%s/%s.npy" % (ARG["ground"], n)) for n in ("near", "far"))

def ground_at(x, y):
    """How high the ground is there, and which way it faces."""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); d = y - EYE[1]; z = np.zeros(len(x))
    for G, m in ((NEARS, d < 59.), (FARS, d >= 59.)):
        Y = G[1][:, 0] - EYE[1]; s = (G[0][0] - EYE[0]) / Y[0]; i = np.clip(np.searchsorted(Y, d) - 1, 0, len(Y) - 2); u = (x - EYE[0]) / np.maximum(d, .1); j = np.clip((u - s[0]) / (s[1] - s[0]), 0, len(s) - 1.001); f = np.clip((d - Y[i]) / (Y[i + 1] - Y[i]), 0, 1); k = j.astype(int); g = j - k
        q = (G[2][i, k] * (1 - g) + G[2][i, k + 1] * g) * (1 - f) + (G[2][i + 1, k] * (1 - g) + G[2][i + 1, k + 1] * g) * f; z = np.where(m, q, z)
    return z
from moon_way import WAY
def on(x, y): return float(ground_at(x, y)[0])

# ================================================================== surfaces
def image(name, raw=False): im = bpy.data.images.load("%s/tex/%s" % (IN, name), check_existing=True); im.colorspace_settings.name = "Non-Color" if raw else "sRGB"; return im
def tex(m, name, v, raw=False): return m.n("TexImage", {"image": image(name, raw), "interpolation": "Linear"}, Vector=v).outputs[0]
def flat(m, k, turn=0.): return m.n("Mapping", {"vector_type": "POINT"}, Vector=m.pos(), Scale=(k, k, k), Rotation=(0, 0, turn)).outputs[0]
SOIL = "b0aca5"
def soil_colour(m):
    """Regolith: the scans, two of them so that they do not repeat, less brown than under a lamp, darker where it was walked on."""
    p = m.pos(); a = tex(m, "moon_01_diff_4k.jpg", flat(m, 1 / 3.1)); b = tex(m, "moon_04_diff_4k.jpg", flat(m, 1 / 4.7, 1.1)); c = m.mix(a, b, m.fit(m.noise(p, .23, 3.), .42, .58)); g = tex(m, "moon_dusted_01_diff_2k.jpg", flat(m, 1 / .37)); d = m.n("CameraData").outputs["View Distance"]
    c = m.mix(c, m.mix(c, m.mix(g, (4.6, 5.2, 6.4), 1., "MULTIPLY"), 1., "MULTIPLY"), m.fit(d, 24., 9., 0., .75)); h = m.n("HueSaturation", Saturation=.50, Value=2.10, Color=c).outputs[0]
    big = m.math("MULTIPLY", m.noise(m.scale(p, (.012, .012, .012)), 1., 6., .6), m.noise(m.scale(p, (.00021, .00021, .00021)), 1., 5.)); h = m.mix(h, m.mix(h, (.62, .62, .64), 1., "MULTIPLY"), m.fit(big, .33, .14)); return h
def dusty(m, colour, rough, much=1.):
    """Dust climbs up everything here: thick at the foot, thin higher up, and it lies on whatever faces the sky."""
    p = m.n("NewGeometry").outputs; z = m.n("SeparateXYZ", Vector=p["Position"]).outputs[2]; up = m.n("SeparateXYZ", Vector=p["Normal"]).outputs[2]; n = m.noise(p["Position"], 3.1, 5., .62); k = m.math("ADD", m.fit(m.math("ADD", z, m.math("MULTIPLY", n, 1.1)), 1.75, .35, 0., .80), m.math("MULTIPLY", m.fit(up, .3, 1.), m.fit(n, .35, .7, .05, .42)), clamp=True); k = m.math("MULTIPLY", k, much)
    return m.mix(colour, SOIL, k), m.math("ADD", m.math("MULTIPLY", m.math("SUBTRACT", .95, rough), k), rough), k

def regolith():
    m = Mat("regolith"); c = soil_colour(m); t = m.attr("trod"); c = m.mix(c, m.mix(c, (.74, .73, .72), 1., "MULTIPLY"), t); d = m.n("CameraData").outputs["View Distance"]
    h = m.math("ADD", m.math("MULTIPLY", tex(m, "moon_dusted_04_disp_2k.png", flat(m, 1 / .56), True), 1.), m.math("MULTIPLY", tex(m, "moon_macro_01_disp_2k.png", flat(m, 1 / 1.3, .7), True), 1.6)); lump = m.noise(m.pos(), 2.2, 9., .68)
    n = m.bump(m.noise(m.pos(), 9., 8., .72), .05, m.fit(d, 60., 14., 0., .55)); n = m.bump(h, .016, m.fit(d, 45., 12.), n); n = m.bump(lump, .22, m.fit(d, 30., 70., 0., .8), n); wide = m.noise(m.pos(), .06, 8., .66); n = m.bump(wide, 7., m.fit(d, 250., 900., 0., .7), n); vast = m.noise(m.pos(), .0035, 9., .62); n = m.bump(vast, 110., m.fit(d, 6000., 16000., 0., .75), n)
    return m.done(m.pbr(c, 1., n, Specular_IOR_Level=.06, Diffuse_Roughness=1.))
def stone(i):
    m = Mat("stone%d" % i); uv = m.n("TexCoord").outputs["UV"]; f = "../rock/moon_rock_%02d/textures/moon_rock_%02d_%s_2k.jpg"; c = m.n("HueSaturation", Saturation=.5, Value=1.9, Color=tex(m, f % (i, i, "diff"), uv)).outputs[0]; c = m.mix(c, m.mix(c, (.72, .72, .74), 1., "MULTIPLY"), m.math("MULTIPLY", m.rand(), .8))
    p = m.n("NewGeometry").outputs; up = m.n("SeparateXYZ", Vector=p["Normal"]).outputs[2]; w = m.pos(); k = m.math("MULTIPLY", m.fit(up, .45, .95), m.fit(m.noise(w, 5., 5.), .35, .62)); c = m.mix(c, SOIL, m.math("MULTIPLY", k, .8)); fine = m.math("ADD", m.noise(w, 7., 9., .66), m.math("MULTIPLY", m.voro(w, 16.), .35)); return m.done(m.pbr(c, .95, m.bump(fine, .035, .7), Specular_IOR_Level=.12, Diffuse_Roughness=.8))

# ================================================================== the ground and what lies on it
def ground():
    r = regolith()
    for n, G in (("near", NEARS), ("far", FARS)):
        h, w = G.shape[1:]; V = np.stack([G[0].ravel(), G[1].ravel(), G[2].ravel()], 1); i, j = np.meshgrid(np.arange(w - 1, dtype=np.int32), np.arange(h - 1, dtype=np.int32)); a = (j * w + i).ravel(); mesh("ground_" + n, V, np.stack([a, a + 1, a + w + 1, a + w], 1), r, smooth=True, trod=G[3].ravel())
def rocks():
    K = []
    for i in range(1, 8):
        old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath="%s/rock/moon_rock_%02d/moon_rock_%02d.gltf" % (IN, i, i)); new = [o for o in bpy.data.objects if o not in old]; o = max((o for o in new if o.type == "MESH"), key=lambda o: len(o.data.vertices)); me = o.data
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); M = np.array(o.matrix_world); v = v @ M[:3, :3].T; v -= (v.min(0) + v.max(0)) / 2; v /= np.ptp(v, 0).max(); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.materials.clear(); me.materials.append(stone(i)); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.update(); q = bpy.data.objects.new("rock%d" % i, me); K.append(q); [bpy.data.objects.remove(x) for x in new]
    c = kinds(K); P, S_ = [], []
    def strew(n, y0, y1, lo, hi, side=2.1, p=2.3):          # few big ones, many small ones
        y = np.sqrt(U3(y0 ** 2, y1 ** 2, n)); x = EYE[0] + y * U3(-side, side, n); y = y + EYE[1]; d = (lo ** -p - R.random(n) * (lo ** -p - hi ** -p)) ** (-1 / p); keep = np.ones(n, bool)
        for (a, b), r in (((-2.3, 17.2), 8.8), ((3, 1), 10.5), (LANDER, 5.8), (GREEN, 9.5), (ROVER, 2.6)): keep &= (np.hypot(x - a, y - b) > r) | (d < .055)
        for a, b in WAY: keep &= (np.hypot(x - a, y - b) > 1.7) | (d < .06)      # nobody drives over boulders
        P.append(np.stack([x, y], 1)[keep]); S_.append(d[keep])
    strew(26000, 5.6, 22, .010, .16, p=2.6); strew(12000, 20, 34, .022, .34); strew(9000, 28, 75, .05, .8); strew(5000, 70, 320, .18, 2.6); strew(1800, 300, 1600, .9, 9.)
    for (x, y, D, f, n) in ((17.6, 7.5, 4.6, .6, 60), (31., 6., 8.5, .75, 160), (44., 36., 19., .7, 340), (14., 62., 24., .65, 300), (-14., 58., 16., .8, 260)):      # young craters threw stones about
        r = D / 2 * (1 + np.abs(R.normal(0, .55, n))); a = U3(0, 2 * PI, n); P.append(np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1)); S_.append(np.clip(.035 * D * (R.random(n) + .02) ** -.42 * .55, .03, .13 * D) * U3(.3, 1, n))
    for x, y, d in ((21.4, 8.2, 1.9), (23.2, 7.6, .9), (20.3, 6.8, .45), (-29., 15.6, 2.3), (-30.8, 17.4, 1.1), (-19.4, 8.6, .7), (11.6, 24.6, 1.2), (30., 22., 2.6), (-8.4, 33., 2.0), (5.5, 40., 3.2), (-46., 62., 6.5), (52., 78., 8.), (-11.6, 7.2, .38), (-4.2, 5.2, .22), (12.7, 6.6, .30)): P.append(np.array([[x, y]])); S_.append(np.array([d]))
    big = sum(len(p) for p in P[-15:]); P, D = np.concatenate(P), np.concatenate(S_); n = len(P); z = ground_at(P[:, 0], P[:, 1]) + D * R.uniform(.02, .20, n); scatter("rocks", c, np.column_stack([P, z]), np.stack([R.normal(0, .35, n), R.normal(0, .35, n), U3(0, 2 * PI, n)], 1), np.stack([D * U3(.8, 1.1, n), D * U3(.8, 1.1, n), D * U3(.70, 1.05, n)], 1), idx=np.where(np.arange(n) < n - big, R.integers(0, 7, n), np.array([1, 2, 5, 6])[np.arange(n) % 4])); print("rocks", n)

PROPS = os.path.join(HERE, "moon_props.py")
if os.path.exists(PROPS): exec(compile(open(PROPS).read(), PROPS, 'exec'))
for f in [ground, rocks] + (THINGS if "THINGS" in globals() else []):
    if f.__name__ not in ARG.get("skip", "").split(","): f(); print("built", f.__name__, flush=True)

# ================================================================== the sun: World.LOOK[5]
EL, AZ = math.radians(24), math.radians(-79); TRAVEL = Vector((-math.sin(AZ) * math.cos(EL), math.cos(AZ) * math.cos(EL), -math.sin(EL)))
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 5.8; sun.color = (1., .965, .915); sun.angle = math.radians(.53); so = link(bpy.data.objects.new("sun", sun)); so.rotation_euler = TRAVEL.to_track_quat("-Z", "Y").to_euler()
W = bpy.data.worlds.new("sky"); S.world = W; W.use_nodes = True; b = next(n for n in W.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.35, .55, 1., 1.); b.inputs[1].default_value = .0035       # what the Earth gives, and the stars
cam = bpy.data.cameras.new("cam"); co = link(bpy.data.objects.new("cam", cam)); co.location = EYE; co.rotation_euler = (Vector((1.65, 0, 1.72)) - co.location).to_track_quat("-Z", "Y").to_euler(); S.camera = co; cam.clip_end = 90000; cam.clip_start = .2
S.render.engine = "CYCLES"; bpy.ops.file.make_paths_absolute(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(ARG["save"]), compress=False); print("saved", sum(len(q.vertices) for q in bpy.data.meshes), "points")
