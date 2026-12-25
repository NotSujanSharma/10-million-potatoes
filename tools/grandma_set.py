"""Everything around and on Grandma that is not her moving: skin, hair, glasses, cloth, her rocking chair and the things she keeps by it.
Metres in the space of her chair (it stands at the origin, she looks along -y, her left is +x). Used by tools/grandma_render.py; the shorthand
for materials and shapes is Cousin Timmy's (tools/timmy_set.py)."""
import bpy, math, numpy as np
from mathutils import Matrix
import timmy_set as ts, grandma_act as act
from timmy_set import Mat, Shape, grid, Rx, Ry, Rz, wood, metal, enamel, heap, spud, potato_skin, bare, ribbon, curl, join, creases, AS
def put(o, name, v, kind="FLOAT"): a = o.data.attributes.new(name, kind, "POINT"); a.data.foreach_set("value" if kind == "FLOAT" else "vector", np.asarray(v, np.float32).ravel())
def line(m, v, at, wd): return m.span(m.math("ABSOLUTE", m.math("SUBTRACT", v, at)), wd, wd * .4)
def far(m, r, p, k=(1, 1, 1)):       # distance from a place
    n = m.N.new("ShaderNodeVectorMath"); n.operation = "DISTANCE"; m.put(n.inputs[0], m.scale(r, k)); n.inputs[1].default_value = tuple(a * b for a, b in zip(p, k)); return n.outputs[1]
def mirrored(m, r): q = m.xyz(r); return m.node("CombineXYZ", 0, i_X=m.math("ABSOLUTE", q[0]), i_Y=q[1], i_Z=q[2])
# ------------------------------------------------------------------ her skin, her head
SKULL, ROUND = np.array([0, -.073, 1.438]), np.array([.0835, .092, .099])
def head_dir(az, el): return np.array([math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)])       # az 0 is her face, positive to her left
def hairline(az): return float(np.interp(abs(math.atan2(math.sin(az), math.cos(az))), (0, .45, .85, 1.10, 1.35, 1.62, 1.90, 2.3, math.pi), (.70, .66, .46, .16, -.02, .10, -.16, -.46, -.56)))
def skin():
    d = AS + "skins/old_caucasian_female/old_lightskinned_female_diffuse.png"; m = Mat("skin", .50, .38); r = m.attr("rest"); q = m.xyz(r); s = mirrored(m, r); im = m.image(d); t = im.outputs[0]; c = m.mix(1., t, (.95, .745, .63), "MULTIPLY")
    lum = m.node("RGBToBW", 0, i_0=t); c = m.mix(m.span(lum, .50, .34, 0, .38), c, (.30, .125, .080))        # the lines of eighty years a little deeper
    for p, rad, k, col in (((.044, -.150, 1.402), .034, .40, (.62, .21, .16)), ((0, -.190, 1.402), .020, .34, (.60, .22, .16)), ((0, -.172, 1.362), .016, .50, (.56, .16, .14)), ((.030, -.152, 1.418), .015, .30, (.40, .18, .16))): c = m.mix(m.math("MULTIPLY", m.span(far(m, s, p), rad, 0.), k), c, col)       # cheeks, nose, lips, under the eyes
    spots = m.span(m.noise(r, 62., 2., .5), .63, .70); c = m.mix(m.math("MULTIPLY", spots, m.math("MAXIMUM", m.math("MULTIPLY", m.span(m.math("ABSOLUTE", q[0]), .30, .36), .55), m.math("MULTIPLY", m.span(q[2], 1.30, 1.36), .26))), c, (.25, .12, .065)); c = m.mix(m.span(m.noise(r, 18., 4., .6), .5, .75, 0, .22), c, (.56, .27, .20))       # hands that have seen the sun
    c = m.mix(m.attr("scalp", "Fac"), c, (.50, .43, .39)); m.put("Base Color", c).put("Subsurface Weight", .24).put("Subsurface Radius", (1., .36, .18)).put("Subsurface Scale", .006); n = m.math("ADD", m.math("MULTIPLY", lum, 5.5), m.math("ADD", m.math("MULTIPLY", m.noise(r, 380., 3., .6), .22), m.math("MULTIPLY", m.noise(m.scale(r, (150, 150, 90)), 1., 4., .6), .34))); return m.put("Roughness", m.span(m.noise(r, 60., 3.), .3, .7, .42, .58)).bump(n, .55, .0022)
class Scalp:       # how far out her skin is in any direction from the middle of her head
    def __init__(s, r, faces):
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        t = BVHTree.FromPolygons(r.tolist(), faces); s.t = np.zeros((73, 41))
        for i, a in enumerate(np.linspace(-math.pi, math.pi, 73)):
            for j, e in enumerate(np.linspace(-1.2, math.pi / 2, 41)): u = head_dir(a, e); h = t.ray_cast(Vector((SKULL + u * .30).tolist()), Vector((-u).tolist())); s.t[i, j] = .30 - h[3] if h[0] is not None else .09
    def __call__(s, u):
        u = np.atleast_2d(u); u = u / np.linalg.norm(u, axis=1, keepdims=True); a = np.arctan2(u[:, 0], -u[:, 1]); e = np.arcsin(np.clip(u[:, 2], -1, 1)); x, y = np.clip((a + math.pi) / (2 * math.pi) * 72, 0, 71.999), np.clip((e + 1.2) / (math.pi / 2 + 1.2) * 40, 0, 39.999); i, j = x.astype(int), y.astype(int); x, y, t = x - i, y - j, s.t; return (t[i, j] * (1 - x) + t[i + 1, j] * x) * (1 - y) + (t[i, j + 1] * (1 - x) + t[i + 1, j + 1] * x) * y
def scalp(r):       # 1 where hair grows
    d = (r - SKULL) / ROUND; az = np.arctan2(d[:, 0], -d[:, 1]); el = np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])); return .8 * np.clip((el - np.array([hairline(a) for a in az]) - .05) / .16, 0, 1) * (r[:, 2] > 1.36) * (np.linalg.norm(d, axis=1) > .80)
def eyes(m0):
    n = m0.node_tree.nodes; b = next(q for q in n if q.type == "BSDF_PRINCIPLED"); [setattr(q.image, "filepath", AS + "eyes/materials/bluegreen_eye.png") for q in n if q.type == "TEX_IMAGE"]; b.inputs["Roughness"].default_value = .08; b.inputs["Coat Weight"].default_value = 1.; b.inputs["Coat Roughness"].default_value = .02; t = m0.node_tree; l = b.inputs["Base Color"].links
    if l: h = n.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = .45; h.inputs["Value"].default_value = .23; t.links.new(l[0].from_socket, h.inputs["Color"]); t.links.new(h.outputs[0], b.inputs["Base Color"])
