"""The roadside at night, the second location: modelled here and path-traced from exactly where the game's camera stands.
A two-lane road after the rain, a filling station that has closed for the night, a neon sign, and Spudopolis on the horizon.
The game shows the picture (src/world/roadside.gd). See tools/roadside.sh for the whole recipe.
blender -b --factory-startup -P tools/roadside.py -- save=/tmp/road.blend"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from yard_lib import *
ARG = dict(a.split("=", 1) for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if "=" in a)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
U3 = lambda a, b, n: R.uniform(a, b, n)
_src = open(os.path.join(HERE, "backyard.py")).read(); _a = _src.index("# ================================================================== surfaces"); _b = _src.index("# ================================================================== ground")
exec(_src[_a:_b])                      # bark, soil, wood, leaves, twigs, tufts of grass and wild flowers are those of the backyard
FONT = bpy.data.fonts.load(os.path.join(HERE, "..", "fonts", "texgyrebonum-bold.otf")); SANS = bpy.data.fonts.load(os.path.join(HERE, "..", "fonts", "FiraSansCondensed-Bold.otf"))
EYE = np.array([1.65, -9.75, 5.35])

# ================================================================== where things are
_k = np.array([(-90, 11.6), (-60, 11.9), (-30, 12.), (-10, 12.), (2, 12.2), (10, 13.4), (17, 17.), (22.2, 23.), (25.6, 31), (28.2, 43), (30.5, 60), (31.6, 80), (29.5, 105), (22, 132), (11, 158), (1, 186), (-6, 222), (-8, 262)], float)
def _spline(P, n):                     # Catmull-Rom, evenly spaced
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]; a, b, c, d = Q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    o = np.vstack(o + [P[-1:]]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(o, axis=0).T))]; q = np.linspace(0, s[-1], n); return np.stack([np.interp(q, s, o[:, 0]), np.interp(q, s, o[:, 1])], 1), q
ROAD, ROAD_S = _spline(_k, 1500); _d = unit(np.gradient(ROAD, axis=0)); SIDE = np.stack([_d[:, 1], -_d[:, 0]], 1)      # SIDE points to the right of somebody driving away: our side
HALF = 3.75
def off_road(x, y):
    """How far from the middle of the road, and which way: positive on our side."""
    x, y = np.asarray(x, float).ravel(), np.asarray(y, float).ravel(); d, l = np.empty(len(x)), np.empty(len(x))
    for i in range(0, len(x), 4000): v = np.stack([x[i:i + 4000], y[i:i + 4000]], 1)[:, None] - ROAD[None, ::3]; q = np.einsum("nkj,nkj->nk", v, v); k = q.argmin(1); d[i:i + 4000] = np.sqrt(q[np.arange(len(k)), k]); l[i:i + 4000] = np.einsum("nj,nj->n", v[np.arange(len(k)), k], SIDE[::3][k])
    return d * np.sign(l + 1e-9)
def hill(x, y): x, y = np.asarray(x, float), np.asarray(y, float); return 15.5 * np.clip((y - 62) / 230, 0, 1.6) ** 1.35 * (.42 + 1.1 * fbm(x * .0085 + 3, y * .006, 2)) * (1 - .62 * np.exp(-(((x - 1.65) / (y + 9.75) + .335) / .16) ** 2)) + .55 * np.clip((y - 24) / 30, 0, 1) * (fbm(x * .06, y * .06, 2) - .5)
def road_z(x, y): return hill(x, y) * 1.
def lot(x, y): return np.asarray(y) < 6.3 + .35 * np.sin(np.asarray(x) * .5) + .25 * np.sin(np.asarray(x) * 1.7)      # the gravel in front of the stand
STATION = np.array([-14.2, 27.6]); SIGN = np.array([10.4, 19.3])
def apron(x, y): x, y = np.asarray(x), np.asarray(y); return (x > -23.5) & (x < -5.6) & (y > 15.2) & (y < 34.5)

# ================================================================== light: every kind of lamp is a group of its own, so that the game can dim one without the others
for g in ("moon", "sky", "lamps", "neon", "arrow", "bulbs", "station", "far"): S.view_layers[0].lightgroups.add(name=g)
def lamp(kind, at, power, color, group, radius=.05, aim=None, cone=None, blend=.6, size=None):
    l = bpy.data.lights.new(group, kind); l.energy = power; l.color = rgb(color)
    if kind == "AREA": l.shape = "RECTANGLE"; l.size, l.size_y = size
    else: l.shadow_soft_size = radius
    if cone: l.spot_size = math.radians(cone); l.spot_blend = blend
    o = link(bpy.data.objects.new(group, l)); o.location = at; o.lightgroup = group; o.visible_glossy = False; o.visible_camera = False      # what shines is seen as the bulb itself
    if aim is not None: o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return o
def shine(name, color, k, core=None, edge=.35):
    """Something that glows. Only seen, directly or mirrored; the light it throws comes from a lamp, which is far less noisy."""
    m = Mat(name); p = m.n("LightPath"); see = m.math("MAXIMUM", p.outputs["Is Camera Ray"], p.outputs["Is Glossy Ray"]); c = color
    if core: c = m.mix(core, color, m.n("LayerWeight", Blend=edge).outputs[1])
    e = m.n("Emission", Color=c, Strength=m.math("MULTIPLY", see, k)); m.done(e.outputs[0]); m.m.cycles.emission_sampling = "NONE"; return m.m
def grouped(o, g): o.lightgroup = g; return o

# ================================================================== surfaces
def asphalt():
    """Old blacktop after a shower: a film of water in the hollows and wheel tracks, wet stones between, tar in the cracks, worn paint."""
    m = Mat("asphalt"); p = m.pos(); s, l = m.attr("s"), m.attr("l"); al = m.math("ABSOLUTE", l); grit = m.voro(p, 95.); fine, mid, big = m.noise(p, 42., 5., .7), m.noise(p, 3.1, 6., .62), m.noise(p, .33, 4., .55)
    c = m.mix("1d1d20", "38373a", m.fit(grit, .1, .75)); c = m.mix(c, "4a4747", m.fit(fine, .60, .78, 0., .55)); c = m.mix(c, "141417", m.fit(mid, .52, .72, 0., .6))
    lane = m.math("ABSOLUTE", m.math("SUBTRACT", al, 1.85)); track = m.fit(m.math("ABSOLUTE", m.math("SUBTRACT", lane, .78)), .42, .05); c = m.mix(c, m.mix(c, "0d0d10", .5), track)
    # patches of newer tar, and seams run along and across
    w = m.n("VectorMath", {"operation": "ADD"}, i0=p, i1=m.n("VectorMath", {"operation": "SCALE"}, i0=m.n("TexNoise", Vector=p, Scale=1.3, Detail=5.).outputs[1], Scale=.9).outputs[0]).outputs[0]; crack = m.math("MULTIPLY", m.fit(m.voro(w, .42, "DISTANCE_TO_EDGE"), .022, .010), m.fit(big, .44, .56)); c = m.mix(c, "08080a", crack)
    # paint: two yellow lines in the middle, a white one along each edge
    worn = m.fit(m.math("ADD", m.math("MULTIPLY", fine, .55), m.math("MULTIPLY", mid, .5)), .60, .47); band = lambda a, wd: m.fit(m.math("ABSOLUTE", m.math("SUBTRACT", a, wd[0])), wd[1], wd[1] - .014)
    yel = m.math("MULTIPLY", band(al, (.13, .062)), worn); wht = m.math("MULTIPLY", band(al, (3.38, .062)), worn); c = m.mix(c, "b98a1f", m.math("MULTIPLY", yel, .92)); c = m.mix(c, "a9a8a2", m.math("MULTIPLY", wht, .92)); paint_ = m.math("MAXIMUM", yel, wht)
    wet = m.math("ADD", m.math("MULTIPLY", track, .20), m.math("ADD", m.math("MULTIPLY", big, .95), m.math("MULTIPLY", mid, .42))); film_ = m.fit(wet, .60, .86); m.sway(m.math("MULTIPLY", film_, .30)); damp = m.fit(wet, .38, .72)
    h = m.math("ADD", m.math("MULTIPLY", m.fit(grit, .0, .5), .7), m.math("ADD", m.math("MULTIPLY", fine, .9), m.math("MULTIPLY", mid, .5))); n = m.bump(h, .011, m.math("SUBTRACT", 1., m.math("MULTIPLY", film_, .82))); rip = m.bump(m.math("ADD", m.noise(p, 7., 3.), m.math("MULTIPLY", h, .10)), .004, .5)
    return m.done(m.pbr(c, m.n("MapRange", i0=damp, i1=0., i2=1., i3=.60, i4=.30).outputs[0], n, Specular_IOR_Level=.5, Coat_Weight=m.math("ADD", .25, m.math("MULTIPLY", film_, .75)), Coat_Roughness=m.n("MapRange", i0=film_, i1=0., i2=1., i3=.30, i4=.055).outputs[0], Coat_IOR=1.33, Coat_Normal=rip))
def gravel():
    m = Mat("gravel"); p = m.pos(); v1 = m.n("TexVoronoi", Vector=p, Scale=23.); v2 = m.n("TexVoronoi", Vector=p, Scale=61.); r1, r2 = (m.n("SeparateColor", i0=v.outputs[1]).outputs[0] for v in (v1, v2)); big, mid = m.noise(p, .55, 5., .6), m.noise(p, 4., 6., .65); a = m.ramp(r1, (0., "4d4740"), (.35, "746b60"), (.65, "8f867a"), (1., "5b5552")); b = m.ramp(r2, (0., "3b3630"), (.5, "6b6258"), (1., "8b8175"))
    k = m.fit(v1.outputs[0], .55, .35); c = m.mix(b, a, k); c = m.mix(c, m.mix("2b241d", "4a3f33", mid), m.fit(m.math("ADD", m.math("MULTIPLY", big, .6), m.math("MULTIPLY", mid, .5)), .50, .66, 0., .85)); wet = m.fit(m.attr("low"), .1, .9); c = m.mix(c, m.mix(c, "000000", .45), m.math("ADD", .3, m.math("MULTIPLY", wet, .6)))
    h = m.math("ADD", m.math("MULTIPLY", m.fit(v1.outputs[0], .62, .1), .9), m.math("ADD", m.math("MULTIPLY", m.fit(v2.outputs[0], .6, .1), .35), m.math("MULTIPLY", mid, .25))); return m.done(m.pbr(c, m.n("MapRange", i0=wet, i1=0., i2=1., i3=.62, i4=.24).outputs[0], m.bump(h, .030), Specular_IOR_Level=.5))
def concrete(name="concrete", tone="6d6a66", joints=True):
    m = Mat(name); p = m.pos(); mid, fine, big = m.noise(p, 2.2, 7., .65), m.noise(p, 55., 4., .7), m.noise(p, .5, 4.); c = m.mix(tone, m.mix(tone, "2a2724", .55), m.fit(mid, .35, .72)); c = m.mix(c, "1a1917", m.fit(m.noise(p, 1.1, 6., .7, 1.), .60, .70, 0., .75)); wet = m.fit(m.math("ADD", big, m.math("MULTIPLY", mid, .3)), .60, .80)
    if joints: x = m.n("SeparateXYZ", Vector=p).outputs; g = m.math("MAXIMUM", *(m.fit(m.math("PINGPONG", x[i], 1.75), .03, .015) for i in (0, 1))); c = m.mix(c, "0f0e0d", g)
    return m.done(m.pbr(c, .62, m.bump(m.math("ADD", fine, mid), .006, m.math("SUBTRACT", 1., m.math("MULTIPLY", wet, .8))), Coat_Weight=wet, Coat_Roughness=.08, Coat_IOR=1.33))
def enamel(name, color, rough=.30, rust=.4, coat=.5):
    """Painted steel that has stood outside for years."""
    m = Mat(name); p = m.pos(); a = m.noise(p, 3.3, 7., .68); run = m.noise(m.scale(p, (6., 6., .5)), 1.5, 5., .65); c = m.mix(color, tuple(np.array(rgb(color)) * .62), m.fit(run, .42, .75)); ru = m.fit(m.math("ADD", a, m.math("MULTIPLY", run, .25)), .74, .80, 0., rust); c = m.mix(c, m.mix("3a1c0e", "7a4122", m.noise(p, 40., 4.)), ru)
    return m.done(m.pbr(c, m.math("ADD", rough, m.math("MULTIPLY", ru, .5)), m.bump(a, .003), Coat_Weight=coat, Coat_Roughness=.12))
def metal(name, color, rough=.4): m = Mat(name); n = m.noise(m.pos(), 9., 5., .7); return m.done(m.pbr(m.mix(color, tuple(np.array(rgb(color)) * .6), n), m.fit(n, .2, .8, rough * .7, rough * 1.4), Metallic=.9))
def glass(name="shopglass"):
    m = Mat(name); f = m.math("ADD", m.math("MULTIPLY", m.n("LayerWeight", Blend=.5).outputs[1], .7), .06, clamp=True); lp = m.n("LightPath").outputs["Is Shadow Ray"]; g = m.n("MixShader", i0=f, i1=m.n("BsdfTransparent", Color="d9e4e0").outputs[0], i2=m.n("BsdfGlossy", Color="ffffff", Roughness=.01).outputs[0]).outputs[0]; return m.done(m.n("MixShader", i0=lp, i1=g, i2=m.n("BsdfTransparent").outputs[0]).outputs[0])
def field_soil():
    m = Mat("fieldsoil"); p = m.pos(); f, g = m.noise(p, 7., 6., .7), m.noise(p, .05, 4.); c = m.mix("2a2417", "4b4a2a", f); c = m.mix(c, "3d4a22", m.fit(g, .4, .6)); return m.done(m.pbr(c, .95, m.bump(m.noise(p, 22., 5., .7), .04), Specular_IOR_Level=.2))
M_road, M_gravel, M_conc, M_field = asphalt(), gravel(), concrete(), field_soil(); M_white = enamel("whitepaint", "d8d3c6"); M_red = enamel("redpaint", "a3231b", .25, .35); M_green = enamel("greenpaint", "1f4c40", .3, .35); M_dark = enamel("darksteel", "17191c", .4, .3); M_post = enamel("poststeel", "2b3a3a", .4, .5); M_chrome = metal("chrome", "c9ccce", .15); M_galv = metal("galv", "8a8f90", .42); M_glass = glass()
M_rubber = plain("rubber", "101011", .75); M_pole = wood("polewood", "3b2f25", "5d4c3c", 2, .85, .35); M_plank = wood("plank", "6a4d33", "94714c", 0, .7, .3); M_rail = wood("rail", "5b4d3f", "857563", 0, .8, .6); M_water = Mat("water"); M_water.sway(.5); M_water = M_water.done(M_water.pbr("2c261f", .02, M_water.bump(M_water.noise(M_water.pos(), 9., 2.), .0012, .4), Specular_IOR_Level=.5, IOR=1.33))

# ================================================================== ground
def ground():
    # from the eye outwards: fine near by, coarse far away
    u = np.linspace(-2.6, 2.6, 640); r_ = np.geomspace(6.5, 640, 520); U_, D_ = np.meshgrid(u, r_); x, y = (EYE[0] + U_ * D_).ravel(), (EYE[1] + D_).ravel(); d = np.abs(off_road(x, y)); z = hill(x, y); z = z - .06 - .30 * np.exp(-((d - 5.9) / .9) ** 2) * (y > 7.2) + .10 * (fbm(x * .8, y * .8, 3) - .5) * (d > 5.2); z = np.where(d < HALF + .7, z - .16, z); z = np.where(lot(x, y), -.25, z); z = np.where(apron(x, y), np.minimum(z, -.10), z)
    i, j = np.meshgrid(np.arange(639), np.arange(519)); a = (j * 640 + i).ravel(); mesh("field", np.stack([x, y, z], 1), np.stack([a, a + 1, a + 641, a + 640], 1), M_field, smooth=True)
    # the road, with its crown
    l = np.r_[-HALF - .35, -HALF, np.linspace(-HALF + .02, HALF - .02, 17), HALF, HALF + .35]; n, k = len(ROAD), len(l); P = ROAD[:, None] + SIDE[:, None] * l[None, :, None]; crown = .055 * (1 - (l / HALF) ** 2); crown[[0, -1]] = -.16; Z = road_z(ROAD[:, 0], ROAD[:, 1])[:, None] + crown[None]
    a = (np.arange(n - 1)[:, None] * k + np.arange(k - 1)[None]).ravel(); mesh("road", np.concatenate([P, Z[..., None]], 2).reshape(-1, 3), np.stack([a, a + k, a + k + 1, a + 1], 1)[:, ::-1], M_road, smooth=True, s=np.repeat(ROAD_S, k), l=np.tile(l, n))
    # gravel, driven into ruts; water stands in the lowest places
    nx, ny = 1500, 420; gx, gy = np.linspace(-27, 31, nx), np.linspace(-6, 8.6, ny); X, Y = np.meshgrid(gx, gy); x, y = X.ravel(), Y.ravel(); rut = np.zeros(len(x))
    for c0, s0, a0 in ((-2., .06, 1.), (2.6, -.05, .7), (4.9, .03, .8)):
        for w in (-.75, .75): rut += a0 * np.exp(-((y - (c0 + 1.2 + s0 * x + .5 * np.sin(x * .16 + c0)) - w) / .19) ** 2)
    lows = fbm(x * .30 + 11, y * .62 + 4, 3); h = .070 * (lows - .5) - .011 * rut * (.4 + fbm(x * .4, y * .4, 2)) + .010 * (fbm(x * 6, y * 6, 3) - .5) + .012 * (fbm(x * 21, y * 21, 2) - .5); edge = np.clip((y - (6.3 + .35 * np.sin(x * .5) + .25 * np.sin(x * 1.7) - .5)) / .9, 0, 1); h = h - .24 * edge ** 2; low = np.clip((-h - .002) / .020, 0, 1); i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1)); a = (j * nx + i).ravel()
    mesh("lot", np.stack([x, y, h], 1), np.stack([a, a + 1, a + nx + 1, a + nx], 1), M_gravel, smooth=True, low=low); mesh("puddles", [(-27, -6, -.0215), (31, -6, -.0215), (31, 6.2, -.0215), (-27, 6.2, -.0215)], np.array([[0, 1, 2, 3]]), M_water)
    b = Heap(); b.grid(lambda u, v: (np.cos(u * 2 * PI) * np.sin(v * PI) * .5, np.sin(u * 2 * PI) * np.sin(v * PI) * .4, -np.cos(v * PI) * .3), 9, 6); V = b.V[0]; b.V[0] = V * (1 + .35 * (fbm(V[:, 0] * 3 + 5, V[:, 1] * 3 + V[:, 2] * 2, 2) - .5)[:, None]); m = Mat("pebble"); peb = kinds([b.put("pebble", m.done(m.pbr(m.mix("4c463f", "a0978a", m.rand()), .5)), True, do_link=False)]); n = 17000; x, y = U3(-20, 24, n), 7.0 - 12.5 * R.random(n); scatter("pebbles", peb, np.stack([x, y, np.interp(x, gx, np.zeros(nx)) - .012 + .05 * (fbm(x * .33 + 11, y * .55 + 4, 4) - .5)], 1), U3(0, 6.28, (n, 3)), .018 + .05 * R.random(n) ** 4)
    # the station's forecourt, with a dropped kerb
    h = Heap(); x0, x1, y0, y1 = -23, -6., 15.45, 34; h.grid(lambda u, v: (x0 + u * (x1 - x0), y0 + v * (y1 - y0), -.02 + .11 * np.clip((v * (y1 - y0) - .3) / 3., 0, 1)), 60, 60); h.put("forecourt", M_conc, True)

def verge():
    """Grass wherever nobody drives: mown by nobody, long along the ditch, bent by the rain."""
    def ok(x, y): d = np.abs(off_road(x, y)); return (d > HALF + .42) & ~lot(x, y) & ~apron(x, y), d
    n = 26000; y = 6.0 + 46 * R.random(n) ** 1.5; x = EYE[0] + (y - EYE[1]) * U3(-1.75, 1.75, n); k, d = ok(x, y); x, y, d = x[k], y[k], d[k]; t = np.clip((fbm(x * .16, y * .16, 3) - .5) * 1.6 + .55 + R.normal(0, .08, len(x)), 0, 1); s = U3(.9, 1.5, len(x)); scatter("turf", TURF, np.stack([x, y, hill(x, y) - .07 - .28 * np.exp(-((d - 5.9) / .9) ** 2) * (y > 7.2)], 1), scl=np.stack([s, s, s * U3(.9, 2.2, len(x))], 1), tint=t); print("turf", len(x))
    n = 15000; y = 6.2 + 34 * R.random(n) ** 1.6; x = EYE[0] + (y - EYE[1]) * U3(-1.75, 1.75, n); k, d = ok(x, y); g = fbm(x * .35 + 7, y * .35, 3); k &= R.random(n) < np.clip((g - .34) * 3.2, .04, 1) * np.where(d < 4.7, .35, 1.); x, y, d, g = x[k], y[k], d[k], g[k]; hgt = U3(.45, 1.05, len(x)) * np.clip((d - 3.9) / 2.2, .35, 1.) * np.where(y < 8.4, .62, 1.); scatter("long", LONG, np.stack([x, y, hill(x, y) - .10 - .26 * np.exp(-((d - 5.9) / .9) ** 2) * (y > 7.2)], 1), np.stack([R.normal(0, .1, len(x)), R.normal(0, .1, len(x)), U3(0, 6.28, len(x))], 1), np.stack([hgt * 1.15, hgt * 1.15, hgt], 1), tint=np.clip(g + R.normal(0, .1, len(x)), 0, 1)); print("long", len(x))
    n = 26000; y = 38 + 170 * R.random(n) ** 1.7; x = EYE[0] + (y - EYE[1]) * U3(-1.3, 1.3, n); k = np.abs(off_road(x, y)) > HALF + 1.; x, y = x[k], y[k]; t = np.clip(fbm(x * .03, y * .05, 3) * 1.5 - .15 + R.normal(0, .08, len(x)), 0, 1); w = 1.6 + y / 34.; scatter("meadow", LONG, np.stack([x, y, hill(x, y) - .12], 1), scl=np.stack([w * U3(.8, 1.2, len(x))] * 2 + [U3(.7, 1.25, len(x)) * (1 + y / 260.)], 1), tint=t)
    for kind, n, r in ((F_shasta, 420, 1), (F_rud, 620, 2), (F_lav, 700, 3)):      # what flowers along a road
        y = 6.4 + 17 * R.random(n) ** 1.4; x = EYE[0] + (y - EYE[1]) * U3(-1.3, 1.3, n); k, d = ok(x, y); k &= (fbm(x * .5 + 30 * r, y * .5, 2) > .56) & (d > 4.6); x, y = x[k], y[k]; scatter("wild", kind, np.stack([x, y, hill(x, y) - .12], 1), np.stack([R.normal(0, .15, len(x)), R.normal(0, .15, len(x)), U3(0, 6, len(x))], 1), U3(.9, 1.4, len(x)))
    n = 700; x = U3(-14, 17, n); y = 5.7 + .35 * np.sin(x * .5) + .25 * np.sin(x * 1.7) + R.normal(0, .28, n); scatter("weeds", TUFT, np.stack([x, y, np.full(n, -.05)], 1), scl=U3(.7, 1.7, n), tint=U3(.2, .8, n))

# ================================================================== things
def text(s, size, font=FONT, depth=.0, bevel=0., fill=True, spacing=1.):
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.font = font; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"; c.extrude = depth; c.bevel_depth = bevel; c.bevel_resolution = 3; c.resolution_u = 8; c.space_character = spacing; c.fill_mode = "BOTH" if fill else "NONE"; return c
def write(s, size, at, mat, turn=0., group=None, **kw):       # facing us
    o = link(bpy.data.objects.new("text", text(s, size, **kw))); o.data.materials.append(mat); o.location = at; o.rotation_euler = (PI / 2, 0, turn)
    if group: o.lightgroup = group
    return o

LAMPS = [((-25.2, 16.7), -1), ((.6, 16.8), -1), ((24.6, 18.6), 1), ((31.3, 34.5), 1), ((35.2, 54), 1), ((36.8, 78), 1), ((34.6, 107), 1), ((26.2, 137), 1), ((14., 166), 1), ((-50., 16.9), -1)]
def lamps():
    """Gooseneck lamps with warm globes, the ones Spudopolis has."""
    h = Heap(); gl = Heap(); sh = Heap(); at = []
    for i, ((x, y), side) in enumerate(LAMPS):
        k = int(np.argmin(np.hypot(*(ROAD - (x, y)).T))); d = unit(ROAD[k] - np.array([x, y])); z0 = float(hill(x, y)) - .1; H = 6.2; h.lathe([(.17, 0), (.17, .12), (.12, .18), (.11, .75), (.085, .82), (.062, 3.), (.05, H - .5)], (x, y, z0), 18)
        a = np.linspace(0, PI, 14); rr = .62; h.tube(np.stack([x + d[0] * rr * (1 - np.cos(a)), y + d[1] * rr * (1 - np.cos(a)), z0 + H - .5 + rr * np.sin(a)], 1), .036, 10); hx, hy, hz = x + d[0] * 2 * rr, y + d[1] * 2 * rr, z0 + H - .62
        sh.lathe([(.05, .12), (.09, .08), (.12, 0), (.30, -.10), (.33, -.14), (.32, -.145), (.28, -.10), (.10, -.01)], (hx, hy, hz), 28); q = np.linspace(.05, PI - .02, 12); gl.lathe([(math.sin(t) * .135, -.16 + math.cos(t) * .135) for t in q], (hx, hy, hz), 20)
        at += [hx, hy, float(hz) - .16]; far = max(1., (y + 9.75) / 60.); lamp("SPOT", (hx, hy, hz - .3), 15000 * far, "ffbf78", "lamps", .13, (hx, hy, z0), 150, .9); lamp("POINT", (hx, hy, hz - .32), 600 * far, "ffbf78", "lamps", .13)
    S["globes"] = [float(q) for q in at[:12]]; h.put("lampposts", M_dark, True); sh.put("shades", enamel("shade", "1f3f3a", .3, .3), True); grouped(gl.put("globes", shine("globe", "ffb562", 34., "fff0d0"), True), "lamps")

def sign():
    """HOT FRIES: enamel on two posts, letters bent from glass tube, an arrow of bulbs that sweeps over the top and points at the stand."""
    x, y = SIGN; t = -.16; M = np.array(Matrix.Rotation(t, 3, "Z")); g = Heap(); g.xf = (M, (x, y, -.1)); at = lambda a, b, c: tuple(M @ np.array([a, b, c]) + np.array([x, y, -.1])); W = 4.5
    for s in (-1, 1): g.box((.17, .17, 7.0), (s * 1.55, .12, 3.5), bev=.012); g.box((.42, .42, .22), (s * 1.55, .12, .06), bev=.02)
    for z in (1.4, 2.6): g.box((3.1, .06, .08), (0, .14, z));
    g.tube([(-1.55, .14, 1.4), (1.55, .14, 2.6)], .018, 8); g.tube([(1.55, .14, 1.4), (-1.55, .14, 2.6)], .018, 8); g.put("signposts", M_post)
    def slab(w, z0, z1, mat, name, r=.22, dep=.30):      # a box with round corners
        h = Heap(); h.xf = g.xf; a = np.concatenate([np.linspace(q * PI / 2, (q + 1) * PI / 2, 8) for q in range(4)]); cx = np.repeat([1, -1, -1, 1], 8) * (w / 2 - r); cz = np.repeat([1, 1, -1, -1], 8) * ((z1 - z0) / 2 - r); px, pz = cx + np.cos(a) * r, cz + np.sin(a) * r + (z0 + z1) / 2; n = len(a); V = np.vstack([np.stack([px, np.full(n, q), pz], 1) for q in (-dep / 2, dep / 2)] + [[(0, -dep / 2, (z0 + z1) / 2), (0, dep / 2, (z0 + z1) / 2)]]); i = np.arange(n); j = (i + 1) % n
        h.add(V, [np.stack([i, i + n, j + n, j], 1), np.concatenate([np.stack([np.full(n, 2 * n), i, j], 1), np.stack([np.full(n, 2 * n + 1), j + n, i + n], 1)])]); return h.put(name, mat)
    slab(W + .12, 3.98, 6.02, M_chrome, "signrim", .27, .26); slab(W, 4.04, 5.96, M_red, "signface"); slab(3.7, 3.05, 3.86, M_dark, "readerrim", .10, .24)
    rd = Mat("reader"); lp = rd.n("LightPath"); see = rd.math("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"]); xz = rd.n("SeparateXYZ", Vector=rd.pos()).outputs; tubes = rd.math("ADD", .62, rd.math("MULTIPLY", rd.fit(rd.math("ABSOLUTE", rd.math("SUBTRACT", xz[2], 3.36)), .40, .02), .5)); rd.t.links.new(rd.n("Emission", Color="fff0cf", Strength=rd.math("MULTIPLY", rd.math("MULTIPLY", see, .85), tubes)).outputs[0], rd.out.inputs[0]); rd.m.cycles.emission_sampling = "NONE"; grouped(slab(3.58, 3.11, 3.80, rd.m, "reader", .06, .27), "neon")
    write("OPEN ALL NIGHT", .43, at(0, -.145, 3.455), plain("black", "0b0b0c", .5), t, font=SANS)
    # painted letters below, tubes in front of them
    write("HOT FRIES", .99, at(0, -.165, 5.0), enamel("cream", "e9dcb6", .3, .15), t, depth=.012, bevel=.006, spacing=.95); n1 = shine("tube_gold", "ff9a1c", 3.0, "ffd98a", .5); write("HOT FRIES", .99, at(0, -.235, 5.0), n1, t, "neon", fill=False, bevel=.0165, spacing=.95); n2 = shine("tube_red", "ff1c22", 2.9, "ff7a62", .4)
    r = Heap(); r.xf = g.xf; a = np.concatenate([np.linspace(q * PI / 2, (q + 1) * PI / 2, 8) for q in range(4)] + [[2 * PI]])
    for k, w in enumerate((.10, .19)): cx, cz = np.r_[np.repeat([1, -1, -1, 1], 8), 1] * (W / 2 - .22 - .0), np.r_[np.repeat([1, 1, -1, -1], 8), 1] * (.96 - .22); r.tube(np.stack([cx + np.cos(a) * (.22 - w), np.full(33, -.19), 5. + cz + np.sin(a) * (.22 - w)], 1), .014, 8, cap=False)
    grouped(r.put("border", n2, True), "neon")
    # the arrow: from the right hand end up over the top and down on the left
    q = np.linspace(0, 1, 60); C = np.stack([2.72 - 5.75 * q, np.full(60, 0.), 5.05 + 2.05 * np.sin(PI * (.06 + .80 * q)) ** .8 - .55 * q], 1); T = unit(np.gradient(C, axis=0)); N = np.stack([-T[:, 2], T[:, 1] * 0, T[:, 0]], 1); wd = .13 + .13 * q; A = Heap(); A.xf = g.xf
    for f in (-.10, .10): A.add(np.concatenate([C + N * wd[:, None] + (0, f, 0), C - N * wd[:, None] + (0, f, 0)]), np.stack([np.arange(59), np.arange(59) + 1, np.arange(59) + 61, np.arange(59) + 60], 1)[:, ::(1 if f < 0 else -1)])
    for sg in (-1, 1): e = C + N * (wd * sg)[:, None]; A.add(np.concatenate([e + (0, -.10, 0), e + (0, .10, 0)]), np.stack([np.arange(59), np.arange(59) + 1, np.arange(59) + 61, np.arange(59) + 60], 1)[:, ::sg])
    tip, d, nn = C[-1], T[-1], N[-1]; hd = np.array([tip + nn * .62, tip + d * .95, tip - nn * .62]); A.add(np.concatenate([hd + (0, -.10, 0), hd + (0, .10, 0)]), [np.array([[0, 2, 1], [3, 4, 5]]), np.array([[0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]])]); A.put("arrow", enamel("arrowpaint", "e0a21f", .3, .3))
    dots = [C[int(i)] for i in np.linspace(1, 58, 21)] + [tip + nn * .42 + d * .10, tip + nn * .21 + d * .38, tip + d * .68, tip - nn * .21 + d * .38, tip - nn * .42 + d * .10, tip + d * .28]; b = Heap(); b.xf = g.xf; so = Heap(); so.xf = g.xf; th = np.linspace(0, PI, 8)
    for p in dots: b.lathe([(math.sin(k) * .052, math.cos(k) * .052) for k in th], p + np.array([0, -.165, 0]), 12); so.tube([p + (0, -.10, 0), p + (0, -.135, 0)], .035, 10)
    grouped(b.put("dots", shine("dot", "ffae42", 4.2, "ffe2ac"), True), "arrow"); so.put("sockets", M_chrome, True); W_ = np.array([at(*(p + np.array([0, -.165, 0]))) for p in dots]); S["dots"] = W_.ravel().tolist()
    lamp("AREA", at(0, -.45, 5.0), 900, "ff7a35", "neon", aim=at(0, -4, 4.6), size=(4.2, 1.6)); lamp("AREA", at(0, -.5, 3.45), 200, "ffeac0", "neon", aim=at(0, -4, 2.8), size=(3.5, .6)); lamp("AREA", at(-.4, -.6, 6.5), 330, "ffbe62", "arrow", aim=at(-.8, -4, 4.), size=(5., .5)); lamp("AREA", at(0, -.9, 6.6), 26, "ffbe62", "arrow", aim=at(0, 0, 5), size=(4.4, .3)); lamp("POINT", at(0, -.45, 4.4), 14, "ff7a35", "neon", .2)

def station():
    """A filling station of the fifties, closed: the canopy and the office still burn, nobody is there."""
    x, y = STATION; w, t, r, d, fr = Heap(), Heap(), Heap(), Heap(), Heap(); bx0, bx1, by0, by1, H = x - 5.4, x + 5.0, y + 1.6, y + 6.4, 3.35
    # office on the right with corner glass, two garage doors on the left
    gx0 = x + .7; w.box((.22, by1 - by0, H), (bx0 + .11, (by0 + by1) / 2, H / 2)); w.box((bx1 - bx0, .2, H), ((bx0 + bx1) / 2, by1, H / 2)); w.box((.22, by1 - by0, H), (gx0, (by0 + by1) / 2, H / 2)); w.box((gx0 - bx0, .22, .62), ((bx0 + gx0) / 2, by0, H - .31)); [w.box((.34, .24, H), (q, by0, H / 2)) for q in (bx0 + .17, (bx0 + gx0) / 2, gx0)]; w.box((bx1 - gx0, .2, .75), ((bx1 + gx0) / 2, by0, .37)); w.box((bx1 - gx0, .2, .5), ((bx1 + gx0) / 2, by0, H - .25)); w.box((.2, by1 - by0, .75), (bx1, (by0 + by1) / 2, .37)); w.box((.2, by1 - by0, .5), (bx1, (by0 + by1) / 2, H - .25)); w.put("stationwalls", enamel("tiles", "cfcabb", .28, .22, .7))
    r.box((bx1 - bx0 + .7, by1 - by0 + .8, .30), ((bx0 + bx1) / 2, (by0 + by1) / 2, H + .14), bev=.05); r.put("stationroof", M_white); s = Heap(); [s.box((bx1 - bx0 + .74, .05, .055), ((bx0 + bx1) / 2, by0 - .42, H + z)) for z in (.05, .20)]; s.put("stripes", M_red)
    for i in range(2):      # doors of glazed panels
        a, b = (bx0 + .34, (bx0 + gx0) / 2 - .17) if i == 0 else ((bx0 + gx0) / 2 + .17, gx0 - .17)
        for k in range(5): z = .27 + k * .545; [d.box(((b - a) / 4 - .05, .05, .47), (a + (j + .5) * (b - a) / 4, by0 + .06, z), bev=.012) for j in range(4) if k != 3]; fr.box((b - a, .07, .045), ((a + b) / 2, by0 + .05, z + .27))
        [fr.box((.05, .07, 2.75), (a + j * (b - a) / 4, by0 + .05, 1.37)) for j in range(5)]
    d.put("doorpanels", enamel("doorgreen", "2f6a5a", .35, .3)); n = 5; gl = Heap()
    for j in range(n + 1): q = gx0 + .12 + j * (bx1 - gx0 - .12) / n; fr.box((.055, .09, 2.1), (q, by0, 1.8))
    fr.box((bx1 - gx0, .09, .05), ((bx1 + gx0) / 2, by0, 2.35)); [fr.box((.09, .055, 2.1), (bx1, by0 + j * (by1 - by0) / 4, 1.8)) for j in range(5)]; fr.put("mullions", M_chrome); gl.add([(gx0, by0, .75), (bx1, by0, .75), (bx1, by0, 2.85), (gx0, by0, 2.85), (bx1, by0, .75), (bx1, by1, .75), (bx1, by1, 2.85), (bx1, by0, 2.85), (bx0 + .3, by0 + .06, 1.68), (gx0, by0 + .06, 1.68), (gx0, by0 + .06, 2.12), (bx0 + .3, by0 + .06, 2.12)], np.array([[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11]])); gl.put("stationglass", M_glass)
    # inside: counter, shelves with cans and boxes, a clock, a calendar, strip lights left on
    q = Heap(); q.box((2.2, .55, 1.0), (x + 3.2, by0 + 2.0, .5)); q.box((.4, .35, .3), (x + 3.7, by0 + 2.0, 1.15)); q.put("till", M_plank); g = Heap()
    for z in (.9, 1.35, 1.8, 2.25):
        g.box((3.6, .32, .03), (x + 2.75, by1 - .3, z));
    g.put("shelves", M_galv); cn = Heap(); [cn.lathe([(0, 0), (.055, 0), (.055, .22), (0, .22)], (x + 1.1 + a, by1 - .3 + R.normal(0, .03), z), 10, var=R.random()) for z in (.915, 1.365, 1.815) for a in np.arange(0, 3.3, .135) if R.random() < .82]; m = Mat("cans"); cn.put("cans", m.done(m.pbr(m.ramp(m.attr("var"), (0., "a3231b"), (.3, "e0a21f"), (.5, "e6e0cf"), (.7, "1f6a62"), (1., "28324f")), .35)), True)
    st = Heap(); [st.box((1.3, .16, .05), (x + 2.0 + 1.7 * k, by0 + 2.2, H - .30)) for k in range(2)]; grouped(st.put("strips", shine("strip", "fff2d8", 14.)), "station"); lamp("AREA", (x + 2.9, by0 + 2.3, H - .38), 330, "ffe2b4", "station", aim=(x + 2.9, by0 + 2.3, 0), size=(3.4, 1.6)); lamp("AREA", (x - 2.4, by0 + 2.6, H - .4), 14, "ffd49a", "station", aim=(x - 2.4, by0 + 2.4, 0), size=(3., 1.))
    # canopy over the pumps, thin as a wing, on two raked posts
    cy, cw, cd, cz = y - 3.6, 9.0, 4.6, 4.1; c = Heap(); c.box((cw, cd, .26), (x + .5, cy, cz), bev=.09); c.box((4.2, 3.4, .16), (x + .5, by0 - 1.4, H + .55), bev=.05); c.put("canopy", M_white); e = Heap(); [e.box((cw + .03, .03, .06), (x + .5, cy - cd / 2 - .005, cz + z)) for z in (-.06, .07)]; e.put("canopyred", M_red); p = Heap(); [p.tube([(x + .5 + s * 2.6, cy + .2, .05), (x + .5 + s * 3.0, cy, cz)], .085, 14) for s in (-1, 1)]; p.put("canopyposts", M_white, True)
    grouped(write("SPUD OIL CO.", .62, (x + .5, cy - cd / 2 + .12, cz + .47), shine("letters", "ff3a26", 2.4, "ff7a58", .4), 0, "station", depth=.05, bevel=.01, spacing=1.12), "station")
    k = Heap(); [k.lathe([(.0, 0), (.17, 0), (.19, -.03), (.0, -.05)], (x + .5 + i * 1.9, cy + j, cz - .13), 20) for i in (-1.6, -.55, .55, 1.6) for j in (-1.2, 1.2)]; grouped(k.put("downlights", shine("down", "fff0d0", 24.), True), "station"); [lamp("SPOT", (x + .5 + i * 1.9, cy + j, cz - .22), 520, "ffe3b8", "station", .15, (x + .5 + i * 1.9, cy + j, 0), 130, .8) for i in (-1.6, -.55, .55, 1.6) for j in (-1.2, 1.2)]
    # the island, two pumps with lit globes, oil cans, a bucket
    s = Heap(); s.box((5.2, 1.0, .20), (x + .5, cy, .18), bev=.08); s.put("island", concrete("kerb", "8a867d", False)); pr, pw, pc, pg = Heap(), Heap(), Heap(), Heap()
    for i in (-1, 1):
        px = x + .5 + i * 1.25; pr.box((.62, .46, 1.35), (px, cy, .28 + .68), bev=.07); pw.box((.50, .48, .46), (px, cy, 1.32), bev=.03); pc.box((.66, .50, .07), (px, cy, .31), bev=.02); pc.box((.64, .48, .05), (px, cy, 1.02), bev=.015); pc.tube([(px + .33, cy, 1.25), (px + .42, cy - .05, 1.1), (px + .46, cy - .1, .7), (px + .40, cy - .12, .52), (px + .36, cy - .06, .9), (px + .35, cy, 1.05)], .017, 8); th = np.linspace(0, PI, 12); pg.lathe([(math.sin(a) * .19, 1.90 + math.cos(a) * .19) for a in th], (px, cy, 0), 24)
    pr.put("pumps", M_red); pw.put("pumpfaces", M_white); pc.put("pumptrim", M_chrome); grouped(pg.put("pumpglobes", shine("pumpglobe", "ffd9a0", 2.0, "fff0d4"), True), "station"); [lamp("POINT", (x + .5 + i * 1.25, cy - .1, 2.2), 13, "ffe9c2", "station", .15) for i in (-1, 1)]
    # a drinks machine that hums, an ice chest, tyres, a bench
    v = Heap(); v.box((.95, .75, 1.95), (bx1 + .75, by0 + .7, 1.05), bev=.06); v.put("machine", enamel("machinered", "8d1a16", .22, .15)); f = Heap(); f.box((.72, .02, .95), (bx1 + .75, by0 + .315, 1.38), bev=.01); m = shine("machineface", "4fd6c4", 1.5, "a8fff2"); grouped(f.put("machineface", m), "station"); lamp("AREA", (bx1 + .75, by0 + .26, 1.38), 70, "8fe8da", "station", aim=(bx1 + .75, by0 - 3, 1.), size=(.7, .9)); a = np.linspace(0, 2 * PI, 33); ty = Heap(); [ty.tube(np.stack([bx0 - .75 + .30 * np.cos(a), by0 - .1 + .30 * np.sin(a), np.full(33, .20 + i * .19)], 1), .10, 10, cap=False) for i in range(4)]; ty.put("tyres", M_rubber, True)
    # its round sign on a pole by the road
    sx, sy = x + 7.4, y - 9.4; pole = Heap(); pole.tube([(sx, sy, 0), (sx, sy, 5.0)], .06, 12); th = np.linspace(0, 2 * PI, 41); pole.tube(np.stack([sx + np.cos(th) * .80, np.full(41, sy), 4.6 + np.sin(th) * .80], 1), .045, 8, cap=False); pole.put("discpole", M_post, True); di = Heap(); di.lathe([(0, .06), (.78, .06), (.78, -.06), (0, -.06)], k=48); o = di.put("disc", shine("disc", "ffdca6", .95)); o.location = (sx, sy, 4.6); o.rotation_euler = (PI / 2, 0, 0); grouped(o, "station"); po = Heap(); po.grid(lambda u, v: (sx + np.sin(v * PI) * np.cos(u * 2 * PI) * .42 * (1 + .08 * np.sin(u * 13)), sy - .06 - .05 * np.sin(v * PI) * np.abs(np.sin(u * 2 * PI)), 4.70 - np.cos(v * PI) * .29), 40, 14); po.put("spudmark", plain("spudmark", "6a3f17", .5), True); write("SPUD", .34, (sx, sy - .08, 4.17), plain("discred", "9c1d14", .4)); lamp("POINT", (sx, sy - .5, 4.6), 26, "ffe9c0", "station", .3)

def poles():
    """Electricity, and the wires that go with every road."""
    P = [(-52, 19.6), (-27.5, 19.4), (-3.9, 20.6), (18.4, 28), (20.4, 52), (23., 80), (20, 108), (12.4, 134), (2, 160)]; h, w = Heap(), Heap(); tops = []
    for i, (x, y) in enumerate(P):
        z = float(hill(x, y)) - .2; a, b = np.array(P[max(i - 1, 0)]), np.array(P[min(i + 1, len(P) - 1)]); d = unit(b - a); n = np.array([d[1], -d[0]]); h.tube([(x, y, z), (x + R.normal(0, .06), y, z + 9.3)], np.array([.15, .10]), 12); ang = math.atan2(n[1], n[0]); t = []
        for q, L in ((8.8, 2.3), (7.9, 1.7)):
            h.box((L, .10, .12), (x + d[0] * .12, y + d[1] * .12, z + q), (0, 0, ang))
            for s in (-.9, -.35, .35, .9): e = np.array([x + n[0] * s * L / 2, y + n[1] * s * L / 2, z + q + .06]); h.lathe([(.02, 0), (.045, .03), (.03, .07), (.045, .10), (.0, .15)], e, 8); t.append(e + (0, 0, .13))
        tops.append(np.array(t))
    for a, b in zip(tops[:-1], tops[1:]):
        for k in range(8): q = np.linspace(0, 1, 26)[:, None]; C = a[k] + (b[k] - a[k]) * q; C[:, 2] -= (1.0 + .2 * R.random()) * 4 * (q * (1 - q))[:, 0]; w.tube(C, .011 * max(1., (C[:, 1].mean() + 9.75) / 55), 4, cap=False)
    x, y = P[2]; h.lathe([(0, 0), (.24, 0), (.26, .03), (.26, .75), (.20, .82), (0, .84)], (x + .36, y - .05, 6.4), 20); h.put("poles", M_pole, True); w.put("wires", plain("wire", "0c0c0e", .5), True)

def fence():      # split rails, along the field
    h = Heap(); k = np.arange(560, 1320, 9); prev = None
    for i in k:
        p = ROAD[i] - SIDE[i] * 8.6; q = ROAD[i] + SIDE[i] * 7.4
        for side, c in ((0, p), (1, q)):
            if apron(*c) or (side == 0 and np.hypot(*(c - SIGN)) < 1.6): continue
            z = float(hill(*c)) - .2; j = min(i + 9, len(ROAD) - 1); e = (ROAD[j] - SIDE[j] * 8.6) if side == 0 else (ROAD[j] + SIDE[j] * 7.4); h.box((.14, .12, 1.45), (c[0], c[1], z + .65), (R.normal(0, .03), R.normal(0, .04), R.random() * .4), .01)
            if apron(*e): continue
            ze = float(hill(*e)) - .2; [h.tube([(c[0], c[1], z + a + R.normal(0, .02)), (e[0], e[1], ze + a + R.normal(0, .02))], R.uniform(.045, .06), 6) for a in (.55, 1.0)]
    h.put("rails", wood("railwood", "5b4d3f", "857563", 2, .8, .6), True)

BULBS = []
def strings():
    """Warm bulbs on a wire from two poles to the roof of the stand, which is above the picture."""
    h, w, b, s = Heap(), Heap(), Heap(), Heap(); pl, pr, roof = np.array([-9.4, 5.6, 5.0]), np.array([13.6, 5.4, 5.2]), np.array([1.6, -5.2, 7.3])
    for p in (pl, pr): h.tube([(p[0], p[1], -.2), p], np.array([.075, .055]), 12); h.box((.5, .5, .3), (p[0], p[1], .05), bev=.03)
    h.put("stringpoles", M_pole, True); mid = np.array([2.2, 6.4, 5.7]); th = np.linspace(0, PI, 9)
    for a, c, sag, n in ((pl, np.array([-3.4, -4.8, 7.0]), .75, 15), (pr, np.array([7.8, -4.8, 7.0]), .75, 15), (pl + (0, 0, -.1), np.array([-13.5, -7., 6.]), .6, 10), (pr + (0, 0, -.1), np.array([19., -7., 6.]), .6, 10)):
        q = np.linspace(0, 1, 60)[:, None]; C = a + (c - a) * q; C[:, 2] -= sag * 4 * (q * (1 - q))[:, 0]; w.tube(C, .009, 6, cap=False)
        for t in (np.arange(n) + .5) / n: p = a + (c - a) * t; p = p - (0, 0, sag * 4 * t * (1 - t)); s.tube([p, p - (0, 0, .09)], .02, 8); b.lathe([(math.sin(k) * .046, -.135 + math.cos(k) * .058) for k in th], p, 14); BULBS.append(p - (0, 0, .135)); lamp("POINT", tuple(p - (0, 0, .16)), 85, "ffc27a", "bulbs", .045)
    w.put("stringwire", M_rubber, True); s.put("stringsockets", M_rubber, True); grouped(b.put("bulbs", shine("bulb", "ffa445", 7., "ffe6b4"), True), "bulbs"); S["bulbs"] = np.array(BULBS).ravel().tolist()

def lot_things():
    """What stands around in front of the stand: a table with two benches, sacks, crates, a board."""
    h = Heap(); M = np.array(Matrix.Rotation(.32, 3, "Z")); h.xf = (M, (-8.3, 2.6, 0))
    for i in range(6): h.box((2.3, .145, .045), (0, -.39 + i * .156, .84), (0, 0, R.normal(0, .003)), .006)
    for s in (-1, 1):
        [h.box((2.3, .14, .045), (0, s * .86 + k * .15, .50), bev=.006) for k in (-.5, .5)]
        for e in (-.8, .8): h.box((.05, .10, 1.02), (e, s * .42, .42), (-s * .42, 0, 0)); h.box((.045, 1.95, .10), (e + .05, 0, .44)); h.box((.045, .85, .09), (e + .05, 0, .78))
    h.put("picnic", M_plank); L = Heap(); L.xf = h.xf; L.lathe([(0, .865), (.085, .865), (.09, .90), (.06, .93), (.055, .95)], (.35, .05, 0), 20); L.lathe([(.05, 1.16), (.08, 1.18), (.05, 1.24), (.015, 1.27)], (.35, .05, 0), 20); L.put("lantern", M_dark, True); g = Heap(); g.xf = h.xf; g.lathe([(.05, .95), (.07, 1.02), (.066, 1.1), (.05, 1.16)], (.35, .05, 0), 20); g.put("lanternglass", M_glass, True); f = Heap(); f.xf = h.xf; f.lathe([(.001, .965), (.018, .99), (.012, 1.03), (.001, 1.07)], (.35, .05, 0), 12); grouped(f.put("flame", shine("flame", "ffb14d", 30., "fff1c8"), True), "bulbs"); lamp("POINT", tuple(M @ np.array([.35, .05, 1.03]) + np.array([-8.3, 2.6, 0])), 60, "ffab50", "bulbs", .03)
    c = Heap()
    for i, (x, y, z, a) in enumerate(((-11.2, 5.2, 0, .3), (-11.25, 5.25, .37, .15), (-10.5, 5.6, 0, -.2), (12.4, 6.0, 0, .2), (12.45, 6.0, .37, .4), (13.0, 6.5, 0, -.3))):
        c.xf = (np.array(Matrix.Rotation(a, 3, "Z")), (x, y, z))
        for s in (-1, 1): [c.box((.62, .018, .095), (0, s * .21, .06 + k * .115), bev=.004) for k in range(3)]; [c.box((.018, .42, .095), (s * .31, 0, .06 + k * .115), bev=.004) for k in range(3)]
        [c.box((.04, .04, .34), (sx * .28, sy * .18, .18)) for sx in (-1, 1) for sy in (-1, 1)]; [c.box((.62, .085, .015), (0, -.16 + k * .105, .02)) for k in range(4)]
    c.put("crates", M_plank); b = Heap(); b.grid(lambda u, v: (np.cos(u * 2 * PI) * np.sin(v * PI) * .042, np.sin(u * 2 * PI) * np.sin(v * PI) * .055, -np.cos(v * PI) * .036), 13, 9); m = Mat("spudskin"); sp = kinds([b.put("spud", m.done(m.pbr(m.mix(m.mix("8a6238", "b08a58", m.rand()), "5a3d22", m.fit(m.noise(m.obj(), 60., 5.), .5, .8)), .7, m.bump(m.noise(m.obj(), 90.), .003))), True, do_link=False)]); P = []
    for x, y, z, n in ((-11.25, 5.25, .70, 46), (-10.5, 5.6, .33, 46), (12.45, 6.0, .70, 46), (13., 6.5, .33, 46)): P.append(np.stack([x + U3(-.26, .26, n), y + U3(-.17, .17, n), z + U3(-.05, .06, n)], 1))
    P = np.vstack(P); scatter("spuds", sp, P, U3(0, 6.28, (len(P), 3)), U3(1.1, 1.7, len(P)))
    k = Heap(); k.xf = (np.array(Matrix.Rotation(-.35, 3, "Z")), (-7.4, 6.2, -.05)); [k.box((.75, .04, 1.2), (0, s * .20, .58), (s * .33, 0, 0), .008) for s in (-1, 1)]; k.put("aboard", M_plank); bd = Heap(); bd.xf = k.xf; bd.box((.63, .012, .98), (0, -.232, .60), (-.33, 0, 0), .003); bd.put("slate", plain("slate", "0f1413", .6))
    for s, z, sz in (("FRIES", .82, .24), ("ALL NIGHT", .56, .125), ("< HERE", .34, .16)): o = write(s, sz, tuple(k.xf[0] @ np.array([0, -.243 + (z - .60) * .335, z]) + np.array(k.xf[1])), plain("chalk", "d9d6c8", .9), -.35, font=SANS); o.rotation_euler = (PI / 2 - .33, 0, -.35)

def far():
    """The hills, a farm that is still up, and the city that is waiting."""
    h = Heap(); x, y = -84., 128.; z = float(hill(x, y)); h.box((13, 18, 7), (x, y, z + 3.2)); h.add([(x - 6.9, y - 9.3, z + 6.5), (x + 6.9, y - 9.3, z + 6.5), (x, y - 9.3, z + 11.6), (x - 6.9, y + 9.3, z + 6.5), (x + 6.9, y + 9.3, z + 6.5), (x, y + 9.3, z + 11.6)], [np.array([[0, 1, 2], [4, 3, 5]]), np.array([[0, 2, 5, 3], [2, 1, 4, 5]])]); si = Heap(); si.lathe([(2.6, 0), (2.6, 13), (2.3, 14.4), (1.2, 15.6), (0, 16)], (x + 12, y + 4, z), 24); si.put("silo", enamel("silo", "3d4348", .5, .4, 0.), True); h.put("barn", enamel("barnred", "4a1f1a", .8, .2, 0.)); g = Heap(); g.lathe([(0, .5), (.45, .2), (.45, -.2), (0, -.5)], (x + .5, y - 9.8, z + 6.6), 12); grouped(g.put("yardlamp", shine("yardlamp", "ffe6b8", 60.), True), "far"); lamp("POINT", (x + .5, y - 11.2, z + 6.4), 1500, "ffdca4", "far", .4)
    # Spudopolis
    m = Mat("city"); p = m.pos(); xz = m.n("SeparateXYZ", Vector=p).outputs; v = m.attr("var"); a, b = m.math("DIVIDE", xz[0], 9.), m.math("DIVIDE", xz[2], 8.); cell = m.n("CombineXYZ", i0=m.math("FLOOR", a), i1=m.math("FLOOR", b), i2=m.math("MULTIPLY", v, 50.)).outputs[0]; wn = m.n("TexWhiteNoise", Vector=cell); on = m.math("GREATER_THAN", wn.outputs[0], .66); inn = m.math("MULTIPLY", m.math("LESS_THAN", m.math("ABSOLUTE", m.math("SUBTRACT", m.math("FRACT", a), .5)), .30), m.math("LESS_THAN", m.math("ABSOLUTE", m.math("SUBTRACT", m.math("FRACT", b), .5)), .30)); hue = m.n("SeparateColor", i0=wn.outputs[1]).outputs[2]; col = m.ramp(hue, (0., "ffc470"), (.55, "ffaa50"), (.74, "ff78ac"), (.87, "35b8ac")); lp = m.n("LightPath"); see = m.math("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"])
    e = m.n("Emission", Color=col, Strength=m.math("MULTIPLY", m.math("MULTIPLY", on, inn), m.math("MULTIPLY", see, 1.25))).outputs[0]; bk = m.n("Emission", Color=m.mix("1a1638", "3a2a5c", m.fit(xz[2], 160., 10.)), Strength=m.math("MULTIPLY", see, .8)).outputs[0]; m.done(m.n("AddShader", i0=e, i1=bk).outputs[0]); m.m.cycles.emission_sampling = "NONE"; c = Heap(); cx, cy = -830., 2450.
    for i in range(95): u = R.normal(0, .36); w_, hh = R.uniform(24, 52), (30 + 128 * math.exp(-(u / .26) ** 2) * R.uniform(.3, 1.)); c.box((w_, 40, hh + 40), (cx + u * 1000, cy + R.uniform(-150, 150), hh / 2 - 10), bev=.1)
    grouped(c.put("city", m.m), "far"); s = Heap(); s.lathe([(0, -26), (17, -17), (24, -2), (22, 13), (13, 23), (0, 27)], (cx - 30, cy - 170, 142), 24); grouped(s.put("cityspud", shine("cityspud", "e08a18", 1.9, "ffc04a"), True), "far"); t = Heap(); t.box((22, 22, 122), (cx - 30, cy - 170, 61)); grouped(t.put("cityplinth", shine("plinth", "2b2148", .6)), "far"); S["city"] = [cx, cy, 120.]

def trees():
    oak = tree("oak", T_oak, M_oakbark, 4, 12.5, .44, thin=.8, limbs=15, first=.26, spread=1.15, dens=1.1); lin = tree("linden", T_lin, M_bark2, 11, 13, .30, 1.1, limbs=18, first=.16, dens=1.1); sp = tree("spruce", T_nee, M_bark2, 41, 17, .24, 1.35, limbs=70, first=.05, spread=.66, shape="cone", dens=1.1, up=-.25); mp = tree("maple", T_map, M_bark2, 23, 14, .34, 1.15, limbs=18, first=.15, spread=1.1, dens=1.05)
    for c, x, y, t, s in ((oak, 32., 13.5, .4, .95), (lin, 41, 24, 2., .9), (mp, 37.5, 5, 1., .9), (sp, 46, 36, 0, .9), (sp, 49, 33, 1.4, 1.05), (lin, 49, 50, 3, 1.), (oak, -29.5, 27, 2.2, .85), (mp, -35, 33, .7, 1.), (sp, -31.6, 40, 0, .82), (sp, -28.5, 44, 2, 1.0), (sp, -35, 47, 4, .9), (lin, -4.2, 52, 1., .62), (mp, 6, 62, 2, .85), (lin, -39, 20, 3., .95), (sp, 54, 60, 2, 1.1), (mp, 47, 75, 1, 1.)): plant(c, (x, y, float(hill(x, y)) - .15), t, s)
    fa = tree("far_a", T_lin, M_bark2, 51, 13, .3, 2.3, limbs=14, first=.10, dens=.75); fb = tree("far_b", T_nee, M_bark2, 52, 16, .24, 2.1, limbs=40, first=.06, spread=.62, shape="cone", dens=.55, up=-.2)
    for i in range(250):      # hedges between the fields and woods on the hills
        x, y = R.uniform(-230, 230), 90 + 230 * R.random() ** 1.1
        if i % 3: y = (96, 148, 205, 262, 300)[i % 5] + .10 * x + R.normal(0, 2.4)
        u = (x - 1.65) / (y + 9.75)
        if -.47 < u < -.20 and y < 285: y = 292 + R.uniform(-4, 30); x = 1.65 + u * (y + 9.75)
        if abs(off_road([x], [y])[0]) < 11 or np.hypot(x + 80, y - 122) < 20: continue
        plant((fa, fa, fb)[i % 3], (x, y, float(hill(x, y)) - .4), R.uniform(0, 6), R.uniform(.45, .95) * (.55 if -.47 < u < -.20 else 1.))
    for i, (x, y, k) in enumerate(((-24.6, 20.4, 1.), (-25.6, 24, 1.3), (13.6, 21.5, .8), (8.0, 23.4, .7), (28.4, 10.4, 1.1), (21.5, 7.6, .8), (31, 24.5, .9), (-15.5, 7.6, .8))): mound("bush%d" % i, (T_shr, T_dark)[i % 2], (x, y, -.1), np.array((1.0, .9, .95)) * k, int((520, 800)[i % 2] * k), (1.3, 1.6)[i % 2], i)

def standin():      # what the game puts here itself: keeps the light off the ground below it; the camera does not see it. The stage with the machines is across the road: World.ROAD_STAGE
    h = Heap(); h.box((10, .55, .12), (0, -.72, .26)); h.box((20, 4.4, .5), (0, -4.25, .25)); h.box((9.7, 2.15, .8), (.6, 21.1, .4)); o = h.put("stand", plain("standin", "4a3a2e", .8)); o.visible_camera = False

for f in (ground, verge, lamps, sign, station, poles, fence, strings, lot_things, far, trees, standin):
    if f.__name__ not in ARG.get("skip", "").split(","): f(); print("built", f.__name__)

# ================================================================== moon, sky and air: the numbers of Spudopolis in src/world/world.gd
TRAVEL = Vector((-.4300, .5125, -.7431))
sun = bpy.data.lights.new("moon", "SUN"); sun.energy = 2.4; sun.color = rgb("a9b8ff"); sun.angle = math.radians(.9); so = link(bpy.data.objects.new("moon", sun)); so.rotation_euler = TRAVEL.to_track_quat("-Z", "Y").to_euler(); so.lightgroup = "moon"; S["travel"] = list(TRAVEL)
W = bpy.data.worlds.new("sky"); S.world = W; W.use_nodes = True; W.lightgroup = "sky"; m = Mat.__new__(Mat); m.t = W.node_tree; m.t.nodes.clear(); m.m = None; m.out = m.t.nodes.new("ShaderNodeOutputWorld"); e = m.n("SeparateXYZ", Vector=m.n("NewGeometry").outputs["Incoming"]).outputs; z = m.math("MULTIPLY", e[2], -1.)
c = m.mix("46305f", "0d0f24", m.math("POWER", m.math("MULTIPLY", z, 1.7, clamp=True), .65)); az = m.math("ADD", m.math("DIVIDE", e[0], m.math("MINIMUM", e[1], -.05)), .34); gl = m.math("MULTIPLY", m.math("EXPONENT", m.math("MULTIPLY", m.math("MULTIPLY", az, az), -14.)), m.math("EXPONENT", m.math("MULTIPLY", m.math("MAXIMUM", z, 0.), -9.))); c = m.mix(c, "7a456c", m.math("MULTIPLY", gl, .42)); W.cycles.sampling_method = "MANUAL"; W.cycles.sample_map_resolution = 256
m.t.links.new(m.n("Background", Color=c, Strength=1.).outputs[0], m.out.inputs[0])
cam = bpy.data.cameras.new("cam"); co = link(bpy.data.objects.new("cam", cam)); co.location = EYE; co.rotation_euler = (Vector((1.65, 0, 1.72)) - co.location).to_track_quat("-Z", "Y").to_euler(); S.camera = co; cam.clip_end = 6000
S.render.engine = "CYCLES"; bpy.ops.wm.save_as_mainfile(filepath=ARG.get("save", "/tmp/road.blend"), compress=False); print("saved", sum(len(q.vertices) for q in bpy.data.meshes), "points")
