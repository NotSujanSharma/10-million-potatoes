class_name Clipboard extends Node3D
## The shop: a clipboard that leans on the fryer. One click on a line buys, one anywhere else picks it up (src/ui/shop.gd), one on the tape
## hangs it on a thread at the top of the screen, where it faces you. Shape, light and surfaces come from tools/clipboard.py.

signal picked

const LEAN := 32.0; const TURN := -2.5          # as in tools/clipboard.py, and so are the next lines
const SIZE := Vector3(3.20, 0.036, 1.98); const LEAF := Vector2(2.96, 1.70); const LEAF_Z := 0.085
const HOLE := Vector3(0, 0.177, -0.973)         # in the steel, for the thread
const LIGHT_HUNG := Vector3(-0.42, 0.50, -0.75); const LIGHT_LEAN := Vector3(-0.42, 0.80, -0.38)      # where the lamp stood when its light was traced
const ZOOM := 0.36        # hung up: pixels for every dot of the page
const THREAD := 92.0       # how far below the edge of the screen the hole hangs, just clear of the menu's sign
const EDGE := 12.0         # room on the right

var world: World
var slip := Slip.new()
var hung := false
var held := false          # somebody is reading it: the big one is open
var drop := 0.0            # how much of the thread has come down, 0..1
var _k := 0.0              # 0 leans on the fryer, 1 hangs
var _tw: Tween
var _vp := SubViewport.new()
var _parts: Array[MeshInstance3D] = []
var _home: Transform3D     # as it leans, in the world
var _now: Transform3D
var _tip := 0.0
var _sway := 0.0           # the thread's angle, and how fast it changes
var _swing := 0.0
var _over := false
var _t := 0.0