BUN, BUN_R = SKULL + head_dir(math.pi, .92) * (ROUND + .021), .037
def strands(name, P, R, taper=(1.3, .7), melanin=.045):
    P = np.array(P, np.float32); n, seg = P.shape[:2]; cu = bpy.data.hair_curves.new(name); cu.add_curves([seg] * n); cu.attributes["position"].data.foreach_set("vector", P.ravel()); rad = np.repeat(np.array(R, np.float32)[:, None], seg, 1) * np.linspace(*taper, seg, dtype=np.float32); a = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", rad.ravel())
    m = bpy.data.materials.new(name); t = m.node_tree; t.nodes.clear(); h = t.nodes.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = "MELANIN"; h.inputs["Melanin"].default_value = melanin; h.inputs["Melanin Redness"].default_value = .25; h.inputs["Roughness"].default_value = .36; h.inputs["Radial Roughness"].default_value = .55; h.inputs["Random Color"].default_value = .9; t.links.new(h.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); cu.materials.append(m); o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); return o
def hair(skin, n=11000, seed=6):
    """White hair combed back into a bun, with what has escaped from it at the temples and down the neck."""
    r = np.random.default_rng(seed); P, R = [], []; seg = 12; axis = act.unit(BUN - SKULL)
    while len(P) < n:
        az = r.uniform(-math.pi, math.pi); el = hairline(az) + r.normal(0, .022) + r.random() ** 1.6 * 1.5
        if el > 1.55: continue
        d = head_dir(az, el); root = SKULL + d * ROUND; lock = math.sin(az * 23 + 3 * math.sin(el * 3)) * .5 + .5; end = BUN + act.unit(np.cross(axis, r.normal(size=3))) * BUN_R * r.uniform(.2, .75) - axis * .010
        if d @ axis > .93: continue
        t = np.linspace(0, 1, seg)[:, None]; e = (root - SKULL) / ROUND; g = (end - SKULL) / ROUND; g = g / np.linalg.norm(g); a = math.acos(np.clip(e @ g / np.linalg.norm(e), -1, 1)); arc = (np.sin((1 - t) * a) * e + np.sin(t * a) * g) / math.sin(a); lift = (.0055 + .0125 * np.sin(t * math.pi) ** .8 + .0045 * lock * np.sin(t * math.pi)) * (1 - .35 * t) * np.minimum(1, t * 6 + .05) * r.uniform(.35, 1.05); wave = np.cross(d, axis) * np.sin(t * 9 + az * 6) * .0022
        q = arc * ROUND; q /= np.linalg.norm(q, axis=1, keepdims=True); q = SKULL + q * (skin(q)[:, None] + lift) + wave * t + r.normal(0, .00045, (seg, 3)); q[-1] = end; P.append(q); R.append(r.uniform(.00020, .00032))
    u = act.unit(np.cross(axis, [1, 0, 0])); v = np.cross(axis, u); coil = []
    for i in range(4200):        # the bun: strands wound round and round, some of them over it
        k = r.uniform(0, 1); ph = r.uniform(0, 6.3); th = np.linspace(0, r.uniform(1.6, 3.4), seg); lat = (r.beta(1.6, 1.6) - .42) * 2.3; tw = .32 * np.sin(th * 2 + ph + k * 3); ring = np.cos(lat + tw * .5) * BUN_R * (1 + .05 * math.sin(lat * 11)); h = np.sin(lat + tw * .5) * BUN_R * .78; coil.append(BUN + axis * (h[:, None] + .004) + (np.cos(th + ph)[:, None] * u + np.sin(th + ph)[:, None] * v) * ring[:, None] + r.normal(0, .0004, (seg, 3))); R.append(r.uniform(.00020, .00032))
    P += coil; o = [strands("hair", P, R)]; P, R = [], []
    for i in range(230):       # and what will not stay in it
        side = r.choice((-1, 1)); kind = r.random(); az = side * r.normal(1.12, .10) if kind < .45 else side * r.uniform(2.1, 3.1) if kind < .75 else r.uniform(-math.pi, math.pi); el = hairline(az) + (r.uniform(-.02, .10) if kind < .75 else r.uniform(.2, 1.2)); d = head_dir(az, el); u_ = act.unit(d * ROUND); p = SKULL + u_ * (skin(u_)[0] + (.001 if kind < .75 else .012)); L = r.uniform(.020, .055) if kind < .75 else r.uniform(.02, .045); q = act.unit(d * (.22 if kind < .75 else .30) + np.array([0, .75 if kind > .75 else .12, -.85 if kind < .75 else .25]) + r.normal(0, .20, 3)); c = r.normal(0, .10, 3) - d * .10; ln = [p.copy()]
        for _ in range(seg - 1): q = act.unit(q + c + r.normal(0, .06, 3) + np.array([0, 0, -.07])); p = p + q * L / (seg - 1); e = p - SKULL; k = np.linalg.norm(e); lim = skin(e)[0] + .0015; p = SKULL + e / k * lim if k < lim else p; ln.append(p.copy())
        P.append(ln); R.append(r.uniform(.00012, .00020))
    return o + [strands("wisps", P, R, (1.2, .4))]
