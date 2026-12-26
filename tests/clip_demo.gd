extends "res://tests/shots.gd"
## A try-out: the shop as a clipboard on the counter. `play` to play with it, or c:<location> for pictures.
## Buying works on both; everything here is a sketch and nothing in src/ knows about it.
const INK := Color("2e1a0c")
const SOFT := Color(0.18, 0.10, 0.05, 0.62)
const RED := Color("a3301a")
const PAPER := Color("eadcbd")
var clip: Clip
var big: Big

## Something printed on paper. `spots` are the places that can be clicked.
class Sheet extends Control:
	var spots: Array = []      # [Rect2, Callable]
	var mouse := Vector2(-999, -999)
	func _init() -> void: texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	func say(f: Font, t: String, x: float, y: float, s: int, k: Color, ax := 0.0) -> void: Look.write(self, f, t, Vector2(x, y), s, k, ax)
	func sp(u: float) -> String: return Game.num(u) if u >= 1.0 else "%.2f" % u
	func line(k: int) -> Array: return Game.of_kind(Data.KINDS[k]).filter(func(i): return Game.b_visible(i))
	func ups() -> Array:
		var l: Array = Data.upgrades().keys().filter(func(i): return Game.up_available(i)); l.sort_custom(func(a, b): return Data.upgrades()[a].cost < Data.upgrades()[b].cost); return l
	func price(id: String) -> float: return Game.cost(id) if Data.BUILDINGS.has(id) else float(Data.upgrades()[id].cost)
	func can(id: String) -> bool: return Game.cash >= price(id)
	func pic(t: Texture2D, c: Vector2, s: float, on: bool) -> void:
		draw_texture_rect(t, Rect2(c - Vector2(s, s) / 2 + Vector2(0, s * 0.05), Vector2(s, s)), false, Color(0, 0, 0, 0.22)); draw_texture_rect(t, Rect2(c - Vector2(s, s) / 2, Vector2(s, s)), false, Color.WHITE if on else Color(0.72, 0.66, 0.58, 0.72))
	func spot(q: Rect2, cb: Callable, shade := true) -> void:
		spots.append([q, cb])
		if shade and q.has_point(mouse): var b := StyleBoxFlat.new(); b.bg_color = Color(0.45, 0.24, 0.06, 0.13); b.set_corner_radius_all(8); draw_style_box(b, q)
	func buy(id: String) -> void:
		var ok: bool = Game.buy(id, 1) if Data.BUILDINGS.has(id) else Game.buy_upgrade(id)
		Sfx.play("buy" if ok else "deny", randf_range(0.95, 1.08), -5); queue_redraw()
	func press(at: Vector2) -> bool:
		for i in range(spots.size() - 1, -1, -1):
			if (spots[i][0] as Rect2).has_point(at): (spots[i][1] as Callable).call(); return true
		return false
	func effect(id: String) -> String:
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

