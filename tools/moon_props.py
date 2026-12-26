# What stands on the Moon: run by tools/moon.py, which has the names used here. THINGS at the end is what gets built.
NASA = IN + "/nasa/"; FONTS = {n: bpy.data.fonts.load(os.path.join(HERE, "..", "fonts", f)) for n, f in (("slab", "texgyrebonum-bold.otf"), ("sans", "FiraSansCondensed-Bold.otf"))}
def turn(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])

# ================================================================== surfaces
_made = {}
def once(f):
    def g(*a, **k):
        key = (f.__name__, a, tuple(sorted(k.items())))
        if key not in _made: _made[key] = f(*a, **k)
        return _made[key]
    return g
@once
def foil(col="c98a2b", rough=.24, big=5.):      # kapton blankets: crumpled by hand, every facet a small mirror
    m = Mat("foil"); p = m.pos(); w = m.n("VectorMath", {"operation": "ADD"}, i0=p, i1=m.n("VectorMath", {"operation": "SCALE"}, i0=m.n("TexNoise", Vector=p, Scale=2.3, Detail=3.).outputs[1], Scale=.35).outputs[0]).outputs[0]
    h = m.math("ADD", m.voro(w, big, "F1"), m.math("MULTIPLY", m.voro(w, big * 2.7, "F1"), .42)); h = m.math("ADD", h, m.math("MULTIPLY", m.noise(w, big * 1.6, 5.), .35)); c, r, k = dusty(m, m.mix(col, m.mix(col, (.55, .50, .45), 1., "MULTIPLY"), m.noise(p, 1.7, 3.)), rough, .75)
    return m.done(m.pbr(c, r, m.bump(h, .10, .9), Metallic=m.math("SUBTRACT", .92, m.math("MULTIPLY", k, .9))))
@once
def cloth(col="dcd8cd", seams=0., rough=.82):      # beta cloth over many layers: soft folds, stitched
    m = Mat("cloth"); p = m.pos(); c, r, k = dusty(m, m.mix(col, m.mix(col, (.86, .84, .80), 1., "MULTIPLY"), m.fit(m.noise(p, .9, 5.), .35, .7)), rough); h = m.math("ADD", m.noise(m.scale(p, (1., 1., 2.2)), 3.1, 6., .58, .6), m.math("MULTIPLY", m.noise(p, 14., 4.), .16))
    if seams: x = m.n("SeparateXYZ", Vector=p).outputs[2]; q = m.math("ABSOLUTE", m.math("SUBTRACT", m.math("FRACT", m.math("MULTIPLY", x, 1 / seams)), .5)); h = m.math("SUBTRACT", h, m.math("MULTIPLY", m.fit(q, .06, .0), .55))
    return m.done(m.pbr(c, r, m.bump(h, .07, .8), Diffuse_Roughness=.6))
@once
def paint(col, rough=.42, metal=0., much=1., worn=.0):
    m = Mat("paint_" + col); p = m.pos(); c = col
    if worn: c = m.mix(col, "77736c", m.fit(m.noise(p, 9., 7., .68), .62 - worn * .1, .72))
    c, r, k = dusty(m, c, rough, much); return m.done(m.pbr(c, r, m.bump(m.noise(p, 30., 3.), .002, .4), Metallic=m.math("MULTIPLY", metal, m.math("SUBTRACT", 1., k))))
def alu(): return paint("b4b5b6", .34, .95, .8)
def dark(): return paint("26272a", .5)
@once
def lamp(col, power, name="lamp"): m = Mat(name); return m.done(m.n("Emission", Color=col, Strength=power).outputs[0])
@once
def pane():                                       # a greenhouse pane: clear where you look through it, a mirror at a flat angle, dusty at the foot
    m = Mat("pane"); z = m.n("SeparateXYZ", Vector=m.pos()).outputs[2]; g = m.pbr("ffffff", .06, m.bump(m.noise(m.pos(), .9, 2.), .02, .5), Metallic=0.); f = m.math("ADD", m.math("MULTIPLY", m.n("Fresnel", IOR=1.5).outputs[0], .9), .02); d = m.math("MULTIPLY", m.fit(m.math("ADD", z, m.noise(m.pos(), 2.1, 5.)), 1.9, .5, .05, .75), m.fit(m.noise(m.pos(), 5., 6.), .3, .7, .5, 1.))
    x = m.n("MixShader", i0=f, i1=m.n("BsdfTransparent", Color=(.93, .97, .96)).outputs[0], i2=m.n("BsdfGlossy", Color="ffffff", Roughness=.05).outputs[0]).outputs[0]; return m.done(m.n("MixShader", i0=d, i1=x, i2=m.n("BsdfDiffuse", Color=SOIL).outputs[0]).outputs[0])
@once
def cells():                                      # solar cells: blue-black, a fine silver grid
    m = Mat("cells"); u = m.n("TexCoord").outputs["Object"]; x = m.n("SeparateXYZ", Vector=u).outputs; ln = lambda s, k, w: m.fit(m.math("ABSOLUTE", m.math("SUBTRACT", m.math("FRACT", m.math("MULTIPLY", s, k)), .5)), .5 - w, .5); g = m.math("MAXIMUM", ln(x[0], 3., .04), ln(x[2], 3., .04)); cell = m.noise(m.scale(u, (3., 3., 3.)), 1., 0.)
    return m.done(m.pbr(m.mix(m.mix("0a1026", "15204a", cell), "8f9296", g), .16, Metallic=.35, Coat_Weight=.6, Coat_Roughness=.05))