LENS, LENS_AT, TIP = .0205, np.array([.0305, -.1745, 1.4215]), .10          # low on her nose
def glasses():
    gold = metal("gold", (.83, .60, .27), .22, .12); s = Shape(); R = Rx(TIP)
    for e in (-1, 1):
        c = LENS_AT * [e, 1, 1]; an = np.linspace(0, 2 * math.pi, 41); s.tube([c + R @ (Rz(-e * .10) @ np.array([math.cos(a) * LENS, 0, math.sin(a) * LENS * .97])) for a in an], .00095, 8); h = c + np.array([e * LENS, .001, .004]); s.tube([h, h + [e * .010, .004, .001], [e * .0790, -.140, 1.4300], [e * .0845, -.085, 1.4385], [e * .0850, -.062, 1.4370], [e * .0830, -.050, 1.4240]], .00085, 8)
        s.tube([c + [-e * LENS * .92, .001, -.002], c + [-e * (LENS + .001), .009, -.004], c + [-e * (LENS - .001), .013, -.007]], .0006, 6)
    s.tube([LENS_AT * [-1, 1, 1] + [LENS * .98, 0, .004], [-.0045, LENS_AT[1] - .004, LENS_AT[2] + .0085], [.0045, LENS_AT[1] - .004, LENS_AT[2] + .0085], LENS_AT + [-LENS * .98, 0, .004]], .0010, 8); o = [s.make("glasses", gold)]
    m = bpy.data.materials.new("lens"); t = m.node_tree; t.nodes.clear(); N = t.nodes.new; tr = N("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (.95, .97, .96, 1); gl = N("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .02; f = N("ShaderNodeFresnel"); f.inputs[0].default_value = 1.45; mx = N("ShaderNodeMixShader"); t.links.new(f.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(gl.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], N("ShaderNodeOutputMaterial").inputs[0])
    for e in (-1, 1):
        g = Shape(); c = LENS_AT * [e, 1, 1]; v = [c + R @ (Rz(-e * .10) @ np.array([math.cos(a) * LENS * k, -.0022 * (1 - k * k), math.sin(a) * LENS * k * .97])) for k in np.linspace(.02, 1, 7) for a in np.arange(32) * 2 * math.pi / 32]; g.add(v, [(i * 32 + j, i * 32 + (j + 1) % 32, (i + 1) * 32 + (j + 1) % 32, (i + 1) * 32 + j) for i in range(6) for j in range(32)]); o.append(g.make("lens", m, True, 180))
    pearl = Mat("pearl", .18, .6); pearl.put("Base Color", (.80, .74, .66)).put("Coat Weight", .6).put("Subsurface Weight", .2); s = Shape()
    for e in (-1, 1): s.lathe([(0, -.0042), (.0024, -.0035), (.0042, 0), (.0024, .0035), (0, .0042)], 14, (e * .0865, -.074, 1.394))
    return o + [s.make("pearls", pearl)]
# ------------------------------------------------------------------ her clothes
def wool():
    """The purple cardigan: cables a finger wide, ribbed where it ends. `band` is 1 along the front edges, the hem and the cuffs."""
    m = Mat("wool", .95, .15); r = m.attr("rest"); u = m.xyz(m.attr("weave")); n = m.noise(r, 9., 4., .6); c = m.mix(m.span(n, .35, .7), (.078, .034, .110), (.136, .064, .182)); c = m.mix(m.span(m.noise(r, 420., 2., .7), .35, .75, 0, .22), c, (.25, .14, .32)); band = m.attr("band", "Fac"); wv = lambda x, k, p=0.: m.math("SINE", m.math("ADD", m.math("MULTIPLY", x, k), p))
    lane = m.math("FRACT", m.math("MULTIPLY", u[0], 24.)); twist = m.math("ABSOLUTE", wv(m.math("ADD", m.math("MULTIPLY", u[1], 1.), m.math("MULTIPLY", m.math("ABSOLUTE", m.math("SUBTRACT", lane, .5)), .05)), 150.)); cable = m.math("MULTIPLY", m.span(m.math("ABSOLUTE", m.math("SUBTRACT", lane, .5)), .36, .24), m.math("ADD", .45, m.math("MULTIPLY", twist, .75))); rib = m.math("MULTIPLY", m.math("ADD", wv(u[2], 780.), 1.), .5); h = m.math("ADD", m.math("MULTIPLY", cable, m.math("SUBTRACT", 1., band)), m.math("MULTIPLY", rib, m.math("MULTIPLY", band, .8)))
    c = m.mix(m.span(h, .30, .0, 0, .26), c, (.040, .012, .062)); h = m.math("ADD", h, m.math("ADD", m.math("MULTIPLY", m.noise(r, 300., 2., .7), .30), m.math("MULTIPLY", m.noise(m.scale(r, (15, 15, 11)), 1., 4., .6), .7))); return m.put("Base Color", c).put("Sheen Weight", .10).put("Sheen Roughness", .45).put("Sheen Tint", (.75, .55, .85)).bump(h, .8, .0052)
def print_():
    """Her good summer dress: small flowers on cream."""
    m = Mat("print", .82, .22); r = m.attr("weave"); g = m.mix(m.span(m.noise(r, 6., 4., .6), .35, .7), (.50, .455, .375), (.60, .555, .475)); c = g
    for scale, rad, cols, k in ((30., .23, ((.42, .19, .52), (.24, .27, .56), (.62, .22, .34)), 0.), (47., .19, ((.17, .27, .11), (.25, .34, .15), (.13, .22, .12)), 3.1)):
        at = m.node("VectorMath", 0, operation="ADD", i_0=r, i_1=(k, k * .7, 0)); v = m.N.new("ShaderNodeTexVoronoi"); m.L.new(at, v.inputs["Vector"]); v.inputs["Scale"].default_value = scale; v.voronoi_dimensions = "2D"; v.inputs["Randomness"].default_value = .72; ds, rc = v.outputs[0], m.xyz(v.outputs[1]); off = m.xyz(m.node("VectorMath", 0, operation="SUBTRACT", i_0=m.scale(at, (scale,) * 3), i_1=m.scale(v.outputs[2], (scale,) * 3))); an = m.math("ARCTAN2", off[1], off[0]); petal = m.math("ADD", rad, m.math("MULTIPLY", m.math("SINE", m.math("ADD", m.math("MULTIPLY", an, 5.), m.math("MULTIPLY", rc[2], 6.3))), rad * .30)); on = m.span(m.math("SUBTRACT", petal, ds), 0., .05); col = m.mix(m.span(rc[0], .32, .36), cols[0], m.mix(m.span(rc[0], .66, .70), cols[1], cols[2])); c = m.mix(m.math("MULTIPLY", on, .92), c, col)
        if k == 0.: c = m.mix(m.span(ds, rad * .42, rad * .28), c, (.78, .52, .10))
    k = creases(m, m.attr("rest"), (9, 9, 5), 0., .12); c = m.mix(m.math("MULTIPLY", k, .10), c, (.70, .66, .60)); h = m.math("ADD", m.noise(m.scale(m.attr("rest"), (22, 22, 9)), 1., 5., .6), m.math("MULTIPLY", k, .5)); return m.put("Base Color", c).put("Sheen Weight", .05).bump(h, .55, .0060)
def linen():
    """The apron: white cotton that has been boiled a thousand times, with a pocket, a hem and a few honest stains."""
    m = Mat("apron", .88, .2); r = m.attr("rest"); q = m.xyz(r); c = m.mix(m.span(m.noise(r, 7., 5., .6), .35, .7), (.46, .44, .395), (.60, .58, .54)); c = m.mix(m.span(m.noise(r, 11., 4., .7), .62, .74, 0, .34), c, (.50, .39, .24)); st = m.attr("stitch", "Fac"); c = m.mix(m.math("MULTIPLY", st, .55), c, (.40, .37, .33)); wv = m.math("MULTIPLY", m.math("SINE", m.math("MULTIPLY", q[0], 1500.)), m.math("SINE", m.math("MULTIPLY", q[2], 1500.))); k = m.math("MAXIMUM", creases(m, r, (9, 9, 6), 0., .13), m.math("MULTIPLY", creases(m, r, (17, 17, 13), .05, .13), .7)); c = m.mix(m.math("MULTIPLY", k, .16), c, (.72, .70, .67))
    h = m.math("ADD", m.math("ADD", m.math("MULTIPLY", wv, .06), m.math("MULTIPLY", k, .8)), m.math("ADD", m.noise(m.scale(r, (24, 24, 13)), 1., 5., .62), m.math("MULTIPLY", st, .5))); return m.put("Base Color", c).bump(h, .8, .0095)
def lace():
    m = Mat("lace", .85, .2); r = m.attr("rest"); v = m.N.new("ShaderNodeTexVoronoi"); m.L.new(r, v.inputs["Vector"]); v.inputs["Scale"].default_value = 170.; n = m.span(v.outputs[0], .22, .34); m.put("Base Color", m.mix(n, (.34, .32, .30), (.62, .60, .56))); return m.bump(m.math("ADD", n, m.noise(r, 90., 3.)), .5, .002)
# ------------------------------------------------------------------ the rocking chair: it moves with her
def turned_post(s, a, b, r, seg=14, rings=((.18, 1.25), (.24, .70), (.30, 1.18), (.72, 1.18), (.78, .70), (.84, 1.25))):       # a leg off the lathe
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, 46); k = 1 + .16 * np.sin(t * math.pi)
    for c, h in rings: k += (h - 1) * np.exp(-((t - c) / .022) ** 2)
    return s.tube(a + (b - a) * t[:, None], r * k, seg)