## The sheet on the counter: one line of machines on the left, upgrades on the right.
class Small extends Sheet:
	const S := Vector2(1080, 620)
	const STAGE := ["stage_spud", "stage_raw", "stage_carton"]
	const WORDS := ["Peeling", "Frying", "Selling"]
	var kind := 0
	func _draw() -> void:
		spots = []; draw_rect(Rect2(Vector2.ZERO, S), PAPER)
		for i in 9: draw_line(Vector2(18, 92 + i * 64), Vector2(S.x - 18, 92 + i * 64), Color(0.45, 0.30, 0.14, 0.20), 2.0)
		draw_line(Vector2(636, 22), Vector2(636, S.y - 18), Color(0.45, 0.30, 0.14, 0.35), 2.0)
		for k in 3:
			var q := Rect2(16 + k * 82, 10, 78, 74); spot(q, func() -> void: kind = k; Sfx.play("click"); queue_redraw(), k != kind); var on := k == kind
			if on: draw_rect(Rect2(q.position.x + 6, 82, 66, 7), RED)
			draw_texture_rect(load("res://ui/%s.webp" % STAGE[k]), Rect2(q.get_center() - Vector2(31, 33), Vector2(62, 62)), false, Color.WHITE if on else Color(1, 1, 1, 0.50))
			if not on and line(k).any(can): draw_circle(q.position + Vector2(70, 13), 8.0, RED, true, -1.0, true)
		for h: Array in [["each/s", 366.0], ["total/s", 482.0], ["price", 622.0]]: say(Look.semi, h[0], h[1], 74, 28, SOFT, 1.0)
		say(Look.display, "Upgrades", 660, 72, 34, INK)
		var l := line(kind)
		for i in l.size():
			var id: String = l[i]; var y := 92.0 + i * 64.0; var ok := can(id); var ink := INK if ok else SOFT; var o: int = Game.owned[id]; var u := Game.unit_rate(id)
			spot(Rect2(14, y + 2, 616, 60), buy.bind(id)); pic(Look.tex(id), Vector2(54, y + 32), 62, ok or o > 0); if o > 0: say(Look.bold, "×%d" % o, 92, y + 44, 33, ink)
			say(Look.bold, "+" + sp(u), 366, y + 45, 38, ink, 1.0); say(Look.semi, sp(u * o) if o > 0 else "–", 482, y + 45, 38, Color(ink, 0.72 * ink.a), 1.0); say(Look.bold, "$" + Game.num(price(id)), 622, y + 45, 38, RED if ok else SOFT, 1.0)
		l = ups()
		for i in mini(l.size(), 8):
			var id: String = l[i]; var y := 92.0 + i * 64.0; var ok := can(id); spot(Rect2(644, y + 2, 424, 60), buy.bind(id)); pic(Look.tex(Data.upgrades()[id].icon), Vector2(680, y + 32), 60, ok)
			say(Look.semi, effect(id), 718, y + 44, 35, INK if ok else SOFT); say(Look.bold, "$" + Game.num(price(id)), 1062, y + 45, 38, RED if ok else SOFT, 1.0)

