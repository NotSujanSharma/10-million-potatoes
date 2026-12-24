import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
R = {}
def model(f): R[f.__name__] = f; return f

# ---------------------------------------------------------------- hero props
def _hero(m, seed, sc):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=72, ring_count=40)
    o = bpy.context.object
    for v in o.data.vertices:
        d = v.co.normalized(); off = Vector((seed * 5.3, seed * 1.7, 9))
        r = 1 + .16 * noise.noise(d * 1.15 + off) + .06 * noise.noise(d * 2.7 + off) + .012 * noise.noise(d * 9 + off)
        v.co = Vector((d.x * sc[0], d.y * sc[1], d.z * sc[2])) * r
    m._add("potato", "potato", None, False, 0); bpy.ops.object.shade_smooth()
@model
def potato_a(m): _hero(m, 1, (1.32, .92, .92))
@model
def potato_b(m): _hero(m, 2, (1.12, 1., .98))
@model
def potato_c(m): _hero(m, 5, (1.55, .78, .78))
def _mesh(m, verts, faces, mt, part, smooth=True, bevel=0, seg=2):
    me = bpy.data.meshes.new("u"); me.from_pydata([tuple(v) for v in verts], [], faces); me.validate(); o = bpy.data.objects.new("u", me); bpy.context.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = o; o.select_set(True); return m._add(mt, part, None, smooth, bevel, seg)