def bent(s, pts, w, h, n=40):      # a flat bar along a line of points: w across, h thick
    p = np.asarray(pts, float); u = np.linspace(0, len(p) - 1, n); q = np.stack([np.interp(u, np.arange(len(p)), p[:, i]) for i in range(3)], 1)
    for _ in range(4): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); x = np.cross(t, [0, 0, 1.]); x /= np.linalg.norm(x, axis=1, keepdims=True); z = np.cross(x, t); v = []; w = np.broadcast_to(w, n); c = .22
    prof = [(-1, -1 + c * 2), (-1 + c, -1), (1 - c, -1), (1, -1 + c * 2), (1, 1 - c * 2), (1 - c, 1), (-1 + c, 1), (-1, 1 - c * 2)]
    for i in range(n): v += [q[i] + x[i] * a * w[i] / 2 + z[i] * b * h / 2 for a, b in prof]
    k = 8; return s.add(v, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)] + [list(range(k))[::-1], [(n - 1) * k + j for j in range(k)]])
def oak(name, along): m = wood(name, (.150, .070, .032), (.045, .019, .009), along, rough=.36, worn=.42); m.put("Coat Weight", .25).put("Coat Roughness", .22); return m
def chair():
    up, flat, side = oak("oak_up", (16, 16, 1.2)), oak("oak_long", (16, 1.2, 16)), oak("oak_across", (1.2, 16, 16)); O = []; T = act.SEAT - .036; R = act.RADIUS
    s = Shape(); X = (.243, .222)
    for e in (-1, 1):
        an = np.linspace(-.455, .56, 24); bent(s, [(e * (X[0] + (X[1] - X[0]) * (i / 23)), .02 + (R - .016) * math.sin(a), R - (R - .016) * math.cos(a)) for i, a in enumerate(an)], .030, .032, 60)            # rockers
        bent(s, [(e * .262, -.292, .640), (e * .268, -.255, .642), (e * .272, -.12, .640), (e * .262, .08, .645), (e * .236, .262, .668)], np.interp(np.linspace(0, 1, 40), (0, .08, .3, 1), (.050, .078, .070, .040)), .021)      # arms
    O.append(s.make("rockers", flat)); s = Shape(); back = lambda t: (.205 + .022 * t, .205 + .165 * t + .030 * t * t, T + .01 + .775 * t); foot = lambda y: R - math.sqrt((R - .032) ** 2 - (y - .02) ** 2)
    for e in (-1, 1):
        turned_post(s, (e * .237, -.205, foot(-.205) - .004), (e * .226, -.195, T + .004), .0175); turned_post(s, (e * .226, -.195, T), (e * .264, -.205, .633), .0145, rings=((.2, 1.3), (.28, .7), (.5, 1.25), (.75, .7), (.82, 1.3))); turned_post(s, (e * .226, .235, foot(.235) - .004), (e * .205, .200, T + .006), .0175)
        p = np.array([back(t) for t in np.linspace(0, 1, 30)]) * [e, 1, 1]; k = 1 + .22 * np.exp(-((np.linspace(0, 1, 30) - .30) / .03) ** 2) + .22 * np.exp(-((np.linspace(0, 1, 30) - .36) / .03) ** 2); s.tube(p, .0165 * k, 14); s.lathe([(0, .030), (.012, .026), (.018, .012), (.011, 0), (.016, -.008)], 14, p[-1] + [0, 0, .010])
    for i in range(7):       # the spindles of the back, each a little bowed
        x = (i - 3) * .0565; s.tube([(x * (1 + .10 * t), .212 + .148 * t + .046 * t * t - .016 * math.sin(math.pi * t), T + .075 + .60 * t) for t in np.linspace(0, 1, 20)], .0062 + .0032 * np.sin(np.linspace(0, math.pi, 20)) ** 2, 10)
    O.append(s.make("posts", up)); s = Shape()
    for z, y, w in ((.105, -.205, .237), (.185, -.203, .234)): s.tube([(-w, y, z + .02), (0, y, z + .02), (w, y, z + .02)], (.008, .012, .008), 10)
    s.tube([(-.224, .228, .17), (0, .228, .17), (.224, .228, .17)], (.008, .012, .008), 10)
    for t, h, d in ((.075, .046, .020), (.90, .125, .021)):       # the rail below and the broad one behind her shoulders, both curved to fit a back
        nu, nv = 25, 9; f, g = [], []
        for u in np.linspace(-1, 1, nu):
            x, y, z = back(t); a = np.array([u * (x + .006), y + .026 * (1 - u * u) - .006, z + (.030 * (1 - u * u) ** 2 if h > .1 else 0)]); n = np.array([0, .168 + .06 * t, .775]); n /= np.linalg.norm(n); f.append([a + n * (q * h) for q in np.linspace(-.5, .5, nv)]); g.append([a + n * (q * h) + [0, d, 0] for q in np.linspace(-.5, .5, nv)])
        k = nu * nv; F = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]; rim = [i * nv for i in range(nu)] + [(nu - 1) * nv + j for j in range(1, nv)] + [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + [j for j in range(nv - 2, 0, -1)]; s.add(np.array(f).reshape(-1, 3).tolist() + np.array(g).reshape(-1, 3).tolist(), F + [tuple(q + k for q in p[::-1]) for p in F] + [(rim[i], rim[i - 1], rim[i - 1] + k, rim[i] + k) for i in range(len(rim))])
    O.append(s.make("rails", side)); nu, nv = 33, 33; top, low = np.zeros((nu, nv, 3)), np.zeros((nu, nv, 3))
    for i, u in enumerate(np.linspace(-1, 1, nu)):         # the seat, hollowed by all who sat in it
        for j, w in enumerate(np.linspace(-1, 1, nv)): k = (1 - .035 * abs(w) ** 6) * (1 - .02 * (w > 0) * w); x, y = u * .252 * k * (1 - .06 * (w + 1) / 2), .012 + w * .232 * (1 - .05 * abs(u) ** 5); d = .010 * (1 - u * u) * (1 - w * w); e = max(abs(u), abs(w)) ** 14; top[i, j] = (x, y, T - d - .006 * e); low[i, j] = (x * (1 - .02 * e), y * (1 - .02 * e), T - .034 + .006 * e)
    s = Shape(); k = nu * nv; F = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)]; rim = [i * nv for i in range(nu)] + [(nu - 1) * nv + j for j in range(1, nv)] + [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + [j for j in range(nv - 2, 0, -1)]; s.add(np.concatenate([top.reshape(-1, 3), low.reshape(-1, 3)]), F + [tuple(q + k for q in p[::-1]) for p in F] + [(rim[i - 1], rim[i], rim[i] + k, rim[i - 1] + k) for i in range(len(rim))]); O.append(s.make("seat", side)); return O + cushion(T) + afghan(back, O)
def cushion(T):       # tied on, checked, and long since flat where she sits
    m = Mat("ticking", .92, .15); at = m.obj(); q = m.xyz(at); st = lambda v: m.span(m.math("ABSOLUTE", m.math("SUBTRACT", m.math("FRACT", m.math("MULTIPLY", v, 26.)), .5)), .22, .28); c = m.mix(m.math("MULTIPLY", st(q[0]), .62), (.72, .66, .55), (.42, .10, .12)); c = m.mix(m.math("MULTIPLY", st(q[1]), .50), c, (.36, .085, .11)); m.put("Base Color", c).bump(m.noise(at, 40., 4.), .5, .004); nu, nv = 41, 72; v = np.zeros((nu, nv, 3))
    for i, a in enumerate(np.linspace(-math.pi / 2, math.pi / 2, nu)):
        for j, b in enumerate(np.arange(nv) * 2 * math.pi / nv): c_, s_ = math.cos(b), math.sin(b); k = (abs(c_) ** 7 + abs(s_) ** 7) ** (-1 / 7); r = math.cos(a) ** .32 if i not in (0, nu - 1) else 0; sat = 1 - .55 * math.exp(-((r * k * c_) ** 2 + (r * k * s_) ** 2) * 1.6); v[i, j] = (r * k * c_ * .236, .006 + r * k * s_ * .215, T + .021 + math.sin(a) * .023 * (sat if a > 0 else .9) * (1 + .05 * math.sin(b * 16)))
    return [grid("cushion", v, nu, nv, m, True)]
def resting(P, frame, front):      # the front of a blanket lies on the posts and spindles, it does not go through them
    from mathutils.bvhtree import BVHTree
    v, f = [], []
    for o in frame: n = len(v); v += [q.co.copy() for q in o.data.vertices]; f += [tuple(i + n for i in p.vertices) for p in o.data.polygons]
    t = BVHTree.FromPolygons(v, f); y = P[:, :, 1].copy(); lim = np.full(y.shape, 9.)
    for i, j in zip(*np.nonzero(np.broadcast_to(front, y.shape))):
        h = t.ray_cast((P[i, j, 0], y[i, j] - .10, P[i, j, 2]), (0, 1, 0), .20)
        if h[0] is not None: lim[i, j] = h[0].y - .009
    k = np.pad(lim, ((3, 3), (0, 0)), constant_values=9.); lim = np.min([k[q:q + len(y)] for q in range(7)], 0); y = np.minimum(y, lim)          # wool bridges the gaps
    for _ in range(6): k = np.pad(y, 1, mode="edge"); y = np.where(front, np.minimum(np.minimum(y, lim), (k[:-2, 1:-1] + k[2:, 1:-1] + k[1:-1, :-2] + k[1:-1, 2:]) / 4), y)
    return y
def afghan(back, frame):     # a blanket of crocheted squares over the back
    m = Mat("afghan", .95, .12); w = m.attr("weave"); q = m.xyz(w); cell = lambda v: m.math("FLOOR", v); fr = lambda v: m.math("ABSOLUTE", m.math("SUBTRACT", m.math("FRACT", v), .5)); u, v = m.math("MULTIPLY", q[0], 11.), m.math("MULTIPLY", q[1], 11.); d = m.math("MAXIMUM", fr(u), fr(v)); col = lambda k: palette(m, m.node("TexWhiteNoise", 0, i_Vector=m.node("CombineXYZ", 0, i_X=cell(u), i_Y=cell(v), i_Z=k)))
    c = m.mix(m.span(d, .115, .125), col(1.), col(2.)); c = m.mix(m.span(d, .245, .255), c, col(3.)); c = m.mix(m.span(d, .375, .385), c, (.46, .41, .32)); c = m.mix(m.span(d, .465, .48), c, (.055, .026, .075)); knot = m.math("MULTIPLY", m.math("SINE", m.math("MULTIPLY", q[0], 620.)), m.math("SINE", m.math("MULTIPLY", q[1], 620.))); ring = m.math("SINE", m.math("MULTIPLY", d, 100.)); m.put("Base Color", c).put("Sheen Weight", .2).bump(m.math("ADD", m.math("MULTIPLY", knot, .5), m.math("MULTIPLY", ring, .4)), .8, .004)
    nu, nv = 64, 60; P, W = np.zeros((nu, nv, 3)), np.zeros((nu, nv, 3)); x1, y1, z1 = back(1.0); top = np.array([0, back(.985)[1] + .014, back(.985)[2] + .055]); L0, L1 = .40, .50
    for i, a in enumerate(np.linspace(-1, 1, nu)):
        for j, b in enumerate(np.linspace(-L0, L1, nv)):
            x = .118 + a * .150; bow = .024 * (1 - min(1, abs(x / .23)) ** 2); sag = -.020 * max(0, x - .225) / .04; s_ = max(0., abs(b) - .020); f = min(abs(b) / .020, 1.) * math.pi / 2; fold = (.004 + .022 * min(1, s_ / .22)) * math.sin(a * 6.5 + (1.3 if b > 0 else 0) + .9 * math.sin(s_ * 8)) + .006 * math.sin(a * 15 + s_ * 11); lean = np.array([0, -.215, -.975]) if b < 0 else np.array([0, .05, -1.])
            y = (-.019 if b < 0 else .019) * math.sin(f); p = top + [x, bow + y, .030 * (1 - min(1, abs(x / .23)) ** 2) ** 2 + .018 * math.cos(f) + sag] + lean * s_ + np.array([.016 * math.sin(s_ * 7 + a) - .05 * s_ * a, 0, .010 * math.sin(a * 5) * min(1, s_ / .1)]); post = float(np.clip((abs(x) - .165) / .05, 0, 1)); p[1] += -.030 * post if b < 0 else 0; p[2] += .022 * post * math.exp(-s_ / .03); p[1] += fold * (.35 if b < 0 else 1.) + (-.004 if b < 0 else .006); P[i, j] = p; W[i, j] = (x + .03, b + .02, 0)
    P[:, :, 1] = resting(P, frame, np.linspace(-L0, L1, nv) < -.012); o = grid("afghan", P, nu, nv, m); put(o, "weave", W, "FLOAT_VECTOR"); s = o.modifiers.new("thick", "SOLIDIFY"); s.thickness = .005; return [o]
WOOLS = ((.215, .040, .034), (.33, .27, .19), (.052, .080, .135), (.105, .040, .130), (.150, .165, .080), (.33, .190, .058), (.215, .100, .100))       # what was left over in the basket, faded
def palette(m, v):
    n = m.N.new("ShaderNodeValToRGB"); m.L.new(v, n.inputs[0]); r = n.color_ramp; r.interpolation = "CONSTANT"; r.elements[0].color = (*WOOLS[0], 1); r.elements[1].position = 1 / 7; r.elements[1].color = (*WOOLS[1], 1)
    for i in range(2, 7): e = r.elements.new(i / 7); e.color = (*WOOLS[i], 1)
    return n.outputs[0]
# ------------------------------------------------------------------ what stands by it
TABLE, TOP = np.array([-.605, -.245, 0]), .548; KNIT = np.array([.600, -.150, 0]); HOOP, HOOP_TURN, HOOP_TILT, HOOP_R = np.array([.585, -.405, .158]), .30, .24, .150       # the hoop: the game writes on it how many Grandmas there are
def wicker(s, at, r0, r1, H, rows, stakes=26, thick=.0042, lean=0.):
    for i in range(rows):
        t = i / (rows - 1); r = r0 + (r1 - r0) * t ** .8; a = np.linspace(0, 2 * math.pi, stakes * 4 + 1); s.tube(np.stack([at[0] + np.cos(a) * (r + .0042 * np.cos(a * stakes / 2 + math.pi * i)), at[1] + np.sin(a) * (r + .0042 * np.cos(a * stakes / 2 + math.pi * i)), np.full(len(a), at[2] + .006 + H * t)], 1), thick, 6)
    for k in range(stakes): a = k * 2 * math.pi / stakes; s.tube([(at[0] + math.cos(a) * (r0 + (r1 - r0) * t ** .8), at[1] + math.sin(a) * (r0 + (r1 - r0) * t ** .8), at[2] + H * t + .004) for t in np.linspace(0, 1.03, 9)], thick * .75, 5)
    a = np.linspace(0, 2 * math.pi, 180)
    for q in range(3): s.tube(np.stack([at[0] + np.cos(a) * (r1 + .004 + .0055 * np.cos(a * 15 + q * 2.1)), at[1] + np.sin(a) * (r1 + .004 + .0055 * np.cos(a * 15 + q * 2.1)), at[2] + H + .010 + .0055 * np.sin(a * 15 + q * 2.1)], 1), thick * 1.15, 6)
def yarn(name, at, r, col, seed):
    g = np.random.default_rng(seed); m = Mat(name, .95, .12); o = m.obj(); m.put("Base Color", m.mix(m.noise(o, 120., 3., .7), tuple(q * .55 for q in col), col)).put("Sheen Weight", .25).bump(m.noise(o, 500., 2.), .5, .001); s = Shape(); s.lathe([(1e-4, -r * .93)] + [(math.cos(a) * r * .93, math.sin(a) * r * .93) for a in np.linspace(-1.4, 1.4, 12)] + [(1e-4, r * .93)], 20, at)
    for _ in range(13):
        n = act.unit(g.normal(size=3)); u = act.unit(np.cross(n, [.3, .5, .8])); w = np.cross(n, u)
        for k in range(6): h = (k - 2.5) * .0037; a = np.linspace(0, 2 * math.pi, 40); q = math.sqrt(max(r * r - h * h, 1e-6)); s.tube(at + n * h + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) * (q + .0012), .0021, 5)
    return s.make(name, m)
