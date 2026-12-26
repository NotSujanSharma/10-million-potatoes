"""The deep fryer, every shape and surface of it: a double floor fryer in brushed steel with automatic basket lifts, and the propane bottle it burns.
Metres in its own space (tools/deepfryer_act.py, which has the measures). Used by tools/deepfryer_render.py. The bottle is a scan from Poly Haven (CC0, tools/deepfryer_get.py)."""
import bpy, bmesh, math, os, numpy as np
from mathutils import Matrix, Vector
import deepfryer_act as act
from timmy_set import Mat, Shape, Rx, Ry, Rz, grid
from pan_set import put, ball
AS = os.environ.get("FRYER_ASSETS", os.path.expanduser("~/.cache/fryer-assets")) + "/"; FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts") + "/"
PI = math.pi; W, F, B, DECK, TOP = act.W, act.FRONT, act.BACK, act.DECK, act.TOP
SIGN = np.array([-.205, F - .0225, .515]); SIGN_W, SIGN_H = .250, .178      # the enamel plate with the number on it: the game writes it
TANK = eval(os.environ.get("TANK", "(-.640, .400, 0.)"))      # where the bottle stands: clear of the shadow of Grandma's chair, which is in her picture
def link(o): bpy.context.scene.collection.objects.link(o); return o
def soft(o, r=.004, seg=3, angle=35):           # every edge of folded sheet metal is round
    m = o.modifiers.new("soft", "BEVEL"); m.width = r; m.segments = seg; m.limit_method = "ANGLE"; m.angle_limit = math.radians(angle); m.harden_normals = True; o.data.shade_smooth(); return o