@once
def bark(col="7d5b34"):                           # rough boards
    m = Mat("board"); p = m.pos(); g = m.noise(m.scale(p, (1.5, 1.5, 14.)), 2.5, 6., .62, .4); c = m.mix(m.mix(col, (.45, .40, .36), 1., "MULTIPLY"), col, m.fit(g, .35, .62)); c = m.mix(c, m.mix(c, (.62, .60, .58), 1., "MULTIPLY"), m.attr("var")); c, r, k = dusty(m, c, .78, .7); return m.done(m.pbr(c, r, m.bump(g, .006, .7)))
@once
def spudskin():
    m = Mat("spudskin"); p = m.pos(); c = m.mix("8d6237", "b58a55", m.fit(m.noise(p, 7., 6., .65), .35, .66)); c = m.mix(c, m.mix(c, (.6, .55, .5), 1., "MULTIPLY"), m.math("MULTIPLY", m.attr("var"), .8)); c, r, k = dusty(m, c, .75, .45); return m.done(m.pbr(c, r, m.bump(m.noise(p, 22., 5.), .008, .7), Subsurface_Weight=.05))
@once
def burlap(): m = Mat("burlap"); p = m.pos(); w = m.math("ADD", m.n("TexWave", Vector=p, Scale=38., Distortion=.6).outputs[1], m.n("TexWave", {"bands_direction": "Z"}, Vector=p, Scale=38., Distortion=.6).outputs[1]); c, r, k = dusty(m, m.mix("7d6440", "b69a6a", m.noise(p, 5., 5.)), .95, .6); return m.done(m.pbr(c, r, m.bump(m.math("ADD", m.math("MULTIPLY", w, .12), m.noise(p, 6., 5., .6)), .03, .8), Diffuse_Roughness=.8))

# ================================================================== shapes
class Bag:
    """Heaps by surface, all turned and moved together: b[material] is the heap to add to."""
    def __init__(s, name, at=(0, 0), a=0., scl=1., z=None): s.name, s.h, s.M = name, {}, turn(a) * scl; s.o = V3(at[0], at[1], on(*at) if z is None else z)
    def __getitem__(s, m):
        if m.name not in s.h: s.h[m.name] = (Heap(), m); s.h[m.name][0].xf = (s.M, s.o)
        return s.h[m.name][0]
    def put(s, smooth=()):
        for k, (h, m) in s.h.items():
            o = h.put(s.name + "_" + k, m, smooth=True); e = o.modifiers.new("e", "EDGE_SPLIT") if False else None
            try: o.data.set_sharp_from_angle(angle=math.radians(38))
            except Exception: pass
        return s
    def at(s, *p): return s.M @ V3(*p) + s.o
