"""Grandma's backyard, the first location: modelled here and path-traced from exactly where the game's camera stands.
The game shows the picture (src/world/backyard.gd). See tools/backyard.sh for the whole recipe.
blender -b --factory-startup -P tools/backyard.py -- save=/tmp/yard.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yard_lib import *
ARG = dict(a.split("=", 1) for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if "=" in a)
SUN_EL, SUN_AZ = math.radians(36), math.radians(-70)          # the same as LOOK[0].dir in src/world/world.gd
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
U3 = lambda a, b, n: R.uniform(a, b, n)

# ================================================================== where things are
def patio(x, y): return (x > -7.6) & (y < np.where(x > 7.6, 8.1, 4.7))
BEDS = [(-9.0, 7.2, 1.5, 4.6), (-11.6, 7.2, 1.5, 4.6)]                  # x, y, width, length
def back_edge(x): return 28.2 + .9 * np.sin(x * .35) + .5 * np.sin(x * .83 + 1)
def left_edge(y): return -16.6 + .7 * np.sin(y * .4) + .4 * np.sin(y * .9)
def border(x, y): return (y > back_edge(x)) | (x < left_edge(y)) | ((x > 9.9) & (x < 27.4) & (y > 10.0) & (y < 22.4)) | ((x > 8.7) & (y > 10.6) & (y < 21.5))
_t = np.linspace(0, 1, 40); PATH = np.stack([5.0 - 1.5 * np.sin(_t * 5.2) * (1 - _t * .3) + _t * .8, 5.1 + _t * 11.6], 1)
def on_path(x, y, r=.30): return (np.hypot(x[:, None] - STONES[:, 0], y[:, None] - STONES[:, 1]) < r).any(1)
seg = np.r_[0, np.cumsum(np.hypot(*np.diff(PATH, axis=0).T))]; q = np.arange(.1, seg[-1], .78); STONES = np.stack([np.interp(q, seg, PATH[:, 0]) + R.normal(0, .05, len(q)), np.interp(q, seg, PATH[:, 1])], 1)
COVER = np.zeros((90, 40), bool)                                         # which cells of the paving grid carry a slab
SLABS = []
def paved(x, y, m=0.):
    ok = np.zeros(np.shape(x), bool)
    for a, b in ((-m, -m), (m, -m), (-m, m), (m, m)): i, j = np.floor((x + a + 7.6) / .32).astype(int), np.floor((y + b + 3.8) / .32).astype(int); k = (i >= 0) & (i < 90) & (j >= 0) & (j < 40); ok |= k & COVER[np.clip(i, 0, 89), np.clip(j, 0, 39)]
    return ok
def lawn(x, y):
    ok = ~paved(x, y, .13) & (y > -3.4) & ~border(x, y) & (y < 31) & (x > -19) & (x < 31)
    for bx, by, w, l in BEDS: ok &= ~((np.abs(x - bx) < w / 2 + .03) & (np.abs(y - by) < l / 2 + .03))
    return ok

# ================================================================== surfaces
def stone(name, tones, sc=1., wear=1.):
    """Riven sandstone: split in thin layers, so its face steps down in shallow shelves; stained, worn and spotted with lichen."""
    m = Mat(name); p0 = m.pos(); v = m.attr("var"); p = m.n("VectorMath", {"operation": "ADD"}, i0=p0, i1=m.n("CombineXYZ", i0=m.math("MULTIPLY", v, 61.), i1=m.math("MULTIPLY", v, 23.)).outputs[0]).outputs[0]      # each slab from another block
    c = m.ramp(v, *tones); big, mid, fine, grit = m.noise(p0, 1.1 * sc, 5., .6), m.noise(p, 5.5 * sc, 8., .66, .7), m.noise(p, 38 * sc, 6., .74), m.voro(p, 120 * sc); lay = m.noise(p, 2.6 * sc, 7., .62, 1.1); shelf = m.math("ADD", m.fit(lay, .40, .425), m.math("ADD", m.fit(lay, .50, .52), m.fit(lay, .585, .605)))
    c = m.mix(c, "7a6a4d", m.fit(mid, .50, .66, 0., .62)); c = m.mix(c, "d6c9ad", m.fit(mid, .46, .32, 0., .55)); c = m.mix(c, m.mix(c, "a5673c", .55), m.fit(m.noise(p, 2.1 * sc, 6., .65, 1.5), .56, .70, 0., .55)); c = m.mix(c, "3f3a31", m.fit(big, .50, .70, 0., .55 * wear)); c = m.mix(c, m.mix("0c0c0c", "f4f4f4", fine), .5, "OVERLAY"); c = m.mix(c, "37322a", m.fit(grit, .18, .05, 0., .55)); c = m.mix(c, m.mix(c, "2d2820", .5), m.math("MULTIPLY", m.math("SUBTRACT", 1., m.math("MULTIPLY", shelf, .3334)), .38))
    e = m.math("ADD", m.attr("edge"), m.math("MULTIPLY", m.math("SUBTRACT", mid, .5), 2.2)); damp = m.fit(e, .62, .0, 0., .8); c = m.mix(c, m.mix("51473a", "4c5330", m.fit(big, .42, .6)), damp if wear else 0.)
    li = m.fit(m.math("ADD", m.voro(p, 9 * sc), m.math("MULTIPLY", m.noise(p, 34 * sc), .26)), .26, .20); c = m.mix(c, "c3c2b0", m.math("MULTIPLY", li, m.fit(m.noise(p0, .8), .60, .46, 0., .6)))
    h = m.math("ADD", m.math("MULTIPLY", shelf, .42), m.math("ADD", m.math("MULTIPLY", mid, 1.1), m.math("ADD", m.math("MULTIPLY", fine, .55), m.math("MULTIPLY", big, .6)))); return m.done(m.pbr(c, m.fit(mid, .2, .8, .5, .88), m.bump(h, .026), Specular_IOR_Level=.42))
def joint(name):
    m = Mat(name); p = m.pos(); a, b = m.noise(p, .8, 4.), m.noise(p, 26., 5., .7); c = m.mix("6e614b", "8f8064", b); c = m.mix(c, "535c2c", m.fit(m.math("ADD", a, m.math("MULTIPLY", b, .3)), .60, .72, 0., .85)); c = m.mix(c, "3a3125", m.fit(b, .55, .3, 0., .6)); return m.done(m.pbr(c, .95, m.bump(b, .012), Specular_IOR_Level=.15))
def wood(name, lo, hi, axis=2, rough=.75, grey=0., k=1., wind=0.):
    """axis: the way the grain runs."""
    m = Mat(name); st = [14., 14., 14.]; st[axis] = .7; off = m.n("Combine" + "XYZ", i0=m.math("MULTIPLY", m.attr("var"), 37.), i1=m.math("MULTIPLY", m.attr("var"), 91.), i2=m.math("MULTIPLY", m.attr("var"), 53.)).outputs[0]
    p = m.n("VectorMath", {"operation": "ADD"}, i0=m.scale(m.pos(), tuple(st)), i1=off).outputs[0]; g, f = m.noise(p, 1., 5., .6, .6), m.noise(p, 6., 3., .6); blot = m.noise(m.pos(), 1.3, 4.)
    c = m.mix(lo, hi, m.math("ADD", m.math("MULTIPLY", m.attr("var"), .55), m.math("MULTIPLY", g, .55), clamp=True)); c = m.mix(c, m.mix(c, "1d140d", .7), m.fit(g, .60, .74, 0., .75 * k)); c = m.mix(c, "8d8a82", m.math("MULTIPLY", m.fit(blot, .35, .65), grey))
    if wind: m.sway(wind)
    return m.done(m.pbr(c, rough, m.bump(m.math("ADD", g, m.math("MULTIPLY", f, .5)), .006 * k), Specular_IOR_Level=.3))
def bark(name, lo, hi, sc=1.):
    m = Mat(name); p = m.scale(m.obj(), (1., 1., .16)); q = m.n("TexNoise", Vector=p, Scale=9 * sc, Detail=5.).outputs[1]; w = m.n("VectorMath", {"operation": "ADD"}, i0=p, i1=m.n("VectorMath", {"operation": "SCALE"}, i0=q, Scale=.16 / sc).outputs[0]).outputs[0]
    a, b = m.voro(w, 17 * sc, "DISTANCE_TO_EDGE"), m.voro(w, 41 * sc, "DISTANCE_TO_EDGE"); n, f = m.noise(p, 26 * sc, 6., .7), m.noise(m.obj(), 55 * sc, 5., .7); h = m.math("ADD", m.math("MULTIPLY", m.fit(a, 0., .34), .62), m.math("ADD", m.math("MULTIPLY", m.fit(b, 0., .3), .22), m.math("ADD", m.math("MULTIPLY", n, .55), m.math("MULTIPLY", f, .25))))
    c = m.mix(lo, hi, m.fit(h, .35, 1.35)); c = m.mix(c, "8f8c7c", m.fit(m.noise(m.obj(), 2.6, 5.), .55, .75, 0., .35)); c = m.mix(c, "5c6a38", m.fit(m.noise(m.obj(), 1.1, 5.), .50, .68, 0., .55)); return m.done(m.pbr(c, .92, m.bump(h, .045), Specular_IOR_Level=.2))
def soil(name, a, b): m = Mat(name); p = m.pos(); f = m.noise(p, 8., 6., .7); return m.done(m.pbr(m.mix(a, b, f), .95, m.bump(m.noise(p, 30., 5., .7), .03), Specular_IOR_Level=.15))
def fields(name):      # meadows, stubble and pasture, seen from far away
    m = Mat(name); p = m.scale(m.pos(), (.016, .028, 0.)); v = m.voro(p, 1., out=1); r = m.n("SeparateColor", i0=v).outputs[0]; c = m.ramp(r, (0., "5f7a34"), (.3, "7d8c42"), (.55, "a89a58"), (.75, "54702f"), (1., "8f9a50")); c = m.mix(c, "3f5a26", m.fit(m.voro(p, 1., "DISTANCE_TO_EDGE"), .035, .012, 0., .9)); c = m.mix(c, m.mix(c, "2f4420", .5), m.noise(m.pos(), .25, 6.)); return m.done(m.pbr(c, .95, Specular_IOR_Level=.1))
def grass_mat(name, tips="a9b455", wind=.0):
    """Every blade differs, every handful differs, and the lawn as a whole has lush and dry places."""
    m = Mat(name); h, v, r, t = m.attr("tt"), m.attr("var"), m.rand(), m.attr("tint", True); c = m.mix("2f4a14", "5f7d26", m.math("ADD", m.math("MULTIPLY", v, .5), m.math("MULTIPLY", r, .5))); c = m.mix(c, "8b9440", m.fit(t, .52, .95, 0., .75)); c = m.mix(c, "28470f", m.fit(t, .42, .10, 0., .6))
    c = m.mix(c, "b8a565", m.fit(v, .91, .95, 0., .8)); c = m.mix(m.mix(c, "2a3312", .6), m.mix(c, tips, .16), m.fit(h, 0., .75)); p = m.pbr(c, .42, Specular_IOR_Level=.4); m.sway(wind)
    return m.done(m.n("MixShader", i0=.42, i1=p, i2=m.n("BsdfTranslucent", Color=m.mix(c, "b4c832", .45)).outputs[0]).outputs[0])

M_soil = soil("soil", "2a1d13", "4a3625"); M_moss = joint("joint"); M_far = fields("far")
M_paver = stone("paver", [(0., "a08f72"), (.22, "b3a182"), (.42, "8f8a7c"), (.58, "ad8f70"), (.78, "a59b85"), (1., "857c6c")]); M_rock = stone("rock", [(0., "8d8878"), (1., "a89a80")], 1.6)
M_fence = wood("fence", "6f5b47", "a08a70", 2, grey=.55); M_bedwood = wood("bedwood", "6a4d33", "8f7050", 1, grey=.45); M_teak = wood("teak", "7b532f", "a9794a", 0, .6, .18, .6); M_teakz = wood("teakz", "7b532f", "a9794a", 2, .6, .18, .6)
M_oakbark = bark("oakbark", "33291f", "857560"); M_bark2 = bark("bark2", "3a3128", "857868", 1.5); M_birch = bark("birch", "8f8a80", "d6d1c4", .6); M_stem = plain("stem", "5f6a34", .7, .6); M_twig = plain("twigwood", "5a4a36", .8, .8)
L_oak = leaf_mat("l_oak", "2c4a16", "4f7425", "a6c23a", wind=.9, dry="8c7a34"); L_lin = leaf_mat("l_lin", "33551b", "5c8330", "acc948", wind=1.); L_map = leaf_mat("l_map", "294619", "4c6d28", "9cb63c", wind=1.); L_bir = leaf_mat("l_bir", "48692a", "7d9a40", "c3d65a", wind=1.); L_nee = leaf_mat("l_nee", "1d3420", "38543a", "5d7a3f", .5, .6, light=.2)
L_shr = leaf_mat("l_shr", "2f5220", "567f33", "a3c44a", .36, .45); L_dark = leaf_mat("l_dark", "1f3b18", "3c5c26", "86a63a", .3, .35); L_grey = leaf_mat("l_grey", "6d7f62", "93a283", "b6c490", .6, .5); L_pot = leaf_mat("l_pot", "35561f", "5f8434", "a9c84c", .45, .5); L_lime = leaf_mat("l_lime", "6c8a2c", "94ac47", "cbdc60", .4, .4)

# ================================================================== shoots, tufts, blossoms
tw = lambda pre, shape, leaf, many=5, **k: kinds([twig(pre, shape, [leaf, M_twig], seed=70 + i * 7 + len(pre), **k) for i in range(many)])
T_oak = tw("oak", "oak", L_oak, 6, n=17, size=(.085, .135), length=.40, spread=.9); T_lin = tw("linden", "ovate", L_lin, 5, n=15, size=(.085, .13), length=.46); T_map = tw("mapl", "maple", L_map, 5, n=13, size=(.10, .15), length=.46); T_bir = tw("bir", "ovate", L_bir, 5, n=20, size=(.045, .07), length=.5, droop=.75)
T_nee = tw("needle", "long", L_nee, 4, n=130, size=(.05, .08), length=.5, spread=1.0, droop=.12, tip=6); T_shr = tw("shrub", "ovate", L_shr, 5, n=16, size=(.05, .085), length=.26); T_dark = tw("darks", "ovate", L_dark, 5, n=22, size=(.028, .045), length=.18, droop=.1); T_hyd = tw("hyd", "ovate", L_shr, 4, n=10, size=(.11, .17), length=.28, droop=.35)
T_pot = tw("pot", "ovate", L_pot, 6, n=17, size=(.055, .10), length=.30, droop=.45, fold=.3); T_lime = tw("lime", "round", L_lime, 4, n=13, size=(.05, .09), length=.22); T_rose = tw("rose", "ovate", L_dark, 5, n=15, size=(.045, .07), length=.32, droop=.5)
def tuft(name, mat, k, **kw): V, F, var, tt = blades(**kw); return mesh(name, V, F, mat, do_link=False, smooth=True, var=var, tt=tt)
G = grass_mat("grass"); G_long = grass_mat("grass_long", "c9bd6a", .35); G_grey = grass_mat("grass_grey", "aab08a", .3)
TURF = kinds([tuft("turf%d" % i, G, i, n=900, rad=.30, h=(.035, .085), w=(.0035, .0065), lean=.55, seed=i, bias=(.18 * math.cos(i), .18 * math.sin(i))) for i in range(8)])
TUFT = kinds([tuft("tuft%d" % i, G, i, n=70, rad=.05, h=(.08, .22), w=(.004, .007), lean=.55, seed=20 + i) for i in range(5)]); LONG = kinds([tuft("long%d" % i, G_long, i, n=260, rad=.13, h=(.45, .95), w=(.005, .009), lean=.55, seed=40 + i, levels=(0, .25, .5, .75)) for i in range(3)])

def bloom(name, mats, petals, plen, centre, stalk=.45, cup=.15, rows=1, shape="petal", leafy=True, seed=0, dome=.35):
    """One flower on its stalk: petals, heart, a few leaves."""
    r = np.random.default_rng(seed); h = Heap(); idx = []; bend = r.normal(0, .06, 2); top = np.array([bend[0], bend[1], stalk]); tilt = unit(np.array([bend[0] * 5 + r.normal(0, .25), -.35 + r.normal(0, .25), 1.])); B = frame([tilt], (0, 1, .1))[0]; x, z, y = B[:, 0], B[:, 1], B[:, 2]
    for k in range(rows):
        a = np.arange(petals) * 2 * PI / petals + k * .4 + r.normal(0, .06, petals); o = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y; c = cup + k * .5; V, F, v = leaves(shape, top + o * centre * .7, o + z * c, np.broadcast_to(z, o.shape), np.full(petals, plen) * r.uniform(.88, 1.08, petals) * (1 - .22 * k), .12, .15 - cup, seed + k); h.add(V, F, v); idx += [0] * len(F)
    u = np.linspace(0, PI / 2, 5); k = 10; a = np.arange(k) * 2 * PI / k; V = np.concatenate([top + centre * (np.sin(q) * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) + math.cos(q) * dome * 2 * z) for q in u[::-1]]); i = np.arange(k); F = np.concatenate([np.stack([j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i], 1) for j in range(4)]); h.add(V, F); idx += [1] * len(F)
    if stalk > .03:
        t = np.linspace(0, 1, 5)[:, None]; P = np.hstack([bend * t ** 2, t * stalk]); n0 = sum(len(f) for f in h.F[4]); h.tube(P, .003, 4, cap=False); idx += [2] * (sum(len(f) for f in h.F[4]) - n0)
        if leafy: n = 5; b = P[r.integers(0, 3, n)] * np.array([1, 1, .9]); a = r.uniform(0, 6.28, n); V, F, v = leaves("long", b, np.stack([np.cos(a), np.sin(a), np.full(n, .8)], 1), (0, 0, 1), r.uniform(.12, .2, n), seed=seed + 9); h.add(V, F, v); idx += [2] * len(F)
    return mesh(name, np.concatenate(h.V), np.concatenate(h.F[4]), mats, smooth=True, do_link=False, mat_idx=idx, var=np.concatenate(h.var))
def petal_mat(name, a, b, thru=None, by="rand"):
    m = Mat(name); c = m.mix(a, b, m.rand() if by == "rand" else m.attr("tint", True)); c = m.mix(c, "ffffff", m.math("MULTIPLY", m.attr("var"), .12)); m.sway(.5); return m.done(m.n("MixShader", i0=.35, i1=m.pbr(c, .6, Specular_IOR_Level=.25), i2=m.n("BsdfTranslucent", Color=c).outputs[0]).outputs[0])
M_yolk = plain("yolk", "d49a1c", .8, .5, .3); M_cone = plain("cone", "7a3512", .8, .5, .4)
P_white = petal_mat("p_white", "f1efe6", "fbfaf4"); P_pink = petal_mat("p_pink", "c2557f", "de8fae"); P_gold = petal_mat("p_gold", "e8a613", "f4c437"); P_rose = petal_mat("p_rose", "c9365a", "e88a9b"); P_red = petal_mat("p_red", "b3151b", "d6362c"); P_blue = petal_mat("p_blue", "5a62bd", "8f8fd6"); P_lav = petal_mat("p_lav", "6a549f", "9a83c4"); P_hyd = petal_mat("p_hyd", "7f8fd2", "d59ac0", by="tint"); P_cream = petal_mat("p_cream", "f0ead2", "dfe3b8")
F_shasta = kinds([bloom("shasta%d" % i, [P_white, M_yolk, M_stem], 17, .042, .013, .5 + .06 * i, seed=i) for i in range(5)]); F_echi = kinds([bloom("echi%d" % i, [P_pink, M_cone, M_stem], 13, .05, .017, .62 + .07 * i, cup=-.45, seed=i, dome=.7) for i in range(5)]); F_rud = kinds([bloom("rud%d" % i, [P_gold, M_cone, M_stem], 13, .042, .012, .5 + .06 * i, cup=.0, seed=i, dome=.5) for i in range(5)])
F_rose = kinds([bloom("rose%d" % i, [P_rose, P_rose, M_stem], 6, .04, .010, .02, .35, 4, "round", False, i) for i in range(4)]); F_red = kinds([bloom("gera%d" % i, [P_red, P_red, M_stem], 5, .022, .004, .02, .3, 1, "round", False, i) for i in range(4)]); F_daisy = kinds([bloom("daisy%d" % i, [P_white, M_yolk, M_stem], 14, .011, .005, .055, .1, 1, "petal", False, i) for i in range(4)]); F_dand = kinds([bloom("dand%d" % i, [P_gold, P_gold, M_stem], 20, .016, .006, .07, .5, 2, "long", False, i) for i in range(3)]); F_spud = kinds([bloom("spudf%d" % i, [P_white, M_yolk, M_stem], 5, .019, .005, .04, .1, 1, "round", False, i) for i in range(3)])
def globe(i):      # a hydrangea head: some ninety florets of four petals
    r = np.random.default_rng(i); n = 90; k = np.arange(n) + .5; ph = np.arccos(1 - 1.55 * k / n); th = k * 2.39996; d = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); M = frame(d, roll=r.uniform(0, 6, n)); B, D, UP = [], [], []
    for q in range(4): a = q * PI / 2; o = M[:, :, 0] * math.cos(a) + M[:, :, 2] * math.sin(a); B.append(d * .078 + o * .001); D.append(o + d * .22); UP.append(d)
    V, F, v = leaves("round", np.concatenate(B), np.concatenate(D), np.concatenate(UP), r.uniform(.013, .018, 4 * n), .1, .1, i); return mesh("globe", V, F, P_hyd, smooth=True, do_link=False, var=v)
F_hyd = kinds([globe(i) for i in range(4)])
def spike(i, mat, n=46, L=.12, stalk=.38, size=.009):
    r = np.random.default_rng(i); h = Heap(); b = r.normal(0, .10, 2); t = np.linspace(0, 1, 5)[:, None]; h.tube(np.hstack([b * t ** 2, t * (stalk + L)]), .0016, 3, cap=False); n0 = len(h.F[4][0]); s = np.sort(r.random(n)); a = np.arange(n) * 2.4; f = (stalk + L * s) / (stalk + L); P = np.stack([b[0] * f ** 2, b[1] * f ** 2, stalk + L * s], 1); V, F, v = leaves("round", P, np.stack([np.cos(a), np.sin(a), np.full(n, .7)], 1), (0, 0, 1), r.uniform(.8, 1.3, n) * size * (1.3 - .6 * s), seed=i); h.add(V, F, v)
    return mesh("spike", np.concatenate(h.V), np.concatenate(h.F[4]), [mat, M_stem], smooth=True, do_link=False, mat_idx=np.r_[np.ones(n0), np.zeros(len(F))], var=np.concatenate(h.var))
F_lav = kinds([spike(i, P_lav) for i in range(6)]); F_delph = kinds([spike(20 + i, P_blue, 90, .55, .75, .026) for i in range(5)]); F_fox = kinds([spike(40 + i, P_cream, 60, .5, .6, .03) for i in range(4)])

# ================================================================== ground
def ground():
    g = Heap(); g.grid(lambda u, v: ((u - .5) * 420, -30 + v * 300, hill((u - .5) * 420, -30 + v * 300) - .06), 90, 90); g.put("far", M_far, True); mesh("under", [(-19.4, -14, -.028), (31.5, -14, -.028), (31.5, 32, -.028), (-19.4, 32, -.028)], np.array([[0, 1, 2, 3]]), M_soil); mesh("joints", [(-7.75, -14, -.008), (24, -14, -.008), (24, 4.4, -.008), (-7.75, 4.4, -.008)], np.array([[0, 1, 2, 3]]), M_moss); mesh("joints2", [(7.7, 4.4, -.008), (24, 4.4, -.008), (24, 7.9, -.008), (7.7, 7.9, -.008)], np.array([[0, 1, 2, 3]]), M_moss)
    # sandstone slabs in four or five sizes, laid by hand
    u = .32; nx, ny = int(27 / u), int(12 / u); used = np.zeros((nx, ny), bool); SLABS.clear(); h = Heap(); sizes = [(3, 2), (2, 3), (3, 3), (2, 2), (4, 2), (2, 4), (4, 3), (2, 1), (1, 2), (1, 1)]; p = np.array([.2, .15, .16, .2, .08, .06, .06, .05, .04, 0.]); p /= p.sum(); edge = []
    for j in range(ny):
        for i in range(nx):
            if used[i, j]: continue
            for a, b in [sizes[k] for k in R.choice(10, 5, p=p)] + sizes[7:]:
                if i + a <= nx and j + b <= ny and not used[i:i + a, j:j + b].any(): break
            used[i:i + a, j:j + b] = True; cx, cy = -7.6 + (i + a / 2) * u, -3.8 + (j + b / 2) * u
            if not patio(np.array(cx), np.array(cy + b * u * .3)): continue
            COVER[i:i + a, j:j + b] = True; SLABS.append((cx, cy, a * u / 2, b * u / 2)); g = .0065; n = 9; X, Y = a * u / 2 - g, b * u / 2 - g; tz, tx, ty = R.normal(0, .0022), R.normal(0, .003), R.normal(0, .003); sd = R.uniform(0, 99)
            def top(uu, vv):
                x, y = (uu * 2 - 1), (vv * 2 - 1); r = np.maximum(np.abs(x), np.abs(y)); ex, ey = np.sign(x) * np.abs(x) ** .55, np.sign(y) * np.abs(y) ** .55       # more points near the edge
                wob = 1 - .016 * fbm(x * 3 + sd, y * 3 - sd, 3) * (r > .9); px, py = ex * X * wob, ey * Y * wob; d = np.minimum(X - np.abs(px), Y - np.abs(py)); edge.append(np.clip(d / .12, 0, 1)); return px + cx, py + cy, tz + px * tx + py * ty + .005 * (fbm(px * 3 + sd, py * 3 + sd) - .5) - .010 * np.exp(-np.maximum(d, 0) / .007) - .03 * (r > .999)
            h.grid(top, n + 4, n + 4)
    h.put("slabs", M_paver, True, edge=np.concatenate(edge))
    h = Heap()
    for x, y in STONES:
        a = np.arange(14) * 2 * PI / 14; r = R.uniform(.27, .36) * (1 + .16 * (fbm(np.cos(a) * 1.4 + x * 9, np.sin(a) * 1.4 + y * 9, 2) - .5) * 2); V = [np.stack([x + np.cos(a) * r * k, y + np.sin(a) * r * k * .85, np.full(14, z)], 1) for k, z in ((1, -.02), (.995, .008), (.95, .017), (.6, .019), (.05, .018))]; i = np.arange(14); h.add(np.concatenate(V), np.concatenate([np.stack([j * 14 + i, j * 14 + (i + 1) % 14, (j + 1) * 14 + (i + 1) % 14, (j + 1) * 14 + i], 1) for j in range(4)]))
    h.put("steps", M_paver, True)

def turf():
    g = .235; X, Y = np.meshgrid(np.arange(-19, 31, g), np.arange(-3.5, 31, g)); x, y = X.ravel() + R.uniform(-.1, .1, X.size), Y.ravel() + R.uniform(-.1, .1, X.size); k = lawn(x, y) & ~on_path(x, y, .40) & (np.abs(x - 1.65) < (y + 9.75) * 1.45 + 1.5); x, y = x[k], y[k]
    wear = np.exp(-(np.hypot(x + 6.6, y - 12.3) / 1.2) ** 2) + .5 * np.exp(-(np.hypot(x - 6.2, y - 18.5) / 2.2) ** 2); t = fbm(x * .16, y * .16, 3) * .62 + fbm(x * .9 + 40, y * .9, 3) * .38 + .05 * np.sign(np.sin(x * 2 * PI / 1.9)) + wear * .3; keep = R.random(len(x)) > wear * .75; x, y, t = x[keep], y[keep], t[keep]; t = np.clip((t - .5) * 1.7 + .5, 0, 1); a = fbm(x * .3 + 9, y * .3, 2) * 9 + R.normal(0, .5, len(x))
    s = R.uniform(.85, 1.2, len(x)) * (.85 + .4 * fbm(x * .5, y * .5 + 70, 2)); scatter("turf", TURF, np.stack([x, y, np.full(len(x), -.02)], 1), np.stack([R.normal(0, .06, len(x)), R.normal(0, .06, len(x)), a], 1), np.stack([s, s, s * R.uniform(.8, 1.25, len(x))], 1), t); print("turf", len(x))
    # taller where the mower does not reach: round slabs, beds, posts, trunk
    P = [np.stack([U3(-7.7, 7.6, 700), 4.78 + np.abs(R.normal(0, .05, 700))], 1), np.stack([np.full(260, -7.68) - np.abs(R.normal(0, .05, 260)), U3(-3, 4.8, 260)], 1), np.stack([U3(7.5, 9.8, 120), 8.2 + np.abs(R.normal(0, .05, 120))], 1)]
    for bx, by, w, l in BEDS: P += [np.stack([bx + s * (w / 2 + .06) + R.normal(0, .02, 190), by + U3(-l / 2, l / 2, 190)], 1) for s in (-1, 1)] + [np.stack([bx + U3(-w / 2, w / 2, 70), by - l / 2 - .06 + R.normal(0, .02, 70)], 1)]
    a = U3(0, 2 * PI, 420); q = .75 + np.abs(R.normal(0, .22, 420)); P += [np.stack([-9.6 + np.cos(a) * q, 13.2 + np.sin(a) * q], 1)]; bx = U3(-15, 9, 900); P += [np.stack([bx, back_edge(bx) - R.uniform(0, .12, 900)], 1)]; by = U3(4, 28, 500); P += [np.stack([left_edge(by) + R.uniform(0, .12, 500), by], 1)]
    i = R.integers(0, len(STONES), 420); a = U3(0, 6.28, 420); P += [np.stack([STONES[i, 0] + np.cos(a) * .37, STONES[i, 1] + np.sin(a) * .33], 1)]; P = np.vstack(P); scatter("tufts", TUFT, np.c_[P, np.full(len(P), -.02)], scl=R.uniform(.5, 1.15, len(P)), tint=R.uniform(.2, .7, len(P)))
    n = 5200; q = np.array(SLABS)[R.integers(0, len(SLABS), n)]; t, e = U3(-1, 1, n), R.random(n) < .5; x = np.where(e, q[:, 0] + t * q[:, 2], q[:, 0] + np.sign(t) * q[:, 2]); y = np.where(e, q[:, 1] + np.sign(R.random(n) - .5) * q[:, 3], q[:, 1] + U3(-1, 1, n) * q[:, 3]); k = (fbm(x * .55 + 3, y * .55, 3) + R.normal(0, .05, n) > .55) & (y > -2.5); k &= ~((np.abs(x) < 4.9) & (np.abs(y - .9) < 1.1)); x, y = x[k], y[k]; scatter("weeds", TUFT, np.stack([x, y, np.full(len(x), -.012)], 1), scl=np.stack([R.uniform(.25, .6, len(x))] * 2 + [R.uniform(.12, .42, len(x))], 1), tint=R.uniform(.1, .55, len(x))); print("weeds", len(x))
    x, y = U3(-17, 12, 9000), U3(5, 28, 9000); k = lawn(x, y) & (fbm(x * .35 + 5, y * .35, 3) > .655); scatter("daisies", F_daisy, np.c_[x[k], y[k], R.uniform(.0, .02, k.sum())], scl=R.uniform(.9, 1.4, k.sum())); x, y = U3(-17, 12, 260), U3(5, 28, 260); k = lawn(x, y); scatter("dandelions", F_dand, np.c_[x[k], y[k], np.zeros(k.sum())], scl=R.uniform(.9, 1.4, k.sum())); 
    V, F, v = leaves("oak", np.zeros((1, 3)), np.array([[0, 1., .05]]), (0, 0, 1), [.11], .2, .5, 3); L = kinds([mesh("fallen", V, F, leaf_mat("l_fallen", "7a6a2a", "8f5a24", "a8873a", wind=0.), smooth=True, do_link=False, var=v)])
    x, y = np.r_[R.normal(-4, 6, 260), U3(-7.5, 16, 120)], np.r_[R.normal(13, 5, 260), U3(-2, 7.5, 120)]; k = (lawn(x, y) | patio(x, y)) & (y > -2); scatter("fallen", L, np.c_[x[k], y[k], np.where(patio(x, y), .012, .05)[k]], np.stack([R.normal(0, .35, k.sum()), R.normal(0, .35, k.sum()), U3(0, 6.28, k.sum())], 1), R.uniform(.7, 1.1, k.sum()))

# ================================================================== fence, house, furniture
def fence():
    h = Heap(); hr = Heap()
    def run(a, b, face):
        a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); d = (b - a) / L; n = np.array([-d[1], d[0]]) * face; ang = math.atan2(d[1], d[0]); s = 0.
        while s < L: w = R.uniform(.135, .15); p = a + d * (s + w / 2) + n * R.normal(0, .003); H = 1.92 + R.normal(0, .012); h.box((w, .02, H), (p[0], p[1], H / 2 + .05), (R.normal(0, .006), R.normal(0, .006), ang + R.normal(0, .012)), .003); s += w + R.uniform(.004, .012)
        for z in (.4, 1.55): p = (a + b) / 2 - n * .04; hr.box((L, .04, .09), (p[0], p[1], z), (0, 0, ang))
        for s in np.arange(0, L + .1, 2.4): p = a + d * s - n * .1; hr.box((.1, .1, 2.12), (p[0], p[1], 1.06), (0, 0, ang))
        p = (a + b) / 2; hr.box((L, .09, .03), (p[0], p[1], 2.0), (0, 0, ang), .006)
    run((-19.2, 31), (31.4, 31), -1); run((-19.2, -9), (-19.2, 31), -1); run((31.4, 31), (31.4, -4), -1); h.put("fence", M_fence); hr.put("rails", M_fence)

M_paint = None
def paint(name, c, dirt=.5, sc=1.):
    m = Mat(name); p = m.pos(); st = m.noise(m.scale(p, (5., 5., .5)), 1.6 * sc, 5., .65); bl = m.noise(p, 1.1, 4.); col = m.mix(c, tuple(np.array(rgb(c)) * .84), m.attr("var")); col = m.mix(col, "8b8470", m.math("MULTIPLY", m.fit(st, .5, .78), dirt)); z = m.n("SeparateXYZ", Vector=p).outputs[2]; col = m.mix(col, "6f6a50", m.math("MULTIPLY", m.fit(m.math("ADD", z, m.math("MULTIPLY", bl, .9)), 1.6, .5), dirt)); fl = m.fit(m.noise(p, 17., 5., .7), .69, .72); col = m.mix(col, "8f8272", m.math("MULTIPLY", fl, dirt * 1.1)); g = m.noise(m.scale(p, (1., 1., 9.)), 5., 4., .6)
    return m.done(m.pbr(col, .52, m.bump(m.math("SUBTRACT", g, m.math("MULTIPLY", fl, .8)), .003), Specular_IOR_Level=.4))
def house():
    x0, y0, x1, y1, z0, z1 = 9.6, 11.27, 27., 22., .52, 5.75; wall = paint("clapboard", "d9d4c3", .45); trim = paint("trim", "ece8dc", .3); base = Mat("brick"); p = base.pos(); br = base.n("TexBrick", {"offset": .5}, Vector=base.n("CombineXYZ", i0=base.math("ADD", base.n("SeparateXYZ", Vector=p).outputs[0], base.n("SeparateXYZ", Vector=p).outputs[1]), i1=base.n("SeparateXYZ", Vector=p).outputs[2]).outputs[0], Color1="7f4130", Color2="98604a", Mortar="a39a88", Scale=1., Mortar_Size=.006, Brick_Width=.22, Row_Height=.075); bc = base.mix(br.outputs[0], "3a2c24", base.fit(base.noise(p, 6., 5., .7), .45, .8, 0., .6)); M_brick = base.done(base.pbr(bc, .88, base.bump(base.math("ADD", base.math("MULTIPLY", br.outputs[1], -1.), base.math("MULTIPLY", base.noise(p, 60.), .3)), .008)))
    b = Heap(); b.box((x1 - x0 - .06, .3, z0 + .1), ((x0 + x1) / 2, y0 + .19, z0 / 2 - .05), bev=.01); b.box((.3, y1 - y0 - .06, z0 + .1), (x0 + .19, (y0 + y1) / 2, z0 / 2 - .05), bev=.01); b.put("plinth", M_brick)
    w, t, g, cur, dk = Heap(), Heap(), Heap(), Heap(), Heap(); wins = [("f", 17.6, 2.35, 1.25, 1.7), ("s", 14.0, 2.35, 1.1, 1.6), ("s", 18.2, 2.35, 1.1, 1.6), ("s", 16.1, 4.7, .9, 1.1)]; e = .148
    for face in "fs":
        a0, a1 = (x0, x1) if face == "f" else (y0, y1); w.xf = t.xf = None
        for i in range(int((z1 - z0) / e) + 1):
            z = z0 + (i + .5) * e; s = a0 + .05
            while s < a1:
                l = min(R.uniform(2.6, 4.9), a1 - s); cuts = [(c - ww / 2, c + ww / 2) for f_, c, zc, ww, hh in wins if f_ == face and abs(z - zc) < hh / 2 + e / 2]; parts = [(s, s + l)]
                for ca, cb in cuts: parts = [q for pa, pb in parts for q in ((pa, min(pb, ca)), (max(pa, cb), pb)) if q[1] - q[0] > .02]
                for pa, pb in parts:
                    c, ll = (pa + pb) / 2, pb - pa - .003; tilt = .075 + R.normal(0, .006); w.box((ll, .016, e + .018), (c, y0 + R.normal(0, .0012), z), (-tilt, 0, 0), .003) if face == "f" else w.box((.016, ll, e + .018), (x0 + R.normal(0, .0012), c, z), (0, tilt, 0), .003)
                s += l
    t.box((.13, .13, z1 - z0 + .1), (x0 - .005, y0 - .005, (z0 + z1) / 2), bev=.006); t.box((x1 - x0, .035, .2), ((x0 + x1) / 2, y0 - .02, z0 + .02), bev=.005); t.box((.035, y1 - y0, .2), (x0 - .02, (y0 + y1) / 2, z0 + .02), bev=.005)
    for face, c, zc, ww, hh in wins:
        xf = (np.eye(3), (c, y0, zc)) if face == "f" else (np.array([[0, 1., 0], [-1., 0, 0], [0, 0, 1.]]), (x0, c, zc))         # local: x along the wall, -y out of it
        for h in (t, g, cur, dk): h.xf = xf
        for s in (-1, 1): t.box((.11, .05, hh + .22), (s * (ww / 2 + .05), -.03, 0), bev=.005); t.box((.045, .06, hh), (s * (ww / 2 - .02), .015, 0)); 
        t.box((ww + .28, .06, .13), (0, -.035, hh / 2 + .06), bev=.005); t.box((ww + .36, .10, .03), (0, -.05, hh / 2 + .14), bev=.005); t.box((ww + .30, .13, .045), (0, -.055, -hh / 2 - .02), bev=.008)
        for z, dy in ((0, .02), (hh / 2 - .025, .03), (-hh / 2 + .035, .02)): t.box((ww, .045, .05), (0, dy, z))
        for q in (0,): t.box((.022, .035, hh), (q, .03, 0)); [t.box((ww, .035, .022), (0, .03, zz)) for zz in (hh / 4, -hh / 4)]
        g.add([(-ww / 2, .035, -hh / 2), (ww / 2, .035, -hh / 2), (ww / 2, .035, hh / 2), (-ww / 2, .035, hh / 2)], np.array([[0, 1, 2, 3]])); dk.box((ww + .5, .02, hh + .5), (0, 1.3, 0)); [dk.box((.02, 1.3, hh + .5), (s * (ww / 2 + .2), .66, 0)) for s in (-1, 1)]; [dk.box((ww + .5, 1.3, .02), (0, .66, s * (hh / 2 + .2))) for s in (-1, 1)]
        for s in (-1, 1): cur.grid(lambda u, v, s=s: (s * (ww / 2 - u * ww * (.30 + .06 * v)), .13 + .025 * np.sin(u * 23 + s) * (.6 + .4 * v), hh / 2 - v * hh), 40, 6)
    for h in (t, g, cur, dk): h.xf = None
    # downpipe, gutter, eave, roof
    t2 = Heap(); t2.tube([(x0 - .07, y0 + .35, .25), (x0 - .07, y0 + .35, z1 - .25), (x0 - .20, y0 + .20, z1 - .05), (x0 - .20, y0 - .3, z1 + .02)], .038, 12); a = np.linspace(PI, 2 * PI, 9)
    for s in (0, 1): t2.grid(lambda u, v, s=s: (x0 - .5 + u * (x1 - x0 + .5), y0 - .47 + (.065 - .004 * s) * np.cos(PI + v * PI), z1 + .10 + (.065 - .004 * s) * np.sin(PI + v * PI)), 2, 9)
    t2.put("gutter", paint("gutter", "e4e1d8", .5), True); t.box((x1 - x0 + .5, .42, .025), ((x0 + x1) / 2 - .25, y0 - .2, z1 + .02)); t.box((x1 - x0 + .5, .03, .2), ((x0 + x1) / 2 - .25, y0 - .40, z1 + .10)); r = Heap(); pitch = math.radians(38); L = (y1 - y0) / 2 + .45; n = int(L / math.cos(pitch) / .145)
    for i in range(n):
        s = x0 - .52 + R.uniform(-.2, 0); d = i * .145
        while s < x1: ww = R.uniform(.16, .32); r.box((ww - .006, .24, .012), (s + ww / 2, y0 - .46 + (d + .1) * math.cos(pitch), z1 + .17 + (d + .1) * math.sin(pitch) + R.normal(0, .002)), (pitch - .045, 0, R.normal(0, .004)), .002); s += ww
    m = Mat("shingle"); c = m.mix("3f3d3b", "6c6660", m.attr("var")); c = m.mix(c, "4e5638", m.fit(m.noise(m.pos(), 1.6, 5.), .55, .75, 0., .5)); r.put("roof", m.done(m.pbr(m.mix(c, "8a857c", m.fit(m.noise(m.pos(), 160., 2.), .5, .8, 0., .5)), .92, m.bump(m.noise(m.pos(), 120., 2.), .004))))
    yr = y0 - .45 + L * 1.; zr = z1 + .16 + L * math.tan(pitch); gb = Heap(); ym = (y0 + y1) / 2          # the gable end, boarded like the walls
    for i in range(int((zr - z1) / e)):
        z = z1 + (i + .5) * e; half = (zr - z) / math.tan(pitch) - .4
        if half > .1: gb.box((.016, 2 * half, e + .018), (x0, ym, z), (0, .075, 0), .003)
    gb.put("gable", wall); ln = L / math.cos(pitch); [t.box((.035, ln, .2), (x0 - .5, ym + s * L / 2, (zr + z1) / 2 + .10), (-s * pitch, 0, 0)) for s in (-1, 1)]; [t.box((.5, ln, .02), (x0 - .25, ym + s * L / 2, (zr + z1) / 2 + .02), (-s * pitch, 0, 0)) for s in (-1, 1)]
    w.put("boards", wall); t.put("trim", trim); gl = Mat("pane"); g.put("panes", gl.done(gl.n("MixShader", i0=gl.math("ADD", gl.math("MULTIPLY", gl.n("LayerWeight", Blend=.5).outputs[1], .75), .13, clamp=True), i1=gl.n("BsdfTransparent", Color="c5d0cc").outputs[0], i2=gl.n("BsdfGlossy", Color="ffffff", Roughness=.0, Normal=gl.bump(gl.noise(gl.pos(), 1.7, 1.), .02, .35)).outputs[0]).outputs[0])); c = Mat("curtain"); cur.put("curtains", c.done(c.n("MixShader", i0=.4, i1=c.pbr("efe9da", .9), i2=c.n("BsdfTranslucent", Color="efe6d0").outputs[0]).outputs[0]), True); dk.put("indoors", plain("indoors", "2a2520", .9))
    o = Heap(); o.box((4.7, .08, 2.64), (12.9, 10.8, 3.9), (.29, 0, 0)); o = o.put("tv_shadow", M_soil); o.visible_camera = False; o.visible_glossy = False              # the game hangs its television here
    # climbing rose on the corner
    n = 900; t_ = R.random(n); s = R.random(n) < .5; hgt = 4.6 * t_ ** .8; wd = (1.1 + .5 * np.sin(hgt * 2.1)) * (1.15 - .5 * t_); a = R.random(n) * wd; P = np.where(s[:, None], np.stack([x0 + a * .75, np.full(n, y0 - .10), hgt], 1), np.stack([np.full(n, x0 - .10), y0 + a * 1.6, hgt], 1)); P += R.normal(0, .06, (n, 3)); P[:, 2] = np.abs(P[:, 2]); o = np.where(s[:, None], [0, -1., 0], [-1., 0, 0]); d = unit(o * .8 + R.normal(0, .5, (n, 3)) + np.array([0, 0, -.1])); scatter("rose_leaves", T_rose, P, rot_to_euler(frame(d, roll=R.normal(0, .5, n))), R.uniform(.7, 1.1, n)); k = R.random(n) < .36; Q = P[k] + o[k] * .20; scatter("roses", F_rose, Q, rot_to_euler(frame(np.cross(o[k] + R.normal(0, .3, Q.shape), (1., .3, 0)), o[k] + np.array([0, 0, .3]))) if False else np.stack([R.normal(.9, .3, k.sum()) * s[k], -R.normal(.9, .3, k.sum()) * ~s[k], R.normal(0, .4, k.sum())], 1), R.uniform(.9, 1.35, k.sum()))
    h = Heap()
    for q in range(5): z = np.linspace(0, 4.2 - q * .4, 12); h.tube(np.stack([x0 - .06 - .02 * q + .05 * np.sin(z * 3 + q) + (q % 2) * .4 * z / 4, np.full(12, y0 - .07) - .03 * np.cos(z * 2 + q), z], 1), np.linspace(.016, .006, 12), 6)
    h.put("rose_wood", M_oakbark, True)

def pots():
    m = Mat("terracotta"); c = m.mix("a55a38", "c17a52", m.noise(m.pos(), 5., 5., .7)); c = m.mix(c, "d9c8b4", m.fit(m.noise(m.pos(), 9., 6., .7), .52, .75, 0., .65)); T = m.done(m.pbr(c, .85, m.bump(m.noise(m.pos(), 60.), .002))); h, e = Heap(), Heap()
    for x, y, r, kind in ((8.55, 9.75, .27, "red"), (9.25, 9.45, .2, "lime"), (8.15, 9.05, .17, "lav"), (-7.2, 5.5, .28, "red"), (-6.55, 5.25, .19, "lime"), (16.2, 9.6, .3, "red")):
        h.lathe([(0, 0), (r * .68, 0), (r * .70, .01), (r * .93, r * 1.35), (r * 1.04, r * 1.36), (r * 1.07, r * 1.40), (r * 1.07, r * 1.72), (r * 1.03, r * 1.76), (r * .95, r * 1.74), (r * .92, r * 1.5)], (x, y, 0), 36); e.lathe([(r * .93, r * 1.58), (r * .4, r * 1.62), (.001, r * 1.62)], (x, y, 0), 24); top = np.array([x, y, r * 1.6])
        if kind == "red":
            mound("ger", T_lime if r < .2 else T_shr, top, (r * 1.5, r * 1.5, r * 1.5), 90, .55, int(x * 10) % 97); n = 170; k = 9; c0 = unit(R.normal(0, 1, (k, 3))); c0[:, 2] = np.abs(c0[:, 2]) + .35; c0 = unit(c0) * r * 1.65; P = top + c0[R.integers(0, k, n)] + R.normal(0, .028, (n, 3)); scatter("gerf", F_red, P, np.stack([R.normal(.4, .5, n), R.normal(0, .5, n), U3(0, 6, n)], 1), R.uniform(.9, 1.3, n))
        elif kind == "lime": mound("lim", T_lime, top, (r * 1.7, r * 1.7, r * 1.4), 110, .8, 5)
        else: lavender(x, y, r * 1.6, 70, .1)
    h.put("pots", T, True); e.put("potsoil", M_soil)
def lavender(x, y, z, n, rad): a, q = U3(0, 6.28, n), rad * np.sqrt(R.random(n)); scatter("lav", F_lav, np.stack([x + np.cos(a) * q, y + np.sin(a) * q, np.full(n, z)], 1), np.stack([-np.sin(a) * q / rad * .5, np.cos(a) * q / rad * .5, U3(0, 6, n)], 1), R.uniform(.8, 1.15, n)); m = max(3, n // 25); a = U3(0, 6.28, m); scatter("lavg", LAVG, np.stack([x + np.cos(a) * rad * .5, y + np.sin(a) * rad * .5, np.full(m, z - .01)], 1), scl=R.uniform(.8, 1.2, m))
LAVG = kinds([tuft("lavg%d" % i, G_grey, i, n=170, rad=.10, h=(.12, .30), w=(.003, .006), lean=.6, seed=60 + i) for i in range(3)])

def beds():
    h, e = Heap(), Heap()
    for bx, by, w, l in BEDS:
        for z in (.09, .27): [h.box((.05, l, .175), (bx + s * w / 2, by, z), bev=.006) for s in (-1, 1)]; [h.box((w, .05, .175), (bx, by + s * l / 2, z), bev=.006) for s in (-1, 1)]
        [h.box((.09, .09, .42), (bx + a * (w / 2 - .06), by + b * l / 2 * k, .2), bev=.006) for a in (-1, 1) for b in (-1, 1) for k in (.975, .02)]; e.grid(lambda u, v: (bx + (u - .5) * (w - .06), by + (v - .5) * (l - .06), .29 + .05 * fbm(u * 8 + bx, v * 22, 3) + .05 * np.cos(u * 4 * PI) * -1), 30, 80)
    h.put("bedboards", M_bedwood); e.put("bedsoil", soil("bedsoil", "1f140c", "453120"), True); bx, by, w, l = BEDS[0]
    for i in range(7):
        for s in (-.36, .36): x, y = bx + s + R.normal(0, .04), by - l / 2 + .4 + i * .63 + R.normal(0, .05); r = R.uniform(.30, .37); mound("spud", T_pot, (x, y, .30), (r, r, r * 1.35), 85, 1., i * 2 + int(s > 0), .25, .7); n = 9; a = U3(0, 6.28, n); q = r * .55 * np.sqrt(R.random(n)); scatter("spudf", F_spud, np.stack([x + np.cos(a) * q, y + np.sin(a) * q, np.full(n, .30 + r * 1.42) + R.normal(0, .03, n)], 1), np.stack([R.normal(.3, .4, n), R.normal(0, .4, n), U3(0, 6, n)], 1), R.uniform(1., 1.5, n))
    bx, by, w, l = BEDS[1]; c = Heap(); tom = []
    for i in range(5):
        for s in (-.38, .38): x, y = bx + s, by - l / 2 + .45 + i * .9; c.tube([(x, y, .2), (x + R.normal(0, .04), y + R.normal(0, .04), 1.9)], .009, 6); mound("tom", T_pot, (x, y, .35), (.27, .27, 1.35), 110, .95, 50 + i * 2 + int(s > 0), .2, .1); n = 13; a = U3(0, 6.28, n); tom.append(np.stack([x + np.cos(a) * .25, y + np.sin(a) * .25, U3(.5, 1.45, n)], 1))
    c.put("canes", plain("cane", "a8905a", .6), True); b = Heap(); b.lathe([(math.sin(a) * .036, -math.cos(a) * .031) for a in np.linspace(.02, PI - .02, 9)], k=14); scatter("tomatoes", kinds([b.put("tomato", plain("tomato", "b8200f", .22), True, do_link=False)]), np.vstack(tom), scl=R.uniform(.8, 1.25, 13 * 10))

def barrow(x, y, turn):
    M = np.array(Matrix.Rotation(turn, 3, "Z")); g, w, k = Heap(), Heap(), Heap(); g.xf = w.xf = k.xf = (M, (x, y, 0)); n = 12
    def tray(u, v):       # a pressed steel tub, deeper and narrower towards the wheel
        a = u * 2 * PI; c, s = np.cos(a), np.sin(a); sq = lambda q: np.sign(q) * np.abs(q) ** .55; r = np.where(v < .5, .62 + .38 * (v / .5) * 0, 1.); f = np.clip(v / .8, 0, 1); rx, ry = .24 + .13 * f, .30 + .20 * f; z = .34 + .30 * f + .0 * r; o = np.where(v > .8, (v - .8) * .12, 0); return sq(c) * (rx + o), sq(s) * (ry + o) + .04, z + .05 * np.sin(a) * f
    g.grid(tray, 60, 14); g.grid(lambda u, v: ((u - .5) * .42, (v - .5) * .54 + .04, .345 + 0 * u), 4, 4); [w.tube([(s * .16, .62, .20), (s * .20, .30, .30), (s * .26, -.40, .40), (s * .29, -.85, .56)], .02, 10) for s in (-1, 1)]; [k.tube([(s * .24, -.20, .37), (s * .27, -.30, .02), (s * .27, -.12, .02), (s * .22, .05, .33)], .012, 8) for s in (-1, 1)]; a = np.linspace(0, 2 * PI, 25); k.tube(np.stack([0 * a, .66 + np.cos(a) * .165, .20 + np.sin(a) * .165], 1), .035, 10, cap=False); k.tube([(-.17, .66, .2), (.17, .66, .2)], .012, 8)
    m = Mat("tub"); c = m.mix("3f6b4d", "35593f", m.noise(m.pos(), 4.)); ru = m.fit(m.noise(m.pos(), 11., 6., .7), .55, .64); g.put("tub", m.done(m.pbr(m.mix(c, "6b3a1e", ru), m.math("ADD", m.math("MULTIPLY", ru, .4), .4))), True); w.put("shafts", M_teak, True); k.put("tyre", plain("tyre", "1b1a19", .8), True)
    b = Heap(); b.grid(lambda u, v: (np.cos(u * 2 * PI) * np.sin(v * PI) * .042, np.sin(u * 2 * PI) * np.sin(v * PI) * .055, -np.cos(v * PI) * .036), 17, 11); m = Mat("spudskin"); s = kinds([b.put("spud", m.done(m.pbr(m.mix(m.mix("8a6238", "b08a58", m.rand()), "5a3d22", m.fit(m.noise(m.obj(), 60., 5.), .5, .8)), .8, m.bump(m.noise(m.obj(), 90.), .003))), True, do_link=False)]); n = 230; a, q = U3(0, 6.28, n), np.sqrt(R.random(n)); P = np.stack([np.cos(a) * q * .30, np.sin(a) * q * .43 + .04, .60 + .13 * (1 - q ** 2) + R.uniform(-.05, .02, n)], 1) @ M.T + np.array([x, y, 0]); scatter("spuds", s, P, U3(0, 6.28, (n, 3)), R.uniform(.9, 1.45, n))

def table_set(x, y):
    h, z = Heap(), Heap(); r = .62
    for i in range(11): px = -r + (i + .5) * 2 * r / 11; ln = 2 * math.sqrt(max(.02, r * r - px * px)); h.box((ln, 2 * r / 11 - .008, .024), (x, y + px, .73), bev=.004)
    for a in range(4): z.box((.045, .045, .72), (x + .36 * math.cos(a * PI / 2 + .78), y + .36 * math.sin(a * PI / 2 + .78), .36)); h.box((1.0, .05, .05), (x, y, .69), (0, 0, a * PI / 4))
    for a, d in ((-2.5, 1.05), (-.55, 1.1), (1.2, 1.1), (2.6, 1.15)):
        cx, cy = x + math.cos(a) * d, y + math.sin(a) * d; M = np.array(Matrix.Rotation(a + PI / 2 + R.normal(0, .15), 3, "Z")); h.xf = z.xf = (M, (cx, cy, 0))         # chairs look at the table (local +y)
        for i in range(6): h.box((.46, .062, .018), (0, -.2 + i * .074, .45), bev=.004)
        for s in (-1, 1): z.box((.038, .038, .45), (s * .21, .18, .225)); z.box((.038, .038, .92), (s * .21, -.24, .46), (.12, 0, 0)); h.box((.03, .46, .04), (s * .21, -.02, .43)); h.box((.05, .5, .022), (s * .235, -.02, .65)); z.box((.035, .035, .2), (s * .235, .17, .55))
        for i in range(6): z.box((.05, .014, .40), (-.165 + i * .066, -.265, .70), (.12, 0, 0))
        h.box((.46, .025, .07), (0, -.29, .91), (.12, 0, 0)); h.xf = z.xf = None
    h.put("teak", M_teak); p = Heap(); p.tube([(x, y, 0), (x, y, 2.62)], .02, 12); p.lathe([(.24, 0), (.24, .05), (.05, .09), (.03, .3)], (x, y, 0), 24); z.put("teakz", M_teakz); p.put("pole", M_teakz, True); n = 8; c = Heap(); R0 = 1.45
    def canvas(u, v):       # eight panels, sagging between the ribs, with a skirt
        a = u * 2 * PI; k = np.abs(((u * n) % 1) - .5) * 2; f = np.minimum(v / .9, 1); q = f * R0 * (1 - .06 * (1 - k ** 2)); sk = np.maximum(v - .9, 0) / .1; return x + np.cos(a + .2) * (q + sk * .01), y + np.sin(a + .2) * (q + sk * .01), 2.62 - .52 * f ** 1.12 - .035 * (1 - k ** 2) * f - sk * (.16 + .012 * np.sin(u * 90))
    c.grid(canvas, 129, 22); m = Mat("canvas"); col = m.mix("e9e0c8", "d8ccb0", m.noise(m.pos(), 2.2, 4.)); c.put("parasol", m.done(m.n("MixShader", i0=.42, i1=m.pbr(col, .9, m.bump(m.noise(m.pos(), 240., 2.), .001)), i2=m.n("BsdfTranslucent", Color="f0e2bd").outputs[0]).outputs[0]), True); rib = Heap(); [rib.tube([(x, y, 2.58), (x + math.cos(i * PI / 4 + .2) * R0 * .97, y + math.sin(i * PI / 4 + .2) * R0 * .97, 2.07)], .009, 6) for i in range(n)]; rib.put("ribs", M_teakz)
    j = Heap(); j.lathe([(.0, .745), (.055, .745), (.075, .80), (.07, .88), (.045, .94), (.052, .98)], (x + .2, y - .15, 0), 24); [j.lathe([(.0, .745), (.03, .745), (.036, .85), (.033, .85), (.028, .752)], (x + dx, y + dy, 0), 18) for dx, dy in ((-.25, -.1), (.02, -.32), (.33, .15))]; j.put("jug", plain("glaze", "e8e4da", .15), True)

def washing(xa, xb, y):
    h = Heap(); [h.tube([(x, y, 0), (x, y, 2.15)], .045, 12) for x in (xa, xb)]; [h.box((.07, 1.1, .07), (x, y, 2.12)) for x in (xa, xb)]; h.put("lineposts", M_fence, True); w = Heap(); sag = lambda x, d: 2.13 - .13 * np.sin((x - xa) / (xb - xa) * PI) - d * 0; c = {}
    for o in (-.4, .0, .4): x = np.linspace(xa, xb, 24); w.tube(np.stack([x, np.full(24, y + o), sag(x, 0)], 1), .003, 4)
    w.put("lines", plain("line", "c9c7bd", .6)); pegs = Heap()
    for i, (a, b, H, o, col, bl) in enumerate(((.25, 2.25, 1.55, -.4, "f3f1ea", .34), (2.4, 3.05, .72, -.4, "c9d8e2", .15), (3.15, 3.8, .72, -.4, "c9d8e2", .18), (2.6, 4.7, 1.5, .4, "efe9dc", .3), (3.95, 5.35, 1.2, -.4, "e6c9c4", .28))):
        k = Heap(); sd = i * 7.7
        def cloth(u, v):
            x = xa + a + u * (b - a); f = .035 * np.sin(u * 21 + sd) + .05 * np.sin(u * 8.5 + sd * 2 + v * 1.4) + .02 * np.sin(u * 47 + sd); return x + .02 * np.sin(v * 5 + sd), y + o + f * (.25 + .9 * v) + bl * v ** 1.6 * (.75 + .25 * np.sin(u * 3 + sd)), sag(x, 0) - v * H + .015 * np.sin(u * 13 + sd) * v + .10 * bl * v ** 2 - .012 * np.sin(u * PI * 4) ** 2 * (1 - v)
        k.grid(cloth, 110, 60); m = Mat("linen%d" % i); cc = m.mix(col, tuple(np.array(rgb(col)) * .9), m.noise(m.pos(), 3.)); m.sway(.35); k.put("linen%d" % i, m.done(m.n("MixShader", i0=.45, i1=m.pbr(cc, .9, m.bump(m.noise(m.pos(), 300., 2.), .0008)), i2=m.n("BsdfTranslucent", Color=col).outputs[0]).outputs[0]), True)
        [pegs.box((.012, .03, .08), (xa + a + f * (b - a), y + o, sag(xa + a + f * (b - a), 0) - .01)) for f in (.02, .5, .98)]
    pegs.put("pegs", M_teakz); b = Heap(); bx, by = xa + 3.2, y - 1.25; b.lathe([(.0, .02), (.23, .02), (.29, .16), (.31, .30), (.33, .30), (.30, .15)], (bx, by, 0), 40); m = Mat("wicker"); q = m.math("MULTIPLY", m.math("SINE", m.math("MULTIPLY", m.n("SeparateXYZ", Vector=m.pos()).outputs[2], 260.)), .5); b.put("basket", m.done(m.pbr(m.mix("7d5730", "b98f58", m.math("ADD", q, .5)), .7, m.bump(q, .01))), True); k = Heap(); k.grid(lambda u, v: (bx + (u - .5) * .5, by + (v - .5) * .5, .26 + .12 * fbm(u * 5, v * 5) - .3 * np.maximum(np.hypot(u - .5, v - .5) - .42, 0)), 30, 30); k.put("inbasket", plain("folded", "ece8de", .9), True)

def swing(oak_limb, x, y, z):
    h, r = Heap(), Heap(); h.box((.62, .24, .035), (x, y, .52), (.02, .03, .12), .008); [r.tube([(x + s * .27, y + s * .033, .50), (x + s * .27, y + s * .033, .56), (x + s * .24, y, z)], .011, 8) for s in (-1, 1)]; h.put("seat", M_teak); r.put("ropes", plain("rope", "b39a6b", .9))

# ================================================================== planting
def borders():
    kinds_ = [(T_shr, (.6, .55, .75), 330, 1.1), (T_dark, (.55, .5, .55), 520, 1.), (T_hyd, (.65, .6, .7), 210, 1.), (T_lime, (.45, .45, .45), 260, 1.)]; back = [(x, 30.0 + R.normal(0, .15)) for x in np.arange(-18, 9.5, 1.15)] + [(-18.0 + R.normal(0, .15), y) for y in np.arange(-6, 29, 1.25)] + [(30.4 + R.normal(0, .15), y) for y in np.arange(1, 30, 1.7)]
    for i, (x, y) in enumerate(back):
        tw_, rad, n, s = kinds_[[0, 2, 0, 1, 0, 2, 3, 1][(i * 5 + i // 3) % 8]]; k = R.uniform(1., 1.75); mound("bush%d" % i, tw_, (x, y, .0), np.array(rad) * k * (1., 1., R.uniform(1., 1.5)), int(n * k), s, i)
        if tw_ is T_hyd: heads(x, y, 0, np.array(rad) * k, 26, R.random())
    x = np.arange(-15.6, 9, .5) + R.normal(0, .12, 50)[:len(np.arange(-15.6, 9, .5))]; groups = [("lav", 0), (F_shasta, 26), (F_echi, 22), ("lav", 0), (F_rud, 24), (F_delph, 9), (F_shasta, 26), ("long", 0), (F_echi, 22), (F_fox, 8)]
    def drift(px, py, g):
        kind, n = g
        if kind == "lav": lavender(px, py, 0, 75, .19); return
        if kind == "long": scatter("ornam", LONG, [(px, py, 0)], scl=R.uniform(.9, 1.25, 1)); return
        a, q = U3(0, 6.28, n), .30 * np.sqrt(R.random(n)); P = np.stack([px + np.cos(a) * q, py + np.sin(a) * q, np.zeros(n)], 1); scatter("flw", kind, P, np.stack([R.normal(0, .12, n), R.normal(0, .12, n), R.normal(0, .5, n)], 1), R.uniform(.85, 1.3, n)); scatter("flwg", TUFT, P[:n // 2 + 1], scl=R.uniform(1.2, 1.9, n // 2 + 1), tint=.35); mound("flwl", T_lime if n % 4 else T_shr, (px, py, 0), (.26, .26, .22), 34, .8, int(abs(px) * 10))
    for i, px in enumerate(x): e = back_edge(np.array(px)); [drift(px + R.normal(0, .1), e + d + R.normal(0, .08), groups[int(i // 2.6 + k * 3) % 10]) for k, d in enumerate((.28, .85))]
    for i, py in enumerate(np.arange(-3, 27.5, .55)): e = left_edge(np.array(py)); [drift(e - d + R.normal(0, .08), py + R.normal(0, .1), groups[int(i // 2.4 + 4 + k * 3) % 10]) for k, d in enumerate((.28, .85))]
    # along the house
    for i, (x, y, k) in enumerate(((10.9, 10.75, 1.), (12.3, 10.7, 1.2), (13.8, 10.75, 1.05), (15.2, 10.7, 1.15), (16.9, 10.75, .95), (18.4, 10.7, 1.1), (19.9, 10.7, 1.1))): mound("hydr%d" % i, T_hyd, (x, y, 0), (.72 * k, .55 * k, .85 * k), int(230 * k), 1., 80 + i); heads(x, y, 0, np.array((.72, .55, .85)) * k, 34, (.1, .9, .2, .75, .15, .95, .4)[i])
    [lavender(px, 10.12 + R.normal(0, .04), 0, 75, .18) for px in np.arange(10.2, 20.5, .46)]; [lavender(8.95 + R.normal(0, .04), py, 0, 75, .18) for py in np.arange(11.2, 21, .5)]
def heads(x, y, z, rad, n, hue):
    d = unit(R.normal(0, 1, (n, 3)) + np.array([0, -.55, .55])); d[:, 2] = np.abs(d[:, 2]); P = d * np.asarray(rad) * 1.06 + np.array([x, y, z]); M = frame(np.cross(d, (1., .2, .1)), d); scatter("heads", F_hyd, P, rot_to_euler(M), R.uniform(.85, 1.35, n), np.clip(hue + R.normal(0, .12, n), 0, 1))

def trees():
    oak = tree("oak", T_oak, M_oakbark, 4, 13.5, .47, at=(-9.6, 13.2, -.05), thin=.76, limbs=15, first=.30, spread=1.12, dens=1.12, lean=(.05, -.02), extra=((.27, .12, 5.6, 1.32), (.33, 2.6, 5.2, 1.2), (.30, -1.5, 4.6, 1.2)))
    lin = tree("linden", T_lin, M_bark2, 11, 13, .30, 1.1, limbs=18, first=.16, dens=1.2); mp = tree("maple", T_map, M_bark2, 23, 14.5, .36, 1.15, limbs=18, first=.15, spread=1.1, dens=1.1); bi = tree("birch", T_bir, M_birch, 31, 13, .17, 1.15, limbs=34, first=.2, spread=.7, shape="tall", dens=1.75, up=-.35); sp = tree("spruce", T_nee, M_bark2, 41, 17, .24, 1.35, limbs=74, first=.05, spread=.66, shape="cone", dens=1.15, up=-.25)
    for c, x, y, t, s in ((mp, -23, 24, 0, .95), (lin, -17.5, 38, 1, 1.), (bi, -12.8, 35.8, 2, .95), (bi, -10.9, 38, 4, .85), (sp, 18.5, 44, 0, .95), (mp, 21, 38, 4, 1.05), (sp, -22.5, 45, 1, 1.1), (sp, -19.5, 47, 2, .95), (lin, 30, 34, 5, 1.1), (mp, 35.5, 17, 2, .9), (lin, 34, 5, 1, .8), (lin, -27, 10, 2, 1.0), (bi, -23.5, 2.5, 1, .9), (lin, -16.8, -2.8, 2.2, .82), (lin, -20, 54, 4, 1.1), (lin, 12.6, 47, 3, .72), (mp, 21, 58, 1, 1.1), (mp, -32, 40, 3, 1.1)): plant(c, (x, y, -.1), t, s)
    for i, x in enumerate(np.arange(-26, 24, 1.9)): k = 1. if x < -9 or x > 11 else .62; mound("hedge%d" % i, (T_shr, T_dark, T_hyd)[i % 3], (x + R.normal(0, .3), 33.4 + R.normal(0, .4), 0), np.array((1.35, 1.1, 1.)) * (1, 1, R.uniform(2.3, 3.4) * k), (640, 900, 520)[i % 3], (1.5, 1.9, 1.15)[i % 3], 300 + i, .7)
    fa = tree("far_a", T_lin, M_bark2, 51, 13, .3, 2.3, limbs=14, first=.10, dens=.75); fb = tree("far_b", T_map, M_bark2, 52, 15, .3, 2.3, limbs=14, first=.10, dens=.7)
    for i in range(230):      # hedgerows and copses, thicker towards the sides, with a long view down the middle
        x, y = R.uniform(-150, 150), 66 + 200 * R.random() ** 1.3
        if -.12 < (x - 1.65) / (y + 9.75) < .30 and y < 150: y = R.choice([157., 163., 205., 212.]) + .10 * x + R.normal(0, 2.5)
        if i % 4: y = (88, 118, 160, 215)[i // 4 % 4] + .12 * x + R.normal(0, 1.6)
        plant((fa, fb)[i % 2], (x, y, hill(x, y) - .4), R.uniform(0, 6), R.uniform(.55, 1.) * (.8 if y > 110 else 1.))
def hill(x, y): return 12. * np.clip((np.asarray(y) - 60) / 210, 0, 1) ** 1.25 * (.45 + 1.1 * fbm(np.asarray(x) * .010 + 3, np.asarray(y) * .008, 2))

def meadow():       # beyond the fence: uncut grass gone to seed
    n = 15000; y = 34.5 + 62 * R.random(n) ** 1.5; x = 1.65 + (y + 9.75) * R.uniform(-1.25, 1.25, n); t = np.clip(fbm(x * .05, y * .09, 3) * 1.5 - .1 + R.normal(0, .08, n), 0, 1); scatter("meadow", LONG, np.stack([x, y, hill(x, y) - .1], 1), scl=np.stack([R.uniform(2.6, 4.2, n)] * 2 + [R.uniform(.7, 1.25, n)], 1), tint=t)

def can(x, y, turn):      # a zinc watering can
    h = Heap(); h.xf = (np.array(Matrix.Rotation(turn, 3, "Z")), (x, y, .012)); h.lathe([(.0, .0), (.125, .0), (.13, .02), (.115, .26), (.10, .30), (.085, .31), (.085, .29), (.0, .28)], k=32); h.tube([(.11, 0, .07), (.20, 0, .16), (.30, 0, .33)], np.array([.022, .017, .013]), 12); h.lathe([(.0, 0), (.0, 0)], k=6); a = np.linspace(-.5, PI * .95, 12); h.tube(np.stack([-.10 - .085 * np.sin(np.linspace(0, PI, 12)), 0 * a, np.linspace(.06, .30, 12)], 1), .008, 8); h.tube(np.stack([np.linspace(-.09, .09, 9), np.zeros(9), .30 + .085 * np.sin(np.linspace(0, PI, 9))], 1), .008, 8); h.tube([(.295, 0, .325), (.33, 0, .365)], np.array([.014, .045]), 14)
    m = Mat("zinc"); n = m.noise(m.pos(), 9., 5., .7); h.put("can", m.done(m.pbr(m.mix("8d9392", "b9bdbb", n), m.fit(n, .3, .7, .32, .55), Metallic=.85)), True)

def stand():      # what the game puts here (the belt and the counter; the stage is at the far end for now, World.YARD_STAGE), so that the ground beneath it gets its share of the sky; the camera does not see it
    h = Heap(); h.box((10, .55, .12), (0, -.72, .26)); h.box((20, 4.4, .5), (0, -4.25, .25)); o = h.put("stand", plain("standin", "4a4238", .8)); o.visible_camera = False

for f in (ground, turf, fence, house, pots, beds, borders, trees, meadow, stand): f(); print("built", f.__name__)
barrow(-4.4, 10.6, 2.45); table_set(6.4, 18.8); washing(-7.2, -1.2, 24.6); can(-5.75, 5.15, .5); swing(None, -6.2, 12.6, 4.55)

# ================================================================== light and air
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 4.6; sun.color = (1., .865, .69); sun.angle = math.radians(.6); so = link(bpy.data.objects.new("sun", sun)); travel = Vector((-math.sin(SUN_AZ) * math.cos(SUN_EL), math.cos(SUN_AZ) * math.cos(SUN_EL), -math.sin(SUN_EL))); so.rotation_euler = travel.to_track_quat("-Z", "Y").to_euler()
W = bpy.data.worlds.new("sky"); S.world = W; W.use_nodes = True; t = W.node_tree; t.nodes.clear(); N = t.nodes.new; o = N("ShaderNodeOutputWorld"); bg = N("ShaderNodeBackground"); st = N("ShaderNodeTexSky"); st.sky_type = "MULTIPLE_SCATTERING"; st.sun_disc = False; st.sun_elevation = SUN_EL; st.sun_rotation = math.atan2(-travel.x, -travel.y); st.altitude = 100
g = N("ShaderNodeNewGeometry"); sx = N("ShaderNodeSeparateXYZ"); L = t.links.new; L(g.outputs["Incoming"], sx.inputs[0])         # soft fair-weather clouds on a flat ceiling
def mth(op, a, b=0.):
    x = N("ShaderNodeMath"); x.operation = op
    for i, v in enumerate((a, b)): L(v, x.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(x.inputs[i], "default_value", v)
    return x.outputs[0]
z = mth("MAXIMUM", mth("MULTIPLY", sx.outputs[2], -1.), .02); zz = mth("ADD", z, .10); cb = N("ShaderNodeCombineXYZ"); L(mth("DIVIDE", sx.outputs[0], zz), cb.inputs[0]); L(mth("DIVIDE", sx.outputs[1], zz), cb.inputs[1]); nz = N("ShaderNodeTexNoise"); L(cb.outputs[0], nz.inputs["Vector"]); nz.inputs["Scale"].default_value = .62; nz.inputs["Detail"].default_value = 9; nz.inputs["Roughness"].default_value = .56
mr = N("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; L(nz.outputs[0], mr.inputs[0]); mr.inputs[1].default_value = .50; mr.inputs[2].default_value = .72; mr.inputs[4].default_value = .8; mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; L(mr.outputs[0], mx.inputs[0]); L(st.outputs[0], mx.inputs[6]); SKYK = float(ARG.get("sky", .16)); mx.inputs[7].default_value = (.95 / SKYK, .93 / SKYK, .92 / SKYK, 1)
L(mx.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = SKYK; L(bg.outputs[0], o.inputs[0])

cam = bpy.data.cameras.new("cam"); co = link(bpy.data.objects.new("cam", cam)); co.location = (1.65, -9.75, 5.35); co.rotation_euler = (Vector((1.65, 0, 1.72)) - co.location).to_track_quat("-Z", "Y").to_euler(); S.camera = co; cam.clip_end = 400
S.view_layers[0].use_pass_mist = True; W.mist_settings.start = 25; W.mist_settings.depth = 400; W.mist_settings.falloff = "LINEAR"; S.render.engine = "CYCLES"; bpy.ops.wm.save_as_mainfile(filepath=ARG.get("save", "/tmp/yard.blend"), compress=False); print("saved", sum(len(m.vertices) for m in bpy.data.meshes), "points")