def box(name, c, size, mat, r=.004, R=None, seg=3):
    h = np.array(size, float) / 2; v = np.array([(a, b, c_) for a in (-1, 1) for b in (-1, 1) for c_ in (-1, 1)]) * h; v = v if R is None else v @ np.asarray(R).T; me = bpy.data.meshes.new(name); me.from_pydata((v + c).tolist(), [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(mat.m); o = link(bpy.data.objects.new(name, me)); return soft(o, min(r, h.min() * .9), seg) if r else o
def extrude(name, prof, x0, x1, mat, r=.0):     # an outline in y and z, pulled along x
    n = len(prof); v = [(x, y, z) for x in (x0, x1) for y, z in prof]; me = bpy.data.meshes.new(name); me.from_pydata(v, [], [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(mat.m); o = link(bpy.data.objects.new(name, me)); return soft(o, r) if r else o
def ring(x0, x1, y0, y1, r, z, n=7, m=12):      # a rounded rectangle, always with the same number of points
    q = []
    for (cx, cy, a0), (ex, ey) in zip(((x1 - r, y1 - r, 0), (x0 + r, y1 - r, PI / 2), (x0 + r, y0 + r, PI), (x1 - r, y0 + r, 1.5 * PI)), ((-1, 0), (0, -1), (1, 0), (0, 1))):
        arc = [(cx + r * math.cos(a0 + t * PI / 2), cy + r * math.sin(a0 + t * PI / 2)) for t in np.linspace(0, 1, n)]; L = (x1 - x0 - 2 * r) if ex else (y1 - y0 - 2 * r); q += arc + [(arc[-1][0] + ex * L * t, arc[-1][1] + ey * L * t) for t in np.linspace(0, 1, m + 1)[1:-1]]
    q = np.array(q); return np.c_[q, np.broadcast_to(np.asarray(z, float), len(q)) if np.ndim(z) else np.full(len(q), z)]
def loft(name, rings, mat, cap=False, angle=30):
    n = len(rings[0]); v = np.concatenate(rings); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rings) - 1) for j in range(n)] + ([tuple(range((len(rings) - 1) * n, len(rings) * n))] if cap else []); s = Shape(); s.add(v, f); return s.make(name, mat, True, angle)
# ------------------------------------------------------------------ surfaces
def crevice(m, far, lo=.35, hi=.95):            # dirt sits where nobody can wipe: 1 deep in a corner
    a = m.N.new("ShaderNodeAmbientOcclusion"); a.samples = 6; a.inputs["Distance"].default_value = far; return m.span(a.outputs["AO"], hi, lo)
def steel(name, grain="x", col=(.60, .59, .565), rough=.25, dirt=1., heat=None, wavy=1., runs=0.):
    """Brushed stainless steel that works for its living: ground one way, a little wavy like all sheet metal, wiped in arcs, with old grease in the corners."""
    m = Mat(name, rough); p = m.obj(); x, y, z = m.xyz(p); st = {"x": (1.5, 150, 150), "z": (150, 150, 1.5), "y": (150, 1.5, 150)}[grain]; g = m.noise(m.scale(p, st), 1., 3., .7); g2 = m.noise(m.scale(p, tuple(q * 3.2 for q in st)), 1., 2., .6); wipe = m.noise(p, 6., 5., .62); blot = m.noise(p, 21., 5., .68)
    c = m.mix(m.span(g, .30, .72, 0, .30), col, tuple(q * .70 for q in col)); c = m.mix(m.span(wipe, .42, .68, 0, .26), c, tuple(q * w for q, w in zip(col, (.74, .69, .60))))
    if heat: h = m.math("ADD", z, m.math("MULTIPLY", m.math("SUBTRACT", wipe, .5), .10)); u = m.span(h, heat[0], heat[1]); c = m.mix(m.span(u, .05, .40, 0, .75), c, (.55, .38, .17)); c = m.mix(m.span(u, .40, .68, 0, .85), c, (.30, .145, .095)); c = m.mix(m.span(u, .72, .96, 0, .75), c, (.17, .175, .235))       # straw, brown, blue: where the flue has been hot for years
    cr = m.math("MULTIPLY", crevice(m, .030), m.span(blot, .30, .56, .35, 1.)); film = m.math("MULTIPLY", cr, dirt, None, True)
    if runs:                                    # oil that ran down from the deck and baked on
        s = m.noise(m.scale(p, (46, 46, 1.6)), 1., 3., .6); film = m.math("MAXIMUM", film, m.math("MULTIPLY", m.math("MULTIPLY", m.span(s, .56, .70), m.span(z, runs - .30, runs)), .62))
    c = m.mix(m.math("MULTIPLY", film, .86), c, (.085, .040, .012)); m.put("Base Color", c).put("Metallic", m.math("SUBTRACT", 1., m.math("MULTIPLY", film, .80))); r = m.math("ADD", m.math("MULTIPLY", m.math("SUBTRACT", g, .5), .20), m.math("ADD", rough, m.math("MULTIPLY", m.span(wipe, .40, .72), .15))); m.put("Roughness", m.math("ADD", r, m.math("MULTIPLY", film, .22), None, True)).put("Coat Weight", m.math("MULTIPLY", film, .5)).put("Coat Roughness", .16)
    m.put("Anisotropic", .55); t = m.N.new("ShaderNodeTangent"); t.direction_type = "RADIAL"; t.axis = {"x": "Z", "y": "X", "z": "X"}[grain]; m.L.new(t.outputs[0], m.b.inputs["Tangent"])
    b1 = m.N.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = 1.; b1.inputs["Distance"].default_value = .0035 * wavy; m.L.new(m.noise(p, 5.5, 1.5, .4), b1.inputs["Height"]); b2 = m.N.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = .22; b2.inputs["Distance"].default_value = .0006; m.L.new(m.math("ADD", g, g2), b2.inputs["Height"]); m.L.new(b1.outputs[0], b2.inputs["Normal"]); m.L.new(b2.outputs[0], m.b.inputs["Normal"]); return m
def chrome(name="chrome", rough=.13, grease=.5, col=(.72, .71, .69)):
    m = Mat(name, rough); p = m.obj(); n = m.noise(p, 38., 4., .6); k = m.math("MULTIPLY", m.span(n, .46, .70), grease); return m.put("Base Color", m.mix(k, col, (.30, .165, .055))).put("Metallic", m.math("SUBTRACT", 1., m.math("MULTIPLY", k, .5))).put("Roughness", m.span(n, .3, .7, rough, rough * 2.4))
def plain(name, col, rough=.5, spec=.5, metal=0., coat=0., var=.35):
    m = Mat(name, rough, spec); p = m.obj(); n = m.noise(p, 28., 5., .65); m.put("Base Color", m.mix(m.span(n, .35, .72, 0, var), col, tuple(q * .45 + .012 for q in col))).put("Metallic", metal).put("Coat Weight", coat).put("Coat Roughness", .08).put("Roughness", m.span(n, .3, .7, rough * .8, min(1, rough * 1.35))); return m
def glow(name, col, k): m = Mat(name, .4); return m.put("Base Color", (.02, .02, .02)).put("Emission Color", col).put("Emission Strength", k)
# ------------------------------------------------------------------ the cabinet
class Body:
    """Everything that never moves. `top` is what the film shows (from the control panel up), the rest is only in the still picture."""
    def __init__(s, night):
        side, front, deck, riser = steel("side", "z", runs=.85, wavy=1.3), steel("front", "z", runs=.70, wavy=1.1, rough=.23), steel("deck", "x", rough=.20, dirt=1.3), steel("riser", "x", heat=(1.02, 1.25), dirt=1.1, runs=1.02); vent = steel("vent", "x", col=(.26, .25, .235), rough=.46, dirt=1.4); dark = plain("dark", (.020, .019, .018), .7); rubber = plain("rubber", (.022, .022, .023), .62, .35); bolt = chrome("bolt", .22, .8); s.o = []; s.lamp = None; s.flames = []; a = s.o.append
        seam = .0022; z0 = .178
        # the box itself: two sides folded round the front, a floor, a back; between them it is dark
        for q in (-1, 1): a(box("side", (q * (W / 2 - .006), (F + B) / 2 + .012, (z0 + DECK - .004) / 2), (.012, B - F - .024, DECK - .004 - z0), side, .0035)); a(box("fold", (q * (W / 2 - .0095), F + .003, (z0 + .690) / 2), (.019, .012, .690 - z0), front, .003))
        a(box("floor", (0, (F + B) / 2 + .02, z0 + .006), (W - .026, B - F - .06, .010), dark, 0)); a(box("back", (0, B - .008, .50), (W - .026, .008, .64), dark, 0)); a(box("inside", (0, F + .040, .45), (W - .04, .004, .52), dark, 0)); a(box("post", (0, F + .004, (z0 + .690) / 2), (.016, .010, .690 - z0), front, .002)); a(box("sill", (0, F + .004, z0 + .010), (W - .04, .012, .020), front, .003))
        # doors: a tray of sheet metal each, with a stamped field, louvers for the burners, a bent handle
        for q in (-1, 1):
            cx, dw, dz0, dz1 = q * .1945, .364, .203, .684; y = F - .010; k = .012; a(loft("door", [ring(cx - dw / 2, cx + dw / 2, dz0, dz1, .010, 0)[:, [0, 2, 1]] + [0, F + .004, 0], ring(cx - dw / 2, cx + dw / 2, dz0, dz1, .010, 0)[:, [0, 2, 1]] + [0, y + .004, 0], ring(cx - dw / 2 + .0015, cx + dw / 2 - .0015, dz0 + .0015, dz1 - .0015, .009, 0)[:, [0, 2, 1]] + [0, y + .001, 0], ring(cx - dw / 2 + .004, cx + dw / 2 - .004, dz0 + .004, dz1 - .004, .008, 0)[:, [0, 2, 1]] + [0, y, 0], ring(cx - dw / 2 + .022, cx + dw / 2 - .022, dz0 + .022, dz1 - .022, .012, 0)[:, [0, 2, 1]] + [0, y, 0], ring(cx - dw / 2 + .027, cx + dw / 2 - .027, dz0 + .027, dz1 - .027, .010, 0)[:, [0, 2, 1]] + [0, y + .0035, 0]], front, True, 50))
            for i in range(6): z = .252 + i * .0195; a(box("slot", (cx, y + .0033, z), (.205, .002, .0085), dark, 0)); a(extrude("hood", [(y + .004, z + .0095), (y - .0065, z + .0015), (y - .0075, z + .0035), (y + .004, z + .0125)], cx - .106, cx + .106, vent, .0008)); fl = box("burn", (cx, y + .0020, z - .0005), (.196, .0006, .0050), s.flame(), 0); s.flames.append(fl); a(fl)
            hx = cx - q * (dw / 2 - .040); t = np.linspace(0, 1, 26); a(Shape().tube(np.stack([np.full(26, hx), y - .034 * np.minimum(1, np.minimum(t, 1 - t) * 9) ** .5 - .001, .545 + (t - .5) * .185], 1), .0066, 14).make("handle", chrome("bar", .12, .25), True, 180)); [a(Shape().lathe([(.0125, 0), (.0125, .003), (.0085, .0055)], 20, (hx, y, .545 + e * .0925), Rx(PI / 2)).make("foot", bolt)) for e in (-1, 1)]
            for z in (.262, .625): a(Shape().tube([(q * (W / 2 - .0165), F - .0115, z - .024), (q * (W / 2 - .0165), F - .0115, z + .024)], .0052, 12).make("hinge", bolt, True, 40))
        # casters: fork, wheel, brake
        for x in (-1, 1):
            for y in (F + .075, B - .085):
                c = np.array([x * (W / 2 - .060), y, 0]); tn = .5 * x + (.4 if y > 0 else -.25); R = Rz(tn); a(Shape().lathe([(.0005, 0), (.052, 0), (.055, .004), (.055, .030), (.052, .034), (.030, .034), (.026, .028), (.0005, .028)], 40, c + R @ [0, .022, .061] - R @ [0, 0, .0] + R @ [-.017, 0, 0], R @ Ry(PI / 2) @ np.diag([1, 1, 1])).make("wheel", rubber)); a(Shape().lathe([(.0005, -.004), (.016, -.004), (.018, .0), (.018, .034), (.016, .038), (.0005, .038)], 24, c + R @ [-.017, .022, .061], R @ Ry(PI / 2)).make("hub", bolt))
                for e in (-1, 1): a(box("fork", c + R @ [e * .026, .010, .100], (.004, .052, .096), bolt, .0015, R @ Rx(-.22)))
                a(box("yoke", c + R @ [0, 0, .150], (.060, .062, .006), bolt, .002, R)); a(Shape().lathe([(.034, .150), (.034, .162), (.028, .166), (.028, .178)], 28, c).make("race", bolt)); a(box("plate", c + [0, 0, .1755], (.096, .096, .005), bolt, .002))
                if y < 0: a(box("brake", c + R @ [0, -.046, .108], (.034, .046, .007), plain("brake", (.50, .035, .020), .45), .003, R @ Rx(.45)))
        a(Shape().tube([(-.30, .10, .150), (.33, .10, .150)], .014, 16).make("drain", chrome("pipe", .3, 1.), True, 40)); [a(Shape().tube([(v, -.05, z0 + .01), (v, -.05, .152), (v, .02, .150), (v, .10, .150)], .016, 14).make("drop", chrome("pipe", .3, 1.), True, 180)) for v in act.VAT]
        # the front of the deck: a rolled edge, and under it the control panel, leaning back a little
        s.panel(front, dark, bolt)
        # the deck, lofted down into the vats: raised lip, coved corners, the front wall a chute that lets oil and crumbs run back
        for i, v in enumerate(act.VAT):
            L, R_ = (-W / 2, 0.) if i == 0 else (0., W / 2); H, (y0, y1) = act.HALF, act.OPEN; q = lambda d, z, sl=0., r=.030: ring(v - H - d, v + H + d, y0 - d + sl, y1 + d, max(.004, r + d), z)
            a(loft("deck", [ring(L + .001, R_ - .001, F + .004, B - .062, .0015, DECK), q(.0175, DECK + .0002), q(.0145, DECK + .0010), q(.0115, DECK + .0042), q(.0075, DECK + .0055), q(.0030, DECK + .0046), q(.0005, DECK + .0010), q(0, DECK - .006), q(0, DECK - .020, .012), q(-.0005, act.OIL + .005, act.SLOPE * .62), q(-.0010, .770, act.SLOPE * .95), q(-.002, .700, act.SLOPE), q(-.004, .640, act.SLOPE)], deck, True, 28))
        a(box("join", (0, (F + B) / 2 - .03, DECK + .0012), (.022, B - F - .075, .0024), deck, .001)); [a(Shape().lathe([(.0045, .0022), (.0040, .0040), (.0005, .0046)], 14, (0, y, DECK)).make("screw", bolt)) for y in (-.36, -.12, .12)]
        # the riser: splash back, hanger, and the flue with its cap, blue with heat
        a(extrude("riser", [(B - .064, DECK - .02), (B - .064, 1.070), (B - .066, 1.072), (B - .066, 1.120), (B - .040, TOP), (B + .056, TOP), (B + .060, TOP - .006), (B + .060, .80), (B, .80)], -W / 2 + .001, W / 2 - .001, riser, .0028)); a(box("mouth", (0, B + .010, TOP + .0005), (W - .07, .058, .003), plain("soot", (.010, .009, .008), .9), 0))
        for q in (-1, 1): a(extrude("cap", [(B - .034, TOP), (B - .034, TOP + .012), (B + .030, TOP + .040), (B + .032, TOP + .038), (B - .031, TOP + .010), (B - .031, TOP)], q * .20 - .172, q * .20 + .172, riser, .0008))
        a(box("bead", (0, B - .0655, 1.071), (W - .004, .006, .0045), riser, .002)); [a(Shape().lathe([(.0095, 0), (.0095, .003), (.0065, .006), (.0005, .0066)], 20, (x, B - .066, 1.098), Rx(PI / 2)).make("screw", bolt)) for x in (-.37, -.205, .205, .37)]
        # the basket lifts: two posts for every vat behind the baskets, a bridge on top
        for v in act.VAT:
            for q in (-1, 1): a(Shape().tube([(v + q * .058, B - .084, DECK + .002), (v + q * .058, B - .084, 1.318)], .0062, 16).make("post", chrome("posts", .10, .35), True, 40)); a(Shape().lathe([(.016, 0), (.016, .005), (.010, .009), (.0062, .010)], 24, (v + q * .058, B - .084, DECK)).make("foot", bolt))
            a(box("bridge", (v, B - .084, 1.322), (.150, .030, .016), front, .003)); a(box("stay", (v, B - .070, 1.150), (.150, .026, .020), front, .002))
        # a work lamp on a goose neck, for the late shift
        t = np.linspace(0, 1, 60); y = B + .010 - .270 * act.ease(t, .30, 1.) ; z = TOP + .02 + .52 * np.sin(np.minimum(t / .72, 1) * PI / 2) - .055 * act.ease(t, .72, 1.); a(Shape().tube(np.stack([0 * t, y, z], 1), .0085, 14).make("neck", plain("neck", (.030, .030, .032), .38, .5, .6), True, 180)); a(Shape().lathe([(.034, TOP), (.034, TOP + .010), (.018, TOP + .018), (.012, TOP + .040)], 28, (0, B + .010, 0)).make("socket", bolt))
        c = np.array([0, y[-1], z[-1]]); s.bulb_at = c + [0, -.004, -.082]; tilt = Rx(-.16); a(Shape().lathe([(.012, .014), (.022, .008), (.026, -.022), (.036, -.036), (.086, -.074), (.112, -.105), (.1145, -.112), (.1120, -.1125)], 48, c, tilt).make("shade", plain("enamel", (.006, .036, .028), .16, .6, 0., .8, .18), True, 30)); a(Shape().lathe([(.1115, -.1122), (.109, -.105), (.083, -.077), (.033, -.040), (.0005, -.034)], 48, c, tilt).make("lining", plain("lining", (.80, .78, .72), .30, .5, 0., .3, .1), True, 60))
        s.bulb = Shape().lathe([(.0005, -.100), (.014, -.097), (.022, -.086), (.0235, -.074), (.017, -.058), (.011, -.046), (.011, -.036)], 28, c, tilt).make("bulb", glow("bulb", (1., .62, .27), 26. if night else 2.2)); a(s.bulb)
        s.plate(bolt); s.bottle(); s.top = s.o
    def flame(s):
        m = Mat("burners", .5); p = m.obj(); x = m.xyz(p)[0]; n = m.math("ADD", m.math("MULTIPLY", m.math("SINE", m.math("MULTIPLY", x, 340.)), .5), .5); return m.put("Base Color", (0, 0, 0)).put("Emission Color", m.mix(m.math("MULTIPLY", n, m.span(m.noise(p, 30., 3.), .35, .6)), (.03, .10, 1.), (1., .20, .020))).put("Emission Strength", m.math("ADD", .10, m.math("MULTIPLY", n, .55)))
    def panel(s, front, dark, bolt):
        a = s.o.append; y0, z0, y1, z1 = F - .034, .838, F - .012, .702; ang = np.linspace(0, PI / 2, 7); roll = [(F + .004 - .034 * math.sin(t) - .001, DECK - .016 + .016 * math.cos(t)) for t in ang]
        a(extrude("bull", [(F + .02, DECK)] + roll + [(y0, z0), (y1, z1), (y1 + .004, z1 - .006), (F + .02, z1 - .006)], -W / 2, W / 2, front, .0012)); d = np.array([0, y1 - y0, z1 - z0]); L = np.linalg.norm(d); up = -d / L; out = np.array([0, -up[2], up[1]]); out = out if out[1] < 0 else -out; mid = np.array([0, (y0 + y1) / 2, (z0 + z1) / 2]); R = np.stack([[1, 0, 0], -out, up], 1); s.face = (mid, R)
        at = lambda x, h, o=0.: mid + up * h + out * o + [x, 0, 0]; glass = Mat("glass", .10, .6); q = glass.noise(glass.obj(), 30., 5., .7); glass.put("Base Color", (.0045, .0045, .005)).put("Coat Weight", 1.).put("Coat Roughness", glass.span(q, .4, .72, .03, .22)); rim = chrome("rim", .20, .7); key = plain("keys", (.085, .087, .090), .42, .4, 0., .2, .15)
        s.digits = {}; red, green, amber = glow("red", (1., .018, .006), 2.4), glow("green", (.04, 1., .12), 1.8), glow("amber", (1., .30, .01), 2.4); s.leds = [red, green, amber]
        for i, v in enumerate(act.VAT):
            a(box("frame", at(v, -.002, .0005), (.318, .004, .104), rim, .003, R)); a(box("glass", at(v, -.002, .0022), (.308, .004, .094), glass, .003, R))
            for j in range(2): s.digits[i, j] = (at(v + (-.066, .066)[j], .021, .0046), R, red)
            for j in range(8): a(box("key", at(v - .126 + j * .036, -.030, .0046), (.025, .0032, .013), key, .0016, R))
            for j, l in enumerate((green, amber if i == 0 else plain("off", (.10, .045, .010), .3), green if i == 1 else plain("off2", (.012, .06, .016), .3))): a(Shape().lathe([(.0036, .0), (.0032, .0016), (.0005, .0024)], 12, at(v - .012 + j * .012, .021, .0042), R @ Rx(PI / 2)).make("led", l))
            a(box("line", at(v, -.007, .0044), (.280, .0006, .0012), plain("print", (.42, .42, .40), .5), 0, R))
        # the badge between them
        s.badge(at(0, -.002, .0010), R, rim)
    def text(s, t, size, font, mat, at, R, depth=.0006):
        c = bpy.data.curves.new("text", "FONT"); c.body = t; c.font = bpy.data.fonts.load(FONTS + font, check_existing=True); c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"; c.extrude = depth; o = link(bpy.data.objects.new("text", c)); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.transform(Matrix((R @ Rx(PI / 2)).tolist()).to_4x4()); me.transform(Matrix.Translation(Vector(at))); me.materials.clear(); me.materials.append(mat.m); o = link(bpy.data.objects.new("text", me)); s.o.append(o); return o
    def badge(s, at, R, rim): out = R @ np.array([0, -1., 0]); s.o.append(box("badge", at, (.052, .005, .094), plain("badge", (.42, .016, .012), .16, .6, 0., .9, .12), .003, R)); s.text("B", .078, "texgyrechorus-mediumitalic.otf", plain("cream", (.86, .78, .58), .35), at + out * .0032, R)
    def plate(s, bolt):
        a = s.o.append; w, h = SIGN_W, SIGN_H; c = SIGN; r = lambda d, dz: ring(c[0] - w / 2 + d, c[0] + w / 2 - d, c[2] - h / 2 + d, c[2] + h / 2 - d, max(.004, .022 - d * .32), 0, 9, 14)[:, [0, 2, 1]] + [0, c[1] + dz, 0]; m = Mat("sign", .13, .6); p = m.obj(); x, y, z = m.xyz(p); q = m.attr("edge", "Fac"); n = m.noise(p, 42., 5., .7); ivory = m.mix(m.span(m.noise(p, 9., 4.), .4, .75, 0, .3), (.80, .765, .66), (.62, .555, .42)); col = m.mix(m.span(q, .0128, .0118), m.mix(m.span(q, .0082, .0076), m.mix(m.span(q, .0040, .0034), ivory, ivory), (.012, .035, .105)), (.012, .035, .105)); col = m.mix(m.math("MULTIPLY", m.span(q, .0125, .0135), 1.), m.mix(m.span(q, .0070, .0062), (.012, .035, .105), (.012, .035, .105)), ivory)
        chip = m.math("MULTIPLY", m.span(m.math("ADD", q, m.math("MULTIPLY", m.math("SUBTRACT", n, .5), .034)), .0025, .0005), 1.); m.put("Base Color", m.mix(chip, col, (.045, .022, .014))).put("Coat Weight", .7).put("Coat Roughness", .05).put("Roughness", m.math("ADD", .14, m.math("MULTIPLY", chip, .6))); rings = [r(0, .004), r(0, .0015), r(.0012, 0), r(.004, -.0010), r(.010, -.0022), r(.013, -.0028), r(.030, -.0042), r(.055, -.0052)]; o = loft("sign", rings, m, True, 60); a(o); put(o, "edge", np.repeat([0, 0, .0012, .004, .010, .0145, .030, .055], len(rings[0]))); [a(Shape().lathe([(.0062, 0), (.0058, .0022), (.0005, .0032)], 14, (c[0] + e * (w / 2 - .0215), c[1] - .0028, c[2]), Rx(PI / 2)).make("screw", bolt)) for e in (-1, 1)]
    def bottle(s):
        old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=AS + "propane_tank/propane_tank.gltf"); new = [o for o in bpy.data.objects if o not in old]
        for o in [q for q in new if q.type == "MESH"]:
            o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix(); v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); k = .60 / np.ptp(v[:, 2]); mid = (v.max(0) + v.min(0)) / 2; mid[2] = v[:, 2].min(); v = (v - mid) * k @ Rz(2.35).T + TANK; o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); o.data.update(); s.o.append(o); print("bottle", v.min(0).round(3), v.max(0).round(3))
        [bpy.data.objects.remove(o) for o in new if o.type != "MESH"]; T = np.array(TANK); br = chrome("brass", .25, .5, (.62, .42, .16)); a = s.o.append; h = T + [.030, -.030, .515]; d = np.array([.70, -.71, 0]); a(Shape().tube([h, h + d * .05], .013, 6).make("nut", br, True, 30)); a(Shape().lathe([(.0005, -.020), (.030, -.018), (.036, -.008), (.036, .008), (.030, .018), (.012, .024), (.012, .034), (.0005, .034)], 28, h + d * .075, Rx(.0)).make("regulator", plain("reg", (.36, .36, .35), .38, .5, .7)))
        k = np.array([h + d * .075 + [0, 0, -.018], h + d * .080 + [0, 0, -.10], h + d * .10 + [.0, .02, -.30], [T[0] + .15, T[1] - .03, .075], [T[0] + (-.36 - T[0]) * .6 + .02, T[1] + (.27 - T[1]) * .35 - .03, .016], [T[0] + (-.36 - T[0]) * .85 + .02, T[1] + (.27 - T[1]) * .7 - .02, .018], [-.36, .27, .060], [-.30, .245, .150], [-.28, .22, .20]]); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(k, axis=0), axis=1))]; q = act.curve(np.c_[t, k], np.linspace(0, t[-1], 140)); [q.__setitem__(slice(1, -1), (q[:-2] + 2 * q[1:-1] + q[2:]) / 4) for _ in range(14)]; a(Shape().tube(q, .0085, 12).make("hose", plain("hose", (.72, .40, .018), .42, .45, 0., .15, .5), True, 180))
SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcfgd", " ": "", "-": "g", "H": "fbegc", "I": "bc"}
class Clocks:                      # the red figures: how hot it is, how long still
    def __init__(s, body): s.b = body; s.o = []; s.m = body.leds[0]
    def show(s, side, clip, k):
        [bpy.data.objects.remove(o) for o in s.o]; s.o = []; t = act.when(clip, k) / act.FPS; left = 9 - int((k if clip == "work" else k + 6) / act.FPS) % 10; q = 0 if clip == "work" else int(round(180 * (1 - np.clip((k / act.FPS - 1.2) / 2.8, 0, 1)))); right = "%d %02d" % divmod(q if clip == "look" and act.deep(1, clip, k) > .3 else 180, 60)      # three minutes in three seconds
        for (i, j), tx in {(0, 0): "350", (0, 1): "2 %02d" % (left + 10), (1, 0): "35%d" % (1 if clip == "work" else 0), (1, 1): right}.items():
            at, R, m = s.b.digits[i, j]; w, h, th = .0155, .029, .0044; tx = tx.replace(" ", ":"); xs = []; x = 0
            for c in tx: xs.append(x); x += .009 if c == ":" else .0215
            sh = Shape()
            for c, x_ in zip(tx, xs):
                x0 = x_ - (x - .006) / 2
                if c == ":": [sh.box(at + R @ np.array([x0 + .003, -.0004, e]), (.0040, .0008, .0040), R, .0002) for e in (-.006, .006)]; continue
                pos = {"a": (0, h / 2, 1), "g": (0, 0, 1), "d": (0, -h / 2, 1), "f": (-w / 2, h / 4, 0), "b": (w / 2, h / 4, 0), "e": (-w / 2, -h / 4, 0), "c": (w / 2, -h / 4, 0)}
                for g in SEG[c]: px, pz, flat = pos[g]; sh.box(at + R @ np.array([x0 + w / 2 + px, -.0004, pz]), (w - .003, .0008, th) if flat else (th, .0008, h / 2 - .003), R, .0002)
            s.o.append(sh.make("clock", m, False))
        return s.o
