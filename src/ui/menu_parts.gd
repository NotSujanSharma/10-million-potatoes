class_name MenuParts
## What lies on the main menu's red card: fries that can be pulled out and bitten, salt, a sticker that always has another one under it,
## and the peeler that takes the whole picture away. Pictures: tools/menu.py and tools/menu_grade.py.

static var _pics := {}
static func pic(n: String) -> Texture2D:
	if not _pics.has(n): _pics[n] = load("res://ui/menu/%s" % n)
	return _pics[n]
static func image(n: String, size: Vector2) -> TextureRect:
	var t := TextureRect.new(); t.texture = pic(n); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_SCALE; t.size = size
	t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS; t.mouse_filter = Control.MOUSE_FILTER_IGNORE; return t
static func material(n: String) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/menu/%s.gdshader" % n); m.set_shader_parameter("noise_tex", Look.noise); return m

## One fry. Its origin is where it leaves the carton, `reach` how far its tip is from there; `slide` is added to that and moves on a spring.
class Fry extends Button:
	signal pointed
	const LONG := 1100.0; const TALL := 180.0; const HIGH := 124.0
	var reach: float; var turn: float
	var goal := 0.0; var slide := 0.0; var _v := 0.0
	var _tilt := 0.0; var _w := 0.0
	var lit := false; var _heat := 0.0; var _t := 0.0
	var _pic: TextureRect; var _shade: TextureRect; var _mat: ShaderMaterial
	var _mouse := Vector2.INF; var _eaten := 0.0
	func _init(picture: int, y: float, reach_: float, degrees: float, word := "", big := 1.0) -> void:
		reach = reach_; turn = deg_to_rad(degrees); slide = -reach - 260.0; goal = slide; scale = Vector2.ONE * big
		position = Vector2(470, y - HIGH / 2); pivot_offset = Vector2(0, HIGH / 2); size = Vector2(reach, HIGH); rotation = turn
		for s in ["normal", "hover", "pressed", "disabled", "focus", "hover_pressed"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
		_shade = MenuParts.image("fry%d_shade.png" % picture, Vector2(1220, 300)); _shade.modulate = Color(0.18, 0.0, 0.0, 0.62); _shade.material = MenuParts.material("shade"); add_child(_shade)
		_pic = MenuParts.image("fry%d.webp" % picture, Vector2(LONG, TALL)); add_child(_pic)
		_mat = MenuParts.material("fry"); _pic.material = _mat; _mat.set_shader_parameter("size", Vector2(LONG, TALL))
		if word == "": focus_mode = Control.FOCUS_NONE; mouse_filter = Control.MOUSE_FILTER_IGNORE; _mat.set_shader_parameter("bright", 0.86); _mat.set_shader_parameter("word_at", Vector4(-9e3, 0, 1, 1))
		else:
			focus_mode = Control.FOCUS_ALL; mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
			_mat.set_shader_parameter("word", MenuParts.pic("word_%s.png" % word)); _mat.set_shader_parameter("word_at", Vector4(LONG - reach + 104.0, 37, 480, 100))
	func _gui_input(e: InputEvent) -> void:      # only a mouse that really moves chooses: a fry that slides under a resting one does not
		if e is InputEventMouseMotion:
			if _mouse != Vector2.INF and _mouse.distance_to(e.global_position) > 0.5: pointed.emit()
			_mouse = e.global_position
	func tip() -> Vector2: return get_global_transform() * Vector2(reach + slide - 8.0 - _eaten, HIGH / 2)
	func knock(push: float, spin: float) -> void: _v += push; _w += spin
	func bite(part: float) -> void:
		_eaten = part
		for m in [_mat, _shade.material]: m.set_shader_parameter("eaten", part)
		knock(-760, randf_range(-0.5, 0.5))
	func _process(dt: float) -> void:
		_t += dt; dt = minf(dt, 0.05)
		for i in 4:
			var h := dt / 4.0
			_v += ((goal - slide) * 210.0 - _v * 17.0) * h; slide += _v * h
			_w += (-_tilt * 190.0 - _w * 11.0) * h; _tilt += _w * h
		rotation = turn + _tilt; size.x = maxf(20.0, reach + slide)
		_pic.position = Vector2(reach + slide - LONG, (HIGH - TALL) / 2); var up := clampf(slide / 118.0, 0.0, 1.3) if lit else 0.0
		_shade.position = _pic.position + Vector2(-60 + 5 + 7 * up, -60 + 17 + 12 * up).rotated(-rotation); _shade.modulate.a = 0.62 - 0.12 * up
		_heat = move_toward(_heat, (0.34 + 0.10 * sin(_t * 2.3)) if lit else 0.0, dt * (1.5 if lit else 2.2)); _mat.set_shader_parameter("heat", _heat)
		if goal > -50.0 and _pic.material and focus_mode == Control.FOCUS_ALL: _mat.set_shader_parameter("bright", 1.0 + 0.07 * up)
	func light(on: bool) -> void:
		if on and not lit: _heat = 1.0
		lit = on

## Salt on the card, and crumbs over everything. Grains fall, skid, and get out of the way of the mouse.
class Grains extends Control:
	const COLS := [Color(1, 1, 1), Color(0.96, 0.95, 0.93), Color(0.90, 0.88, 0.86)]
	var g: Array[Dictionary] = []
	var brush := false
	var _mouse := Vector2.INF
	func _init(brush_: bool) -> void: brush = brush_; mouse_filter = Control.MOUSE_FILTER_IGNORE
	func drop(at: Vector2, v: Vector2, high: float, big: float, col: Color, life := INF) -> void:
		g.append({"p": at, "v": v, "z": high, "vz": 0.0, "a": randf() * TAU, "w": randf_range(-9, 9), "s": big, "c": col, "t": life, "f": _shape(life < INF)}); set_process(true)
	func _shape(crumb: bool) -> PackedVector2Array:      # salt is a cube, a crumb is anything
		var n := 7 if crumb else 4; var o := PackedVector2Array(); var flat := randf_range(0.55, 1.0)
		for i in n: var a := TAU * (i + randf_range(-0.12, 0.12)) / n; var r := randf_range(0.65, 1.25) if crumb else 1.25; o.append(Vector2(cos(a) * r, sin(a) * r * flat))
		return o
	func sprinkle(n: int, w: float, h: float) -> void:
		for i in n:
			var x := clampf(randfn(0.74, 0.21), 0.30, 1.02); drop(Vector2(x * w, clampf(randfn(0.5, 0.30), 0.0, 1.0) * h), Vector2(randf_range(-20, 60), randf_range(-20, 20)), randf_range(160, 620), randf_range(1.0, 2.6), COLS.pick_random())
	func crumbs(at: Vector2, n: int) -> void:
		for i in n: drop(at + Vector2(randf_range(-20, 6), randf_range(-46, 46)), Vector2(randf_range(60, 620), randf_range(-330, 330)), randf_range(6, 70), randf_range(1.5, 6.0), [Color("e9b13a"), Color("f7dc8c"), Color("fff0b8"), Color("b9691c")].pick_random(), randf_range(0.5, 1.1))
	func sweep() -> void:
		for q in g: q.v += Vector2(randf_range(1500, 3000), randf_range(-260, 260)); q.t = minf(q.t, randf_range(0.5, 0.8))
		set_process(true)
	func _process(dt: float) -> void:
		dt = minf(dt, 0.05); var m := get_local_mouse_position(); var mv := (m - _mouse) / maxf(dt, 0.001) if _mouse != Vector2.INF else Vector2.ZERO; _mouse = m; var moved := false
		var push := brush and mv.length() > 30.0
		for q in g:
			if push and q.z <= 0.0:
				var o: Vector2 = q.p - m; var d := o.length()
				if d < 44.0: q.v += (o / maxf(d, 1.0) * 160.0 + mv.limit_length(900.0) * 0.45) * (1.0 - d / 44.0); q.w = randf_range(-14, 14)
			if q.t < INF: q.t -= dt
			if q.z > 0.0:
				q.vz -= 1700.0 * dt; q.z += q.vz * dt; moved = true
				if q.z <= 0.0:
					if q.vz < -160.0: q.z = 0.01; q.vz *= -0.26; q.v += Vector2(randf_range(-50, 50), randf_range(-50, 50))
					else: q.z = 0.0; q.vz = 0.0
			if q.v.length_squared() > 4.0 or q.z > 0.0:
				q.p += q.v * dt; q.a += q.w * dt; moved = true
				if q.z <= 0.0: q.v *= exp(-6.5 * dt); q.w *= exp(-6.5 * dt)
			else: q.v = Vector2.ZERO
			if q.t < INF: moved = true
		if moved:
			g = g.filter(func(q): return q.t > 0.0); queue_redraw()
	func _draw() -> void:
		for q in g:
			var f: float = clampf(q.t * 4.0, 0.0, 1.0); var s: float = q.s * (1.0 + q.z * 0.0016)
			draw_set_transform(q.p + Vector2(1.2, 1.8) + Vector2(0.30, 0.42) * q.z, q.a, Vector2(s, s)); draw_colored_polygon(q.f, Color(0.16, 0, 0, 0.42 * f / (1.0 + q.z * 0.02)))
			draw_set_transform(q.p, q.a, Vector2(s, s)); draw_colored_polygon(q.f, Color(q.c.darkened(0.16), f))
			draw_set_transform(q.p + Vector2(-0.22, -0.26) * s, q.a, Vector2(s, s) * 0.72); draw_colored_polygon(q.f, Color(q.c, f))      # the side the lamp is on

## The game's name on the carton. Peel it off: there is one more.
class Sticker extends Button:
	signal peeled
	const LOOKS := [["fff3dc", "c4201b"], ["ffc233", "7a1410"], ["7a1410", "ffd98a"], ["f7f1e4", "2c6b4a"], ["ffb3a0", "8c1a14"]]
	var _on: Control; var _next: Control; var _m: Array[ShaderMaterial] = []
	var _i := 0; var fold := 0.0; var _t := 0.0; var _busy := false
	func _init(d: float) -> void:
		size = Vector2(d, d); pivot_offset = size / 2; focus_mode = Control.FOCUS_NONE; mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND; set_meta("say", "One More Peel")
		for s in ["normal", "hover", "pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
		for i in 2:
			var t := MenuParts.image("sticker.png", size * 2.0); t.position = -size / 2; t.material = MenuParts.material("sticker"); add_child(t); _m.append(t.material)
		_paint(); pressed.connect(peel)
	func _has_point(p: Vector2) -> bool: return p.distance_to(size / 2) < size.x * 0.47
	func _paint() -> void:
		for i in 2: var l: Array = LOOKS[(_i + 1 - i) % LOOKS.size()]; _m[i].set_shader_parameter("paper", Color(l[0])); _m[i].set_shader_parameter("ink", Color(l[1]))
	func _process(dt: float) -> void:
		_t += dt
		if not _busy: fold = lerpf(fold, 0.52 if is_hovered() else 0.125 + 0.016 * sin(_t * 1.7), 1.0 - exp(-dt * 9.0))
		_m[1].set_shader_parameter("fold", fold)
	func peel() -> void:
		if _busy: return
		_busy = true; Sfx.play("strip", 1.35, -4)
		var tw := create_tween(); tw.tween_property(self, "fold", 2.02, 0.46).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
		tw.tween_callback(func(): _i += 1; fold = 0.0; _paint(); _busy = false; Sfx.play("pop", 1.2, -8); peeled.emit())

## Takes a picture of what is on the screen off the game in three strokes.
class PeelAway extends TextureRect:
	signal done
	var t := 0.0
	var _tool: Sprite2D; var _k := -1
	func _init(shot: Texture2D) -> void:
		texture = shot; expand_mode = TextureRect.EXPAND_IGNORE_SIZE; stretch_mode = TextureRect.STRETCH_SCALE; mouse_filter = Control.MOUSE_FILTER_STOP; material = MenuParts.material("peel_away")
		_tool = Sprite2D.new(); _tool.texture = MenuParts.pic("peeler.webp"); _tool.centered = false; _tool.offset = Vector2(-338, -1172); _tool.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS; add_child(_tool)
	func _process(dt: float) -> void:
		t += minf(dt, 0.04) / 0.43
		if t >= 3.0: done.emit(); queue_free(); return
		var k := int(t); var x := t - k; x = lerpf(x, x * x * (3.0 - 2.0 * x), 0.55); var m: ShaderMaterial = material
		if k != _k: _k = k; Sfx.play("strip", [1.0, 1.12, 0.94][k])
		m.set_shader_parameter("size", size); m.set_shader_parameter("t", k + x)
		var lean := -0.07; var l := 0.5 * (size.x * cos(lean) + size.y * absf(sin(lean))) + 150.0; var h := 0.5 * (size.y * cos(lean) + size.x * absf(sin(lean))) + 6.0; var way := 1.0 if k % 2 == 0 else -1.0
		_tool.position = size / 2 + Vector2(way * (lerpf(-l, l, x) + 30.0), -h + (k + 0.5) * h * 2.0 / 3.0).rotated(lean); _tool.rotation = lean + way * PI / 2 + 0.03 * sin(t * 21.0); _tool.scale = Vector2.ONE * (h * 2.0 / 3.0) / 560.0