## The clipboard itself, on the counter.
class Clip extends Node3D:
	signal lifted
	const SIZE := Vector2(2.72, 1.80)
	const LEAF := Vector2(2.52, 1.447)
	const LEAN := 28.0
	var main: Node
	var sheet := Small.new()
	var _vp := SubViewport.new()
	var _leaf := MeshInstance3D.new()
	var _t := 0.0
	var _rise := 0.0
	var _over := false
	func _init(m: Node) -> void: main = m
	func _ready() -> void:
		position = Vector3(3.05, 0.5, 4.31); rotation = Vector3(deg_to_rad(LEAN), deg_to_rad(-1.0), 0); position.y += sin(deg_to_rad(LEAN)) * SIZE.y / 2.0 + 0.01
		_vp.size = Vector2i(Small.S); _vp.disable_3d = true; _vp.msaa_2d = Viewport.MSAA_4X; _vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(_vp); sheet.size = Small.S; _vp.add_child(sheet)
		var tab: Table = main.world.table
		var wood := MeshInstance3D.new(); wood.mesh = _slab(SIZE, 0.05, 0.09); var m: ShaderMaterial = (tab.parts.ledge as MeshInstance3D).material_override.duplicate(); wood.material_override = m; wood.layers = 3; add_child(wood)
		var foot := MeshInstance3D.new(); var fb := BoxMesh.new(); fb.size = Vector3(2.0, 0.62, 0.05); foot.mesh = fb; foot.position = Vector3(0, -0.30, -SIZE.y / 2 + 0.24); foot.material_override = m; add_child(foot)
		for i in 3:      # a few sheets, not quite straight
			var n := _leaf if i == 2 else MeshInstance3D.new(); var pl := PlaneMesh.new(); pl.size = LEAF; n.mesh = pl; n.position = Vector3(0, 0.029 + i * 0.004, 0.12); n.rotation.y = [0.013, -0.009, 0.0][i]; add_child(n)
			var s := ShaderMaterial.new(); s.shader = Shader.new(); s.shader.code = PRINT; s.set_shader_parameter("page", _vp.get_texture() if i == 2 else null); s.set_shader_parameter("blank", i < 2); n.material_override = s
		var steel: Material = (tab.parts.steel as MeshInstance3D).material_override
		for b: Array in [[Vector3(0.92, 0.035, 0.20), Vector3(0, 0.055, -0.77)], [Vector3(0.70, 0.09, 0.09), Vector3(0, 0.10, -0.84)]]: var q := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = b[0]; q.mesh = bm; q.position = b[1]; q.material_override = steel; q.layers = 3; add_child(q)
		var roll := MeshInstance3D.new(); var cy := CylinderMesh.new(); cy.top_radius = 0.045; cy.bottom_radius = 0.045; cy.height = 0.98; roll.mesh = cy; roll.rotation.z = PI / 2; roll.position = Vector3(0, 0.075, -0.675); roll.material_override = steel; roll.layers = 3; add_child(roll)
	func _slab(s: Vector2, h: float, r: float) -> ArrayMesh:
		var pts: Array[Vector2] = []
		for c in 4:
			for i in 9: var a := (c + i / 8.0) * PI / 2; pts.append(Vector2((s.x / 2 - r) * [1, -1, -1, 1][c], (s.y / 2 - r) * [1, 1, -1, -1][c]) + Vector2(cos(a), sin(a)) * r)
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); st.set_color(Color(0.62, 0.62, 0.62)); var put := func(p: Vector2, y: float, n: Vector3) -> void: st.set_normal(n); st.set_uv(Vector2(0.17 + 0.60 * (p.x / s.x + 0.5), 0.22 + 0.44 * (p.y / s.y + 0.5))); st.add_vertex(Vector3(p.x, y, p.y))
		for i in pts.size():
			var a := pts[i]; var b := pts[(i + 1) % pts.size()]; for p: Vector2 in [Vector2.ZERO, a, b]: put.call(p, h / 2, Vector3.UP)
			var n2 := ((a + b) / 2).normalized(); var n := Vector3(n2.x, 0, n2.y); for e: Array in [[a, 1], [a, -1], [b, 1], [b, 1], [a, -1], [b, -1]]: put.call(e[0], h / 2 * e[1], n)
		st.generate_tangents(); return st.commit()
	## Where on the sheet the pointer is, and whether it is on the clipboard at all.
	func at(m: Vector2) -> Array:
		var cam: Camera3D = main.world.cam; var inv := _leaf.global_transform.affine_inverse(); var o := inv * cam.global_position; var d := inv.basis * World.ray(cam, m)
		if absf(d.y) < 0.001: return [false, Vector2.ZERO]
		var p := o - d * (o.y / d.y); return [absf(p.x) < SIZE.x / 2 and p.z > -SIZE.y / 2 - 0.14 and p.z < SIZE.y / 2 - 0.1, Vector2(p.x / LEAF.x + 0.5, p.z / LEAF.y + 0.5) * Small.S]
	func free_() -> bool: return visible and main.hud.title == null and not main.hud.modals.is_open()
	func _unhandled_input(e: InputEvent) -> void:
		if not free_(): return
		if e is InputEventMouseMotion:
			var h := at(e.position); sheet.mouse = h[1] if h[0] else Vector2(-999, -999); _over = h[0] and h[1].y < 0.0
			if h[0]: Input.set_default_cursor_shape(Input.CURSOR_POINTING_HAND)
			elif Input.get_current_cursor_shape() == Input.CURSOR_POINTING_HAND: Input.set_default_cursor_shape(Input.CURSOR_ARROW)
		elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			var h := at(e.position); if not h[0]: return
			get_viewport().set_input_as_handled(); if not sheet.press(h[1]): lifted.emit()
	func _process(dt: float) -> void:
		_t += dt; if _t > 0.05: _t = 0.0; sheet.queue_redraw()
		_rise = move_toward(_rise, 1.0 if _over else 0.0, dt * 6.0); rotation.x = deg_to_rad(LEAN + 2.5 * _rise)
	const PRINT := "shader_type spatial;\n#include \"res://shaders/table/table.gdshaderinc\"\nuniform sampler2D page : source_color, repeat_disable, filter_linear; uniform bool blank = false;\nvoid vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }\nvoid fragment() {\n	vec3 c = vec3(0.79, 0.69, 0.49);\n	if (!blank) { c = vec3(0.0); vec2 dx = dFdx(UV), dy = dFdy(UV); for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) c += texture(page, UV + dx * (float(i) - 1.5) * 0.23 + dy * (float(j) - 1.5) * 0.23).rgb; c /= 16.0; }\n	ALBEDO = c * vec3(0.42, 0.38, 0.32); ROUGHNESS = 0.95; SPECULAR = 0.15; EMISSION = c * vec3(0.36, 0.33, 0.265); v_sss = 0.0;\n	IN_THE_YARD(0.9, 1.0)\n}\n"