# ------------------------------------------------------------------ what moves
class Basket:
    """A twin basket of nickel wire in its own space (its bottom in the middle is the origin), the carriage of its lift, its fries."""
    def __init__(s, side, D):
        w, l, d = act.BASKET; w /= 2; l /= 2; wire = chrome("wire", .20, .75, (.66, .64, .60)); thick, fine = Shape(), Shape(); taper = lambda z: (w - .014 * (1 - z / d), l - .012 * (1 - z / d))
        def loop(z, r, sh, n=9): a, b = taper(z); q = ring(-a, a, -b, b, .020, z, 6, 6); sh.tube(np.r_[q, q[:2]], r, 8)
        loop(d, .0034, thick); loop(d - .010, .0020, thick); loop(d * .52, .0017, thick); loop(.004, .0024, thick); P = .0125
        def mesh(axis, at): fine.tube(at, .00090, 5)
        for x in np.arange(-w + .020, w - .018, P): a = taper(0)[1]; k = x / w * taper(0)[0]; mesh(0, [(x, -l, d), (k, -a, .004), (k, -a + .004, 0), (k, a - .004, 0), (k, a, .004), (x, l, d)])
        for y in np.arange(-l + .020, l - .018, P): a = taper(0)[0]; k = y / l * taper(0)[1]; mesh(1, [(-w, y, d), (-a, k, .004), (-a + .004, k, .001), (a - .004, k, .001), (a, k, .004), (w, y, d)])
        for z in np.arange(P, d - .008, P): loop(z, .00090, fine, 5)
        # the handle: two stout wires that run together, and a red grip
        for q in (-1, 1): thick.tube([(q * .050, -l + .004, .020), (q * .050, -l - .003, d * .6), (q * .048, -l - .006, d + .004), (q * .034, -l - .055, d + .034), (q * .016, -l - .105, d + .058), (q * .009, -l - .150, d + .076), (q * .009, -l - .235, d + .104)], .0032, 10)
        for q in (-1, 1): thick.tube([(q * .056, l - .002, d - .030), (q * .056, l + .004, d + .004), (q * .056, l + .016, d + .008), (q * .056, l + .024, d - .004)], .0032, 8)       # hooks
        s.o = [thick.make("frame", wire, True, 60), fine.make("mesh", wire, True, 60)]; t = np.linspace(0, 1, 16); g0, g1 = np.array([0, -l - .138, d + .0725]), np.array([0, -l - .262, d + .1125]); r = .0125 * np.array([.55, .86, 1, 1.02, 1, .98, .97, .97, .98, 1, 1.02, 1.04, 1.04, 1, .86, .5]); gr = Shape().tube(g0 + (g1 - g0) * t[:, None], r, 18); v = gr.v[0]; m = v.mean(0); v[:, 0] *= 1.35; s.o.append(gr.make("grip", plain("grip", (.52, .022, .014), .34, .5, 0., .25, .4), True, 60))
        lift = steel("lift", "x", dirt=.8); y = act.BACK - .084 - act.BY; c = [box("carriage", (0, y, d - .022), (.142, .024, .058), lift, .003), box("shelf", (0, y - .020, d - .022), (.130, .020, .005), lift, .001)] + [Shape().lathe([(.0105, -.034), (.0105, .034)], 20, (q * .058, y, d - .022)).make("bush", chrome("bush", .18, .6), True, 40) for q in (-1, 1)]; s.lift = c; s.side = side; s.fries = Fries(side, D); s.all = s.o + s.lift + s.fries.o
    def at(s, clip, f):            # where everything in it is on a frame, also between two; the lift goes straight up, only the basket nods
        M = act.basket(s.side, clip, f); L = np.eye(4); L[:3, 3] = [act.VAT[s.side], act.BY, act.DOWN + act.pose(s.side, clip, f)[0]]; return [M] * len(s.o) + [L] * len(s.lift) + s.fries.at(M, clip, f)
