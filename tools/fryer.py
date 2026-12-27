"""The twin fryer and the serving ledge at the right end of the counter. What stands still is built into models/table.glb by tools/table.py, so light
bounces between it and its neighbours. What moves (basket, one stick of potato, a carton to hand over) goes into models/fryer.glb by running this file.
usage: blender -b --factory-startup -t 6 -P tools/fryer.py
Same coordinates as tools/table.py: Godot's, y up, from the middle of the counter top."""
import math, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from table import Mesh, lathe, curve, beam, grid, rot, unit, PI
FRYER = np.array([4.27, 0, 2.84]); LEDGE = np.array([6.60, 0, 2.84]); TOP = (2.54, 1.45)     # width and depth of the serving counter
TANKS = (-.455, .455); TANK = (.78, .98, .10); OIL = .80      # tank width, depth, shift to the front; oil level
BLACK, WHITE, RED, GREEN, LABEL = range(5)                                               # paints of shaders/table/plain.gdshader

def rr(w, d, r, n=5):   # rounded rectangle seen from above
    P = []
    for sx, sz, a0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
        for i in range(n + 1): a = (a0 + i / n) * PI / 2; P.append((sx * (w / 2 - r) + r * math.cos(a), sz * (d / 2 - r) + r * math.sin(a)))
    return np.array(P)
def loft(m, rings, at, tag=0, floor=False, n=5):
    """skin over rounded rectangles (w, d, corner, y). Going up it faces inwards, going down outwards: one path can line a tank, cross its lip and come down outside"""
    V = np.concatenate([np.insert(rr(w, d, r, n), 1, y, axis=1) for w, d, r, y in rings]) + at; k = 4 * (n + 1); F = grid(k, len(rings), True)
    if floor: F.append(tuple(range(k))[::-1])
    m.add(V, F, None, (tag, 0))
def rbox(m, size, r, at, turn=None, tag=0, c=None, uv=None, n=4):   # a box with rounded edges
    w, h, d = size; c = max(r, .001) if c is None else c; rings = [(w - 2 * r * (1 - math.sin(a)), d - 2 * r * (1 - math.sin(a)), max(c - r * (1 - math.sin(a)), .0008), h / 2 - r * (1 - math.cos(a))) for a in np.linspace(0, PI / 2, n)]
    rings += [(a, b, e, -y) for a, b, e, y in rings[::-1]]; V = np.concatenate([np.insert(rr(a, b, e, n), 1, y, axis=1) for a, b, e, y in rings]); k = 4 * (n + 1); F = grid(k, len(rings), True) + [tuple(range(k))[::-1], tuple(range(len(V) - k, len(V)))]
    U = uv(V) if uv else None; V = V @ (np.eye(3) if turn is None else turn).T + np.array(at); m.add(V, F, U, (tag, 0), True)
def tube(m, P, r, seg=6, tag=0, closed=False, cap=True):   # wire bent through the points of P
    P = np.array(P, float); n = len(P); T = unit((np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0)); u = unit(np.cross(T[0], [.31, .92, .24])); V = []; a = np.arange(seg) / seg * 2 * PI
    for i in range(n): u = unit(u - T[i] * (u @ T[i])); w = np.cross(T[i], u); V.append(P[i] + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) * r)
    F = grid(seg, n, True)
    if closed: F += [((n - 1) * seg + i, (n - 1) * seg + (i + 1) % seg, (i + 1) % seg, i) for i in range(seg)]
    elif cap: F += [tuple(range(seg))[::-1], tuple(range((n - 1) * seg, n * seg))]
    m.add(np.concatenate(V), F, None, (tag, 0), True)
def turned(m, prof, seg, at, axis="y", tag=0):   # something from the lathe, standing or pointing at you
    V, F, U = lathe(prof, seg); R = np.eye(3) if axis == "y" else rot((1, 0, 0), PI / 2); m.add(V @ R.T + np.array(at), F, U, (tag, 0), True)