## Picked up: the whole shop on one big sheet, with the other sheets behind it.
class Big extends Sheet:
	const S := Vector2(1420, 836)
	const TABS := ["Shop", "Franchise", "Spuds", "Awards"]
	var main: Node
	var page := 0
	var k := 0.0
	var _tw: Tween
	var _from := Vector2(1040, 800)
	var _wood: Texture2D = load("res://shaders/table/board_c.png")
	var _pins: Array = []
	func _init(m: Node) -> void: super(); main = m; visible = false; mouse_filter = Control.MOUSE_FILTER_STOP; set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); for i in Data.ACHIEVEMENTS.size(): _pins.append(Parts.Pin.new(i))
	func _exit_tree() -> void: for p in _pins: p.free()
	func show_(on: bool, from: Vector2) -> void:
		if _tw: _tw.kill()
		_from = from; visible = true; Sfx.play("drawer", 1.0 if on else 0.9, -5); _tw = create_tween(); _tw.tween_property(self, "k", 1.0 if on else 0.0, 0.32 if on else 0.22).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		if not on: _tw.tween_callback(func() -> void: visible = false)
	func _xf() -> Transform2D: var z := lerpf(0.30, 1.0, k); return Transform2D(0.0, Vector2(z, z), 0.0, _from.lerp(size / 2 + Vector2(0, 8), k) - S * z / 2)
	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouse: mouse = _xf().affine_inverse() * e.position
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			if not press(mouse) and not Rect2(Vector2.ZERO, S).has_point(mouse): main.get_parent().put_down()
	func _process(_dt: float) -> void: if visible: queue_redraw()
	func round_(q: Rect2, c: Color, r := 8, sh := 0) -> void: var b := StyleBoxFlat.new(); b.bg_color = c; b.set_corner_radius_all(r); b.anti_aliasing = true; b.shadow_color = Color(0, 0, 0, 0.45); b.shadow_size = sh; b.shadow_offset = Vector2(0, sh * 0.4); draw_style_box(b, q)
	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.015, 0.01, 0.58 * k)); draw_set_transform_matrix(_xf()); spots = []
		for i in 4:      # dividers that stick out on the right
			var q := Rect2(S.x - 30, 120 + i * 128, 62, 118); var on := i == page; round_(q, PAPER if on else Color("c9b48a"), 10, 8); draw_set_transform_matrix(_xf() * Transform2D(PI / 2, q.position + Vector2(45, q.size.y / 2))); say(Look.display, TABS[i], 0, 6, 19, RED if on else INK, 0.5); draw_set_transform_matrix(_xf()); spot(q, func() -> void: page = i; Sfx.play("click"), not on)
		round_(Rect2(Vector2.ZERO, S), Color("5e3a1c"), 22, 26); draw_texture_rect_region(_wood, Rect2(10, 10, S.x - 20, S.y - 20), Rect2(Vector2(20, 60), Vector2(_wood.get_size().x - 40, _wood.get_size().y * 0.8)), Color(0.86, 0.72, 0.58))
		draw_set_transform_matrix(_xf() * Transform2D(-0.006, Vector2(2, 6))); round_(Rect2(26, 40, S.x - 52, S.y - 62), Color("d8c79f"), 3, 8); draw_set_transform_matrix(_xf()); round_(Rect2(26, 40, S.x - 52, S.y - 62), PAPER, 3, 6)
		[shop, franchise, dex, awards][page].call()
		round_(Rect2(S.x / 2 - 150, 6, 300, 44), Color("8f979a"), 9, 9); round_(Rect2(S.x / 2 - 146, 9, 292, 18), Color("c9d0d2"), 7); round_(Rect2(S.x / 2 - 60, -16, 120, 34), Color("a7afb2"), 12, 5); draw_circle(Vector2(S.x / 2, 0), 7, Color("3a332c"), true, -1.0, true)
		var x := Rect2(S.x - 74, 52, 38, 38); spot(x, func() -> void: main.get_parent().put_down()); for s: float in [-1.0, 1.0]: draw_line(x.get_center() + Vector2(-9, -9 * s), x.get_center() + Vector2(9, 9 * s), INK, 3.0, true)
	func shop() -> void:
		var x0 := 50.0
		for g in 3:
			var x := x0 + g * 232.0; say(Look.display, Small.WORDS[g], x, 92, 23, INK); say(Look.bold, "%s/s" % sp(Game.eff(Data.KINDS[g])), x + 212, 92, 17, SOFT, 1.0); draw_line(Vector2(x, 102), Vector2(x + 214, 102), Color(INK, 0.35), 1.5)
			var l := line(g)
			for i in l.size():
				var id: String = l[i]; var y := 108.0 + i * 85.0; var ok := can(id); var o: int = Game.owned[id]; var u := Game.unit_rate(id); spot(Rect2(x - 6, y + 2, 226, 81), buy.bind(id)); pic(Look.tex(id), Vector2(x + 30, y + 42), 64, ok or o > 0)
				say(Look.bold, Data.BUILDINGS[id][1], x + 68, y + 24, 16, INK); say(Look.semi, sp(u) + " each", x + 68, y + 45, 16, SOFT); if o > 0: say(Look.bold, sp(u * o) + "/s", x + 214, y + 45, 16, INK, 1.0); say(Look.semi, "×%d" % o, x + 214, y + 69, 16, SOFT, 1.0)
				say(Look.display, "$" + Game.num(price(id)), x + 68, y + 69, 18, RED if ok else SOFT)
		draw_line(Vector2(752, 70), Vector2(752, S.y - 40), Color(INK, 0.25), 1.5); say(Look.display, "Upgrades", 776, 92, 23, INK); draw_line(Vector2(776, 102), Vector2(1370, 102), Color(INK, 0.35), 1.5)
		var l2 := ups()
		for i in mini(l2.size(), 16):
			var id: String = l2[i]; var d: Dictionary = Data.upgrades()[id]; var x := 776.0 + (i % 2) * 302.0; var y := 108.0 + (i >> 1) * 85.0; var ok := can(id); spot(Rect2(x - 6, y + 2, 298, 81), buy.bind(id)); pic(Look.tex(d.icon), Vector2(x + 30, y + 42), 60, ok)
			say(Look.bold, d.name, x + 68, y + 22, 16, INK); draw_multiline_string(Look.text_f, Vector2(x + 68, y + 39), d.desc, HORIZONTAL_ALIGNMENT_LEFT, 222, 13, 2, SOFT); say(Look.display, "$" + Game.num(price(id)), x + 68, y + 76, 18, RED if ok else SOFT)
	func franchise() -> void:
		var g := Game.prestige_gain(); draw_texture_rect(Look.tex("star"), Rect2(56, 84, 110, 110), false); say(Look.display, "%d Golden Spud%s" % [Game.spud_points, "" if Game.spud_points == 1 else "s"], 186, 132, 34, INK); say(Look.semi, "%d earned so far" % Game.spud_total, 188, 162, 19, SOFT)
		draw_multiline_string(Look.text_f, Vector2(58, 232), "Sell this business and start a bigger one. Cash, machines and upgrades go. Your potato count, location, Spud-dex, awards and perks stay.", HORIZONTAL_ALIGNMENT_LEFT, 380, 19, -1, INK)
		var q := Rect2(58, 372, 380, 60); round_(q, RED if g > 0 else Color("b9a684"), 8, 4); say(Look.display, "New franchise: +%d" % g if g > 0 else "Not ready yet", q.get_center().x, q.get_center().y + 8, 22, PAPER, 0.5); if g > 0: spot(q, func() -> void: main.hud.modals.prestige(), false)
		say(Look.semi, "Next Golden Spud at $%s earned." % Game.num(Game.prestige_next()), 58, 466, 18, SOFT); say(Look.semi, "You are at $%s." % Game.num(Game.run_earned), 58, 490, 18, SOFT)
		say(Look.display, "Perks", 500, 100, 26, INK); var at := func(d: Array) -> Vector2: return Vector2(608 + d[3] * 212, 186 + d[4] * 160)
		for id in Data.PERKS: var d: Array = Data.PERKS[id]; if d[5] != "": draw_line(at.call(Data.PERKS[d[5]]), at.call(d), RED if Game.perk(d[5]) > 0 else Color(INK, 0.25), 5.0, true)
		for id in Data.PERKS:
			var d: Array = Data.PERKS[id]; var c: Vector2 = at.call(d); var cost := Game.perk_cost(id); var open := Game.perk_open(id); var ok: bool = open and cost >= 0 and Game.spud_points >= cost
			draw_circle(c, 38, INK if open else Color("b9a684"), true, -1.0, true); draw_circle(c, 35, Color("f6ecd2") if open else Color("d9c9a3"), true, -1.0, true); pic(Look.tex(Shop.PerkMap.ICON[id]), c, 50, open)
			round_(Rect2(c.x - 84, c.y + 41, 168, 44), PAPER, 4); say(Look.bold, d[0], c.x, c.y + 58, 15, INK if open else SOFT, 0.5); say(Look.bold, "Yours" if cost < 0 else "%d Golden Spud%s" % [cost, "" if cost == 1 else "s"], c.x, c.y + 78, 15, RED if ok else SOFT, 0.5); spot(Rect2(c.x - 90, c.y - 42, 180, 130), func() -> void: Sfx.play("achieve" if Game.buy_perk(id) else "deny"))
	func dex() -> void:
		say(Look.display, "Spud-dex", 58, 100, 28, INK); say(Look.semi, "%d of %d found. Each star raises fry prices by 2%%, now +%d%%." % [Game.spuds.size(), Data.SPUDS.size(), Game.star_count() * 2], 58, 130, 18, SOFT); var i := 0
		for id in Data.SPUDS:
			var c := Vector2(165 + (i % 6) * 214, 236 + int(i / 6.0) * 214); var got: bool = Game.spuds.get(id, 0) > 0; i += 1; draw_circle(c, 70, Color("f6ecd2") if got else Color("d9c9a3"), true, -1.0, true); draw_texture_rect(Look.tex("spud_" + id), Rect2(c - Vector2(56, 56), Vector2(112, 112)), false, Color.WHITE if got else Color(0.2, 0.12, 0.05, 0.35))
			say(Look.bold, Data.SPUDS[id][0] if got else "Not found yet", c.x, c.y + 93, 18, INK if got else SOFT, 0.5); if got: for s in 4: draw_texture_rect(Look.glyph("star" if s < Game.stars(id) else "star_o"), Rect2(c.x - 34 + s * 17, c.y + 100, 15, 15), false, RED if s < Game.stars(id) else SOFT)
	func awards() -> void:
		say(Look.display, "Awards", 58, 100, 28, INK); say(Look.semi, "%d of %d earned. Each one raises fry prices by 1%%." % [Game.ach.size(), Data.ACHIEVEMENTS.size()], 58, 130, 18, SOFT)
		for i in Data.ACHIEVEMENTS.size():
			var c := Vector2(122 + (i % 10) * 130, 196 + int(i / 10.0) * 128); var on := Game.ach_has(i); draw_circle(c, 36, Color("a8762a") if on else Color("c4b189"), true, -1.0, true); draw_circle(c, 32, _pins[i].face if on else Color("d9c9a3"), true, -1.0, true); draw_texture_rect(_pins[i].pic, Rect2(c - Vector2(18, 18), Vector2(36, 36)), false, Color.WHITE if on else Color(INK, 0.35)); draw_multiline_string(Look.semi, c + Vector2(-60, 54), Data.ACHIEVEMENTS[i][2], HORIZONTAL_ALIGNMENT_CENTER, 120, 14, 2, INK if on else SOFT)