class Fries:
    NR, NC = 15, 14
    def __init__(s, side, D):
        z = np.load(D + "/fries_%d.npz" % side); s.rest, s.size = z["rest"], z["size"]; s.side = side; n = len(s.rest); r = np.random.default_rng(17 + side); h = s.rest[:, 2, 3]; s.high = np.clip((h - h.min()) / (np.quantile(h, .97) - h.min()), 0, 1); s.hop = act.hops(); s.lag = r.uniform(0, 2.2, n); s.spin = r.normal(0, 1, (n, 3)); s.drift = r.normal(0, .5, (n, 2)); u = np.linspace(-1, 1, s.NR); u = np.sign(u) * np.abs(u) ** .75; a = (np.arange(s.NC) + .5) * 2 * PI / s.NC; cy, cz = (np.sign(g(a)) * np.abs(g(a)) ** .17 for g in (np.cos, np.sin)); C = np.stack([np.repeat(u[:, None], s.NC, 1), np.tile(cy, (s.NR, 1)), np.tile(cz, (s.NR, 1))], 2).reshape(-1, 3); C = np.concatenate([C, [[-1, 0, 0], [1, 0, 0]]]); nr, nc = s.NR, s.NC
        faces = [(i * nc + j, (i + 1) * nc + j, (i + 1) * nc + (j + 1) % nc, i * nc + (j + 1) % nc) for i in range(nr - 1) for j in range(nc)] + [(nr * nc, j, (j + 1) % nc) for j in range(nc)] + [(nr * nc + 1, (nr - 1) * nc + (j + 1) % nc, (nr - 1) * nc + j) for j in range(nc)]; m = s.skin(); s.o = []
        for i in range(n):
            L, W_, T = s.size[i]; x, y, w = C.T; end = np.abs(x); thin = 1 - .18 * act.ease(end, .84, 1.) + .05 * np.sin(x * r.uniform(2, 5) + r.uniform(0, 6)); v = np.stack([x * L / 2 + r.normal(0, .12) * y * T * act.ease(end, .8, 1), y * W_ / 2 * thin, w * T / 2 * thin], 1); v[:, 1] += r.normal(0, .0042) * (x * x - .33); v[:, 2] += r.normal(0, .0034) * (x * x - .33); q = [r.normal(0, 1, 3) * (70, 120, 120) for _ in range(6)]; bl = sum(np.sin(v @ k + r.uniform(0, 6)) for k in q) / 2.4; v[:, 1:] *= 1 + .022 * bl[:, None]; corner = act.ease(np.abs(y * w), .35, .95); k = np.clip(.27 + r.normal(0, .15) + .15 * bl + .36 * act.ease(end, .74, 1.) * r.uniform(.4, 1.4) + .22 * corner, 0, 1)
            me = bpy.data.meshes.new("fry"); me.from_pydata(v.tolist(), [], faces); me.materials.append(m.m); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38)); o = link(bpy.data.objects.new("fry", me)); put(o, "rest", v + i * .37); put(o, "crisp", k); o.rotation_mode = "QUATERNION"; s.o.append(o)
    @staticmethod
    def skin():
        m = Mat("fry", .42, .5); p = m.attr("rest"); k = m.attr("crisp", "Fac"); n = m.noise(p, 160., 4., .6); k = m.math("ADD", k, m.math("MULTIPLY", m.math("SUBTRACT", n, .5), .30), None, True); c = m.mix(m.span(k, .05, .42), (.83, .465, .038), (.70, .300, .012)); c = m.mix(m.span(k, .40, .85), c, (.300, .100, .009)); c = m.mix(m.span(m.noise(p, 17., 3.), .50, .74, 0, .45), c, (.58, .235, .014)); m.put("Base Color", c).put("Subsurface Weight", .16).put("Subsurface Radius", (1., .5, .15)).put("Subsurface Scale", .006).put("Coat Weight", .42).put("Coat Roughness", .16).put("Roughness", m.span(n, .3, .7, .32, .56)); return m.bump(m.math("ADD", n, m.math("MULTIPLY", m.noise(p, 60., 3.), .6)), .6, .0019)
    def at(s, M, clip, f):
        H = s.hop[s.side, clip]; n = len(H); out = []; wet = act.deep(s.side, clip, f); t = f if clip == "work" else f - act.LOOK; b = act.bob(s.rest[:, :3, 3], t); f_ = np.clip(f - s.lag, 0, n - 1); i = np.minimum(f_.astype(int), n - 2); u = f_ - i; lay = s.high * 8; j = np.minimum(lay.astype(int), 7); g = lay - j; hop = lambda q: H[q, j] * (1 - g) + H[q, j + 1] * g; d = hop(i) * (1 - u) + hop(i + 1) * u
        for k in range(len(s.rest)):
            m = s.rest[k].copy(); e = s.high[k]; a = d[k] * 9. + wet * e * .16 * math.sin(2 * PI * (3 + k % 5) * t / act.WORK + k); m[:3, :3] = act.turn(s.spin[k] / np.linalg.norm(s.spin[k]), a) @ m[:3, :3]; m[:3, 3] += b[k] * wet * (.25 + .75 * e) + [s.drift[k, 0] * d[k], s.drift[k, 1] * d[k], d[k] + wet * ((.022 if s.side else .044) * e - .13 * m[2, 3])]; out.append(M @ m)
        return out
