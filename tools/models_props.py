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
@model
def peeler(m):  # blade at origin, handle goes up/right
    m.box((.5, .05, .012), (0, 0, .02), "steel*", bevel=.004); m.box((.5, .05, .012), (0, .06, .02), "steel*", bevel=.004)
    for x in (-.25, .25): m.rod((x, .03, .02), (x * .72, .06, .34), .022, "steel*")
    m.rod((-.18, .06, .34), (.18, .06, .34), .028, "steel*")
    m.rod((0, .06, .34), (0, .09, .55), .035, "steel*"); m.cyl(.075, .72, (0, .14, .92), "red", rot=(-.1, 0, 0), r2=.095, bevel=.03)
    m.ring(.085, .014, (0, .1, .58), "yellow", rot=(-.1, 0, 0)); m.ball(.03, (0, .18, 1.25), "white")
@model
def board(m):
    m.box((3.3, 1.9, .12), (0, 0, .06), "lwood", bevel=.05)
    for i in range(4): m.box((3.2, .012, .004), (0, -.66 + i * .44, .1215), "wood", bevel=0)
    m.box((.5, .16, .02), (1.32, 0, .115), "dbrown", bevel=.008)
@model
def table(m):
    m.box((6.2, 2.9, .2), (0, 0, .9), "wood", bevel=.06); m.box((5.7, 2.4, .3), (0, 0, .68), "brown", bevel=.03)
    for x in (-2.7, 2.7):
        for y in (-1.05, 1.05): m.box((.24, .24, .8), (x, y, .4), "brown", bevel=.04)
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
    m = Model(n); R[n](m); m.export()
