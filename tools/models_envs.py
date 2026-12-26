import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
PAL.update(pane="8FB6BE", wall1="A9C6B4", wall2="9DBBA9", plank1="96683F", plank2="8A5E39", tile1="E9DFC8", tile2="2D5950", grass="7E9F4A", grass2="6C8E42", dirt="C9A06A",
           night="1E1B3A", night2="2B2750", night3="393465", win="FFD777", cloud="FFF3DC", cloud2="FFE2B0", fwall="75858A", fwall2="66757A", glasspane="CFE9EE", brick2="A64A35", leaf="557F3E", leaf2="6F9648")
E = {}
def env(f): E[f.__name__] = f; return f
W = 15  # half width
rnd = random.Random(11)

def shelf(m, x, y, z, w, items):
    m.box((w, .5, .09), (x, y, z), "wood"); [m.box((.06, .4, .25), (x + s * w * .4, y, z - .15), "brown") for s in (-1, 1)]
    for i in range(items):
        px = x - w / 2 + (i + .5) * w / items; k = rnd.random()
        if k < .4: m.cyl(.13, .34, (px, y, z + .21), rnd.choice(["red", "teal", "mustard", "blue"])); m.cyl(.1, .07, (px, y, z + .41), "white")
        elif k < .7: m.cyl(.17, .22, (px, y, z + .15), "white", r2=.2)
        else: m.spud(.15, (px, y, z + .18), seed=i)

@env
def env_kitchen(m):
    for i in range(32): m.box((1.5, 18, .2), (-24 + .75 + i * 1.5, 4, -.1), "plank1" if i % 2 else "plank2", bevel=.015)
    for i in range(32): m.box((1.5, .2, 9), (-24 + .75 + i * 1.5, 11.5, 4.5), "wall1" if i % 2 else "wall2", bevel=0)
    m.box((48, .25, .5), (0, 11.35, .25), "white"); m.box((48, .22, .16), (0, 11.35, 2.9), "white")
    # window
    m.box((4.4, .2, 3.3), (0, 11.38, 4.55), "white", bevel=.05); m.box((4., .1, 2.9), (0, 11.26, 4.55), "sky!", bevel=0); m.box((.12, .16, 2.9), (0, 11.2, 4.55), "white"); m.box((4., .16, .12), (0, 11.2, 4.55), "white"); m.box((4.8, .5, .14), (0, 11.15, 2.90), "white")
    for s in (-1, 1):
        for i in range(4): m.cyl(.2, 3.3, (s * (1.5 + i * .3), 11.02, 4.65), "red" if i % 2 else "white", v=12)
    m.rod((-3, 11.02, 6.35), (3, 11.02, 6.35), .06, "brown"); [m.spud(.2, (-1.4 + i * .5, 11.05, 3.15), seed=i) for i in range(3)]; m.cyl(.2, .35, (1.3, 11.05, 3.15), "copper", r2=.25); [m.ball(.16, (1.3 + math.cos(i) * .16, 11.05, 3.45 + .1 * (i % 3)), "green", v=10) for i in range(6)]
    shelf(m, -5.2, 11.1, 4.3, 3., 6); shelf(m, -5.2, 11.1, 5.6, 3., 6); shelf(m, 5.2, 11.1, 5.7, 3., 6)
    # clock
    m.cyl(.62, .12, (5.2, 11.3, 4.3), "red", rot=(PI / 2, 0, 0)); m.cyl(.52, .14, (5.2, 11.28, 4.3), "white", rot=(PI / 2, 0, 0)); m.pivot("spinz_hand", (5.2, 11.18, 4.3)); m.box((.05, .03, .42), (5.2, 11.18, 4.48), "black", "spinz_hand", bevel=0)
    # fridge, stove, sacks
    m.box((2.2, 1.8, 4.6), (-8.6, 9.8, 2.3), "teal", bevel=.25); m.box((2.1, .06, .05), (-8.6, 8.88, 3.1), "dgrey", bevel=0); [m.rod((-7.8, 8.8, z), (-7.8, 8.8, z + .7), .05, "steel*") for z in (2.1, 3.4)]
    m.box((3.4, 1.8, 2.1), (9.2, 9.9, 1.05), "white", bevel=.08); m.box((3.6, 1.95, .16), (9.2, 9.85, 2.15), "lwood"); [m.box((1.5, .05, 1.5), (8.4 + i * 1.6, 8.97, 1.), "wall1") for i in range(2)]; m.cyl(.45, .6, (8.6, 9.7, 2.55), "copper*"); m.cyl(.3, .5, (10, 9.7, 2.5), "red")
    for x, y in ((-7.2, 5.2), (-8.4, 4), (-7.6, 2.4), (7.6, 4.6), (8.4, 2.8)):
        m.ball(.62, (x, y, .5), "tan", scale=(1, .9, 1.05)); m.ring(.33, .1, (x, y, 1.02), "tan"); [m.spud(.17, (x + .2 * math.cos(i * 2), y + .2 * math.sin(i * 2), 1.1), seed=i) for i in range(4)]

