"""Shop icons that have no in-world model. Exported next to the others, rendered to PNG by tests/icons.gd, not used in-game."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib; from lib import *
lib.OUT = os.path.join(os.path.dirname(lib.OUT), "tools", "icon_models"); os.makedirs(lib.OUT, exist_ok=True)
def bottle(m, c, cap="white", lab="cream", r=.3, h=.8):
    m.cyl(r, h, (0, 0, h / 2), c, bevel=.06); m.cyl(r, .22, (0, 0, h + .1), c, r2=.11); m.cyl(.11, .2, (0, 0, h + .28), cap, r2=.05); m.cyl(r * 1.02, h * .42, (0, 0, h * .45), lab)
def shaker(m, c, top="steel*"): m.cyl(.26, .75, (0, 0, .38), c, r2=.22, v=10); m.ball(.24, (0, 0, .78), top, scale=(1, 1, .7)); [m.ball(.025, (.09 * math.cos(i * 1.26), -.1 + .09 * math.sin(i * 1.26), .93), "black", v=8) for i in range(5)]
def salt(m): shaker(m, "white"); m.text("S", (0, -.25, .4), .4, "blue")
def ketchup(m): bottle(m, "red")
def mayo(m): bottle(m, "cream", "blue", "blue")
def vinegar(m): bottle(m, "brown", "black", "yellow", .24, .95)
def cajun(m): shaker(m, "orange", "red"); m.ball(.1, (0, -.24, .4), "red", scale=(1, .4, 1.6))
def cheese(m):
    o = m.cyl(.7, .5, (0, 0, .3), "yellow", v=3, bevel=.04, rot=(0, 0, .5)); [m.ball(r, p, "mustard", v=14) for r, p in ((.1, (-.12, -.42, .4)), (.07, (.18, -.35, .2)), (.08, (.05, -.05, .56)), (.06, (-.25, -.2, .56)))]
def gravy(m): m.ball(.45, (0, 0, .42), "white", scale=(1.25, .85, .75)); m.cyl(.42, .02, (0, 0, .66), "brown"); m.ring(.13, .04, (.6, 0, .5), "white", rot=(PI / 2, 0, 0)); m.cyl(.14, .4, (-.55, 0, .62), "white", rot=(0, -1., 0), r2=.09); m.cyl(.25, .08, (0, 0, .06), "white"); [m.ball(.08, (x, y, .68), "cream", v=10) for x, y in ((0, -.1), (.18, .05), (-.16, .08))]
def truffle(m): m.spud(.36, (0, 0, .36), "dbrown", seed=8); m.spud(.2, (.42, -.25, .2), "brown", seed=9); [m.cyl(.13, .015, (-.35 + i * .12, -.42, .04 + i * .02), "tan", rot=(.2, .3, 0)) for i in range(3)]
def tallow(m): m.cyl(.42, .7, (0, 0, .36), "steel*", bevel=.03); m.cyl(.39, .1, (0, 0, .72), "cream"); m.ring(.42, .03, (0, 0, .72), "steel*"); m.box((.5, .02, .3), (0, -.42, .36), "red")
def goldleaf(m): [m.box((.62 - i * .06, .5 - i * .05, .14), (i * .04, 0, .08 + i * .16), "gold*", rot=(0, 0, i * .25), bevel=.03) for i in range(4)]
def dragon(m):
    pts = [(-.45, 0, .85), (-.3, 0, .6), (-.05, 0, .4), (.25, 0, .3), (.55, 0, .38)]; rs = [.17, .2, .17, .11, .03]
    for i in range(4): m.rod(pts[i], pts[i + 1], rs[i], "red!", r2=rs[i + 1]); m.ball(rs[i], pts[i], "red!")
    m.rod((-.47, 0, .9), (-.62, 0, 1.15), .05, "green"); m.ball(.14, (-.47, 0, .95), "green", scale=(1.2, 1, .6))
def stardust(m): m.cyl(.32, .7, (0, 0, .36), "purple~", bevel=.05); m.cyl(.27, .45, (0, 0, .26), "dpurple"); m.cyl(.2, .16, (0, 0, .8), "wood"); r = random.Random(3); [m.ball(.045, (r.uniform(-.26, .26), -.27, r.uniform(.08, .6)), r.choice(["yellow!", "pink!", "sky!"]), v=8) for i in range(12)]
def fry_(m, x, z=0, c="fry", h=1.): m.box((.16, .16, h), (x, 0, z + h / 2), c, bevel=.02)
def crinkle(m): [m.box((.17, .17, .13), (x + (.05 if i % 2 else -.05), 0, .08 + i * .11), "fry" if i % 2 else "dfry", rot=(0, .5 if i % 2 else -.5, 0), bevel=.02) for x in (-.32, 0, .32) for i in range(9)]
def shoestring(m): r = random.Random(1); [m.box((.055, .055, r.uniform(.8, 1.1)), (-.4 + i * .062, r.uniform(-.12, .12), .5), r.choice(["fry", "dfry"]), rot=(r.uniform(-.1, .1), r.uniform(-.14, .14), 0), bevel=.01) for i in range(14)]
def waffle(m): [(m.box((.1, .12, 1.1), (x, 0, .55), "fry", bevel=.03), m.box((1.1, .1, .1), (0, 0, x + .55), "dfry", bevel=.03)) for x in (-.45, -.15, .15, .45)]
def curly(m):
    p = [(.34 * math.cos(t * .5), .2 * math.sin(t * .5), .08 + t * .026) for t in range(40)]; [m.limb(p[i], p[i + 1], .075, "fry") for i in range(39)]
def fractal(m):
    def rec(x, z, s, d):
        m.box((s, .18, s), (x, 0, z), "fry" if d % 2 else "dfry", bevel=.01)
        if d: [rec(x + a * s * .75, z + b * s * .75, s / 2, d - 1) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    rec(0, .6, .5, 2)
def spud(m): [m.spud(.27, p, seed=i) for i, p in enumerate(((-.3, 0, .24), (.32, .02, .24), (0, 0, .66), (0, -.25, .22)))]
def whistle(m): m.cyl(.32, .28, (.1, 0, .4), "yellow*", rot=(PI / 2, 0, 0)); m.box((.6, .28, .24), (-.25, 0, .58), "yellow*", bevel=.03); m.box((.12, .3, .08), (-.12, 0, .71), "black"); m.ring(.12, .03, (.46, 0, .62), "red", rot=(PI / 2, 0, 0))
def coffee(m): m.cyl(.36, .55, (0, 0, .34), "white", r2=.42, bevel=.03); m.cyl(.38, .02, (0, 0, .61), "dbrown"); m.ring(.17, .05, (.46, 0, .36), "white", rot=(PI / 2, 0, 0)); m.cyl(.6, .05, (0, 0, .03), "red", r2=.65); [m.ball(.06, (x, 0, .78 + z), "lgrey", v=10) for x, z in ((-.1, 0), (-.04, .12), (.1, .05), (.15, .18))]
def bell(m): m.ball(.45, (0, 0, .3), "gold*", scale=(1, 1, .9)); m.cyl(.55, .1, (0, 0, .25), "gold*"); m.cyl(.58, .18, (0, 0, .1), "dbrown", bevel=.03); m.ball(.09, (0, 0, .76), "red")
def clock(m): m.cyl(.5, .2, (0, 0, .55), "red", rot=(PI / 2, 0, 0), bevel=.04); m.cyl(.41, .22, (0, 0, .55), "white", rot=(PI / 2, 0, 0)); m.box((.05, .03, .32), (0, -.12, .69), "black"); m.box((.24, .03, .05), (.1, -.12, .55), "black"); [m.ball(.15, (x, 0, 1.05), "yellow", v=14) for x in (-.3, .3)]; [m.limb((x, 0, .15), (x * 1.3, 0, .03), .05, "dbrown") for x in (-.28, .28)]
def contract(m): m.box((.75, .05, 1.), (0, 0, .55), "cream", rot=(-.12, 0, .1), bevel=.01); [m.box((.5, .03, .04), (0, -.05 + i * .012, .85 - i * .13), "dgrey", rot=(-.12, 0, .1), bevel=0) for i in range(4)]; m.cyl(.12, .05, (.2, -.1, .25), "red", rot=(PI / 2 - .12, 0, .1))
def cash(m): [m.cyl(.34, .1, (.03 * (i % 2), 0, .06 + i * .11), "gold*", bevel=.02) for i in range(6)]; m.cyl(.34, .1, (.5, -.2, .06), "gold*", bevel=.02)
def star(m):   # the Golden Spud wears a crown, so it can't be mistaken for a yellow potato
    m.spud(.46, (0, 0, .5), "gold*", seed=3); m.cyl(.25, .12, (0, 0, .93), "red", v=20)
    for i in range(6): a = i * PI / 3; m.cyl(.085, .24, (.22 * math.cos(a), .22 * math.sin(a), 1.08), "gold*", r2=.01, v=8); m.ball(.045, (.22 * math.cos(a), .22 * math.sin(a), 1.22), "white", v=10)
def lock(m): m.box((.75, .3, .6), (0, 0, .32), "gold*", bevel=.06); m.ring(.24, .06, (0, 0, .64), "steel*", rot=(PI / 2, 0, 0)); m.cyl(.08, .05, (0, -.16, .36), "black", rot=(PI / 2, 0, 0)); m.box((.05, .05, .18), (0, -.16, .26), "black")
for n in "salt ketchup mayo vinegar cajun cheese gravy truffle tallow goldleaf dragon stardust crinkle shoestring waffle curly fractal spud whistle coffee bell clock contract cash star lock".split():
    m = Model("i_" + n); globals()[n](m); m.export()