## What is printed on it: the page, and beside it the tabs and the tape, all in one picture.
class Slip extends Paper:
	const PAGE := Vector2(1242, 713)
	const PRINT := Vector2i(1242, 870)
	const TAPE := Rect2(884, -84, 300, 66)
	const TABS := ["stage_spud", "stage_raw", "stage_carton", "ketchup"]
	const LONG := 13           # letters a name may have; a longer one ends after its last whole word
	var kind := 0
	var up := false            # it hangs
	var hang: Callable
	var _lines: Array = []
	var _hot := -1
	func _init() -> void: super(); size = Vector2(PRINT)
	## Every line is put on the paper by hand, one after the other, and sits a hair differently: by its place, so that a new number stands where the old one did.
	func say(f: Font, t: String, x: float, y: float, s: int, k: Color, ax := 0.0) -> void:
		var r := func(n: float) -> float: return fposmod(sin(roundf(x) * 12.9898 + roundf(y) * 78.233 + n) * 43758.5453, 1.0) - 0.5
		draw_set_transform(Vector2(x + r.call(1.0) * 3.0, y + r.call(2.0) * 3.0), r.call(3.0) * 0.013); super(f, t, 0.0, 0.0, s, k, ax); draw_set_transform(Vector2.ZERO)
	func tab(k: int) -> void: kind = k; release(); Sfx.play("click")
	static func cut(n: String) -> String:
		if n.length() <= LONG: return n
		var s := ""
		for w in n.split(" "):
			if (s + " " + w).strip_edges().length() >= LONG: break
			s = (s + " " + w).strip_edges()
		return (s if s != "" else n.left(LONG - 1)) + "…"
	## 1.48K is 1.5K here, and 21.4K is 21K: the big one has it exactly.
	static func brief(v: float) -> String:
		var t := speed(v); var n := t.length(); while n > 0 and not t[n - 1].is_valid_int(): n -= 1
		if n == t.length() or not t.left(n).is_valid_float(): return t
		var x := float(t.left(n)); return (("%.1f" % x).trim_suffix(".0") if x < 9.95 else str(roundi(x))) + t.substr(n)
	func _read() -> Array:
		var l := []
		if kind == 3: for id in upgrades().slice(0, 8): l.append([id, str(Data.upgrades()[id].icon), effect(id), "$" + Game.num(price(id)), Game.cash >= price(id), true])
		else:
			for id in machines(Data.KINDS[kind]):
				var o: int = Game.owned[id]; var u := Game.unit_rate(id); l.append([id, id, cut(Data.BUILDINGS[id][1]), "$" + Game.num(price(id)), Game.cash >= price(id), o > 0, "+" + brief(u), brief(u * o) + "/s" if o else ""])
		for k in 4: l.append((upgrades() if k == 3 else machines(Data.KINDS[k])).any(func(i): return Game.cash >= price(i)))
		l.append(kind); l.append(up); return l
	## Says whether anything on it has changed.
	func stale() -> bool:
		var l := _read(); var h := under(mouse); if l == _lines and h == _hot: return false
		_lines = l; _hot = h; queue_redraw(); return true
	func _draw() -> void:
		spots = []; draw_rect(Rect2(Vector2.ZERO, PAGE), PAPER); if _lines.is_empty(): _lines = _read()
		var l := _lines.filter(func(x): return x is Array); _rows(l)
		for k in 4:
			var at := Vector2(k * 160, 724); var on := k == kind; var hot := spot(Rect2(1230, 44 + k * 158, 126, 140), tab.bind(k), "tab%d" % k)
			draw_rect(Rect2(at, Vector2(158, 144)), PAPER if on else Color("d9c8a2") if hot else Color("cbb890")); pic(Look.tex("ketchup") if k == 3 else load("res://ui/%s.webp" % TABS[k]), at + Vector2(94, 70), 92)
			if not on and _lines[l.size() + k]: draw_circle(at + Vector2(136, 22), 9.0, RED, true, -1.0, true)
		var hot := spot(TAPE, func(): hang.call(), "hang"); var q := Rect2(648, 722, 304, 70); draw_rect(q, PAPER if hot else Color("dfcfab"))
		var t := "Put back" if up else "Hang"; var w := Look.width(Look.menu_b, t, 50); var c := q.get_center(); mid(Look.menu_b, t, c.x - 22, c.y + 3, 50, INK, 0.5); var a := c + Vector2(w / 2.0 + 10, 0); var d := 1.0 if up else -1.0
		draw_line(a - Vector2(0, 17 * d), a + Vector2(0, 14 * d), INK, 6.5, true); draw_polyline(PackedVector2Array([a + Vector2(-13, 3 * d), a + Vector2(0, 17 * d), a + Vector2(13, 3 * d)]), INK, 6.5, true)
	## Two quiet columns: name and total above, price and what one more brings below. All lines share one size, so nothing jumps about.
	func _rows(l: Array) -> void:
		if l.is_empty(): mid(Look.menu, "Nothing new just now.", 621, 300, 60, INK, 0.5); mid(Look.menu, "More of a machine brings its next upgrade.", 621, 385, 46, QUIET, 0.5); return
		var few := l.size() <= 4; var ups := kind == 3; var n := maxi(3, l.size()) if few else 4; var wide := 1186.0 if few else 584.0; var h := 640.0 / n; var top := 36.0 if few else 42.0; var big := h / 160.0 * 1.12 if few else 1.0
		var ic := (146.0 if n < 4 else 117.0) if few else 112.0; var box := maxf(ic, 190.0) if few else ic + 16.0; var x := box + (34.0 if few else 22.0); var right := wide - (30.0 if few else 14.0); var gap := 20.0 * big; var p := int(67.0 * big); var q := int((57.0 if ups else 45.0) * big)
		while p > 20 and l.any(func(r): return Look.width(Look.menu_b, r[3], p) + (0.0 if ups else gap + Look.width(Look.menu_b, r[6], int(p * 0.88))) > right - x): p -= 1
		while q > 20 and l.any(func(r): return Look.width(Look.menu, r[2], q) + (gap + Look.width(Look.menu, r[7], int(q * 0.86)) if not ups and r[7] != "" else 0.0) > right - x): q -= 1
		for i in l.size():
			var r: Array = l[i]; var at := Vector2(28.0 if few or i < 4 else 634.0, top + (i if few else i % 4) * h); var m := at.y + (h - 8.0) / 2.0; var ok: bool = r[4]; var g := 37.0 * big; var low := m + g * 0.78
			if spot(Rect2(at, Vector2(wide, h)), buy.bind(r[0]) if not ups else buy.bind(true, r[0]), r[0], not ups): sheet(Rect2(at, Vector2(wide, h - 8.0)), Color(SHADE, 0.11), 16)
			pic(Look.tex(r[1]), Vector2(at.x + box / 2.0 + 6.0, m), ic, 1.0 if ok or r[5] else 0.6); mid(Look.menu, r[2], at.x + x, m - g, q, INK if ok else FADED); mid(Look.menu_b, r[3], at.x + x, low, p, RED if ok else FADED)
			if not ups: mid(Look.menu, r[7], at.x + right, m - g + 1.0, int(q * 0.86), QUIET if ok else FADED, 1.0); mid(Look.menu_b, r[6], at.x + right, low + 1.0, int(p * 0.88), INK if ok else FADED, 1.0)