def _curve(pts, n):   # Catmull-Rom through pts
    P = [Vector(p) for p in pts]; P = [P[0] * 2 - P[1], *P, P[-1] * 2 - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        for k in range(n): f = k / n; a, b, c, d = P[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return out + [P[-2]]
def _lathe(m, prof, mt, part, v=40, squash=1., lean=0.):   # prof: (radius, height); squash flattens front to back, lean bends the grip forward
    V, F = [], []; n = len(prof)
    for r, z in prof: V += [(r * math.cos(k / v * 2 * PI), r * squash * math.sin(k / v * 2 * PI) + lean * max(0, z - .5) ** 2, z) for k in range(v)]
    for i in range(n - 1): F += [(i * v + k, i * v + (k + 1) % v, (i + 1) * v + (k + 1) % v, (i + 1) * v + k) for k in range(v)]
    F += [tuple(range(v))[::-1], tuple((n - 1) * v + k for k in range(v))]; return _mesh(m, V, F, mt, part)
@model
def peeler(m):   # a Y-peeler. The cutting edges lie along X at the origin, the handle goes up; "blade" swivels on its pins
    # swivel blade: a strip of steel arched over a slot, honed along both long edges
    half, nx = .300, 40; prof = [(-.088, .000), (-.070, .013), (-.050, .0235), (-.027, .031), (-.024, .0315)]; prof += [(-y, z) for y, z in prof[::-1]]; V, F = [], []; th = .0075
    xs = [-half - .045 + (2 * half + .09) * i / nx for i in range(nx + 1)]
    for x in xs:
        k = max(0., (abs(x) - half) / .045); pinch = 1 - .72 * k ** 1.6                # the ends narrow into the pivots
        for s in (0, 1): V += [(x, y * pinch, z + (.012 * k) - (th * (0. if i in (0, 9) else 1.) if s else 0)) for i, (y, z) in enumerate(prof)]
    at = lambda i, s, j: i * 20 + s * 10 + j; hole = lambda i, j: j == 4 and abs((xs[i] + xs[i + 1]) / 2) < half - .018
    for i in range(nx):
        for j in range(9):
            if hole(i, j): F += [(at(i, 0, 4), at(i + 1, 0, 4), at(i + 1, 1, 4), at(i, 1, 4)), (at(i, 0, 5), at(i + 1, 0, 5), at(i + 1, 1, 5), at(i, 1, 5))]; continue
            F += [(at(i, 0, j), at(i + 1, 0, j), at(i + 1, 0, j + 1), at(i, 0, j + 1)), (at(i, 1, j), at(i + 1, 1, j), at(i + 1, 1, j + 1), at(i, 1, j + 1))]
        for q in (i - 1, i + 1):
            if not hole(i, 4) and 0 <= q < nx and hole(q, 4): e = i if q < i else i + 1; F.append((at(e, 0, 4), at(e, 0, 5), at(e, 1, 5), at(e, 1, 4)))
    for e in (0, nx): F += [(at(e, 0, j), at(e, 0, j + 1), at(e, 1, j + 1), at(e, 1, j)) for j in range(9)]
    m.pivot("blade", (0, 0, .034)); _mesh(m, V, F, "steel*", "blade")
    for sx in (-1, 1): m.rod((sx * .335, 0, .040), (sx * .392, 0, .040), .0125, "steel*", "blade", v=16)
    # frame: one flat bar bent into a Y, rounded on its edges
    path = _curve([(-.372, 0, .020), (-.374, 0, .10), (-.366, 0, .19), (-.318, 0, .285), (-.215, 0, .360), (-.105, 0, .418), (-.048, 0, .500), (-.034, 0, .60)], 7)
    for sx in (-1, 1):
        V, F = [], []; ring = [(-.034, -.0045), (-.030, -.0085), (.030, -.0085), (.034, -.0045), (.034, .0045), (.030, .0085), (-.030, .0085), (-.034, .0045)]
        for i, p in enumerate(path):
            t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); nn = t.cross(Vector((0, 1, 0))).normalized(); w = 1. - .30 * min(1, max(0, i / len(path) - .55) / .35)
            V += [(sx * (p.x + nn.x * b), a * w, p.z + nn.z * b) for a, b in ring]
        n = len(path); F = [(i * 8 + k, i * 8 + (k + 1) % 8, i * 8 + 8 + (k + 1) % 8, i * 8 + 8 + k) for i in range(n - 1) for k in range(8)] + [tuple(range(8)), tuple((n - 1) * 8 + k for k in range(8))]
        _mesh(m, V, F, "steel*", "base")
        m.cyl(.039, .017, (sx * .372, 0, .040), "steel*", rot=(0, PI / 2, 0), v=28, bevel=.003); m.ball(.0185, (sx * .388, 0, .040), "steel*", scale=(.62, 1, 1), v=16)
    # the little loop for digging out eyes
    loop = _curve([(.374, 0, .100), (.420, 0, .108), (.452, 0, .142), (.450, 0, .186), (.415, 0, .214), (.366, 0, .206)], 6); V, F = [], []
    for i, p in enumerate(loop):
        t = (loop[min(i + 1, len(loop) - 1)] - loop[max(i - 1, 0)]).normalized(); nn = t.cross(Vector((0, 1, 0))).normalized(); V += [(p.x + nn.x * b, a, p.z + nn.z * b) for a, b in ((-.021, -.004), (.021, -.004), (.021, .004), (-.021, .004))]
    n = len(loop); _mesh(m, V, [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(n - 1) for k in range(4)] + [(0, 1, 2, 3), tuple((n - 1) * 4 + k for k in range(4))], "steel*", "base")
    # ferrule and handle
    _lathe(m, [(.050, .520), (.056, .524), (.058, .532), (.058, .548), (.054, .553), (.054, .560), (.060, .566), (.063, .580), (.066, .640)], "steel*", "base", squash=.86)
    body = _curve([(.064, 0, .618), (.070, 0, .628), (.0735, 0, .650), (.072, 0, .700), (.0755, 0, .770), (.086, 0, .860), (.0945, 0, .960), (.0965, 0, 1.060), (.092, 0, 1.160), (.083, 0, 1.250), (.074, 0, 1.320), (.066, 0, 1.360), (.047, 0, 1.388), (.018, 0, 1.398)], 5)
    prof = [(p.x - .0055 * sum(math.exp(-((p.z - z) / .0075) ** 2) for z in (.735, .775, .815)), p.z) for p in body]; _lathe(m, prof, "red", "handle", 48, .74, .055)
    m.cyl(.0165, .006, (0, -.0545, 1.262), "steel*", rot=(PI / 2 - .09, 0, 0), v=20, bevel=.002)
    m.ring(.043, .0085, (0, .044, 1.425), "steel*", rot=(0, PI / 2, 0), v=28)
@model
def board(m):
    m.box((3.3, 1.9, .13), (0, 0, .065), "lwood", bevel=.045)
    for i in range(6): m.box((3.31, .008, .02), (0, -.68 + i * .272, .122), "wood", bevel=0)
    m.ring(.72, .018, (0, 0, .124), "wood", scale=(1.95, 1.05, .5), v=64)
    m.cyl(.11, .15, (1.42, 0, .065), "dbrown", v=24); m.ring(.12, .012, (1.42, 0, .131), "wood", v=24)
@model
def counter(m):  # the worktop you stand at: runs past both edges of the screen
    for i in range(4): m.box((4.98, 4.5, .2), (-7.5 + i * 5, .05, -.1), "terrazzo", bevel=.012)
    m.box((20, .09, .19), (0, 2.34, -.1), "steel*", bevel=.02); m.box((19.8, .3, 1.), (0, 2.12, -.7), "dgreen", bevel=.02)
@model
def dressing(m):  # what lives on the counter around the board
    # enamel bowl of peeled potatoes
    b = (-2.62, .0, 0); m.cyl(.36, .34, (b[0], b[1], .2), "enamel", r2=.64, v=44, bevel=.02); m.ring(.64, .032, (b[0], b[1], .37), "navy", v=48); m.ring(.36, .03, (b[0], b[1], .03), "navy", v=36); m.cyl(.58, .02, (b[0], b[1], .33), "zinc", v=36)
    k = random.Random(2)
    for i in range(6): a = i * 1.047; m.spud(.2, (b[0] + math.cos(a) * .33, b[1] + math.sin(a) * .33, .42), "flesh", rot=(0, 0, a * 1.7), seed=i)
    for i in range(3): a = i * 2.1 + .4; m.spud(.2, (b[0] + math.cos(a) * .15, b[1] + math.sin(a) * .15, .6), "flesh", rot=(.2, .1, a), seed=i + 7)
    # basket of raw ones behind it
    c = (-3.95, .75, 0); m.box((1.3, .9, .05), (c[0], c[1], .05), "wood", bevel=.01)
    for z in (.14, .34, .54):
        for s_ in (-1, 1): m.box((1.36, .05, .14), (c[0], c[1] + s_ * .45, z), "lwood", bevel=.012); m.box((.05, .9, .14), (c[0] + s_ * .66, c[1], z), "lwood", bevel=.012)
    for sx in (-1, 1):
        for sy in (-1, 1): m.box((.08, .08, .66), (c[0] + sx * .61, c[1] + sy * .4, .33), "brown", bevel=.01)
    for i in range(18): m.spud(.19, (c[0] + k.uniform(-.48, .48), c[1] + k.uniform(-.28, .28), .5 + .16 * (i // 8) + k.uniform(0, .06)), rot=(k.uniform(-.4, .4), k.uniform(-.4, .4), k.uniform(0, 6)), seed=i)
    # fries, salt, towel
    m.fries((2.42, .1, 0), .56, .72, n=22); m.fries((3.1, .55, 0), .46, .6, seed=5, n=18)
    m.cyl(.15, .36, (1.98, .95, .19), "enamel", r2=.125, v=24, bevel=.01); m.cyl(.13, .1, (1.98, .95, .41), "steel*", r2=.09, v=24, bevel=.02); m.cyl(.152, .05, (1.98, .95, .12), "navy", r2=.147, v=24)
    [m.ball(.014, (1.98 + .05 * math.cos(i * 1.26), .95 + .05 * math.sin(i * 1.26), .462), "black", v=8) for i in range(5)]
    t = (3.35, -.95, 0)
    for z, w, d in ((.02, 1.5, 1.), (.055, 1.46, .96), (.09, 1.42, .92)): m.box((w, d, .038), (t[0], t[1], z), "towel", rot=(0, 0, -.22), bevel=.016)
    for i in (-.52, -.44, .44, .52): m.box((.045, .925, .004), (t[0] + i * math.cos(.22), t[1] - i * math.sin(.22), .111), "stripe", rot=(0, 0, -.22), bevel=0)
@model
def conveyor(m):  # long belt that carries potatoes through all three stages
    m.box((10.2, .62, .07), (0, 0, .335), "black", bevel=.01); m.box((10.1, .5, .1), (0, 0, .24), "dgrey", bevel=.01)
    for s_ in (-1, 1): m.box((10.4, .07, .2), (0, s_ * .36, .31), "dgreen", bevel=.02); m.box((10.42, .085, .03), (0, s_ * .36, .415), "steel*", bevel=.008)
    for x in (-5.12, 5.12): m.cyl(.12, .64, (x, 0, .29), "steel*", rot=(PI / 2, 0, 0), v=24)
    for i in range(27): m.cyl(.045, .6, (-4.94 + i * .38, 0, .17), "steel*", rot=(PI / 2, 0, 0), v=12)
    for i in range(6):
        x = -4.7 + i * 1.88
        for s_ in (-1, 1): m.box((.1, .08, .3), (x, s_ * .3, .12), "dsteel", bevel=.01); m.cyl(.09, .04, (x, s_ * .3, .02), "black", v=14)
    for x, t in ((-2.75, "PEEL"), (0, "FRY"), (2.75, "SELL")):
        m.box((.98, .035, .27), (x, -.42, .27), "enamel", bevel=.02); m.box((.92, .04, .215), (x, -.421, .27), "plate", bevel=.012); m.text(t, (x, -.443, .27), .19, "cream", depth=.004)
        for q in (-.42, .42): m.cyl(.014, .05, (x + q, -.43, .27), "steel*", rot=(PI / 2, 0, 0), v=10)
@model
def plate(m):  # little enamel number plate on the lip of each terrace
    m.box((.5, .03, .24), (0, 0, 0), "enamel", bevel=.012); m.box((.455, .034, .195), (0, 0, 0), "plate", bevel=.01)
@model
def carton(m): m.fries((0, 0, 0), .5, .62, n=20)
@model
def bowl(m):
    m.cyl(.34, .3, (0, 0, .17), "steel*", r2=.58, v=40); m.ring(.58, .03, (0, 0, .32), "steel*", v=40)
    m.cyl(.53, .02, (0, 0, .3), "dsteel", v=40)
@model
def item_raw(m): m.spud(.13, (0, 0, .12), seed=2)
@model
def item_peeled(m): m.spud(.13, (0, 0, .12), "flesh", seed=2)
@model
def item_fries(m): m.fries((0, 0, 0), .22, .3, n=8)
@model
def crown(m):
    m.cyl(.42, .22, (0, 0, .11), "gold*", r2=.47, v=30); m.ring(.44, .035, (0, 0, .03), "gold*")
    for i in range(6):
        a = i * PI / 3; p = (math.cos(a) * .45, math.sin(a) * .45, .34)
        m.cyl(.11, .28, p, "gold*", r2=.01, v=10); m.ball(.05, (p[0], p[1], .5), "red!")
@model
def golden_spud(m): m.spud(.5, (0, 0, 0), "gold*", seed=3)

# ---------------------------------------------------------------- peelers
@model
def timmy(m):
    m.cyl(.3, .06, (0, .02, .42), "wood"); [m.rod((math.cos(a) * .22, math.sin(a) * .22, .4), (math.cos(a) * .3, math.sin(a) * .3, 0), .03, "brown") for a in (.5, 1.6, 2.7, 3.8, 5.2)]
    m.pivot("bob_body", (0, 0, .4)); m.person((0, 0, .28), "teal", "skin1", "orange", "bob_body", .95, hat="cap", arms=True, legs="dblue")
    m.spud(.12, (0, -.28, .74), part="bob_body", seed=1)
    m.cyl(.2, .3, (.52, -.1, .15), "steel*", r2=.26); [m.spud(.1, (.52 + .1 * math.cos(i * 2.1), -.1 + .1 * math.sin(i * 2.1), .33), seed=i) for i in range(4)]
    for i in range(5): m.box((.16, .05, .015), (-.4 + i * .06, -.3 - .05 * (i % 3), .02), "brown", rot=(0, .2, i * 1.1))
@model
def grandma(m):
    P = "nod_chair"; m.pivot(P, (0, 0, 0))
    for x in (-.32, .32):
        m.ring(.75, .035, (x, .05, .74), "brown", P, (0, PI / 2, 0), scale=(1, 1, 1)) if False else [m.rod((x, -.55 + i * .22, .06 + .12 * abs(i - 2.5) ** 2 * .16), (x, -.55 + (i + 1) * .22, .06 + .12 * abs(i - 1.5) ** 2 * .16), .03, "brown", P) for i in range(5)]
        m.rod((x, -.3, .08), (x, -.3, .65), .03, "wood", P); m.rod((x, .3, .08), (x, .42, 1.25), .035, "wood", P); m.box((.08, .7, .05), (x, -.02, .66), "wood", P)
    for i in range(5): m.rod((-.24 + i * .12, .33, .45), (-.24 + i * .12, .42, 1.2), .02, "wood", P)
    m.box((.7, .66, .06), (0, 0, .42), "wood", P); m.box((.72, .06, .12), (0, .42, 1.25), "wood", P)
    m.person((0, .02, .3), "purple", "skin1", "hair", P, 1., glasses=True, bun=True, apron="white", legs="lgrey")
    m.spud(.13, (0, -.27, .8), part=P, seed=4)
    m.cyl(.22, .18, (.62, -.25, .09), "copper*", r2=.28)
    [m.spud(.09, (.62 + .1 * math.cos(i * 2.1), -.25 + .1 * math.sin(i * 2.1), .2), "flesh", seed=i) for i in range(4)]
@model
def drill(m):
    m.box((1.25, .7, .08), (0, 0, .62), "wood"); [m.box((.09, .09, .6), (x, y, .3), "brown") for x in (-.52, .52) for y in (-.26, .26)]
    m.box((.42, .2, .24), (-.38, 0, 1.), "yellow", bevel=.06); m.box((.14, .16, .34), (-.45, 0, .78), "black", bevel=.04); m.cyl(.08, .16, (-.12, 0, 1.), "black", rot=(0, PI / 2, 0), r2=.05)
    m.box((.2, .1, .1), (-.38, -.08, 1.), "black"); m.pivot("spinx_spud", (.24, 0, 1.))
    m.rod((-.06, 0, 1.), (.55, 0, 1.), .018, "steel*", "spinx_spud"); m.spud(.22, (.24, 0, 1.), "potato", "spinx_spud", seed=2); m.box((.12, .1, .02), (.3, -.18, 1.08), "flesh", "spinx_spud")
    m.box((.06, .1, .5), (.56, 0, .86), "steel*"); m.rod((.24, -.42, .68), (.24, -.21, 1.02), .025, "steel*"); m.ball(.05, (.24, -.42, .68), "red")
    for i in range(6): m.box((.14, .05, .012), (.1 + i * .06, -.12 - .06 * (i % 3), .67), "brown", rot=(.3, .2, i))
@model
def omatic(m):
    m.box((1.1, .85, .16), (0, 0, .1), "dred", bevel=.05); m.box((1., .75, .62), (0, .03, .48), "red", bevel=.1)
    m.box((1.02, .77, .1), (0, .03, .42), "cream", bevel=.03)
    m.pivot("spinz_drum", (0, -.36, .56)); m.cyl(.27, .1, (0, -.36, .56), "steel*", "spinz_drum", (PI / 2, 0, 0)); m.ring(.27, .035, (0, -.4, .56), "yellow", rot=(PI / 2, 0, 0))
    for i in range(3): m.spud(.085, (.13 * math.cos(i * 2.1), -.41, .56 + .13 * math.sin(i * 2.1)), part="spinz_drum", seed=i)
    m.cyl(.2, .4, (0, .03, 1.02), "steel*", r2=.44, v=28); m.ring(.44, .03, (0, .03, 1.22), "yellow")
    for i in range(7): m.spud(.12, (.22 * math.cos(i * .9), .03 + .22 * math.sin(i * .9), 1.24 + .05 * (i % 2)), seed=i)
    m.pivot("pulse_lamp", (.4, -.1, .86)); m.ball(.075, (.4, -.1, .86), "yellow!", "pulse_lamp"); m.cyl(.05, .1, (.4, -.1, .8), "black")
    m.text("PEEL-O-MATIC", (0, -.352, .84 - .06), .1, "yellow")
    m.cyl(.09, .04, (-.38, -.36, .62), "white", rot=(PI / 2, 0, 0)); m.box((.015, .02, .07), (-.37, -.385, .64), "red", rot=(0, .6, 0), bevel=0)
@model
def line(m):
    m.box((1.5, .6, .1), (0, 0, .55), "dgrey", bevel=.04); m.box((1.44, .5, .03), (0, 0, .61), "black", bevel=.01)
    for x in (-.6, 0, .6): m.box((.08, .5, .5), (x, 0, .26), "blue")
    for x in (-.7, -.35, 0, .35, .7): m.cyl(.055, .62, (x, 0, .55), "steel*", rot=(PI / 2, 0, 0), v=14)
    for i, x in enumerate((-.35, .35)):
        for y in (-.32, .32): m.box((.1, .06, .75), (x, y, .92), "yellow")
        m.box((.16, .74, .16), (x, 0, 1.32), "yellow", bevel=.04)
        n = "spinx_blade%d" % i; m.pivot(n, (x, 0, 1.0)); m.cyl(.2, .44, (x, 0, 1.0), "steel*", n, (0, PI / 2, 0), v=8) if False else [m.box((.04, .44, .2), (x, 0, 1.0), "steel*", n, (a, 0, 0), .005) for a in ()]
        m.rod((x, -.28, 1.0), (x, .28, 1.0), .03, "dgrey"); [m.box((.05, .1, .36), (x, y, 1.0), "steel*", n, (y * 7, 0, 0), .01) for y in (-.18, -.06, .06, .18)]
    for i in range(5): m.spud(.11, (-.6 + i * .3, 0, .72), "potato" if i < 2 else "flesh", seed=i)
@model
def robot(m):
    m.cyl(.48, .14, (0, 0, .07), "dgrey", bevel=.03); m.ring(.44, .025, (0, 0, .15), "yellow")
    A = "sway_arm"; m.pivot(A, (0, 0, .15)); m.cyl(.3, .22, (0, 0, .26), "orange", A, bevel=.04); m.box((.34, .3, .3), (0, 0, .46), "orange", A, bevel=.06)
    m.cyl(.14, .42, (0, 0, .55), "dgrey", A, (0, PI / 2, 0)); m.rod((0, 0, .55), (0, .28, 1.2), .12, "orange", A); m.cyl(.13, .34, (0, .28, 1.2), "dgrey", A, (0, PI / 2, 0))
    m.rod((0, .28, 1.2), (0, -.42, 1.42), .09, "orange", A); m.cyl(.1, .24, (0, -.42, 1.42), "dgrey", A, (0, PI / 2, 0)); m.rod((0, -.42, 1.42), (0, -.5, 1.12), .06, "steel*", A)
    for x in (-.12, .12): m.box((.04, .1, .28), (x, -.5, 1.), "steel*", A, bevel=.01)
    m.spud(.16, (0, -.5, .95), part=A, seed=6); m.ball(.06, (0, -.17, .55), "sky!", A)
    m.cyl(.2, .1, (.55, -.45, .05), "steel*", r2=.26); [m.spud(.09, (.55 + .1 * math.cos(i * 2.1), -.45 + .1 * math.sin(i * 2.1), .12), "flesh", seed=i) for i in range(4)]
@model
def laser(m):
    m.cyl(.6, .12, (0, 0, .06), "dgrey", v=6, bevel=.03); m.cyl(.36, .06, (0, 0, .15), "teal!", v=6)
    m.ring(.6, .06, (0, 0, .95), "lgrey", rot=(PI / 2, 0, 0))
    for i in range(6):
        a = i * PI / 3 + .52; c, s_ = math.cos(a), math.sin(a)
        m.rod((c * .7, 0, .95 + s_ * .7), (c * .48, 0, .95 + s_ * .48), .07, "dblue", r2=.03); m.rod((c * .48, 0, .95 + s_ * .48), (c * .2, 0, .95 + s_ * .2), .012, "red!")
    m.rod((-.42, 0, .1), (-.42, 0, .55), .05, "dgrey"); m.rod((.42, 0, .1), (.42, 0, .55), .05, "dgrey")
    m.pivot("spiny_spud", (0, 0, .95)); m.spud(.2, (0, 0, .95), "potato", "spiny_spud", seed=3)
@model
def singularity(m):
    m.cyl(.7, .1, (0, 0, .05), "black", v=8, bevel=.03); m.ring(.6, .025, (0, 0, .11), "purple!")
    for i in range(4):
        a = i * PI / 2 + PI / 4; c, s_ = math.cos(a) * .62, math.sin(a) * .62
        m.rod((c, s_, .1), (c * 1.08, s_ * 1.08, 1.25), .06, "dgrey", r2=.03); m.ball(.08, (c * 1.08, s_ * 1.08, 1.3), "purple!")
    m.ball(.24, (0, 0, .95), "black"); D = "spiny_disk"; m.pivot(D, (0, 0, .95))
    for R_, r_, c in ((.36, .05, "orange!"), (.47, .035, "yellow!"), (.57, .02, "pink!")): m.ring(R_, r_, (0, 0, .95), c, D, (.3, .12, 0), scale=(1, 1, .35), v=40)
    for i in range(4): a = i * 1.57; m.spud(.07, (.68 * math.cos(a), .68 * math.sin(a), .95 - .2 * math.sin(a)), part=D, seed=i)

# ---------------------------------------------------------------- fryers
@model
def pan(m):
    m.box((.95, .8, .75), (0, 0, .4), "white", bevel=.06); m.box((.72, .04, .42), (0, -.4, .36), "black", bevel=.02); m.rod((-.3, -.45, .62), (.3, -.45, .62), .02, "steel*")
    m.cyl(.3, .03, (0, 0, .79), "black"); [m.cyl(.045, .05, (-.3 + i * .2, -.41, .71), "red", rot=(PI / 2, 0, 0)) for i in range(4)]
    P = "swing_pan"; m.pivot(P, (0, 0, .82)); m.cyl(.3, .1, (0, 0, .87), "dgrey", P, r2=.36); m.cyl(.32, .02, (0, 0, .915), "oil", P); m.rod((.3, 0, .9), (.8, 0, .98), .035, "dbrown", P)
    rnd = random.Random(2); [m.box((.05, .05, .26), (rnd.uniform(-.18, .18), rnd.uniform(-.18, .18), .94), "fry", P, (PI / 2, rnd.random(), rnd.random() * 6), .008) for i in range(13)]
def _basket(m, x, y, z, P, w=.34):
    m.box((w, .4, .02), (x, y, z), "dsteel*", P, bevel=0)
    for sx in (-1, 1): m.box((.015, .4, .2), (x + sx * w / 2, y, z + .1), "steel*", P, bevel=0)
    for sy in (-1, 1): m.box((w, .015, .2), (x, y + sy * .2, z + .1), "steel*", P, bevel=0)
    m.rod((x, y - .2, z + .18), (x, y - .55, z + .3), .022, "black", P)
    rnd = random.Random(int(x * 99) + 5); [m.box((.045, .045, .24), (x + rnd.uniform(-.1, .1), y + rnd.uniform(-.1, .1), z + .16), rnd.choice(["fry", "dfry"]), P, (rnd.uniform(-.8, .8), rnd.uniform(-.8, .8), 0), .006) for i in range(12)]
@model
def deepfryer(m):
    m.box((.85, .8, .85), (0, 0, .45), "steel*", bevel=.05); m.box((.7, .6, .03), (0, -.02, .885), "oil", bevel=.01); m.box((.85, .08, .3), (0, .38, 1.0), "steel*")
    m.box((.6, .03, .4), (0, -.41, .4), "dgrey"); m.ball(.04, (.28, -.42, .75), "red!"); m.ball(.04, (.16, -.42, .75), "green!")
    m.pivot("bob_basket", (0, 0, .9)); _basket(m, 0, -.02, .86, "bob_basket", .42)
@model
def station(m):
    m.box((1.45, .8, .85), (0, 0, .45), "steel*", bevel=.05); m.box((1.45, .1, 1.), (0, .4, 1.3), "steel*"); m.box((1.5, .7, .26), (0, .1, 1.8), "red", bevel=.08)
    m.text("FRY", (0, -.27, 1.8), .24, "yellow!"); [m.box((.3, .4, .03), (x, .05, 1.66), "yellow!") for x in (-.4, .4)]
    for i, x in enumerate((-.36, .36)):
        m.box((.55, .58, .03), (x, -.02, .885), "oil", bevel=.01); n = "bob_basket%d" % i; m.pivot(n, (x, 0, .9)); _basket(m, x, -.02, .87, n)
        m.box((.55, .03, .42), (x, -.41, .42), "dgrey"); m.ball(.035, (x, -.42, .74), "green!")
@model
def vat(m):
    m.cyl(.62, .95, (0, 0, .72), "copper*", v=36, bevel=.05); [m.ring(.63, .03, (0, 0, z), "yellow*") for z in (.4, .75, 1.15)]
    m.cyl(.55, .02, (0, 0, 1.2), "oil"); [m.limb((.42 * math.cos(a), .42 * math.sin(a), 0), (.42 * math.cos(a), .42 * math.sin(a), .3), .06, "dgrey") for a in (.8, 2.3, 3.9, 5.4)]
    m.pivot("pulse_bubbles", (0, 0, 1.2)); rnd = random.Random(4); [m.ball(rnd.uniform(.04, .09), (rnd.uniform(-.35, .35), rnd.uniform(-.35, .35), 1.22), "fry", "pulse_bubbles", v=12) for i in range(12)]
    for x in (.2, .46): m.rod((x, -.78, 0), (x, -.62, 1.35), .022, "steel*")
    for i in range(6): m.rod((.2, -.76 + i * .025, .2 + i * .2), (.46, -.76 + i * .025, .2 + i * .2), .018, "steel*")
    m.cyl(.1, .05, (-.3, -.57, .75), "white", rot=(PI / 2, 0, -.45)); m.pivot("spiny_stir", (0, 0, 1.3)); m.rod((0, 0, 1.2), (0, 0, 1.55), .03, "steel*", "spiny_stir"); m.box((.75, .06, .1), (0, 0, 1.24), "steel*", "spiny_stir")
@model
def tower(m):
    m.box((1.2, 1., .2), (0, 0, .1), "concrete"); m.cyl(.4, 1.9, (-.1, .05, 1.1), "steel*", v=30, bevel=.05); m.ball(.4, (-.1, .05, 2.05), "red", scale=(1, 1, .6))
    for z in (.5, 1., 1.5): m.ring(.42, .03, (-.1, .05, z), "yellow")
    for i in range(3): m.cyl(.09, .05, (-.1, -.35, .75 + i * .45), "oil!", rot=(PI / 2, 0, 0))
    m.cyl(.2, 1.2, (.42, .1, .8), "orange", v=20, bevel=.04); m.limb((.42, .1, 1.45), (.42, .1, 1.7), .06, "dgrey"); m.limb((.42, .1, 1.7), (0, .05, 1.7), .06, "dgrey")
    m.limb((.42, -.12, .4), (.42, -.42, .4), .05, "dgrey"); m.limb((.42, -.42, .4), (-.2, -.42, .4), .05, "dgrey"); m.cyl(.07, .5, (-.35, .1, 2.4), "dgrey"); m.pivot("pulse_flame", (-.35, .1, 2.65)); m.cyl(.1, .3, (-.35, .1, 2.8), "orange!", "pulse_flame", r2=.01)
@model
def volcano(m):
    o = m.cyl(.85, 1.35, (0, 0, .67), "rock", r2=.3, v=22)
    for v in o.data.vertices:
        if v.co.z < .6: v.co.x *= 1 + .2 * noise.noise(v.co * 2); v.co.y *= 1 + .2 * noise.noise(v.co * 2 + Vector((4, 4, 4)))
    m.cyl(.27, .06, (0, 0, 1.33), "orange!"); 
    for a, l in ((-1.9, .8), (-1.2, .95), (-2.7, .6), (-.4, .7)):
        c, s_ = math.cos(a), math.sin(a); m.limb((c * .3, s_ * .3, 1.33), (c * (.3 + .56 * l), s_ * (.3 + .56 * l), 1.33 - 1.33 * l), .055, "orange!")
    m.rod((.75, .3, 0), (.75, .3, 2.2), .05, "yellow"); m.rod((.75, .3, 2.15), (0, 0, 2.15), .04, "yellow"); m.pivot("bob_basket", (0, 0, 1.6)); m.rod((0, 0, 2.15), (0, 0, 1.75), .012, "black", "bob_basket"); _basket(m, 0, 0, 1.52, "bob_basket")
    [m.ball(r, (x, y, 0.05), "drock", v=8) for r, x, y in ((.15, -.8, -.3), (.1, .8, -.4), (.12, -.6, -.62))]
@model
def sun(m):
    m.cyl(.55, .1, (0, 0, .05), "dgrey", v=8, bevel=.03); m.cyl(.4, .05, (0, 0, .12), "yellow!", v=8)
    m.pivot("pulse_sun", (0, 0, 1.15)); m.ball(.42, (0, 0, 1.15), "yellow!", "pulse_sun", v=28)
    m.pivot("spiny_ringa", (0, 0, 1.15)); m.ring(.68, .035, (0, 0, 1.15), "dblue", "spiny_ringa", (1.2, 0, 0)); m.pivot("spinx_ringb", (0, 0, 1.15)); m.ring(.8, .03, (0, 0, 1.15), "steel*", "spinx_ringb", (.4, .9, 0))
    for i in range(6): a = i * PI / 3; m.box((.2, .03, .26), (.68 * math.cos(a), .68 * math.sin(a) * math.cos(1.2), 1.15 + .68 * math.sin(a) * math.sin(1.2)), "blue", "spiny_ringa", (.3, 0, a), .01)
    for x in (-.5, .5): m.rod((x, 0, .1), (x * 1.5, 0, .55), .05, "dgrey")

# ---------------------------------------------------------------- sellers
@model
def tray(m):
    P = "bob_kid"; m.pivot(P, (0, 0, 0)); m.person((0, 0, 0), "yellow", "skin2", "black", P, 1.15, hat="paper", apron="red"); m.box((.75, .42, .04), (0, -.4, .52), "red", P); m.box((.7, .37, .02), (0, -.4, .545), "cream", P)
    for i in range(3): m.fries((-.22 + i * .22, -.4, .55), .15, .22, P, i, 8)
    m.limb((-.35, -.35, .54), (-.12, -.05, 1.08), .012, "brown", P); m.limb((.35, -.35, .54), (.12, -.05, 1.08), .012, "brown", P)
def _awning(m, w, d, c, a="red", b="white", n=8, part="base"):
    x, y, z = c
    for i in range(n): m.box((w / n * 1.0, d, .05), (x - w / 2 + (i + .5) * w / n, y, z), a if i % 2 == 0 else b, part, (.38, 0, 0), .005); m.cyl(w / n / 2, .05, (x - w / 2 + (i + .5) * w / n, y - d * .46, z - d * .2), a if i % 2 == 0 else b, part, (PI / 2, 0, 0), v=14)
@model
def cart(m):
    m.box((1.1, .65, .55), (0, 0, .55), "red", bevel=.05); m.box((1.2, .75, .07), (0, 0, .86), "cream"); [m.wheel(.24, (x, -.1, .24)) for x in (-.6, .6)]; m.text("FRIES", (0, -.34, .56), .27, "yellow")
    m.rod((0, .1, .86), (0, .1, 1.75), .03, "steel*")
    U = "swing_umbrella"; m.pivot(U, (0, .1, .9))
    for i in range(8):
        a0, a1 = i * PI / 4, (i + 1) * PI / 4
        me = bpy.data.meshes.new("u"); me.from_pydata([(0, .1, 2.02), (.85 * math.cos(a0), .1 + .85 * math.sin(a0), 1.62), (.85 * math.cos(a1), .1 + .85 * math.sin(a1), 1.62), (0, .1, 1.94), (.85 * math.cos(a0), .1 + .85 * math.sin(a0), 1.56), (.85 * math.cos(a1), .1 + .85 * math.sin(a1), 1.56)], [], [(0, 1, 2), (3, 5, 4), (1, 4, 5, 2)])
        o = bpy.data.objects.new("u", me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); m._add("red" if i % 2 else "white", U, None, False, 0)
    for i in range(3): m.fries((-.32 + i * .32, -.12, .89), .2, .26, seed=i, n=9)
@model
def truck(m):
    m.box((1.55, .85, .95), (.05, 0, .82), "yellow", bevel=.09); m.box((.42, .8, .6), (-.88, 0, .65), "red", bevel=.09); m.box((.05, .62, .28), (-1.07, 0, .78), "sky", bevel=.02); m.box((.26, .02, .24), (-.86, -.41, .8), "sky", bevel=.01)
    m.box((1.57, .87, .12), (.05, 0, .5), "red", bevel=.02); m.box((.85, .04, .42), (.15, -.42, .98), "dbrown"); m.box((.95, .22, .04), (.15, -.5, .75), "cream"); _awning(m, 1., .36, (.15, -.56, 1.3))
    [m.wheel(.2, (x, y, .2), w=.12) if False else m.cyl(.2, .12, (x, y, .2), "black", rot=(PI / 2, 0, 0), bevel=.02) for x in (-.75, .55) for y in (-.38, .38)]
    m.pivot("bob_giant", (.05, 0, 1.3)); m.fries((.05, 0, 1.28), .5, .62, "bob_giant", 3, 14); m.person((.15, -.22, .38), "white", "skin3", "black", scale=.72, hat="paper", arms=False)
@model
def drivethru(m):
    m.box((.95, .8, 1.25), (.25, .15, .62), "cream", bevel=.03); m.box((1.1, .95, .14), (.25, .15, 1.3), "red", bevel=.04); m.box((.5, .03, .42), (.25, -.26, .78), "sky"); m.box((.62, .16, .05), (.25, -.31, .54), "steel*")
    m.box((.97, .82, .14), (.25, .15, .2), "red", bevel=.01); m.rod((-.62, .3, 0), (-.62, .3, 1.7), .045, "steel*"); m.pivot("spiny_sign", (-.62, .3, 1.75)); m.box((.62, .1, .42), (-.62, .3, 1.75), "red", "spiny_sign", bevel=.04); m.text("SPUD", (-.62, .24, 1.75), .2, "yellow!", "spiny_sign"); m.text("SPUD", (-.62, .36, 1.75), .2, "yellow!", "spiny_sign", rot=(PI / 2, 0, PI))
    C = "bob_car"; m.pivot(C, (-.15, -.55, 0)); m.box((.85, .4, .2), (-.15, -.58, .24), "blue", C, bevel=.07); m.box((.46, .36, .2), (-.12, -.58, .42), "sky", C, bevel=.07); [m.cyl(.1, .08, (x, y, .1), "black", C, (PI / 2, 0, 0)) for x in (-.42, .12) for y in (-.75, -.4)]
@model
def franchise(m):
    m.box((1.6, 1.05, .8), (0, .1, .4), "brick", bevel=.03); m.box((1.7, 1.15, .1), (0, .1, .84), "cream", bevel=.03); [m.box((.4, .03, .4), (x, -.44, .42), "yellow!") for x in (-.52, .52)]; m.box((.34, .04, .62), (0, -.44, .33), "dbrown"); _awning(m, 1.62, .34, (0, -.55, .78), n=10)
    m.pivot("spiny_spud", (0, .1, 1.45)); m.rod((0, .1, .85), (0, .1, 1.2), .05, "steel*"); m.spud(.34, (0, .1, 1.45), "gold*", "spiny_spud", seed=4); m.text("FRITES", (0, -.45, .99), .24, "yellow!")
@model
def drone(m):
    m.cyl(.62, .08, (0, 0, .04), "dgrey", bevel=.02); m.ring(.5, .02, (0, 0, .085), "yellow!"); m.text("H", (0, 0, .09), .5, "white", rot=(0, 0, 0), depth=.01)
    for i, (x, y, z, s_) in enumerate(((0, -.1, .75, 1.), (-.5, .2, 1.3, .8), (.5, .25, 1.55, .8))):
        P = "bob_drone%d" % i; m.pivot(P, (x, y, z)); m.box((.26 * s_, .26 * s_, .12 * s_), (x, y, z), "white", P, bevel=.04); m.ball(.05 * s_, (x, y - .13 * s_, z), "red!", P)
        for sx in (-1, 1):
            for sy in (-1, 1): q = (x + sx * .24 * s_, y + sy * .24 * s_, z + .07); m.rod((x, y, z), q, .02, "dgrey", P); m.cyl(.13 * s_, .012, (q[0], q[1], q[2] + .03), "sky~", P)
        m.rod((x, y, z), (x, y, z - .18), .008, "black", P); m.fries((x, y, z - .5 * s_), .22 * s_, .3 * s_, P, i, 8)
@model
def cannon(m):
    m.cyl(.65, .16, (0, 0, .08), "dgrey", v=8, bevel=.03); m.cyl(.45, .2, (0, 0, .24), "lgrey", v=20, bevel=.04)
    A = "sway_gun"; m.pivot(A, (0, 0, .34)); [m.box((.1, .5, .55), (x, .05, .55), "red", A, bevel=.04) for x in (-.3, .3)]
    d = Vector((.3, -.25, .92)).normalized(); b = Vector((0, .1, .6)); m.rod(b - d * .35, b + d * 1.15, .21, "white", A, 28); m.rod(b + d * 1.1, b + d * 1.25, .26, "red", A, 28); m.rod(b + d * 1.24, b + d * 1.262, .19, "black", A, 28)
    [m.rod(b + d * t, b + d * (t + .06), .235, "yellow!", A, 28) for t in (.2, .5, .8)]; m.ball(.22, b - d * .35, "red", A)
    m.fries((-.62, -.4, 0), .3, .4, seed=2, n=10)

names = [n for n in R]
if "--" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]
    if a and "/" in a[0]: k, n = map(int, a[0].split("/")); names = names[k::n]
    elif a: names = a
for n in names:
    m = Model(n); R[n](m); m.export(reach=.9 if n in ("counter", "dressing", "conveyor") else .55, floor=n != "counter", step=0 if n.startswith(("potato_", "item_")) else .3)