def body():
    """returns steel, plain (bakelite, paint, label), brass, wood and the four pilot lamps"""
    import bmesh
    st, pl, br, wd, lamps = Mesh(), Mesh(), Mesh(), Mesh(), [Mesh() for _ in range(4)]; W, D, H = 1.95, 1.45, .93; at = FRYER
    # casing: the folded edge of the deck, down the walls, and in under the foot
    loft(st, [(W - .060, D - .060, .050, H), (W - .034, D - .034, .063, H - .003), (W - .012, D - .012, .074, H - .014), (W, D, .080, H - .034), (W, D, .080, .13), (W - .010, D - .010, .075, .112), (W - .07, D - .07, .06, .100), (W - .07, D - .07, .06, .05)], at)
    # deck with two openings
    P, F = [], []; bm = bmesh.new(); loops = [rr(W - .060, D - .060, .050)] + [rr(TANK[0] + .07, TANK[1] + .07, .10, 10) + [x, TANK[2]] for x in TANKS]; ed = []
    for l in loops: vs = [bm.verts.new((*p, 0)) for p in l]; ed += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]; P += list(l)
    bm.verts.index_update(); bmesh.ops.triangle_fill(bm, edges=ed, use_beauty=True); P = np.array(P)
    for f in bm.faces: q = [v.index for v in f.verts]; a, b, c = P[q[0]], P[q[1]], P[q[2]]; F.append(tuple(q) if (b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0] < 0 else tuple(q[::-1]))
    bm.free(); st.add(np.stack([P[:, 0], np.full(len(P), H), P[:, 1]], 1) + at, F, None, (0, 0))
    w, d, z = TANK
    for x in TANKS:                                                                   # tank: floor, walls, a rolled lip
        loft(st, [(w - .30, d - .30, .05, .42), (w - .10, d - .10, .07, .44), (w - .03, d - .03, .085, .52), (w, d, .09, .66), (w, d, .09, .925), (w + .004, d + .004, .092, .945), (w + .020, d + .020, .098, .955), (w + .042, d + .042, .10, .955), (w + .060, d + .060, .10, .946), (w + .070, d + .070, .10, H)], at + [x, 0, z], 0, True, 10)
    rbox(st, (W - .02, .46, .19), .030, at + [0, H + .22, -D / 2 + .105])                                       # hood at the back
    for i in range(7): rbox(pl, (.52, .013, .02), .003, at + [0, H + .12 + i * .034, -D / 2 + .196], None, BLACK)     # its louvres
    y, zz = H + .345, -D / 2 + .30; tube(st, np.array(curve([(-.90, y, zz - .11), (-.88, y, zz - .02), (-.82, y, zz), (0, y, zz), (.82, y, zz), (.88, y, zz - .02), (.90, y, zz - .11)], 6)) + at, .017, 10)      # rail the baskets hang from
    # front: control strip, dials, lamps, badge, drain tap
    f = D / 2; rbox(st, (W - .20, .30, .026), .010, at + [0, .725, f + .008], None, 0, .03); rbox(pl, (.60, .205, .022), .008, at + [0, .728, f + .026], None, LABEL, .05, lambda V: np.stack([V[:, 0] / .60 + .5, .5 - V[:, 1] / .205], 1))
    for i, x in enumerate((-.62, .62)):
        turned(st, [(.0, 0), (.112, 0), (.112, .006), (.104, .011), (0, .011)], 40, at + [x, .728, f + .020], "z"); turned(pl, [(0, .0), (.070, .0), (.075, .006), (.070, .040), (.064, .052), (.052, .058), (0, .060)], 32, at + [x, .728, f + .030], "z", BLACK)
        a0 = -.5 + i * .35; R = rot((0, 0, 1), -a0); rbox(pl, (.020, .120, .022), .005, at + [x, .728, f + .096], R, BLACK); rbox(pl, (.008, .050, .004), .001, np.array([x, .728, f + .108]) + R @ np.array([0, .030, 0]) + at, R, WHITE)
        for k in range(11): b = (k - 5) * .44; rbox(pl, (.006, .018 if k % 5 else .026, .003), .001, at + [x + .092 * math.sin(b), .728 + .092 * math.cos(b), f + .0315], rot((0, 0, 1), -b), RED if k == 8 else BLACK)
        for j in range(2):
            c = at + [x - math.copysign(.185, x), .775 - j * .095, f + .020]; turned(st, [(.0, 0), (.030, 0), (.030, .008), (.024, .013), (.020, .013), (.020, .006), (0, .006)], 20, c, "z"); turned(lamps[i * 2 + j], [(0, .006), (.0195, .006), (.0185, .016), (.013, .023), (.006, .026), (0, .0265)], 16, c, "z")
    turned(st, [(0, 0), (.046, 0), (.046, .012), (.028, .018), (.028, .075), (.036, .080), (.036, .110), (0, .110)], 20, at + [0, .265, f], "z"); tube(st, np.array(curve([(0, .265, f + .09), (0, .225, f + .10), (0, .175, f + .10)], 4)) + at, .021, 10); tube(pl, np.array([(0, .30, f + .095), (.03, .345, f + .10), (.085, .372, f + .105)]) + at, .013, 8, RED)
    for x in (-1, 1):
        for zf in (-1, 1): turned(pl, [(0, 0), (.060, 0), (.066, .010), (.058, .06), (0, .06)], 20, at + [x * (W / 2 - .15), 0, zf * (D / 2 - .15)], "y", BLACK)
    tube(pl, np.array(curve([(-.80, .10, -.70), (-.95, .06, -.74), (-1.12, .024, -.73), (-1.28, .022, -.74), (-1.36, .022, -.80), (-1.37, .020, -.89), (-1.37, -.10, -.95), (-1.37, -.45, -.94)], 6)) + at, .020, 8, BLACK)
    # ledge: painted boards, a varnished top, a bell
    w, d, h = *TOP, .50; L = LEDGE; rbox(pl, (w - .10, h, d - .08), .006, L + [0, h / 2, -.01], None, GREEN); n = 15
    for i in range(n): V, F, U = beam(h - .05, .030, (w - .06) / n, .008, 9); V = V @ rot((0, 0, 1), PI / 2).T; pl.add(V + L + [(i + .5 - n / 2) * (w - .06) / n, h / 2 + .012, d / 2 - .045], F, None, (GREEN, 0), True)
    rbox(pl, (w - .02, .055, d - .02), .008, L + [0, .028, 0], None, GREEN); top = h + .032; rbox(wd, (w + .08, .062, d + .10), .014, L + [0, h + .001, .01], None, 0, .03, lambda V: np.stack([.01 + .98 * (V[:, 0] / (w + .08) + .5), .08 + .84 * (V[:, 2] / (d + .1) + .5) + V[:, 1] * .3], 1))
    b = L + [w / 2 - .17, top, d / 2 - .17]; turned(pl, [(0, 0), (.105, 0), (.108, .006), (.098, .016), (0, .018)], 40, b, "y", BLACK); turned(br, [(0, .020), (.090, .020), (.092, .024), (.088, .042), (.074, .066), (.050, .083), (.022, .090), (.010, .091), (.010, .108), (.022, .110), (.024, .118), (.014, .125), (0, .126)], 40, b)
    return st, pl, br, wd, lamps

