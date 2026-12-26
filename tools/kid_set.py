"""Every surface on the Tray Kid, and what he wears that does not hang: skin, curls, paper hat, tray. Metres, in the space he was made in
(he stands on the origin and looks along -y, his left is +x). Used by tools/kid_render.py; shader shorthand and shapes are those of tools/timmy_set.py."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix
import timmy_act as act, timmy_set as ts
from timmy_set import Mat, Shape, grid, Rx, Ry, Rz, AS
def put(o, name, v, kind="FLOAT"): a = o.data.attributes.new(name, kind, "POINT"); a.data.foreach_set("value" if kind == "FLOAT" else "vector", np.asarray(v, np.float32).ravel())
def line(m, v, at, wd): return m.span(m.math("ABSOLUTE", m.math("SUBTRACT", v, at)), wd, wd * .4)
def far(m, r, p, k=(1, 1, 1)): n = m.N.new("ShaderNodeVectorMath"); n.operation = "DISTANCE"; m.L.new(m.scale(r, k), n.inputs[0]); n.inputs[1].default_value = tuple(a * b for a, b in zip(p, k)); return n.outputs[1]
def mirrored(m, r): q = m.xyz(r); return m.node("CombineXYZ", 0, i_X=m.math("ABSOLUTE", q[0]), i_Y=q[1], i_Z=q[2])
# ------------------------------------------------------------------ his head
SKULL, ROUND = np.array([0, -.046, 1.322]), np.array([.076, .096, .092])
def head_dir(az, el): return np.array([math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)])       # az 0 is his face, positive to his left
def hairline(az): return float(np.interp(abs(math.atan2(math.sin(az), math.cos(az))), (0, .45, .80, 1.05, 1.25, 1.45, 1.75, 2.1, 2.6, math.pi), (.47, .46, .40, .20, -.20, -.02, -.14, -.46, -.66, -.68)))
class Scalp:       # how far out his skin is in any direction from the middle of his head
    def __init__(s, r, faces):
        from mathutils.bvhtree import BVHTree
        t = BVHTree.FromPolygons(r.tolist(), faces); s.t = np.zeros((73, 41))
        for i, a in enumerate(np.linspace(-math.pi, math.pi, 73)):
            for j, e in enumerate(np.linspace(-1.2, math.pi / 2, 41)): u = head_dir(a, e); h = t.ray_cast(Vector((SKULL + u * .30).tolist()), Vector((-u).tolist())); s.t[i, j] = .30 - h[3] if h[0] is not None else .09
    def __call__(s, u):
        u = np.atleast_2d(u); u = u / np.linalg.norm(u, axis=1, keepdims=True); a = np.arctan2(u[:, 0], -u[:, 1]); e = np.arcsin(np.clip(u[:, 2], -1, 1)); x, y = np.clip((a + math.pi) / (2 * math.pi) * 72, 0, 71.999), np.clip((e + 1.2) / (math.pi / 2 + 1.2) * 40, 0, 39.999); i, j = x.astype(int), y.astype(int); x, y, t = x - i, y - j, s.t; return (t[i, j] * (1 - x) + t[i + 1, j] * x) * (1 - y) + (t[i, j + 1] * (1 - x) + t[i + 1, j + 1] * x) * y
def scalp(r):       # 1 where hair grows
    d = (r - SKULL) / ROUND; az = np.arctan2(d[:, 0], -d[:, 1]); el = np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])); return .92 * np.clip((el - np.array([hairline(a) for a in az]) - .06) / .22, 0, 1) * (r[:, 2] > 1.245) * (np.linalg.norm(d, axis=1) > .80)
def skin():
    m = Mat("skin", .52, .34); r = m.attr("rest"); s = mirrored(m, r); q = m.xyz(r); dark = m.image(AS + "skins/young_african_female/young_darkskinned_female_diffuse.png"); fair = m.image(AS + "skins/young_caucasian_female/young_lightskinned_female_diffuse.png")
    c = m.mix(.16, dark.outputs[0], fair.outputs[0]); c = m.mix(1., c, (1.10, .84, .68), "MULTIPLY"); lum = m.node("RGBToBW", 0, i_0=c)
    for p, rad, k, col in (((.044, -.134, 1.272), .036, .34, (.46, .150, .085)), ((0, -.168, 1.278), .020, .26, (.42, .140, .085)), ((0, -.150, 1.243), .022, .34, (.44, .130, .105)), ((.030, -.130, 1.316), .022, .16, (.10, .045, .030))): c = m.mix(m.math("MULTIPLY", m.span(far(m, s, p), rad, 0.), k), c, col)       # cheeks, nose, lips, under the eyes
    fr = m.span(m.noise(r, 420., 1.5, .45), .60, .68); c = m.mix(m.math("MULTIPLY", m.math("MULTIPLY", fr, m.span(far(m, s, (.026, -.150, 1.280)), .050, .014)), .42), c, (.095, .036, .018))       # freckles over the nose
    c = m.mix(m.span(m.noise(r, 14., 4., .6), .42, .75, 0, .22), c, (.150, .062, .034)); c = m.mix(m.attr("scalp", "Fac"), c, (.020, .013, .010))
    n = m.math("ADD", m.math("MULTIPLY", lum, 1.5), m.math("ADD", m.math("MULTIPLY", m.noise(r, 420., 3., .6), .30), m.math("MULTIPLY", m.noise(m.scale(r, (150, 150, 90)), 1., 4., .6), .25)))
    m.put("Base Color", c).put("Subsurface Weight", .20).put("Subsurface Radius", (1., .34, .16)).put("Subsurface Scale", .006).put("Coat Weight", .05).put("Coat Roughness", .36); c, n = plaster(m, r, c, n); m.put("Base Color", c); return m.put("Roughness", m.span(m.noise(r, 60., 3.), .3, .7, .46, .64)).bump(n, .35, .0012)
def eyes(m0):       # brown, under a cornea that is nothing but clear and wet (in the picture it is the pale disc in the corner, half see-through)
    t = m0.node_tree; n, L = t.nodes, t.links.new; b = next(q for q in n if q.type == "BSDF_PRINCIPLED"); im = next(q for q in n if q.type == "TEX_IMAGE"); im.image = bpy.data.images.load(AS + "eyes/materials/brown_eye.png", check_existing=True); [t.links.remove(l) for l in list(b.inputs["Alpha"].links)]; b.inputs["Alpha"].default_value = 1.; b.inputs["Roughness"].default_value = .35; b.inputs["Specular IOR Level"].default_value = .12; b.inputs["Coat Weight"].default_value = 0.
    h = n.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = .85; h.inputs["Value"].default_value = .70; L(im.outputs[0], h.inputs["Color"]); L(h.outputs[0], b.inputs["Base Color"]); clear, wet, both, f = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeBsdfGlossy"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeFresnel"); wet.inputs["Roughness"].default_value = .03; f.inputs[0].default_value = 1.16; L(f.outputs[0], both.inputs[0]); L(clear.outputs[0], both.inputs[1]); L(wet.outputs[0], both.inputs[2])
    k = n.new("ShaderNodeMath"); k.operation = "GREATER_THAN"; k.inputs[1].default_value = .95; L(im.outputs[1], k.inputs[0]); m = n.new("ShaderNodeMixShader"); L(k.outputs[0], m.inputs[0]); L(both.outputs[0], m.inputs[1]); L(b.outputs[0], m.inputs[2]); L(m.outputs[0], next(q for q in n if q.type == "OUTPUT_MATERIAL").inputs[0])
# ------------------------------------------------------------------ the hat: folded paper, as they wear behind the counter
HAT_AT, HAT_TILT = np.array([.006, -.050, 1.374]), Rz(.10) @ Ry(.13) @ Rx(.10)          # where it sits, a little over one ear
HAT = (.0800, .1060, .070)                      # half as wide, half as long, how high
def rim(a): return np.stack([np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .92 * HAT[0], -np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .86 * HAT[1]], -1)
def inside_hat(p): q = (np.asarray(p) - HAT_AT) @ HAT_TILT; return (q[..., 2] > -.002) & ((q[..., 0] / (HAT[0] - .002)) ** 2 + (q[..., 1] / (HAT[1] - .002)) ** 2 < 1.05)
def hat():
    m = Mat("paper", .82, .25); at = m.attr("rest"); u = m.xyz(at); n = m.noise(at, 26., 5., .6); fold = m.math("ABSOLUTE", m.math("SUBTRACT", m.noise(at, 19., 2., .5), .5)); c = m.mix(m.span(n, .35, .7), (.80, .775, .72), (.90, .885, .85)); band = m.attr("band", "Fac"); red = m.math("MAXIMUM", line(m, band, .30, .085), line(m, band, .80, .045)); c = m.mix(m.math("MULTIPLY", red, m.span(m.noise(at, 90., 3.), .25, .45, .75, 1.)), c, (.60, .028, .022)); c = m.mix(m.span(m.noise(at, 30., 4., .7), .60, .74, 0, .40), c, (.62, .48, .26))       # a thumb of grease
    m.put("Base Color", c).put("Subsurface Weight", .12).put("Subsurface Scale", .003); m.bump(m.math("ADD", m.math("MULTIPLY", m.span(fold, .05, 0.), .5), m.math("MULTIPLY", n, .4)), .35, .0022); made = []
    a = np.arange(96) * 2 * math.pi / 96; R = rim(a); r = np.random.default_rng(8); wob = sum(r.normal(0, .0006) * np.sin(a * k + r.uniform(0, 6)) for k in range(2, 9))
    def add(rows, name, band, thick):
        v = np.array(rows); w = v @ HAT_TILT.T + HAT_AT; o = grid(name, w, len(rows), 96, m, True); put(o, "rest", w, "FLOAT_VECTOR"); put(o, "band", np.repeat(np.asarray(band, float)[:, None], 96, 1)); sh = o.modifiers.new("thick", "SOLIDIFY"); sh.thickness = thick; o.data.set_sharp_from_angle(angle=math.radians(38)); made.append(o)
    crown = []; peak = .5 + .5 * np.cos(2 * a)          # higher at the front and at the back
    for t in np.linspace(0, 1, 15):
        k = 1 - t ** 1.7 * .93; z = HAT[2] * (t + .10 * np.sin(t * math.pi)) * (1 + .16 * peak); crown.append(np.c_[R[:, 0] * k * (1 + .05 * math.sin(t * math.pi)), R[:, 1] * (1 - .10 * t - .06 * t * t), z + wob * 2 * t])
    crown.append(np.c_[R[:, 0] * .02, R[:, 1] * .80, HAT[2] * (.86 + .16 * peak)]); add(crown, "crown", [-1] * len(crown), .0006); cuff = []
    for t in np.linspace(0, 1, 9): h = .046 + .012 * peak ** 3; cuff.append(np.c_[R * (1 + .030 + .055 * t * (1 - .5 * peak ** 6))[:, None], -.003 + h * t + wob * t * 3])
    add(cuff, "cuff", np.linspace(0, 1, 9), .0008); return made
# ------------------------------------------------------------------ and what comes out from under it
def hair(skin, n=3600, seed=11):
    """Tight curls: every lock is a little spring of a few hairs."""
    r = np.random.default_rng(seed); P, R = [], []; seg = 22; T = np.linspace(0, 1, seg)
    while len(P) < n * 4:
        az = r.uniform(-math.pi, math.pi); el = hairline(az) + r.normal(0, .035) + r.random() ** 1.5 * .95; d = head_dir(az, el); u = act.unit(d * ROUND); root = SKULL + u * (skin(u)[0] - .001)
        if el > 1.45 or inside_hat(root + u * .004): continue
        L = r.uniform(.014, .024) * (1.25 if abs(az) < .9 else 1.) * np.interp(el - hairline(az), (0, .15), (.55, 1)); ax = act.unit(u + r.normal(0, .42, 3) + (np.array([0, -.5, -.25]) if abs(az) < .9 else np.array([0, 0, -.12]))); e1 = act.unit(np.cross(ax, r.normal(size=3))); e2 = np.cross(ax, e1); turns = r.uniform(2.2, 3.6); rad = r.uniform(.0022, .0036); ph = r.uniform(0, 6.3); bend = act.unit(r.normal(size=3)) * r.uniform(0, .006)
        for k in range(4):
            o = ph + r.normal(0, .35); q = rad * r.uniform(.8, 1.2); th = T * turns * 2 * math.pi + o; g = np.minimum(1, T * 5)[:, None]; c = root + ax * (T * L)[:, None] + bend * (T ** 2)[:, None] + (np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2) * q * g + r.normal(0, .0003, 3)
            e = c - SKULL; ln = np.linalg.norm(e, axis=1); lim = skin(e) + .0006; c = np.where((ln < lim)[:, None], SKULL + e / ln[:, None] * lim[:, None], c); h = (c - HAT_AT) @ HAT_TILT; into = inside_hat(c); w = np.where(into[:, None], h * [1, 1, 0] + [0, 0, -.004], h); c = w @ HAT_TILT.T + HAT_AT; P.append(c); R.append(r.uniform(.00017, .00026))
    P = np.array(P, np.float32); N = len(P); cu = bpy.data.hair_curves.new("hair"); cu.add_curves([seg] * N); cu.attributes["position"].data.foreach_set("vector", P.ravel()); rad = np.repeat(np.array(R, np.float32)[:, None], seg, 1) * np.linspace(1.2, .7, seg, dtype=np.float32); a = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", rad.ravel())
    m = bpy.data.materials.new("hair"); t = m.node_tree; t.nodes.clear(); h = t.nodes.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = "MELANIN"; h.inputs["Melanin"].default_value = .86; h.inputs["Melanin Redness"].default_value = .55; h.inputs["Roughness"].default_value = .30; h.inputs["Radial Roughness"].default_value = .45; h.inputs["Random Color"].default_value = .35; t.links.new(h.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); cu.materials.append(m); o = bpy.data.objects.new("hair", cu); bpy.context.scene.collection.objects.link(o); return [o]
def brows(o):       # his brows and lashes come with a picture of their own, only too brown
    for sl in o.material_slots:
        b = next((q for q in sl.material.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None)
        if b and b.inputs["Base Color"].links: t = sl.material.node_tree; h = t.nodes.new("ShaderNodeHueSaturation"); h.inputs["Value"].default_value = .30; h.inputs["Saturation"].default_value = .6; t.links.new(b.inputs["Base Color"].links[0].from_socket, h.inputs["Color"]); t.links.new(h.outputs[0], b.inputs["Base Color"]); b.inputs["Specular IOR Level"].default_value = .1
# ------------------------------------------------------------------ what hangs on him
import kid_cut as cut
def tee():
    m = Mat("tee", .88, .2); r = m.attr("rest"); q = m.xyz(r); n = m.noise(r, 5., 5., .6); c = m.mix(m.span(n, .35, .7), (.66, .300, .012), (.82, .410, .024)); c = m.mix(m.span(m.noise(r, 300., 2.), .3, .7, 0, .22), c, (.88, .52, .10)); a = m.attr("hem", "Fac")
    c = m.mix(m.math("MULTIPLY", line(m, a, .5, .30), .55), c, (.40, .155, .006)); k = m.math("MAXIMUM", ts.creases(m, r, (13, 13, 8)), m.math("MULTIPLY", ts.creases(m, r, (8, 8, 19), -.05), .8)); c = m.mix(m.span(q[2], 1.02, 1.14, 0, .22), c, (.86, .56, .16)); c = m.mix(m.span(m.noise(r, 11., 5., .7), .62, .74, 0, .40), c, (.36, .175, .035))      # paler on the shoulders, and a spot of oil
    h = m.math("ADD", m.math("ADD", m.noise(m.scale(r, (26, 26, 20)), 1., 5., .6), m.math("MULTIPLY", k, .7)), m.math("ADD", m.math("MULTIPLY", a, .4), m.math("MULTIPLY", m.noise(r, 700., 1.), .06))); return m.put("Base Color", c).put("Subsurface Weight", .06).put("Subsurface Scale", .004).put("Sheen Weight", .10).bump(h, .8, .0080)
def shorts():
    m = Mat("shorts", .86, .25); r = m.attr("rest"); q = m.xyz(r); ax = m.math("ABSOLUTE", q[0]); w = m.noise(m.scale(r, (900, 900, 260)), 1., 2., .7); n = m.noise(r, 7., 5., .62); c = m.mix(m.span(n, .40, .75, 0, .75), (.026, .050, .110), (.095, .150, .245)); c = m.mix(m.span(w, .35, .7, 0, .20), c, (.20, .27, .37))
    k = m.math("MAXIMUM", ts.creases(m, r, (8, 8, 26), 0., .15), m.math("MULTIPLY", ts.creases(m, r, (20, 20, 13), .06, .13), .5)); c = m.mix(m.math("MULTIPLY", k, .22), c, (.19, .26, .36)); hem = m.math("MAXIMUM", line(m, q[2], cut.KNEE + .022, .0028), line(m, q[2], cut.KNEE + .028, .0022)); st = m.math("MULTIPLY", hem, m.span(m.noise(r, 260., 1.), .30, .45))
    c = m.mix(m.math("MULTIPLY", st, .8), c, (.50, .30, .11)); c = m.mix(m.span(q[2], cut.KNEE + .006, cut.KNEE), c, (.24, .32, .42)); h = m.math("ADD", m.math("MULTIPLY", w, .15), m.math("ADD", m.math("MULTIPLY", st, .4), m.math("ADD", m.noise(m.scale(r, (30, 30, 16)), 1., 5., .6), m.math("MULTIPLY", k, .55)))); return m.put("Base Color", c).put("Sheen Weight", .08).bump(h, .75, .0070)
def apron():       # heavy red cotton with a white edge; `edge` is how far a thread is from it
    m = Mat("apron", .84, .25); r = m.attr("rest"); q = m.xyz(r); ax = m.math("ABSOLUTE", q[0]); w = m.math("ADD", m.node("TexWave", 1, i_Vector=r, i_Scale=260., i_Distortion=.4), m.noise(r, 600., 1.)); n = m.noise(r, 6., 5., .6); c = m.mix(m.span(n, .35, .72), (.400, .012, .012), (.560, .030, .022)); c = m.mix(m.span(w, .6, 1.4, 0, .22), c, (.64, .10, .07)); k = m.math("MAXIMUM", ts.creases(m, r, (9, 9, 6), .03, .10), m.math("MULTIPLY", ts.creases(m, r, (5, 5, 17), -.05, .10), .7)); c = m.mix(m.math("MULTIPLY", k, .30), c, (.68, .16, .11))
    oil = m.math("MULTIPLY", m.span(m.noise(r, 13., 5., .65), .60, .70), m.span(m.math("ABSOLUTE", m.math("SUBTRACT", q[2], .70)), .16, .06)); c = m.mix(m.math("MULTIPLY", oil, .50), c, (.155, .008, .008)); flour = m.math("MULTIPLY", m.span(m.noise(r, 24., 6., .75), .60, .78), m.span(m.math("ABSOLUTE", m.math("SUBTRACT", q[2], .64)), .10, .02)); c = m.mix(m.math("MULTIPLY", flour, .35), c, (.72, .55, .46))       # where he wipes his hands
    e = m.attr("edge", "Fac"); tape = m.span(e, .0115, .0105); c = m.mix(tape, c, m.mix(m.span(n, .3, .7), (.72, .69, .62), (.84, .82, .77))); st = m.math("MULTIPLY", line(m, e, .0088, .0011), m.span(m.noise(r, 300., 1.), .38, .48)); c = m.mix(m.math("MULTIPLY", st, .6), c, (.45, .06, .05)); h = m.math("ADD", m.math("MULTIPLY", w, .07), m.math("ADD", m.math("MULTIPLY", tape, .35), m.math("ADD", m.noise(m.scale(r, (22, 22, 14)), 1., 4., .6), m.math("MULTIPLY", k, .65)))); rough = m.math("SUBTRACT", .84, m.math("MULTIPLY", oil, .28)); return m.put("Base Color", c).put("Roughness", rough).bump(h, .75, .0070)
def socks():
    m = Mat("socks", .92, .15); r = m.attr("rest"); q = m.xyz(r); n = m.noise(r, 30., 4.); c = m.mix(m.span(n, .3, .7), (.66, .64, .59), (.80, .78, .73)); red = m.math("MAXIMUM", line(m, q[2], cut.SOCK - .026, .0055), line(m, q[2], cut.SOCK - .044, .0055)); c = m.mix(red, c, (.52, .03, .025)); c = m.mix(m.span(q[2], .10, .07, 0, .5), c, (.30, .26, .20))
    rib = m.math("SINE", m.math("MULTIPLY", m.node("TexGradient", 1, i_Vector=m.scale(r, (1, 1, 1))), 1.)); w = m.node("TexWave", 1, i_Vector=r, i_Scale=95.); return m.put("Base Color", c).put("Sheen Weight", .2).bump(m.math("ADD", m.math("MULTIPLY", w, .5), m.math("ADD", n, m.math("MULTIPLY", rib, 0.))), .7, .0022)
def plaster(m, r, c, h):       # skin material -> with a plaster under his right knee and a scrape on the other one
    q = m.xyz(r); x, z = m.math("ADD", q[0], .118), m.math("SUBTRACT", q[2], .322); ca, sa = math.cos(.22), math.sin(.22); u = m.math("ADD", m.math("MULTIPLY", x, ca), m.math("MULTIPLY", z, sa)); v = m.math("SUBTRACT", m.math("MULTIPLY", z, ca), m.math("MULTIPLY", x, sa)); front = m.span(q[1], -.045, -.055); box = lambda a, b, e: m.math("MULTIPLY", m.math("MULTIPLY", m.span(m.math("ABSOLUTE", u), a, a - e), m.span(m.math("ABSOLUTE", v), b, b - e)), front)
    on = box(.033, .0105, .003); pad = box(.012, .0088, .004); c = m.mix(on, c, m.mix(pad, m.mix(m.span(m.node("TexVoronoi", 0, i_Vector=r, i_Scale=320.), .10, .18), (.30, .15, .08), (.50, .30, .18)), (.56, .36, .23))); hurt = m.math("MULTIPLY", m.span(far(m, r, (.118, -.090, .385), (1, .4, 1)), .022, .006), m.span(m.noise(m.scale(r, (60, 60, 190)), 1., 4., .7), .48, .60)); return m.mix(m.math("MULTIPLY", hurt, .7), c, (.17, .030, .020)), m.math("ADD", h, m.math("ADD", m.math("MULTIPLY", on, 1.6), m.math("MULTIPLY", pad, .8)))
def edges(o):       # paint goes by how far a thread is from the edge of the apron
    n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.attributes["rest"].data.foreach_get("vector", v); v = v.reshape(-1, 3); x, z = np.abs(v[:, 0]), v[:, 2]
    if o.name.startswith("bib"): e = np.where((z > cut.BIBTOP + .004) | (v[:, 1] > .02) & (z > cut.WAIST + .013), .02, np.minimum(np.where(z > cut.WAIST + .02, cut.BIB - x, 9.), cut.BIBTOP - z))
    else: e = np.minimum(cut.SIDE - x, z - cut.SKIRT)
    put(o, "edge", np.maximum(e, 0))
def hems(o):
    n = len(o.data.vertices); r = np.empty(n * 3, np.float32); o.data.attributes["rest"].data.foreach_get("vector", r); r = r.reshape(-1, 3); d = np.minimum(np.abs((r - cut.NECK) @ cut.NECKN), np.abs(r[:, 2] - cut.HEM)); a = np.abs(cut.along(r) - cut.SLEEVE); put(o, "hem", 1 - np.clip(np.minimum(d, np.where(np.abs(r[:, 0]) > .17, a, 9)) / .016, 0, 1))
def sneakers(o):      # red canvas with white rubber, by where it is on the shoe
    r = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", r)
    m = o.data.materials[0].node_tree if o.data.materials else None; b = next(q for q in m.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .6; return o
# ------------------------------------------------------------------ the tray, the fry, the skates
def tray_top():      # round, brushed aluminium, used for years: too dull to be taken for glass. Its floor is z = 0
    m = Mat("tray", .22); at = m.obj(); q = m.xyz(at); n = m.noise(at, 9., 6., .65); ring = m.node("CombineXYZ", 0, i_X=m.math("SQRT", m.math("ADD", m.math("MULTIPLY", q[0], q[0]), m.math("MULTIPLY", q[1], q[1]))), i_Y=0., i_Z=0.); turned = m.noise(m.scale(ring, (900, 1, 1)), 1., 2., .6); sc = m.math("MAXIMUM", m.span(m.noise(m.scale(at, (14, 420, 14)), 1., 3., .7), .64, .70), m.span(m.noise(m.scale(at, (380, 22, 14)), 1., 3., .7), .66, .72))
    m.put("Metallic", 1.).put("Base Color", m.mix(m.span(n, .45, .75, 0, .5), (.50, .505, .51), (.36, .345, .32))); m.put("Roughness", m.math("ADD", m.span(n, .3, .7, .40, .56), m.math("MULTIPLY", sc, .22))); m.put("Anisotropic", .35); m.bump(m.math("ADD", m.math("MULTIPLY", turned, .15), m.math("ADD", m.math("MULTIPLY", sc, -.2), m.math("MULTIPLY", m.noise(at, 6., 2.), 1.4))), .30, .0016)
    prof = [(0, 0), (.120, 0), (.148, .0003), (.156, .0016), (.164, .0065), (.171, .0128), (.1765, .0150), (.1800, .0146), (.1812, .0128), (.1800, .0112), (.1770, .0116), (.1720, .0098), (.1655, .0035), (.157, -.0010), (.148, -.0021), (.120, -.0024), (0, -.0024)]; return Shape().lathe(prof, 96).make("tray", m, True, 60)
def fry():
    m = Mat("fry", .5, .4); at = m.obj(); n = m.noise(at, 90., 5., .65); z = m.math("ABSOLUTE", m.xyz(at)[2]); c = m.mix(m.span(n, .35, .7), (.78, .42, .085), (.62, .26, .035)); c = m.mix(m.span(z, .024, .036, 0, .8), c, (.36, .12, .015)); m.put("Base Color", c).put("Subsurface Weight", .25).put("Subsurface Radius", (1., .5, .15)).put("Subsurface Scale", .004).bump(n, .5, .0010); return Shape().box((0, 0, 0), (.0075, .0075, .074), None, .0012).make("fry", m)
def skate():         # what goes under one shoe: a plate, two axles, four wheels and a toe stop, in the space of a foot standing at (0, 0) and pointing along -y
    red, steel, rubber = Mat("wheels", .38, .5), ts.metal("plate", (.62, .63, .65), .28, .3), Mat("stop", .8, .3); at = red.obj(); n = red.noise(at, 60., 4.); red.put("Base Color", red.mix(red.span(n, .4, .7), (.86, .30, .020), (.62, .18, .012))).put("Coat Weight", .25); rubber.put("Base Color", (.55, .035, .025, 1.)); made = []
    p = Shape(); p.box((0, -.030, -.0045), (.052, .205, .006), None, .002); p.box((0, .050, -.014), (.030, .036, .016), None, .003); p.box((0, -.095, -.014), (.030, .036, .016), None, .003); [p.tube([(-.046, y, -.030), (.046, y, -.030)], .0038, 10) for y in (.050, -.095)]; [p.tube([(0, y, -.012), (0, y, -.030)], .009, 12) for y in (.050, -.095)]; made.append(p.make("plate", steel)); w = Shape(); R = Ry(math.pi / 2)
    for x in (-.034, .034):
        for y in (.050, -.095): w.lathe([(0, -.0125), (.010, -.0125), (.012, -.0145), (.0295, -.0140), (.0338, -.0105), (.0350, 0), (.0338, .0105), (.0295, .0140), (.012, .0145), (.010, .0125), (0, .0125)], 32, (x, y, -.031), R)
    made.append(w.make("wheels", red)); made.append(Shape().lathe([(0, .012), (.013, .012), (.016, 0), (.0165, -.012), (.013, -.017), (0, -.018)], 20, (0, -.138, -.014), Rx(-.5)).make("stop", rubber)); return made