# ------------------------------------------------------------------ the oil
class Oil:
    """Its surface in one vat: calm and amber, or under a crust of foam that seethes; and the big bubbles on top."""
    nx, ny = 84, 104
    def __init__(s, side):
        s.side = side; v = act.VAT[side]; H = act.HALF - .0012; y0 = act.OPEN[0] + act.SLOPE * .60; y1 = act.OPEN[1] - .0012; s.y = (y0, y1); X, Y = np.meshgrid(np.linspace(-H, H, s.nx), np.linspace(y0, y1, s.ny), indexing="ij"); s.X, s.Y = X, Y; m = Mat("oil", .07, .5); p = m.obj(); f = m.attr("foam", "Fac"); s.time = []
        def four(kind, scale, **k):
            n = m.N.new("ShaderNodeTex" + kind); [setattr(n, a, b) for a, b in k.items()]; setattr(n, "noise_dimensions" if kind == "Noise" else "voronoi_dimensions", "4D"); m.L.new(p, n.inputs["Vector"]); n.inputs["Scale"].default_value = scale; s.time.append((n.inputs["W"], scale)); return n.outputs[0]
        c1, c2, r = four("Voronoi", 85., feature="SMOOTH_F1"), four("Voronoi", 210., feature="F1"), four("Noise", 26.); cell = m.math("ADD", m.math("MULTIPLY", c1, .7), m.math("MULTIPLY", c2, .35)); k = m.math("ADD", f, m.math("MULTIPLY", m.math("SUBTRACT", .42, cell), .55)); k = m.span(k, .34, .62); amber = m.mix(m.span(m.noise(p, 9., 2.), .3, .7), (.36, .125, .010), (.50, .200, .018)); froth = m.mix(m.span(cell, .10, .55), (.97, .80, .42), (.74, .42, .075)); m.put("Base Color", m.mix(k, amber, froth)).put("Roughness", m.span(k, 0, 1, .045, .24)).put("Subsurface Weight", m.math("MULTIPLY", k, .35)).put("Subsurface Radius", (1., .6, .2)).put("Subsurface Scale", .006).put("Coat Weight", 1.).put("Coat Roughness", .03).put("Coat IOR", 1.47)
        m.bump(m.math("ADD", m.math("MULTIPLY", m.math("SUBTRACT", 1., cell), m.math("MULTIPLY", k, 1.)), m.math("MULTIPLY", r, .30)), .75, .0052); s.o = grid("oil", s.flat(0 * X), s.nx, s.ny, m); r = np.random.default_rng(60 + side); s.f = r.normal(0, 26, (14, 2)); s.n = r.choice([5, 8, 11, 14, 17, 21, 26, 31], 14); s.p = r.uniform(0, 6.283, 14); s.foam = Foam(side)
    def flat(s, z): return np.stack([s.X + act.VAT[s.side], s.Y, act.OIL + z], 2).reshape(-1, 3)
    def show(s, clip, k):
        t = act.when(clip, k); w = 2 * PI * t / act.WORK; b = act.boil(s.side, clip, k); wet = act.deep(s.side, clip, k); q = np.stack([s.X, s.Y], 2); n = sum(np.sin(q @ s.f[i] + s.n[i] * w + s.p[i]) for i in range(14)) / 3.4; l, h = act.BASKET[1] / 2, act.BASKET[0] / 2; over = act.ease(np.maximum(np.abs(s.X) / (h + .03), np.abs(s.Y - act.BY) / (l + .05)), 1.05, .72); wall = np.minimum(act.HALF - np.abs(s.X), np.minimum(s.Y - s.y[0], s.y[1] - s.Y)); edge = np.exp(-(wall / .010) ** 2)
        foam = np.clip(b * (.40 + .30 * over + .34 * n) + .10 * n * b + edge * .22 * min(1, b * 3), 0, 1.2); z = .0055 * b * n + .006 * b * over * (.7 + .3 * n) + .0007 * np.sin(s.X * 80 + 5 * w) * np.sin(s.Y * 66 - 4 * w) + .002 * edge; s.o.data.vertices.foreach_set("co", s.flat(z).astype(np.float32).ravel()); put(s.o, "foam", foam.ravel()); s.o.data.update(); [setattr(a, "default_value", t * .0052 * sc ** .5) for a, sc in s.time]; s.foam.show(t, b, wet, lambda x, y: act.OIL + z[np.clip(((x + act.HALF) / (2 * act.HALF) * s.nx).astype(int), 0, s.nx - 1), np.clip(((y - s.y[0]) / (s.y[1] - s.y[0]) * s.ny).astype(int), 0, s.ny - 1)], s.y)
