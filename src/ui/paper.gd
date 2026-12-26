class_name Paper extends Control
## A sheet you can buy from: what the small and the big clipboard share. A page notes down its spots while it draws; pressing one calls it.

const INK := Color("2a170a")
const QUIET := Color("6b553f")
const FADED := Color("79654f")      # what you cannot afford yet
const RED := Color("a3301a")        # and what you can
const PAPER := Color("eadcbd")      # no ink: whatever is drawn darker than this is printed on the sheet (shaders/table/clip_paper.gdshader, shaders/ink.gdshader)
const SHADE := Color(0.45, 0.24, 0.06)

var spots: Array = []               # [place, what to do, whether holding it goes on, name]
var mouse := Vector2(-999, -999)
var _held: Callable
var _hold_t := 0.0

func _init() -> void: texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

# ------------------------------------------------------------------ the pointer
## what() for a plain spot, what(first) for one that goes on while it is held down.
func spot(q: Rect2, what: Callable, name_ := "", hold := false) -> bool: spots.append([q, what, hold, name_]); return q.has_point(mouse)
func under(at: Vector2) -> int:
	for i in range(spots.size() - 1, -1, -1): if (spots[i][0] as Rect2).has_point(at): return i
	return -1
func place(name_: String) -> Vector2:
	for s in spots: if s[3] == name_: return (s[0] as Rect2).get_center()
	return Vector2(-999, -999)
func press(at: Vector2) -> bool:
	var i := under(at); if i < 0: return false
	var what: Callable = spots[i][1]
	if spots[i][2]: _held = what; _hold_t = 0.38; what.call(true)
	else: what.call()
	return true
func release() -> void: _held = Callable()
func _hold(dt: float) -> void:
	if not _held.is_valid(): return
	_hold_t -= dt; if _hold_t <= 0.0: _hold_t = 0.07; _held.call(false)

func buy(first: bool, id: String, n := 1) -> void:
	var ok: bool = Game.b_visible(id) and Game.buy(id, n) if Data.BUILDINGS.has(id) else Game.buy_upgrade(id)
	if ok: Sfx.play("buy", randf_range(0.95, 1.08), -5)
	elif first: Sfx.play("deny", 1.0, -6)

# ------------------------------------------------------------------ what there is
static func machines(kind: String) -> Array: return Game.of_kind(kind).filter(func(i): return Game.b_visible(i))
static func upgrades() -> Array:
	var l: Array = Data.upgrades().keys().filter(func(i): return Game.up_available(i)); l.sort_custom(func(a, b): return Data.upgrades()[a].cost < Data.upgrades()[b].cost); return l
static func price(id: String) -> float: return Game.cost(id) if Data.BUILDINGS.has(id) else float(Data.upgrades()[id].cost)
static func speed(v: float) -> String: return Game.num(v) if v >= 1.0 else "%.2f" % v
## What an upgrade does, in a word or two.
static func effect(id: String) -> String:
	var d: Dictionary = Data.upgrades()[id]
	match str(d.type):
		"building": return "×2 speed"
		"price": return "+%d%% price" % roundi((d.value - 1.0) * 100.0)
		"yield": return "+%d portion" % int(d.value)
		"brush": return "+%d%% wider" % roundi((d.value - 1.0) * 100.0)
		"hand": return "×2 by hand"
		"lead": return "+%ss crew" % str(d.value)
		"all": return "+%d%% speed" % roundi((d.value - 1.0) * 100.0)
	return "new skill"

# ------------------------------------------------------------------ drawing
func say(f: Font, t: String, x: float, y: float, s: int, k: Color, ax := 0.0) -> void: Look.write(self, f, t, Vector2(x, y), s, k, ax)
## The same with y in the middle of the line instead of on its base.
func mid(f: Font, t: String, x: float, y: float, s: int, k: Color, ax := 0.0) -> void: say(f, t, x, y + (f.get_ascent(s) - f.get_descent(s)) / 2.0, s, k, ax)
static func fit(f: Font, t: String, s: int, room: float) -> int:
	while s > 9 and Look.width(f, t, s) > room: s -= 1
	return s
## Text broken into lines no wider than w: the font's own are too far apart for small print.
static func lines(f: Font, t: String, s: int, w: float) -> PackedStringArray:
	var out := PackedStringArray([""])
	for q in t.split(" "):
		var i := out.size() - 1; var one := (out[i] + " " + q).strip_edges()
		if out[i] != "" and Look.width(f, one, s) > w: out.append(q)
		else: out[i] = one
	return out
func pic(t: Texture2D, c: Vector2, s: float, a := 1.0) -> void:
	draw_texture_rect(t, Rect2(c - Vector2(s, s) / 2.0, Vector2(s, s)), false, Color(1, 1, 1, a))
func sheet(q: Rect2, c: Color, r := 8, sh := 0) -> void: var b := StyleBoxFlat.new(); b.bg_color = c; b.set_corner_radius_all(r); b.anti_aliasing = true; b.shadow_color = Color(0, 0, 0, 0.45); b.shadow_size = sh; b.shadow_offset = Vector2(0, sh * 0.4); draw_style_box(b, q)