func _ready() -> void:
	var tab := world.table
	var b := Basis(Vector3.UP, deg_to_rad(TURN)) * Basis(Vector3.RIGHT, deg_to_rad(LEAN)); var n := b.y; var c := Fryer.AT - Vector3(0, 0.5, 0) + Vector3(-0.975 + 0.022, 0.930, 0.725 - 0.012); var t := SIZE.y / 2.0
	var p := Vector3(3.46, sin(deg_to_rad(LEAN)) * SIZE.z / 2.0 + cos(deg_to_rad(LEAN)) * t, 0.0); p.z = c.z + (t + n.x * (c.x - p.x) + n.y * (c.y - p.y)) / n.z; _home = Transform3D(b, p + tab.position); _now = _home
	_vp.size = Slip.PRINT; _vp.disable_3d = true; _vp.msaa_2d = Viewport.MSAA_4X; _vp.render_target_update_mode = SubViewport.UPDATE_ONCE; add_child(_vp); slip.hang = hang; _vp.add_child(slip)
	_dress(tab)
	if Game.settings.hung: hung = true; _k = 1.0; drop = 1.0; slip.up = true
	_settle()

## Every part gets its surface, and all of them know both lights: how it leans and how it hangs.
func _dress(tab: Table) -> void:
	var root: Node3D = load("res://models/clipboard.glb").instantiate(); add_child(root); var paper := {"sheet_c": "sheet_c", "sheet_n": "sheet_n", "light_lean": "light_print_lean", "light_hung": "light_print_hung"}
	for q: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var m: ShaderMaterial
		match str(q.name):
			"hardboard": m = tab._mat("clip_board", {"hard_c": "hard_c", "hard_n": "hard_n", "light_lean": "light_hard_lean", "light_hung": "light_hard_hung"})
			"clip": m = tab._mat("clip_steel", {"plate_n": "plate_n", "light_lean": "light_print_lean", "light_hung": "light_print_hung", "page": _vp.get_texture()})
			"sheets": m = tab._mat("clip_paper", paper)
			_: m = tab._mat("clip_paper", paper); m.set_shader_parameter("page", _vp.get_texture()); m.set_shader_parameter("printed", true)
		m.set_shader_parameter("lamp_hung", LIGHT_HUNG.normalized()); m.set_shader_parameter("lamp_lean", (_home.basis.inverse() * LIGHT_LEAN).normalized()); q.material_override = m; _parts.append(q)

# ------------------------------------------------------------------ up on the thread and down again
func hang() -> void:
	if held or _tw and _tw.is_running(): return
	hung = not hung; Game.settings.hung = hung; slip.up = hung; slip.release(); Sfx.play("drawer", 1.15 if hung else 0.95, -7); _tw = create_tween()
	for q in _parts: q.layers = 1; q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if hung: _tw.tween_property(self, "drop", 1.0, 0.24).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN); _tw.parallel().tween_property(self, "_k", 1.0, 0.55).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT); _tw.tween_callback(func(): _swing = 0.55; Sfx.play("click", 0.8, -4))
	else: _tw.tween_property(self, "_k", 0.0, 0.5).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT); _tw.parallel().tween_property(self, "drop", 0.0, 0.35).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN).set_delay(0.2)
	_tw.tween_callback(_settle)
## The counter mirrors it only while it stands there.
func _settle() -> void:
	for q in _parts: q.layers = 1 if hung else 1 | Table.SEEN; q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if hung or str(q.name) in ["page", "sheets"] else GeometryInstance3D.SHADOW_CASTING_SETTING_ON      # paper on paper only makes noise
	world.table.look_again()
func hold(on: bool) -> void: held = on; slip.release(); slip.mouse = Vector2(-999, -999); _point(false); for q in _parts: q.visible = not on