func attach() -> void:
	clip = Clip.new(main); main.world.add_child(clip); big = Big.new(main); main.hud.root.add_child(big); main.hud.root.move_child(big, main.hud.modals.get_index()); clip.lifted.connect(pick_up); main.hud._sign.visible = false
func middle() -> Vector2: return main.world.cam.unproject_position(clip.global_position)
func pick_up() -> void: if big.k < 0.5: big.show_(true, middle()); clip.visible = false
func put_down() -> void:
	big.show_(false, middle()); await get_tree().create_timer(0.2).timeout; clip.visible = big.k < 0.5
func _input(e: InputEvent) -> void:
	if clip == null or not (e is InputEventKey and e.pressed and not e.echo) or main.hud.title != null or main.hud.modals.is_open(): return
	if e.keycode in [KEY_B, KEY_TAB] or (e.keycode == KEY_ESCAPE and big.visible):
		get_viewport().set_input_as_handled(); if big.visible: put_down()
		else: pick_up()
func _ready() -> void:
	if not OS.get_cmdline_user_args().has("play"): await super(); return
	main = load("res://main.tscn").instantiate(); add_child(main); await wait(12); attach()
func shot(j: String) -> void:
	var p := j.split(":"); if clip == null: attach()
	if p[0] == "test": await check(); return
	if p[0] != "c": await super(j); return
	var e := int(p[1]); state(e); if e >= 2: Game.earn(3e7); Game.spud_points = 7; Game.cash = [77.0, 1100.0, 3.2e4, 1.68e5, 2e6, 5e7, 3e8][e]
	await wait(50); clip.sheet.mouse = Vector2(300, 190); await wait(8); await snap(j)
	if p.size() > 2:
		pick_up(); await wait(4); await snap(j + ":mid"); await wait(40)
		for q in 4: big.page = q; await wait(5); await snap(j + ":" + str(q))
		big.page = 0; put_down(); await wait(40)