def tree(m, x, y, s=1., c="leaf"):
    m.cyl(.2 * s, 1.4 * s, (x, y, .7 * s), "brown", r2=.14 * s, v=10); [m.ball(r * s, (x + a * s, y + b * s, z * s), c, v=12) for r, a, b, z in ((.95, 0, 0, 2.1), (.7, .6, .1, 1.8), (.7, -.6, -.1, 1.9), (.65, .1, 0, 2.9))]
def cloud(m, x, y, z, s, c="white", part="base"):
    [m.ball(r * s, (x + a * s, y, z + b * s), c, part, (1, .6, .75), v=14) for r, a, b in ((1, 0, 0), (.75, 1.1, -.15), (.7, -1.1, -.15), (.6, .45, .5), (.45, 1.8, -.3))]
@env
def env_stand(m):
    m.box((60, 50, .2), (0, 18, -.1), "grass", bevel=0); m.box((60, 3.4, .04), (0, -2.6, .02), "dirt", bevel=0)
    for i, (x, y, r, h) in enumerate(((-13, 32, 11, 4.5), (5, 38, 16, 5.5), (18, 31, 11, 4), (-26, 34, 12, 5.5))): m.ball(r, (x, y, -r + h), "grass2" if i % 2 else "leaf2", v=36)
    for i in range(17):
        x = -14 + i * 1.75
        if abs(x) > .1: m.box((.18, .12, 1.3), (x, 11.6, .65), "white"); m.cyl(.13, .14, (x, 11.6, 1.36), "white", r2=.01, v=4)
    [m.box((29, .07, .14), (0, 11.55, z), "white") for z in (.5, 1.)]
    for x, y, s in ((-9.6, 13, 1.4), (-7.2, 15, 1.7), (9, 13.2, 1.5), (11.5, 14.6, 1.9), (-12.5, 9, 1.3), (12.3, 8, 1.3), (-8.3, 7, .8), (8.6, 6.4, .8)): tree(m, x, y, s, rnd.choice(["leaf", "leaf2"]))
    # potato field rows
    for r in range(3):
        for i in range(12): m.ball(.24, (-5.5 + i * 1., 13.4 + r * 1.3, .15), "leaf", scale=(1, 1, .8), v=10)
    # barn + sign
    m.box((4.4, 3.4, 2.8), (-3.8, 21, 1.4), "red", bevel=.03); m.cyl(2.6, 3.6, (-3.8, 21, 3.1), "dred", rot=(PI / 2, 0, 0), v=6); m.box((1.5, .1, 1.9), (-3.8, 19.25, .95), "white"); m.box((1.3, .12, 1.7), (-3.8, 19.22, .9), "dred")
    for x in (2.6, 6.2): m.rod((x, 12.4, 0), (x, 12.4, 4.6), .13, "brown")
    m.box((4.9, .2, 2.), (4.4, 12.3, 3.9), "white", bevel=.06); m.box((4.6, .22, 1.7), (4.4, 12.28, 3.9), "red", bevel=.05); m.text("HOT FRIES", (4.4, 12.12, 4.15), .78, "yellow"); m.text("NEXT 10,000,000 SPUDS", (4.4, 12.12, 3.45), .33, "cream")
    m.pivot("bob_clouds", (0, 30, 12)); [cloud(m, x, y, z, s, "white!" if False else "white", "bob_clouds") for x, y, z, s in ((-9, 30, 10.5, 1.5), (3, 33, 12.6, 1.8), (13, 30, 10, 1.4))]
    for i in range(26): x, y = rnd.uniform(-13, 13), rnd.uniform(3, 11); abs(x) > 6 and (m.rod((x, y, 0), (x, y, .3), .02, "leaf"), m.ball(.09, (x, y, .32), rnd.choice(["yellow", "white", "pink"]), v=8))