def station():
    """What stands still. Returns the objects that belong to the garden picture, not to the moving one."""
    S0 = []; g = np.random.default_rng(12); dark, pale = oak("oak_table", (14, 14, 1.5)), wood("willow", (.40, .245, .115), (.17, .088, .036), (30, 30, 30), .6)
    # a braided rug, of everything the family has grown out of
    m = Mat("rug", .96, .1); q = m.xyz(m.attr("weave")); ring = m.math("FLOOR", q[0]); seg = m.math("FLOOR", m.math("MULTIPLY", q[1], .9)); rc = m.node("TexWhiteNoise", 0, i_Vector=m.node("CombineXYZ", 0, i_X=ring, i_Y=0., i_Z=3.)); pick = palette(m, m.math("FRACT", m.math("ADD", rc, m.math("MULTIPLY", m.math("FLOOR", m.math("MULTIPLY", m.math("ADD", q[1], m.math("MULTIPLY", ring, 7.3)), .045)), .37))))
    braid = m.math("ABSOLUTE", m.math("SINE", m.math("ADD", m.math("MULTIPLY", q[1], 3.1416), m.math("MULTIPLY", m.math("FRACT", q[0]), 2.2)))); c = m.mix(m.span(braid, .30, .05, 0, .60), pick, (.05, .035, .03)); c = m.mix(m.span(m.noise(m.obj(), 7., 5., .6), .35, .75, 0, .45), c, (.25, .215, .17)); m.put("Base Color", c); nu, nv = 105, 360; v, w = np.zeros((nu, nv, 3)), np.zeros((nu, nv, 3)); RG = 21
    for i, t in enumerate(np.linspace(0, 1, nu)):
        k = t * RG; an = np.arange(nv) * 2 * math.pi / nv; rr = np.maximum(t, 1e-3); wob = 1 + .010 * np.sin(an * 3 + 1) + .006 * np.sin(an * 7); v[i] = np.stack([np.cos(an) * .74 * rr * wob - .01, np.sin(an) * .63 * rr * wob - .06, np.full(nv, .0025 + .0095 * abs(math.sin(k * math.pi)) ** .6 * (t < 1))], 1); w[i] = np.stack([np.full(nv, min(k, RG - 1e-3)), an * rr * .70 / .030, 0 * an], 1)
    o = grid("rug", v, nu, nv, m, True); put(o, "weave", w, "FLOAT_VECTOR"); m.bump(m.math("ADD", m.math("MULTIPLY", braid, .8), m.noise(m.obj(), 120., 3.)), .7, .004); S0.append(o)
    # the little table with a cloth on it
    s = Shape(); s.lathe([(0, TOP), (.285, TOP), (.292, TOP - .006), (.292, TOP - .014), (.280, TOP - .022), (0, TOP - .022)], 72, TABLE); s.lathe([(.030, TOP - .022), (.034, .47), (.020, .45), (.030, .40), (.036, .32), (.024, .25), (.021, .22), (.036, .19), (.038, .13), (.020, .10), (0, .095)], 28, TABLE)
    for k in range(3): a = 2.2 + k * 2 * math.pi / 3; d = np.array([math.cos(a), math.sin(a), 0]); bent(s, [TABLE + d * .02 + [0, 0, .175], TABLE + d * .10 + [0, 0, .165], TABLE + d * .19 + [0, 0, .065], TABLE + d * .245 + [0, 0, .014], TABLE + d * .28 + [0, 0, .014]], .026, .026)
    S0.append(s.make("table", dark)); m = Mat("cloth", .88, .2); q = m.xyz(m.attr("weave")); st = lambda x: m.span(m.math("ABSOLUTE", m.math("SUBTRACT", m.math("FRACT", m.math("MULTIPLY", x, 21.)), .5)), .245, .255); c = m.mix(m.math("MULTIPLY", st(q[0]), .60), (.54, .52, .475), (.070, .125, .26)); c = m.mix(m.math("MULTIPLY", st(q[1]), .60), c, (.062, .110, .235)); rad = m.node("VectorMath", 1, operation="LENGTH", i_0=m.attr("weave")); c = m.mix(m.span(rad, .354, .357), c, (.55, .53, .49)); m.put("Base Color", c).bump(m.noise(m.obj(), 34., 4.), .4, .003); nu, nv = 40, 180; v, w = np.zeros((nu, nv, 3)), np.zeros((nu, nv, 3)); an = np.arange(nv) * 2 * math.pi / nv
    for i, rr in enumerate(np.linspace(1e-3, .380, nu)): over = max(0, rr - .2965); f = min(1, over / .05); r2 = min(rr, .2965) + .010 * f; w[i] = np.stack([np.cos(an) * rr, np.sin(an) * rr, 0 * an], 1); wave = f * (.011 * np.sin(an * 11 + 1.) + .006 * np.sin(an * 17 + 2.)); v[i] = np.stack([np.cos(an) * (r2 + wave), np.sin(an) * (r2 + wave), TOP + .0022 - over + .0008 * np.sin(an * 9 + i)], 1) + TABLE
    o = grid("tablecloth", v, nu, nv, m, True); put(o, "weave", w, "FLOAT_VECTOR"); q = o.modifiers.new("thick", "SOLIDIFY"); q.thickness = .0015; S0.append(o); T = TOP + .004
    # the copper pot for the peeled ones
    cu = metal("copper", (.80, .37, .215), .24, .55); tin = metal("tin", (.66, .64, .60), .40, .3); px, py = act.POT[:2]; H = .128; S0.append(Shape().lathe([(0, T), (.092, T), (.104, T + .006), (.110, T + .020), (.1135, T + H - .012), (.1185, T + H - .003), (.1190, T + H), (.1165, T + H + .001)], 64, (px, py, 0)).make("pot", cu)); S0.append(Shape().lathe([(.1165, T + H + .001), (.1115, T + H - .004), (.1080, T + .022), (.100, T + .010), (0, T + .009)], 64, (px, py, 0)).make("pot_in", tin)); s = Shape()
    for e in (-1, 1): a = np.linspace(-.42, .42, 15); s.tube([(px + math.cos(b + (0 if e > 0 else math.pi)) * (.114 + .032 * math.cos(b / .42 * math.pi / 2) ** .6), py + math.sin(b + (0 if e > 0 else math.pi)) * .124, T + H * .70 + .010 * math.cos(b / .42 * math.pi / 2)) for b in a], .0050, 10); [s.lathe([(0, .004), (.0045, .002), (.0055, -.001)], 10, (px + e * math.cos(b) * .1145, py + math.sin(b) * .124 * e, T + H * .70), Ry(e * math.pi / 2)) for b in (-.40, .40)]
    S0.append(s.make("handles", metal("brass", (.72, .50, .22), .30, .4))); w = Mat("water", .02, .5); w.put("Transmission Weight", 1.).put("IOR", 1.33).put("Base Color", (.95, .95, .88)); S0.append(Shape().lathe([(0, T + .098), (.1118, T + .098)], 64, (px, py, 0)).make("water", w)); raw = potato_skin(); ps = [np.array([px, py, T + .034 + .038 * l]) + np.array([math.cos(a) * r, math.sin(a) * r, g.normal(0, .003)]) for l, (n, r) in enumerate(((5, .066), (5, .062), (3, .048))) for a in [i * 2 * math.pi / n + l * .7 for i in range(n)]]; S0.append(heap("peeled", raw, ps, 1., (.043, .033, .030), seed=8))
    # her basket of raw ones
    bx, by = act.BASKET[:2]; s = Shape(); wicker(s, (bx, by, T), .100, .128, .072, 9); s.lathe([(0, T + .004), (.100, T + .004)], 40, (bx, by, 0)); S0.append(s.make("basket", pale)); ps = [np.array([bx, by, T + .034 + z]) + np.array([math.cos(a) * r, math.sin(a) * r, g.normal(0, .004)]) for n, r, z, o_ in ((6, .072, 0, .2), (6, .076, .040, .7), (4, .044, .070, .1), (1, 0, .098, 0)) for a in [i * 2 * math.pi / max(n, 1) + o_ for i in range(n)]]; S0.append(heap("raw", raw, ps, 0., (.046, .035, .032), seed=9))
    # her tea
    china = Mat("china", .12, .6); china.put("Coat Weight", .6).put("Coat Roughness", .05); q = m = china; at = q.obj(); z = q.xyz(at)[2]; c = q.mix(q.math("MULTIPLY", q.span(q.noise(at, 95., 3., .6), .55, .60), q.span(q.math("ABSOLUTE", q.math("SUBTRACT", z, T + .036)), .016, .012)), (.82, .81, .77), (.085, .16, .42)); c = q.mix(q.span(z, T + .0585, T + .0595), c, (.62, .42, .16)); q.put("Base Color", c); cx, cy = TABLE[0] - .185, TABLE[1] - .015; s = Shape().lathe([(0, T + .002), (.030, T + .002), (.036, T + .004), (.066, T + .013), (.068, T + .014), (.066, T + .0155), (.036, T + .007), (0, T + .006)], 48, (cx, cy, 0)); s.lathe([(0, T + .008), (.019, T + .008), (.021, T + .012), (.031, T + .026), (.038, T + .046), (.0405, T + .062), (.0392, T + .062), (.0365, T + .046), (.029, T + .026), (0, T + .014)], 48, (cx, cy, 0)); s.tube([(cx + math.cos(2.4) * r, cy + math.sin(2.4) * r, T + h) for r, h in ((.038, .054), (.052, .056), (.058, .044), (.052, .030), (.033, .026))], .0030, 8); S0.append(s.make("teacup", china)); tea = Mat("tea", .04, .5); tea.put("Base Color", (.11, .036, .010)); S0.append(Shape().lathe([(0, T + .053), (.0385, T + .053)], 40, (cx, cy, 0)).make("tea", tea)); s = Shape(); s.tube([(cx + .05, cy - .040, T + .0165), (cx + .015, cy - .052, T + .0175), (cx - .028, cy - .046, T + .0165)], (.0016, .0014, .0030), 8); S0.append(s.make("spoon", ts.metal("silver", (.80, .79, .76), .18, .1)))
    # her knitting, with what is to become a second cardigan
    s = Shape(); wicker(s, KNIT, .118, .155, .165, 17, 30, .0046); a = np.linspace(0, math.pi, 40); S0.append(s.make("knitting", pale))
    for i, (d, r, col) in enumerate((((-.060, .030, .150), .052, (.24, .085, .35)), ((.052, .058, .145), .050, (.66, .60, .48)), ((.066, -.048, .148), .048, (.26, .34, .20)), ((-.040, -.066, .146), .050, (.62, .36, .10)), ((.008, .0, .095), .055, (.40, .12, .15)))): S0.append(yarn("yarn%d" % i, KNIT + d, r, col, i))
    s = Shape()
    for a0, a1 in (((-.10, .02, .300), (.075, -.035, .150)), ((.115, .045, .295), (-.055, -.050, .155))): a0, a1 = KNIT + a0, KNIT + a1; s.tube([a0, a0 + (a1 - a0) * .03, a1], .0026, 8); s.lathe([(0, -.006), (.005, -.004), (.0066, 0), (.005, .004), (0, .006)], 12, a0)
    S0.append(s.make("needles", ts.metal("needles", (.70, .71, .74), .22, .1))); m = Mat("half", .95, .12); q = m.xyz(m.attr("weave")); h = m.math("ABSOLUTE", m.math("SINE", m.math("ADD", m.math("MULTIPLY", q[1], 420.), m.math("MULTIPLY", m.math("ABSOLUTE", m.math("SINE", m.math("MULTIPLY", q[0], 300.))), 1.4)))); m.put("Base Color", m.mix(h, (.075, .022, .115), (.24, .085, .35))).put("Sheen Weight", .2).bump(h, .7, .003); v, w = np.zeros((30, 24, 3)), np.zeros((30, 24, 3))
    for i, t in enumerate(np.linspace(0, 1, 30)):       # hanging over the rim towards us
        for j, u in enumerate(np.linspace(-.5, .5, 24)): a = -1.02 + u * .95; f = max(0, t - .35) / .65; r = .085 + .080 * min(1, t / .35) + .006 * math.sin(f * 5) + .006 * math.sin(u * 13) * f; z = .182 + .020 * math.sin(min(1, t / .35) * math.pi) - .115 * f; v[i, j] = KNIT + [math.cos(a) * r, math.sin(a) * r, z]; w[i, j] = (u * .16, t * .2, 0)
    o = grid("half", v, 30, 24, m); put(o, "weave", w, "FLOAT_VECTOR"); q = o.modifiers.new("thick", "SOLIDIFY"); q.thickness = .004; S0.append(o)
    # an embroidery hoop leaning on the basket, lavender all round it
    R = Rz(HOOP_TURN) @ Rx(-HOOP_TILT); n = R @ np.array([0, -1., 0]); a = np.linspace(0, 2 * math.pi, 81); s = Shape(); s.tube([HOOP + R @ np.array([math.cos(b) * HOOP_R, .002, math.sin(b) * HOOP_R]) for b in a], .0062, 10); s.tube([HOOP + R @ np.array([math.cos(b) * (HOOP_R - .010), -.001, math.sin(b) * (HOOP_R - .010)]) for b in a], .0052, 10); s.box(HOOP + R @ np.array([0, 0, HOOP_R + .010]), (.022, .012, .012), R); S0.append(s.make("hoop", wood("birch", (.62, .43, .235), (.40, .24, .11), (18, 18, 18), .5)))
    m = Mat("sampler", .9, .15); q = m.xyz(m.attr("weave")); rad = m.node("VectorMath", 1, operation="LENGTH", i_0=m.attr("weave")); an = m.math("ARCTAN2", q[1], q[0]); wv = m.math("MULTIPLY", m.math("SINE", m.math("MULTIPLY", q[0], 1300.)), m.math("SINE", m.math("MULTIPLY", q[1], 1300.))); stem = m.math("ADD", .112, m.math("MULTIPLY", m.math("SINE", m.math("MULTIPLY", an, 9.)), .0055)); c = m.mix(m.span(m.noise(m.obj(), 20., 4.), .3, .7), (.72, .66, .55), (.80, .75, .65)); c = m.mix(m.math("MULTIPLY", line(m, rad, stem, .0022), .85), c, (.14, .23, .09)); v = m.N.new("ShaderNodeTexVoronoi"); m.L.new(m.attr("weave"), v.inputs["Vector"]); v.inputs["Scale"].default_value = 135.; on = m.math("MULTIPLY", m.span(v.outputs[0], .46, .34), m.span(m.math("ABSOLUTE", m.math("SUBTRACT", rad, .113)), .019, .013)); k = m.xyz(v.outputs[1])[0]; c = m.mix(m.math("MULTIPLY", on, m.span(k, .30, .36)), c, m.mix(m.span(k, .72, .78), (.25, .11, .42), (.17, .27, .11))); m.put("Base Color", c).bump(m.math("ADD", m.math("MULTIPLY", wv, .15), m.math("MULTIPLY", on, .8)), .5, .0016); nu, nv = 12, 72; v, w = np.zeros((nu, nv, 3)), np.zeros((nu, nv, 3)); an = np.arange(nv) * 2 * math.pi / nv
    for i, r in enumerate(np.linspace(1e-3, HOOP_R - .006, nu)): w[i] = np.stack([np.cos(an) * r, np.sin(an) * r, 0 * an], 1); v[i] = HOOP + np.stack([np.cos(an) * r, np.full(nv, -.0055), np.sin(an) * r], 1) @ R.T
    o = grid("sampler", v, nu, nv, m, True); put(o, "weave", w, "FLOAT_VECTOR"); S0.append(o); return S0