## Where on the screen a spot of the small sheet is.
func seen(at: Vector2) -> Vector2: return main.world.cam.unproject_position(clip._leaf.global_transform * Vector3((at.x / Small.S.x - 0.5) * Clip.LEAF.x, 0, (at.y / Small.S.y - 0.5) * Clip.LEAF.y))
func push(at: Vector2, down: bool) -> void: var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_LEFT; e.pressed = down; e.position = at; e.global_position = at; get_viewport().push_input(e, true)
func tap(at: Vector2) -> void: push(at, true); await wait(3); push(at, false); await wait(6)
func say_(good: bool, t: String) -> void: print("SHOT %s %s" % ["ok  " if good else "FAIL", t])
func check() -> void:
	state(1); Game.cash = 1e5; await wait(40); var n: int = Game.owned.timmy; await tap(seen(Vector2(300, 124))); say_(Game.owned.timmy == n + 1, "a click on Timmy's line hires one")
	var u: int = Game.ups.size(); await tap(seen(Vector2(850, 124))); say_(Game.ups.size() == u + 1, "a click on an upgrade buys it")
	await tap(seen(Vector2(56 + 82, 46))); say_(clip.sheet.kind == 1, "the fries open the frying sheet"); n = Game.owned.pan; await tap(seen(Vector2(300, 124))); say_(Game.owned.pan == n + 1, "and the pan can be bought there")
	var had: String = str(Game.owned) + str(Game.ups); push(main.world.hero.screen_pos(), true); await wait(2)
	for i in 40: var e := InputEventMouseMotion.new(); e.position = main.world.hero.screen_pos().lerp(seen(Vector2(900, 400)), i / 39.0); e.global_position = e.position; e.button_mask = MOUSE_BUTTON_MASK_LEFT; get_viewport().push_input(e, true); await wait(1)
	push(seen(Vector2(900, 400)), false); await wait(5); say_(had == str(Game.owned) + str(Game.ups) and not big.visible, "a peeling stroke that slides over it buys nothing")
	await tap(seen(Vector2(540, -45))); await wait(40); say_(big.visible and big.k > 0.99 and not clip.visible, "a click on the clip picks it up")
	n = Game.owned.timmy; await tap(big._xf() * Vector2(150, 150)); say_(Game.owned.timmy == n + 1, "buying works on the big one"); await tap(big._xf() * Vector2(big.S.x + 15, 300)); say_(big.page == 1, "its tabs turn the page")
	await tap(big._xf() * Vector2(big.S.x - 55, 71)); await wait(40); say_(not big.visible and clip.visible, "the cross puts it down")