def basket():
    """origin in the middle of its rim"""
    m, g = Mesh(), Mesh(); W, D, H = .64, .82, .42; k = .90; c = .06
    U = [(-W / 2, 0), (-W / 2 * (1 + k) / 2, -H * .5), (-W / 2 * k, -H + c), (-W / 2 * k + c, -H), (W / 2 * k - c, -H), (W / 2 * k, -H + c), (W / 2 * (1 + k) / 2, -H * .5), (W / 2, 0)]      # a U of wire: down one wall, across the floor, up the other
    for i in range(10): z = (i + .5) / 10 - .5; tube(m, [(x, y, z * D * (1 + (k - 1) * -y / H)) for x, y in U], .0075, 5, 0, False, False)
    for i in range(8): x = (i + .5) / 8 - .5; tube(m, [(x * W * (1 + (k - 1) * -y / H), y, z * D / W) for z, y in U], .0075, 5, 0, False, False)
    for y, r in ((0, .017), (-.10, .0075), (-.20, .0075), (-.30, .0075)): s = 1 + (k - 1) * -y / H; tube(m, np.insert(rr(W * s, D * s, c), 1, y, axis=1), r, 8 if y == 0 else 5, 0, True)
    for s in (-1, 1): tube(m, curve([(s * .13, -.12, D / 2 * .975), (s * .128, .015, D / 2 + .008), (s * .122, .15, D / 2 + .014), (s * .105, .27, D / 2 + .055), (s * .065, .325, D / 2 + .15), (s * .024, .332, D / 2 + .26), (s * .020, .332, D / 2 + .36)], 6), .0135, 8)      # steeply up: down in the oil it has to clear the clip of the clipboard
    for s in (-1, 1): tube(m, curve([(s * .16, 0, -D / 2), (s * .16, .05, -D / 2 - .03), (s * .16, .055, -D / 2 - .075), (s * .16, .01, -D / 2 - .085)], 5), .0125, 8)                              # hooks for the rail
    P = curve([(0, .328, D / 2 + .30), (0, .335, D / 2 + .40), (0, .338, D / 2 + .55), (0, .334, D / 2 + .72)], 5); n = len(P); T = np.linspace(0, 1, n); V = []; seg = 14; a = np.arange(seg) / seg * 2 * PI
    for p, t in zip(P, T): r = .040 * (1 + .16 * math.sin(t * PI * 1.0) - .10 * (t > .9)) * (.55 if t in (0, 1) else 1); V.append(np.array(p) + np.stack([np.cos(a) * r * 1.12, np.sin(a) * r * .86, a * 0], 1))
    g.add(np.concatenate(V), grid(seg, n, True) + [tuple(range(seg))[::-1], tuple(range((n - 1) * seg, n * seg))], None, (RED, 0), True); return m, g