func _px() -> float: return tan(deg_to_rad(world.cam.fov) / 2.0) * 2.0 / get_viewport().get_visible_rect().size.y      # how wide a pixel is, one metre away
## Where the thread comes over the edge of the screen.
func nail() -> Vector2: return Vector2(get_viewport().get_visible_rect().size.x - EDGE - (1356.0 - Slip.PAGE.x / 2.0) * ZOOM, 0)
## The left edge of the board as it hangs: the bulbs make room for it.
func left() -> float: return nail().x - SIZE.x / 2.0 * _dots() * ZOOM
func foot() -> float: return THREAD + (SIZE.z / 2.0 - HOLE.z) * _dots() * ZOOM if hung else 0.0
func _dots() -> float: return Slip.PAGE.x / LEAF.x
func _up() -> Transform3D:
	var cam := world.cam.global_transform; var px := _px(); var far := 1.0 / (_dots() * ZOOM * px); var vs := get_viewport().get_visible_rect().size; var turn := Basis(Vector3.FORWARD, _sway)
	var at := nail() - vs / 2.0; var h := Vector3(at.x, -at.y, 0.0) * px * far + turn * Vector3(0, -THREAD * px * far, 0) - Vector3(0, 0, far); var b := cam.basis * turn * Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN); return Transform3D(b, cam * h - b * HOLE)
## The end of the thread: in the hole while the clipboard hangs from it.
func thread_end() -> Vector2: return nail() + Vector2(0, THREAD * drop).rotated(_sway)

func _process(dt: float) -> void:
	_t += dt; if _t > 0.1: _t = 0.0; if slip.stale(): _vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	slip._hold(dt); var h := minf(dt, 0.03); _swing += (-_sway * 26.0 - _swing * (5.0 if _over else 1.7)) * h; _sway += _swing * h
	# with the pointer on the steel it tips towards you, as if a hand took hold of it
	_tip = move_toward(_tip, 1.0 if _over and slip.under(slip.mouse) < 0 else 0.0, dt * 6.0); var foot := Vector3(0, -SIZE.y / 2.0, SIZE.z / 2.0); var lean := _home * Transform3D(Basis(), foot) * Transform3D(Basis(Vector3.RIGHT, deg_to_rad(2.2 * smoothstep(0.0, 1.0, _tip))), Vector3.ZERO) * Transform3D(Basis(), -foot)
	if _k <= 0.0: _now = lean
	elif _k >= 1.0: _now = _up()
	else: _now = lean.interpolate_with(_up(), _k); _now.origin += world.cam.global_basis.z * sin(_k * PI) * 0.7
	for q in _parts: q.global_transform = _now
	world.table.lift(1.0 if held else smoothstep(0.0, 0.35, _k)); world.hero.away = _over

# ------------------------------------------------------------------ the pointer
## Whether it is on the clipboard, and where on the page.
func at(m: Vector2) -> Array:
	var cam := world.cam; var inv := (_now * Transform3D(Basis(), Vector3(0, SIZE.y / 2.0 + 0.022, LEAF_Z))).affine_inverse(); var o := inv * cam.global_position; var d := inv.basis * cam.project_ray_normal(m)
	if absf(d.y) < 0.001: return [false, Vector2.ZERO]
	var p := o - d * (o.y / d.y); var s := Vector2(p.x / LEAF.x + 0.5, p.z / LEAF.y + 0.5) * Slip.PAGE; return [s.y > -122.0 and s.y < 738.0 and s.x > -50.0 and s.x < 1292.0 or slip.under(s) >= 0, s]
## Where on the screen a spot of the page is.
func seen(s: Vector2) -> Vector2: return world.cam.unproject_position(_now * Vector3((s.x / Slip.PAGE.x - 0.5) * LEAF.x, SIZE.y / 2.0 + 0.022, (s.y / Slip.PAGE.y - 0.5) * LEAF.y + LEAF_Z))
func _point(on: bool) -> void:
	if on != _over: _over = on; Input.set_default_cursor_shape(Input.CURSOR_POINTING_HAND if on else Input.CURSOR_ARROW)
func _input(e: InputEvent) -> void:
	if e is InputEventMouseButton and not e.pressed and e.button_index == MOUSE_BUTTON_LEFT: slip.release()
	if e is InputEventMouseMotion:
		var h := at(e.position); var on: bool = h[0] and not held and not world.hero.paused and not world.hero._down and get_viewport().gui_get_hovered_control() == null
		_point(on); slip.mouse = h[1] if on else Vector2(-999, -999)
func _unhandled_input(e: InputEvent) -> void:
	if held or world.hero.paused or not (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT): return
	var h := at(e.position); if not h[0]: return
	get_viewport().set_input_as_handled(); if _tw and _tw.is_running(): return
	if not slip.press(h[1]): picked.emit()