class Swarm:                       # many small balls in one mesh
    def __init__(s, name, n, half, m): s.n = n; s.v, F_ = ball(8, half); F_ = np.concatenate([F_ + i * len(s.v) for i in range(n)]); me = bpy.data.meshes.new(name); me.from_pydata(np.zeros((n * len(s.v), 3)).tolist(), [], F_.tolist()); me.materials.append(m.m); me.shade_smooth(); s.o = link(bpy.data.objects.new(name, me))
    def set(s, at, rad, long_=None):
        q = s.v[None] * np.asarray(rad)[:, None, None]
        if long_ is not None: q = q * np.stack([np.ones(s.n), np.ones(s.n), long_], 1)[:, None]
        s.o.data.vertices.foreach_set("co", (q + at[:, None]).astype(np.float32).ravel()); s.o.data.update()
class Foam(Swarm):                 # each grows, bursts, and comes back somewhere else
    def __init__(s, side, n=2600):
        m = Mat("bubble", .04, .6); N = m.N.new; rim = N("ShaderNodeLayerWeight"); rim.inputs[0].default_value = .22; clear, shine, both = N("ShaderNodeBsdfTransparent"), N("ShaderNodeBsdfGlossy"), N("ShaderNodeMixShader"); clear.inputs[0].default_value = (1., .93, .74, 1); shine.inputs[0].default_value = (1., .95, .84, 1); shine.inputs["Roughness"].default_value = .03; m.L.new(m.span(rim.outputs[1], .02, .95, .05, .62), both.inputs[0]); m.L.new(clear.outputs[0], both.inputs[1]); m.L.new(shine.outputs[0], both.inputs[2]); m.L.new(both.outputs[0], next(q for q in m.N if q.type == "OUTPUT_MATERIAL").inputs[0]); super().__init__("bubbles", n, True, m); r = np.random.default_rng(8 + side); s.side = side; s.life = r.uniform(4, 13, n); s.born = r.uniform(0, 13, n); s.size = r.lognormal(math.log(.0028), .55, n).clip(.0011, .0105); s.seed = r.integers(0, 1 << 30, n)
    def show(s, k, b, wet, z, Y):
        t = (k + 500 + s.born) / s.life; i = np.floor(t).astype(np.int64); u = t - i; h = (s.seed + i * 7919) % 100003; r = lambda q: np.modf(np.abs(np.sin(h * (12.9898 + q) + q)) * 43758.5453)[0]; near = r(4.7) < .30 + .55 * wet; H = act.HALF - .006; x = np.where(near, (r(1.) - .5) * act.BASKET[0] * 1.08, (r(2.3) - .5) * 2 * H); y = np.where(near, act.BY + (r(3.1) - .5) * act.BASKET[1] * 1.05, Y[0] + .004 + r(5.9) * (Y[1] - Y[0] - .008)); on = (r(8.8) < b * .95) & (u < .93); s.set(np.stack([x + act.VAT[s.side], y, z(x, y) - .0006], 1), s.size * u ** .5 * on)