# ------------------------------------------------------------------ in her lap, and in her hands
BOWL_R, BOWL_H = .128, .066
def bowl(at):       # for the peelings: it lies on her apron and rocks with her
    m = Mat("stoneware", .28, .5); m.put("Coat Weight", .3).put("Coat Roughness", .12); z = m.xyz(m.obj())[2]; c = m.mix(m.noise(m.obj(), 40., 4.), (.60, .47, .27), (.70, .57, .36)); c = m.mix(m.math("MAXIMUM", line(m, z, at[2] + BOWL_H * .60, .0045), line(m, z, at[2] + BOWL_H * .76, .0022)), c, (.07, .13, .27)); m.put("Base Color", c); r, h = BOWL_R, BOWL_H; o = [Shape().lathe([(0, 0), (.055, 0), (.060, .003), (.092, h * .32), (.116, h * .70), (r, h * .95), (r + .003, h), (r - .002, h + .002), (r - .008, h * .94), (.108, h * .68), (.085, h * .34), (.052, .008), (0, .007)], 64, at).make("bowl", m)]; g = np.random.default_rng(21); mat, first = ts.peelings(); bpy.data.objects.remove(first); out = []
    for i in range(64): a, q = g.uniform(0, 6.3), .098 * math.sqrt(g.random()); p, sd, w = curl(g, g.uniform(.05, .13)); R = Rz(g.uniform(0, 6.3)) @ Rx(g.normal(0, .5)); out.append(ribbon("pl", mat, p @ R.T + np.asarray(at) + [math.cos(a) * q, math.sin(a) * q, h * .55 + .024 * (1 - (q / .098) ** 2) + g.uniform(0, .020)], sd @ R.T, w))
    return mat, o + [join(out, "in_bowl")]