if __name__ == "__main__":
    import bpy, table
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    r = np.random.default_rng(5); w, g = basket(); s = Mesh(); table.fry(s, np.array([-.30, 0, 0]), np.array([1., 0, 0]), .60, .082, 0, r, None, 8, 8); c, f = Mesh(), Mesh(); table.carton(c, f, (0, 0, 0), .42, .56, 20, 5, 0., 40, 7, (8, 8))
    made = {"wire": w.build("wire", (.6, .6, .6), 50), "grip": g.build("grip", (.5, .1, .08), 50), "stick": s.build("stick", (.8, .5, .16), 62), "pack_card": c.build("pack_card", (.62, .20, .13), 60), "pack_fries": f.build("pack_fries", (.80, .50, .16), 62)}
    for n, x in (("stick", 6), ("pack_card", 12), ("pack_fries", 12)): made[n].location.x = x                # apart while the light is traced
    bpy.context.view_layer.update(); table.bake(list(made.values()), [])
    for o in made.values(): o.location.x = 0
    ca = made["wire"].data.color_attributes["Col"]; k = np.empty(len(ca.data) * 4, np.float32); ca.data.foreach_get("color", k); ca.data.foreach_set("color", np.maximum(k, .5))      # where wires meet the rim the light has nowhere to be measured
    print("FRYER", {n: len(o.data.polygons) for n, o in made.items()}); bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(table.ROOT, "models", "fryer.glb"), export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False, export_texcoords=True, export_vertex_color="ACTIVE", export_materials="PLACEHOLDER")