class Drops(Swarm):
    """Oil that drips off the basket that hangs, runs off it when it comes up, and spits when it goes down."""
    def __init__(s, n=300):
        m = Mat("drop", .03, .6); m.put("Base Color", (.95, .62, .16)).put("Transmission Weight", .65).put("IOR", 1.42).put("Coat Weight", 1.).put("Coat Roughness", .02); super().__init__("drops", n, False, m); r = np.random.default_rng(31); s.kind = np.r_[np.zeros(70, int), np.ones(120, int), np.full(n - 190, 2)]; s.x = (r.random(n) - .5) * act.BASKET[0] * .9; s.y = act.BY + (r.random(n) - .5) * act.BASKET[1] * .9; s.r = r.lognormal(math.log(.0021), .30, n).clip(.0013, .0042)
        s.every = act.WORK / r.integers(2, 5, n); s.off = r.random(n); s.t0 = np.where(s.kind == 1, 4.72 + r.exponential(.42, n), 1.02 + r.exponential(.55, n)); s.vel = np.stack([r.normal(0, .22, n), r.normal(0, .20, n), r.uniform(.7, 1.75, n)], 1); s.late = r.random(n) < .22; s.t1 = r.uniform(0, act.WORK / act.FPS, n)
    def show(s, clip, k):
        t = np.zeros(s.n); p = np.zeros((s.n, 3)); v = np.zeros(s.n); on = np.zeros(s.n, bool); up = act.DOWN + act.pose(1, clip, k)[0]; w = act.when(clip, k); a = s.kind == 0; q = ((w / s.every + s.off) % 1.) * s.every / act.FPS; t[a] = q[a]; dry = act.deep(1, clip, k) < .05; on[a] = dry; p[a] = np.stack([act.VAT[1] + s.x, s.y, up - 4.9 * t * t], 1)[a]; v[a] = 9.8 * t[a]
        a = s.kind == 1; q = k / act.FPS - s.t0 if clip == "look" else np.full(s.n, -1.); t[a] = q[a]; z0 = act.DOWN + np.array([act.pose(1, "look", min(act.LOOK, max(0, f)))[0] for f in s.t0 * act.FPS]); p[a] = np.stack([act.VAT[1] + s.x, s.y, z0 - 4.9 * t * t], 1)[a]; on[a] = t[a] > 0; v[a] = 9.8 * t[a]
        a = s.kind == 2; q = k / act.FPS - s.t0 if clip == "look" else np.full(s.n, -1.); q = np.where(s.late, ((k if clip == "work" else k + act.WORK) / act.FPS - s.t1) % (act.WORK / act.FPS), q); vat = np.where(s.late, act.VAT[0], act.VAT[1]); t[a] = q[a]; p[a] = (np.stack([vat + s.x, s.y, np.full(s.n, act.OIL + .006)], 1) + s.vel * t[:, None] - np.array([0, 0, 4.9]) * t[:, None] ** 2)[a]; on[a] = t[a] > 0; v[a] = np.abs(s.vel[a, 2] - 9.8 * t[a]); on &= p[:, 2] > act.OIL - .002; s.set(p, s.r * on, 1 + np.clip(v * 1.3, 0, 3.2))
# ------------------------------------------------------------------ on the ground
def fallen():                      # a few that never made it into a carton
    r = np.random.default_rng(12); m = Fries.skin(); s = []
    for x, y, a, L in ((.30, -.62, .5, .10), (.37, -.55, 2.1, .085), (-.16, -.60, -.4, .11), (.56, -.36, 1.3, .09)):
        q = Shape().box((0, 0, .0075), (L, .0145, .0140), None, .003).make("fallen", m, True, 60); q.data.transform(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, "Z")); v = np.empty(len(q.data.vertices) * 3, np.float32); q.data.vertices.foreach_get("co", v); put(q, "rest", v.reshape(-1, 3)); put(q, "crisp", r.uniform(.1, .5, len(q.data.vertices))); s.append(q)
    return s