@env
def env_space(m):
    m.box((70, 60, .2), (0, 22, -.1), "moon", bevel=0)
    for i in range(26):
        x, y = rnd.uniform(-20, 20), rnd.uniform(-1, 32); r = rnd.uniform(.4, 1.7)
        if abs(x) < 6.8 and y < 11: continue
        m.ring(r, r * .2, (x, y, .02), "moon", scale=(1, 1, .7)); m.cyl(r * .9, .03, (x, y, .02), "dmoon")
    for i in range(16): x, y = rnd.uniform(-22, 22), rnd.uniform(24, 34); m.ball(rnd.uniform(1.5, 4), (x, y, -.4), "dmoon" if i % 2 else "moon", scale=(1.3, 1, .7), v=12)
    for x, y, r in ((-9.6, 11.5, 2.4), (9.8, 12, 2.8), (-13, 6, 1.6)): m.ball(r, (x, y, 0), "sky~", v=30); m.ring(r, .16, (x, y, .1), "white", v=40); [m.ring(r, .05, (x, y, 0), "white", rot=(PI / 2, 0, a)) for a in (0, PI / 2)]; [m.ball(.3, (x + math.cos(i * 1.3) * r * .5, y + math.sin(i * 1.3) * r * .5, .25), "leaf", v=10) for i in range(5)]
    # earth, with a suspicious continent
    m.pivot("spiny_earth", (-6, 40, 15)); m.ball(5, (-6, 40, 15), "blue", "spiny_earth", v=40)
    for i in range(9): a, b = i * .7, math.sin(i * 1.9) * .9; d = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))); m.ball(1.7, Vector((-6, 40, 15)) + d * 3.7, "green", "spiny_earth", v=14)
    # rocket
    x, y = 6.6, 13.5; m.cyl(.85, 4.2, (x, y, 3.2), "white", v=30, bevel=.05); m.cyl(.85, 1.8, (x, y, 6.2), "red", r2=.03, v=30); m.cyl(.86, .4, (x, y, 4.6), "red", v=30); m.cyl(.3, .1, (x, y - .84, 3.7), "sky!", rot=(PI / 2, 0, 0)); [m.box((.12, 1.1, 1.7), (x + math.cos(a) * 1., y + math.sin(a) * 1., 1.3), "red", rot=(0, 0, a + PI / 2)) for a in (-.6, 1.5, 3.7)]; m.cyl(.55, .5, (x, y, .9), "dgrey", r2=.4)
    m.rod((-5.4, 11.2, 0), (-5.4, 11.2, 3.2), .05, "steel*"); m.box((1.9, .05, 1.1), (-4.42, 11.2, 2.6), "yellow", bevel=.01); m.spud(.32, (-4.42, 11.15, 2.6))
    m.box((5.4, .2, 1.1), (0, 13, 1.), "black", bevel=.05); m.text("ONE SMALL STEP FOR SPUD", (0, 12.86, 1.), .38, "teal!", depth=.02)

@env
def env_golden(m):
    m.cyl(9.5, .4, (0, 4.5, -.2), "cream", v=64, bevel=.1); [m.ring(R_, .06, (0, 4.5, .02), "gold*", v=80) for R_ in (7.4, 8.6, 9.4)]
    for i in range(46):
        a = rnd.uniform(0, 2 * PI); r = rnd.uniform(9.5, 24); x, y = math.cos(a) * r, 4.5 + math.sin(a) * r
        if y < -4: continue
        m.ball(rnd.uniform(1.2, 2.8), (x, y, rnd.uniform(-1.6, -.3)), rnd.choice(["cloud", "cloud2"]), scale=(1.2, 1, .65), v=14)
    for s in (-1, 1):
        for i in range(3):
            x, y = s * (7.9 - i * .7), 5 + i * 3; m.cyl(.55, 5.4, (x, y, 2.9), "white", v=16); m.box((1.5, 1.5, .3), (x, y, .15), "gold*"); m.box((1.5, 1.5, .3), (x, y, 5.7), "gold*"); m.fries((x, y, 5.85), .9, 1.2, seed=i)
    m.cyl(3.2, .5, (0, 13.5, .2), "gold*", v=48); m.cyl(2.4, .5, (0, 13.5, .7), "white", v=48); m.pivot("spiny_spud", (0, 13.5, 4.1)); m.spud(2., (0, 13.5, 4.1), "gold*", "spiny_spud", seed=3)
    for i in range(12): a = i * PI / 6; m.rod((math.cos(a) * 3.4, 14.4, 4.1 + math.sin(a) * 3.4), (math.cos(a) * (5 + i % 2), 14.4, 4.1 + math.sin(a) * (5 + i % 2)), .13, "yellow!", r2=.02)
    m.pivot("bob_clouds", (0, 26, 9)); [cloud(m, x, 26, z, s, "cloud", "bob_clouds") for x, z, s in ((-10, 9, 1.5), (11, 10, 1.7), (-2, 14, 1.3))]

names = list(E)
if "--" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]
    if a and "/" in a[0]: k, n = map(int, a[0].split("/")); names = names[k::n]
    elif a: names = a
for n in names:
    rnd.seed(n); m = Model(n); E[n](m); m.export(step=1.1, reach=2.2, rays=14, floor=False, lift=.05)