def text(s, size, M, o, mat, font="slab", deep=.012, align="CENTER"):
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.font = FONTS[font]; c.size = size; c.extrude = deep; c.align_x = align; c.align_y = "CENTER"; t = link(bpy.data.objects.new("text", c)); t.data.materials.append(mat); X = np.eye(4); X[:3, :3] = M; X[:3, 3] = o; t.matrix_world = Matrix(X.tolist()); return t
def upright(M): return M @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])       # writing that stands and faces -y
def ball(h, at, r, k=20, sq=(1, 1, 1), var=None, lump=0., seed=0):
    t = np.linspace(0, PI, k // 2 + 1); a = np.arange(k) * 2 * PI / k; V = np.stack([np.outer(np.sin(t), np.cos(a)).ravel(), np.outer(np.sin(t), np.sin(a)).ravel(), np.repeat(np.cos(t), k)], 1)
    if lump: V = V * (1 + lump * (2 * fbm(V[:, 0] * 1.4 + V[:, 2] + seed * 3.1 + 9, V[:, 1] * 1.4 - V[:, 2] * .7 + seed + 9, 3) - 1))[:, None]
    i = np.arange(k); return h.add(V * np.asarray(sq) * r + np.asarray(at), np.concatenate([np.stack([(j + 1) * k + i, (j + 1) * k + (i + 1) % k, j * k + (i + 1) % k, j * k + i], 1) for j in range(k // 2)]), var)
def drum(h, a, b, r, k=24, bevel=.03, var=None):      # a can from a to b
    a, b = V3(*a), V3(*b); L = np.linalg.norm(b - a); d = (b - a) / L; e = min(bevel, r * .3, L * .3); q = [0, 1e-4, e, L - e, L - 1e-4, L]; return h.tube([a + d * t for t in q], [1e-4, r - e, r, r, r - e, 1e-4], k, var, cap=False)
def spuds(h, at, w, n, s=.055, seed=0):               # a pile of potatoes
    g = np.random.default_rng(seed)
    for i in range(n): x, y = g.uniform(-1, 1, 2) * np.array(w) / 2; e = max(0, 1 - (2 * x / w[0]) ** 2) * max(0, 1 - (2 * y / w[1]) ** 2); ball(h, (at[0] + x, at[1] + y, at[2] + e * .5 * min(w) * g.uniform(.25, 1)), s * g.uniform(.8, 1.3), 16, (g.uniform(1.1, 1.5), 1, g.uniform(.8, 1)), lump=.25, seed=seed * 50 + i)
def crate(b, at, a=0., size=(.62, .44, .34), full=True, seed=1):
    x, y, z = size; c = turn(a); w = b[bark()]; p = lambda q: c @ V3(*q) + V3(*at)
    for k in range(3):
        for s in (-1, 1): w.box((x, .018, z / 3 - .018), p((0, s * y / 2, z * (k + .5) / 3)), (0, 0, a), .004); w.box((.018, y, z / 3 - .018), p((s * x / 2, 0, z * (k + .5) / 3)), (0, 0, a), .004)
    for s in (-1, 1):
        for t in (-1, 1): w.box((.04, .04, z + .01), p((s * (x / 2 - .02), t * (y / 2 - .02), z / 2)), (0, 0, a), .004)
    w.box((x, y, .02), p((0, 0, .02)), (0, 0, a), .004)
    if full: spuds(b[spudskin()], p((0, 0, z * .82)), (x * .86, y * .86), 34, seed=seed)
def sack(b, at, h=.62, r=.26, seed=0, lie=0.):
    g = np.random.default_rng(seed); t = np.linspace(0, 1, 15); prof = np.interp(t, [0, .08, .35, .7, .86, .92, 1.], [.55, .92, 1.06, .88, .42, .30, .46]) * r; k = 26; a = np.arange(k) * 2 * PI / k; V = np.concatenate([np.stack([np.cos(a) * q, np.sin(a) * q * .8, np.full(k, z * h)], 1) for q, z in zip(prof, t)]); V *= (1 + .16 * (2 * fbm(V[:, 0] * 7 + seed * 5 + 20, V[:, 1] * 7 + V[:, 2] * 5 + 20, 3) - 1))[:, None]
    c = turn(g.uniform(0, 6)) @ np.array([[1, 0, 0], [0, math.cos(lie), -math.sin(lie)], [0, math.sin(lie), math.cos(lie)]]); i = np.arange(k); b[burlap()].add(V @ c.T + V3(*at), [np.concatenate([np.stack([j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i], 1) for j in range(14)])])

# ================================================================== things
def lander():
    """The Apollo lunar module, NASA's own model, in the blankets it really wore."""
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=NASA + "lm.glb"); new = [o for o in bpy.data.objects if o not in old]; bpy.context.view_layer.update(); a, k = 2.5, 1.46; T = Matrix.Translation((LANDER[0], LANDER[1], on(*LANDER) - .19)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Scale(k, 4)
    to = {"blinn1SG": foil(), "blinn9SG": foil("a8641c", .3, 4.), "blinn10SG": foil("cda255", .3), "blinn2SG": dark(), "blinn6SG": paint("121214", .6), "blinn3SG": foil("a9aaa8", .36, 2.4), "blinn4SG": foil("b9bab8", .33, 2.2), "blinn7SG": paint("cfccc4", .5), "initialShadingGr": foil("8c8c8a", .38, 2.2)}
    for o in new:
        if o.type != "MESH": continue
        w = o.matrix_world.copy(); o.parent = None; o.matrix_world = T @ w
        for s in o.material_slots:
            f = to.get(s.material.name.split(".")[0]) if s.material else None
            if f: s.material = f
        o.name = "lander"; link(o) if o.name not in S.collection.all_objects else None
        try: o.data.set_sharp_from_angle(angle=math.radians(30))
        except Exception: pass
    [bpy.data.objects.remove(o) for o in new if o.type != "MESH"]; b = Bag("lander_more", LANDER, a); ball(b[lamp("ff3a20", 60., "blink")], (.0, .0, 7.25), .09)

def rover_parts(b):
    """The lunar roving vehicle: x is forward. Wheels of woven wire with titanium treads, webbing seats, and today's delivery on the back."""
    wire, tread, al, org = paint("6f7072", .42, .9, .7), paint("9b9a96", .4, .9, .6), alu(), paint("a5562a", .5); wh = .41
    for x in (-1.143, 1.143):
        for y in (-.915, .915):
            t = np.linspace(-1, 1, 11); prof = [(wh - .075 * abs(q) ** 2.6, q * .115) for q in t]; k = 56; an = np.arange(k) * 2 * PI / k; V = np.concatenate([np.stack([x + r * np.cos(an), np.full(k, y + z), wh + r * np.sin(an)], 1) for r, z in prof]); i = np.arange(k); b[wire].add(V, np.concatenate([np.stack([j * k + (i + 1) % k, j * k + i, (j + 1) * k + i, (j + 1) * k + (i + 1) % k], 1) for j in range(10)]))
            for j in range(26):
                q = j * 2 * PI / 26
                for s in (-1, 1): b[tread].box((.012, .115, .045), (x + (wh + .001) * math.cos(q + s * .035), y + s * .052, wh + (wh + .001) * math.sin(q + s * .035)), (s * .45, -q, 0), .003)
            s = 1 if y > 0 else -1; drum(b[al], (x, y - s * .10, wh), (x, y + s * .07, wh), .20, 28); drum(b[dark()], (x, y + s * .06, wh), (x, y + s * .10, wh), .085, 20)
            for j in range(8): q = j * PI / 4; b[al].tube([(x + .19 * math.cos(q), y + s * .055, wh + .19 * math.sin(q)), (x + .35 * math.cos(q), y + s * .03, wh + .35 * math.sin(q))], .009, 5)
            b[org].grid(lambda u, v, x=x, y=y: (x + (wh + .07) * np.cos((u * 1.06 - .03) * PI), y + (v - .5) * .30, wh + (wh + .07) * np.sin((u * 1.06 - .03) * PI) + .0 * v), 22, 3); b[al].tube([(x, y - s * .12, wh), (x, y - s * .30, .50)], .03, 8)
            for dx in (-.09, .09): b[al].tube([(x + dx, y - s * .13, wh + .05), (x + dx, y - s * .42, .58)], .018, 7)
    for y in (-.42, .42): b[al].box((2.95, .06, .07), (0, y, .53), bev=.01)
    for x in (-1.42, -.72, .0, .72, 1.42): b[al].box((.05, .86, .06), (x, 0, .53), bev=.01)
    b[paint("8e8f8d", .5, .7)].box((1.45, 1.62, .02), (0, 0, .57), bev=.005)
    for i in range(14): b[al].box((1.40, .012, .008), (0, -.75 + i * .115, .583), bev=.002)
    web = paint("a89a78", .9)
    for y in (-.42, .42):                          # seats: tube frames, webbing between
        for s in (-.23, .23): b[al].tube([(.30, y + s, .60), (.26, y + s, .90), (-.24, y + s, .88), (-.36, y + s, 1.38)], .014, 7); b[al].tube([(-.24, y + s, .88), (-.20, y + s, .60)], .014, 7)
        b[al].tube([(-.36, y - .23, 1.38), (-.36, y + .23, 1.38)], .014, 7)
        for j in range(6): t = j / 5; b[web].box((.075, .46, .008), (.22 - .44 * t, y, .905 - .015 * t), bev=.002); b[web].box((.008, .46, .062), (-.255 - .10 * t, y, .94 + .40 * t), (0, -.24, 0), .002)
    b[al].box((.06, .06, .52), (.42, 0, .84), bev=.01); b[paint("3a3c3f", .5)].box((.20, .34, .26), (.52, 0, 1.13), (0, -.35, 0), .015); b[paint("d8d6d0", .5)].box((.01, .28, .20), (.415, 0, 1.165), (0, -.35, 0), .003); b[al].box((.42, .13, .035), (.02, 0, .93), bev=.01); b[dark()].tube([(.17, 0, .95), (.17, 0, 1.07)], .012, 6); b[dark()].box((.03, .13, .035), (.17, 0, 1.08), bev=.01)
    for y, s in ((-.36, .52), (.24, .62)): b[cloth()].box((.46, s, .26), (1.10, y, .70), bev=.04)          # batteries under their blankets
    b[foil("b9bab8", .2)].box((.44, 1.1, .012), (1.10, -.06, .845), bev=.003); mast = [(1.36, .52, .58), (1.36, .52, 1.95)]; b[al].tube(mast, .020, 8)
    n = 36; an = np.linspace(0, 2 * PI, n, endpoint=False); d = unit(V3(.50, .64, .30)); e = unit(np.cross(d, (0, 0, 1))); f = np.cross(e, d); at = V3(1.36, .52, 2.02)         # the umbrella that talks to Earth
    b[paint("c39a4c", .45, .6, .3)].grid(lambda u, v: (at + (d * ((v * .48) ** 2 * .62)[:, None] + (e * np.cos(u * 2 * PI)[:, None] + f * np.sin(u * 2 * PI)[:, None]) * (v * .48)[:, None])).T, 40, 9)
    for j in range(16): q = j * PI / 8; b[al].tube([at + d * (t * .48) ** 2 * .62 - d * .006 + (e * math.cos(q) + f * math.sin(q)) * t * .48 for t in np.linspace(0, 1, 5)], .004, 4)
    b[al].tube([at, at + d * .34], .010, 6); drum(b[al], at + d * .28, at + d * .36, .03, 10); b[al].tube([(1.36, -.42, .58), (1.36, -.42, 1.25)], .014, 7); b[foil()].box((.30, .13, .15), (1.40, -.42, 1.32), bev=.015); drum(b[dark()], (1.54, -.42, 1.32), (1.64, -.42, 1.32), .045, 16); b[al].tube([(1.0, -.72, .58), (1.0, -.72, 1.75)], .008, 6)
    b[al].box((.72, 1.42, .03), (-1.18, 0, .66), bev=.008)                                                                                       # the load
    for s in (-1, 1): b[al].tube([(-1.52, s * .7, .67), (-1.52, s * .7, 1.02), (-.84, s * .7, 1.02), (-.84, s * .7, .67)], .012, 6)
    b[al].tube([(-1.52, -.7, 1.02), (-1.52, .7, 1.02)], .012, 6); crate(b, (-1.20, .36, .68), 1.57, seed=3); crate(b, (-1.20, -.10, .68), 1.52, seed=5); sack(b, (-1.16, -.50, .67), .58, .21, 4); sack(b, (-1.38, -.52, .67), .52, .19, 7); return b
def rover(): b = Bag("rover", ROVER, 3.72); b.o[2] += -.015; rover_parts(b).put()

def plant_potato():
    K = []
    for s in range(4):
        g = np.random.default_rng(40 + s); n = 90; a = g.uniform(0, 2 * PI, n); h = g.uniform(.10, .52, n); q = .10 + .24 * np.sqrt(g.random(n)) * (1.15 - h); B = np.stack([q * np.cos(a), q * np.sin(a), h], 1); d = np.stack([np.cos(a), np.sin(a), g.uniform(-.2, .5, n)], 1); V, F, var = leaves("ovate", B, d, (0, 0, 1), g.uniform(.11, .20, n), seed=s, wave=.02); H = Heap(); H.add(V, F, var)
        for j in range(7): z = g.uniform(0, 2 * PI); H.tube([(0, 0, 0), (.08 * math.cos(z), .08 * math.sin(z), .25), (.18 * math.cos(z), .18 * math.sin(z), .48)], (.010, .007, .004), 5, .1)
        K.append(H.put("spudplant", leaf_mat("spudleaf%d" % s, "24501b", "4b7f2c", "9cc23c", wind=0.), smooth=True, do_link=False))
    return kinds(K)
def greenhouse():
    """Where the potatoes come from: a glass vault over raised beds, growing light, a lock at the near end."""
    b = Bag("green", GREEN, -.10); L, r = 13., 3.15; al = paint("d5d4cf", .4, .1); z0 = .55; n = 10; arc = lambda x, q, k=1.: (x, r * k * math.cos(q), z0 + r * k * math.sin(q))
    for s in (-1, 1):                               # bricks of baked soil round the foot
        for j in range(2):
            for i in range(26): b[paint("9a958c", .95, 0., .5)].box((.49, .34, .30), (-6.35 + i * .5 + (.25 if j else 0), s * (r + .02), .04 + j * .31), (0, 0, R.normal(0, .02)), .03)
    for i in range(n + 1): x = -L / 2 + i * L / n; b[al].tube([arc(x, q) for q in np.linspace(0, PI, 25)], .055, 8)
    for q in np.linspace(0, PI, 9): b[al].tube([arc(-L / 2, q), arc(L / 2, q)], .035, 7)
    b[pane()].grid(lambda u, v: (-L / 2 + u * L, r * .992 * np.cos(v * PI), z0 + r * .992 * np.sin(v * PI)), 21, 25)
    for x in (L / 2,): b[pane()].grid(lambda u, v, x=x: (np.full(len(u), x), r * .98 * v * np.cos(u * PI), z0 + r * .98 * v * np.sin(u * PI)), 25, 5); [b[al].tube([(x, 0, z0), arc(x, q)], .035, 7) for q in np.linspace(0, PI, 7)]
    b[cloth("cfcabd", .0)].grid(lambda u, v: (np.full(len(u), -L / 2), r * .99 * v * np.cos(u * PI), z0 + r * .99 * v * np.sin(u * PI)), 25, 5)
    b[paint("6d6a64", .9)].box((L, 2 * r - .1, .06), (0, 0, .12)); c = plant_potato(); P = []; soil = paint("4a3a2c", 1., 0., 0.)
    for y in (-2.2, -.75, .75, 2.2):
        b[al].box((L - 1.3, 1.02, .42), (.2, y, .42), bev=.03); b[soil].box((L - 1.4, .92, .06), (.2, y, .63), bev=.02)
        for x in np.arange(-5.7, 6.0, .50): P.append(b.at(x + R.normal(0, .06), y + R.normal(0, .1), .64))
        b[lamp("ff8fd0", 9., "lamp_grow")].box((L - 2., .07, .035), (0, y, 2.75 if abs(y) < 1 else 2.15), bev=.01); b[al].box((L - 1.9, .16, .03), (0, y, 2.79 if abs(y) < 1 else 2.19), bev=.01)
    scatter("spudplants", c, np.array(P), scl=U3(1.0, 1.55, len(P)))
    w = cloth("dedad0", .55); d = [(-L / 2 - .02, 1.5), (-L / 2 - .3, 1.62), (-L / 2 - 2.0, 1.62), (-L / 2 - 2.25, 1.45), (-L / 2 - 2.3, .02)]; k = 36; a = np.arange(k) * 2 * PI / k; i = np.arange(k)      # the lock
    b[w].add(np.concatenate([np.stack([np.full(k, x), q * np.cos(a), 1.72 + q * np.sin(a)], 1) for x, q in d]), np.concatenate([np.stack([j * k + (i + 1) % k, j * k + i, (j + 1) * k + i, (j + 1) * k + (i + 1) % k], 1) for j in range(4)]))
    x = -L / 2 - 2.3; b[al].tube([(x - .02, .72 * math.cos(q), 1.62 + .95 * math.sin(q)) for q in np.linspace(0, 2 * PI, 33)], .06, 8); b[paint("c9c6be", .4)].box((.06, 1.16, 1.62), (x - .02, 0, 1.62), bev=.25); drum(b[lamp("ffdca0", 7.)], (x - .06, 0, 2.05), (x - .08, 0, 2.05), .16, 24); b[al].tube([(x - .08, .17 * math.cos(q), 2.05 + .17 * math.sin(q)) for q in np.linspace(0, 2 * PI, 25)], .03, 6)
    for j in range(4): b[al].box((.30, 1.1, .04), (x - .25 - j * .28, 0, .72 - j * .20), bev=.01)
    for s in (-1, 1): b[paint("d8a21c", .45)].tube([(x - 1.25, s * .6, .05), (x - 1.25, s * .6, .95), (x - .1, s * .6, 1.75), (x - .1, s * .6, .8)], .022, 7)
    ball(b[lamp("ff3a20", 60., "blink")], (-L / 2 - 1.1, 0, 3.42), .08); drum(b[dark()], (-L / 2 - 1.1, 0, 3.28), (-L / 2 - 1.1, 0, 3.36), .09, 14); b.put(); text("SPUD-1", .62, b.M @ upright(np.eye(3)), b.at(-L / 2 - 1.15, -1.645, 1.85), paint("c8371f", .5))
    # power and water go to the stall
    h = Heap()
    for q, w_ in (([(12.4, 19.), (11.2, 15.), (8.4, 9.6), (6.1, 4.6), (4.9, 1.)], .013), ([(12.5, 19.), (11.35, 14.8), (8.7, 9.5), (6.3, 4.5), (5.0, 1.)], .010)): t = np.linspace(0, 1, 160); P = np.stack([np.interp(t, np.linspace(0, 1, 5), [p[i] for p in q]) for i in (0, 1)], 1); k_ = np.ones(31) / 31; P = np.stack([np.convolve(np.pad(P[:, i], 15, mode="edge"), k_, "valid") for i in (0, 1)], 1); P[:, 0] += .05 * np.sin(t * 23 + w_ * 300) * np.sin(t * PI); h.tube(np.column_stack([P, ground_at(P[:, 0], P[:, 1]) + w_ * (.1 + .8 * np.sin(t * 17 + 1))]), w_, 8)
    h.put("cable", paint("8d8a83", .7, 0., .9), smooth=True)

def habitat():
    b = Bag("habitat", (38., 33.), .42); w = cloth("e2ded4", .8); al = alu(); k = 56
    b[w].lathe([(2.55, .7), (2.75, .95), (2.75, 4.9), (2.55, 5.5), (2.0, 6.0), (1.1, 6.35), (.01, 6.45)], k=k)
    for z in (1.5, 3.1, 4.8): b[al].tube([(2.79 * math.cos(q), 2.79 * math.sin(q), z) for q in np.linspace(0, 2 * PI, 49)], .05, 6)
    for i in range(8): q = i * PI / 4; b[al].tube([(2.6 * math.cos(q), 2.6 * math.sin(q), .9), (3.1 * math.cos(q), 3.1 * math.sin(q), -.1)], .07, 8); drum(b[al], (3.1 * math.cos(q), 3.1 * math.sin(q), -.05), (3.1 * math.cos(q), 3.1 * math.sin(q), .03), .25, 16)
    r = 1.7; a = np.arange(k) * 2 * PI / k; i = np.arange(k); d = [(-2.4, 1.2), (-2.7, r), (-8.6, r), (-9.1, 1.4), (-9.3, .02)]; b[w].add(np.concatenate([np.stack([np.full(k, x), q * np.cos(a), 2.3 + q * np.sin(a)], 1) for x, q in d]), np.concatenate([np.stack([j * k + (i + 1) % k, j * k + i, (j + 1) * k + i, (j + 1) * k + (i + 1) % k], 1) for j in range(4)]))
    for x in (-3.6, -5.6, -7.6): b[al].tube([(x, (r + .03) * math.cos(q), 2.3 + (r + .03) * math.sin(q)) for q in np.linspace(0, 2 * PI, 41)], .05, 6); [b[al].tube([(x, s * 1.1, 1.0), (x, s * 1.5, -.1)], .06, 7) for s in (-1, 1)]
    for q, z in ((-1.9, 4.0), (-1.2, 4.0), (-2.6, 2.4), (-1.55, 2.2)): n = V3(math.cos(q), math.sin(q), 0); p = n * 2.76 + V3(0, 0, z); drum(b[al], p - n * .05, p + n * .06, .36, 28); drum(b[lamp("ffcf8c", 8.)], p, p + n * .075, .26, 28)
    for x in (-4.6, -6.6): drum(b[al], (x, -r + .02, 2.6), (x, -r - .08, 2.6), .32, 28); drum(b[lamp("ffcf8c", 8.)], (x, -r, 2.6), (x, -r - .095, 2.6), .23, 28)
    for j in range(3):                              # sandbags full of soil against radiation
        for i in range(40 - 3 * j): q = i * 2 * PI / (40 - 3 * j) + j * .08; b[cloth("b3aca0", 0., .95)].box((.52, .34, .22), ((3.35 - .06 * j) * math.cos(q), (3.35 - .06 * j) * math.sin(q), .10 + .2 * j), (R.normal(0, .06), R.normal(0, .06), q + PI / 2 + R.normal(0, .1)), .09, wob=.012)
    b[al].tube([(0, 0, 6.4), (0, 0, 8.8)], .03, 7); ball(b[lamp("ff3a20", 90., "blink")], (0, 0, 8.85), .12); b[foil("b9bab8", .16, .8)].box((3.4, .05, 1.6), (-5.7, .4, 4.7), (.35, 0, 0), .02); b.put()

def solar():
    for (x, y), s in (((-40., 44.), 1.), ((-50., 57.), 1.), ((-31., 60.), .9), ((58., 60.), 1.)):
        b = Bag("solar", (x, y), -1.13, s); al = alu(); b[al].tube([(0, 0, 0), (0, 0, 12.4)], .10, 10); [b[al].tube([(0, 0, 1.6), (1.5 * math.cos(q), 1.5 * math.sin(q), -.05)], .05, 7) for q in (.4, 2.5, 4.6)]
        for i in range(2): X = (i * 2 - 1) * 1.05; o = Heap(); o.box((1.86, .03, 8.8), (0, 0, 0), bev=.005); q = o.put("cells", cells()); q.matrix_world = Matrix.Translation(tuple(b.at(X, 0, 7.6))) @ Matrix.Rotation(-1.13, 4, "Z") @ Matrix.Scale(s, 4); b[al].tube([(X * 1.92, 0, 3.15), (X * 1.92, 0, 12.05)], .03, 6)
        b[al].tube([(-2.05, 0, 12.05), (2.05, 0, 12.05)], .04, 6); b[al].tube([(-2.05, 0, 3.15), (2.05, 0, 3.15)], .04, 6); b.put()
def dish():
    b = Bag("dish", (25.5, 43.), 0.); al = alu(); d = unit(V3(.05, 1., .42) * V3(1, -1, 1)); d = unit(V3(-.35, -.75, .62)); e = unit(np.cross(d, (0, 0, 1))); f = np.cross(e, d); at = V3(0, 0, 6.6); r = 2.3
    for q in (0.5, 2.6, 4.7): b[al].tube([(0, 0, 5.8), (1.7 * math.cos(q), 1.7 * math.sin(q), -.1)], .07, 8)
    for z in (1.8, 3.6): [b[al].tube([(1.7 * (1 - z / 6) * math.cos(q), 1.7 * (1 - z / 6) * math.sin(q), z), (1.7 * (1 - z / 6) * math.cos(q + 2.1), 1.7 * (1 - z / 6) * math.sin(q + 2.1), z)], .035, 6) for q in (.5, 2.6, 4.7)]
    drum(b[al], (0, 0, 5.6), (0, 0, 6.5), .22, 16); b[paint("dcdad4", .45, 0., .3)].grid(lambda u, v: (at + (d * ((v * r) ** 2 * .13)[:, None] + (e * np.cos(u * 2 * PI)[:, None] + f * np.sin(u * 2 * PI)[:, None]) * (v * r)[:, None])).T, 49, 12); [b[al].tube([at + d * r * r * .13 * .8 + (e * math.cos(q) + f * math.sin(q)) * r * .9, at + d * 1.9], .025, 6) for q in (0, 2.1, 4.2)]; drum(b[dark()], at + d * 1.75, at + d * 2.1, .14, 14); b.put()

def sign():
    """Nobody can say they were not told."""
    b = Bag("sign", (8.6, 18.4), -.42); al = alu(); red = paint("c2331e", .38, 0., .35); cream = paint("f2e6c8", .45, 0., .1); w, h, z = 5.6, 2.5, 3.65
    for s in (-1, 1):
        for t in (0, .5): b[al].tube([(s * 1.9, t, -.1), (s * 1.9, t, z + h / 2 - .1)], .045, 8)
        for j in range(5): b[al].tube([(s * 1.9, 0, j * .85), (s * 1.9, .5, j * .85 + .85)], .022, 6)
        b[al].tube([(s * 1.9, .5, 3.4), (s * 1.9, 2.3, -.1)], .035, 7)
    b[red].box((w, .12, h), (0, -.10, z), bev=.03); f = b[cream]
    for s in (-1, 1): f.box((w - .16, .02, .045), (0, -.168, z + s * (h / 2 - .19)), bev=.004); f.box((.045, .02, h - .36), (s * (w / 2 - .10), -.168, z), bev=.004)
    n = 0
    for i in range(23): [ball(b[lamp("ffc46a", 9., "lamp_bulb")], (-w / 2 + .06 + i * (w - .12) / 22, -.19, z + s * (h / 2 - .075)), .045, 10) for s in (-1, 1)]
    for i in range(1, 9): [ball(b[lamp("ffc46a", 9., "lamp_bulb")], (s * (w / 2 - .0), -.19, z - h / 2 + .075 + i * (h - .15) / 9), .045, 10) for s in (-1, 1)]
    for i in range(9): x = 1.78 + (i - 4) * .098; b[paint("f0bd3c", .5, 0., .1)].box((.075, .05, .62 + .2 * math.sin(i * 2.3) ** 2), (x, -.19 - .02 * (i % 2), z + .28), (0, (i - 4) * .035, 0), .008)      # a carton of fries
    b[paint("f4efe2", .5, 0., .1)].add([(1.34, -.245, z + .14), (2.22, -.245, z + .14), (2.06, -.245, z - .70), (1.50, -.245, z - .70), (1.34, -.17, z + .14), (2.22, -.17, z + .14), (2.06, -.17, z - .70), (1.50, -.17, z - .70)], [np.array([(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])])
    for i in range(3): x = 1.55 + i * .23; b[red].add([(x - .045, -.249, z + .135), (x + .055, -.249, z + .135), (x + .04, -.249, z - .695), (x - .03, -.249, z - .695)], np.array([(3, 2, 1, 0)]))
    b.put(); M = b.M @ upright(np.eye(3)); text("LAST FRIES", .80, M, b.at(-.78, -.17, z + .43), cream); text("FOR 384,400 KM", .62, M, b.at(-.78, -.17, z - .45), cream, "sans")

def flag():
    b = Bag("flag", (-10.7, 3.0), .10); al = alu(); b[al].tube([(0, 0, -.1), (0, 0, 2.62)], .016, 8); b[al].tube([(0, 0, 2.60), (1.42, 0, 2.60)], .011, 7); w, h = 1.38, .88
    f = lambda u, v, o=0.: (.01 + u * w * .97, .017 * np.arcsin(np.sin(u * 11 + 1.1 * v + .6 * np.sin(v * 5))) * (1.05 - .8 * v) + .007 * np.arcsin(np.sin(u * 37 - 2 * v)) * (1 - .7 * v) + .005 * np.arcsin(np.sin(v * 17 + .8 * np.sin(u * 9))) - o, 2.585 - h * (1 - v) - .018 * np.sin(u * 13))
    m = Mat("nylon"); c = m.pbr("c93a22", .55, m.bump(m.voro(m.pos(), 9., 'DISTANCE_TO_EDGE'), .012, .5, m.bump(m.noise(m.pos(), 34., 5.), .004, .5))); red = m.done(m.n("MixShader", i0=.22, i1=c, i2=m.n("BsdfTranslucent", Color=rgb("d8452a")).outputs[0]).outputs[0]); b[red].grid(f, 90, 44); white, gold = plain("flag_white", "efe8d8", .6), plain("flag_gold", "f2b52e", .6)
    q = lambda mat, P, o: b[mat].grid(lambda u, v: f((P[0][0] * (1 - u) + P[1][0] * u) * (1 - v) + (P[3][0] * (1 - u) + P[2][0] * u) * v, P[0][1] * (1 - v) + P[3][1] * v, o), 10, 14)
    for i in range(7): x = .5 + (i - 3) * .037; t = .86 - .05 * ((i * 5) % 3); [q(gold, [(x - .015, .45), (x + .013, .45), (x + .015 + (i - 3) * .006, t), (x - .013 + (i - 3) * .006, t)], s) for s in (.004, -.004)]
    for s in (.007, -.007):
        q(white, [(.405, .14), (.595, .14), (.64, .54), (.36, .54)], s)
        for i in (-1, 0, 1): q(red, [(.5 + i * .06 - .012, .14), (.5 + i * .06 + .012, .14), (.5 + i * .085 + .015, .54), (.5 + i * .085 - .015, .54)], s * 1.5)
    b.put()

def supplies():
    b = Bag("supplies", (-10.9, 4.9), .3)
    for i, (x, y, z, a) in enumerate([(0, 0, 0, .1), (.72, .06, 0, -.1), (.30, .02, .345, .2), (-.1, .74, 0, .4), (1.62, -.42, 0, .5)]): crate(b, (x, y, z), a, seed=20 + i)
    for i, (x, y) in enumerate([(-.75, .1), (-.95, .55), (1.45, .35), (1.85, .15)]): sack(b, (x, y, 0), .66, .27, 30 + i)
    sack(b, (-.62, -.52, .16), .66, .26, 41, 1.45); spuds(b[spudskin()], (1.0, -.62, .03), (.9, .5), 9, seed=9); b.put(); c = Bag("tanks", (-6.6, 1.9), .2)
    for i, (x, y) in enumerate([(0, 0), (.36, .08), (.72, .02), (.17, .34), (.54, .36)]): m = paint(("d9d6cd", "3f7f6a", "d9d6cd", "d9d6cd", "3f7f6a")[i], .4); c[m].lathe([(.01, .02), (.13, .02), (.155, .06), (.155, 1.02), (.12, 1.14), (.04, 1.19), (.04, 1.24), (.01, 1.24)], (x, y, 0), 24); c[alu()].lathe([(.01, 1.22), (.028, 1.22), (.028, 1.32), (.01, 1.32)], (x, y, 0), 10); c[alu()].tube([(x - .06, y, 1.29), (x + .06, y, 1.29)], .012, 6)
    for z in (.35, .85): c[dark()].box((1.08, .02, .05), (.36, -.165, z), bev=.005); c[dark()].box((1.0, .02, .05), (.36, .52, z), bev=.005)
    c.put()

def pad():                                        # slabs of baked soil under the machines
    m = Mat("slab"); p = m.pos(); c = m.mix("8a8781", "a7a39b", m.attr("var")); c = m.mix(c, SOIL, m.fit(m.noise(p, 1.1, 6., .62), .46, .66, 0., .85)); s = m.done(m.pbr(c, .93, m.bump(m.noise(p, 11., 8., .7), .015, .7), Diffuse_Roughness=.8)); h = Heap()
    for i in range(16):
        for j in range(11):
            x, y = -10.0 + i * 1.05 + .5 * (j % 2), 12.15 + j * 1.06
            if R.random() < .06 and (i in (0, 15) or j in (0, 10)): continue
            h.box((1.0, 1.0, .12), (x, y, -.018 + R.normal(0, .004)), (R.normal(0, .004), R.normal(0, .004), R.normal(0, .006)), .018)
    h.put("pad", s); b = Bag("padlights", (0, 0), 0., z=0.)
    for x in (-10.7, 6.7):
        for y in (11.9, 15.6, 19.3, 23.): b[alu()].tube([(x, y, -.1), (x, y, .52)], .03, 8); drum(b[lamp("cfe6ff", 22.)], (x, y, .52), (x, y, .60), .055, 14); drum(b[dark()], (x, y, .60), (x, y, .63), .075, 14)
    b.put()

def people():
    """Two of the staff in NASA's Z-2 suit, its arms already held as if to carry something."""
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=NASA + "z2.glb"); new = [o for o in bpy.data.objects if o not in old]; o = next(o for o in new if o.type == "MESH"); bpy.context.view_layer.update(); w = o.matrix_world.copy(); me = o.data; me.transform(w); [bpy.data.objects.remove(x) for x in new]
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); v[:, 2] -= v[:, 2].min(); me.vertices.foreach_set("co", v.ravel()); me.update()
    for (x, y), a, load in (((12.7, 13.4), .25, 1), ((-9.4, 8.0), 2.3, 0)): q = link(bpy.data.objects.new("z2", me)); q.matrix_world = Matrix.Translation((x, y, on(x, y) - .02)) @ Matrix.Rotation(a, 4, "Z"); b = Bag("load", (x, y), a); crate(b, (0, -.52, .98), 0., (.56, .36, .30), seed=60 + load); b.put()
THINGS = [pad, lander, rover, greenhouse, habitat, solar, dish, sign, flag, supplies, people]
