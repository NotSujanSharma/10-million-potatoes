class_name Parts
## The shop's fittings, one class each. All of them draw themselves; none of them know about the economy.

## The way to ten million: a string of bulbs across the top of the scene. The big ones are the locations, the small ones lie on the way between
## two of them, and each lights up as the potatoes get there. Under it the count, rolling. The bulbs are photographs (tools/bulbs.py).
## Where you are and when you move on is only said while the mouse is there.
class Lights extends Control:
	const N := 18                         # bulbs after the first; every third is a big one
	const TOP := 97.0                    # base line of the count
	const FS := 38
	var value := 0.0
	var stop := 0                         # current location
	var part := 0.0                       # progress to the next one
	var here := ""
	var there := ""
	var span := 640.0                     # as wide as there is room
	var night := false
	var _shown := 0.0
	var _speed := 0.0
	var _t := 0.0
	var _now := 0                         # whole potatoes on show: the crew peels fractions, but nobody wants to see half a figure
	var _was := {}                        # place -> the figure that is just leaving
	var _flip := {}                       # place -> how much of its turn is left, 1 to 0
	var _heat := PackedFloat32Array()     # how hot each filament is
	var _flash := PackedFloat32Array()
	var _wide := 640.0
	var _tell := 0.0
	var _mouse := Vector2(-999, -999)
	var _haze := GradientTexture2D.new()
	var _glow := Control.new()
	var _pics := {}
	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE; texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		custom_minimum_size = Vector2(640, 112); _heat.resize(N + 1); _flash.resize(N + 1)
		for k in ["big", "small", "big_lit", "small_lit"]: _pics[k] = load("res://ui/bulb_%s.png" % k)
		var g := Gradient.new(); g.offsets = [0.0, 0.3, 0.5, 0.75, 1.0]; g.colors = [Color(0.030, 0.022, 0.014, 0.80), Color(0.030, 0.022, 0.014, 0.66), Color(0.030, 0.022, 0.014, 0.40), Color(0.030, 0.022, 0.014, 0.08), Color(0.030, 0.022, 0.014, 0.0)]
		_haze.gradient = g; _haze.width = 256; _haze.height = 256; _haze.fill = GradientTexture2D.FILL_RADIAL; _haze.fill_from = Vector2(0.5, 0.5); _haze.fill_to = Vector2(1.0, 0.5)
		var m := CanvasItemMaterial.new(); m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD; _glow.material = m; _glow.show_behind_parent = false; _glow.mouse_filter = Control.MOUSE_FILTER_IGNORE; _glow.draw.connect(_light); add_child(_glow)
	func jump(v: float) -> void: value = v; _shown = v; _speed = 0.0; _now = int(v + 0.001); _flip.clear(); for i in N + 1: _heat[i] = _want(i)
	func put(s: int, p: float) -> void: stop = s; part = p
	func _want(i: int) -> float:         # the next one in the row begins to glow while you are on the way to it
		var at := (stop + clampf(part, 0.0, 1.0)) / 6.0 * N + 0.001
		return 1.0 if at >= i else 0.30 * pow(clampf(at - i + 1.0, 0.0, 1.0), 1.5)
	func _process(dt: float) -> void:
		_t += dt; var old := _shown; _shown = lerpf(_shown, value, 1.0 - exp(-dt * 9.0)); if value - _shown < 0.004: _shown = value
		_speed = lerpf(_speed, (_shown - old) / maxf(dt, 0.001), 0.2); _wide = lerpf(_wide, span, 1.0 - exp(-dt * 10.0))
		_turn(int(minf(_shown + 0.001, 1e15)), dt)
		for i in N + 1:
			var w := _want(i); if w == 1.0 and _heat[i] < 0.5 and _flash[i] < 0.01: _flash[i] = 1.0
			_heat[i] = lerpf(_heat[i], w, 1.0 - exp(-dt * (7.0 if w > _heat[i] else 4.0))); _flash[i] = move_toward(_flash[i], 0.0, dt * 0.7)
		var m := _mouse; var on := absf(m.x - size.x / 2.0) < _wide / 2.0 and m.y > -4.0 and m.y < TOP + 14.0 and not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
		_tell = move_toward(_tell, 1.0 if on and here != "" else 0.0, dt * 6.0); queue_redraw(); _glow.queue_redraw()
	func _input(e: InputEvent) -> void: if e is InputEventMouseMotion: _mouse = make_input_local(e).position
	func _notification(what: int) -> void: if what == NOTIFICATION_WM_MOUSE_EXIT: _mouse = Vector2(-999, -999)
	func _line(k: float) -> Vector2: return Vector2(size.x / 2.0 + (k - 0.5) * _wide, -7.0 + 25.0 * 4.0 * k * (1.0 - k) + sin(_t * 0.7 + k * 5.0) * 0.8)
	## Every bulb hangs from the wire by itself and swings a little in the wind.
	func _hang(c: Control, i: int, lit: bool) -> void:
		var big := i % 3 == 0; var name_ := "big" if big else "small"; var u := 0.128 if big else 0.125; var hook := Vector2(130, 27) if big else Vector2(90, 25); var k := lerpf(0.03, 0.97, i / float(N))
		c.draw_set_transform(_line(k) + Vector2(0, 1), sin(_t * 1.25 + i * 1.9) * 0.035 + sin(_t * 0.43 + k * 4.0) * 0.03, Vector2(u, u))
		if not lit: c.draw_texture(_pics[name_], -hook, Color(0.62, 0.62, 0.70) if night else Color.WHITE); return
		var h := _heat[i] * (0.965 + 0.035 * sin(_t * 9.0 + i * 2.7) * sin(_t * 3.7 + i)) + _flash[i] * 0.55
		if h > 0.01: c.draw_texture(_pics[name_ + "_lit"], -hook - Vector2(220, 220), Color(h, pow(h, 1.35), pow(h, 1.9)))      # a filament that is not hot yet is red
	func _light() -> void:
		for i in N + 1: _hang(_glow, i, true)
		_glow.draw_set_transform(Vector2.ZERO)
	func _draw() -> void:
		var c := size.x / 2.0; var grow := _tell * _tell * (3.0 - 2.0 * _tell); draw_texture_rect(_haze, Rect2(c - 300.0, -84.0, 600.0, 270.0 + 50.0 * grow), false)
		var wire := PackedVector2Array(); for i in 49: wire.append(_line(i / 48.0))
		draw_polyline(wire, Color(0.035, 0.032, 0.03), 3.0, true); var top := PackedVector2Array(); for p in wire: top.append(p - Vector2(0, 0.8))
		draw_polyline(top, Color(0.42, 0.38, 0.33, 0.55), 0.9, true)
		for i in N + 1: _hang(self, i, false)
		draw_set_transform(Vector2.ZERO); _count(c)
		if grow > 0.01: Look.write(self, Look.semi, here, Vector2(c, TOP + 23.0), 18, Color(Look.CHIP, grow), 0.5, 6, Color(0.05, 0.035, 0.02, 0.7 * grow)); Look.write(self, Look.medium, there, Vector2(c, TOP + 42.0), 17, Color(Look.TEXT, grow), 0.5, 6, Color(0.05, 0.035, 0.02, 0.7 * grow))
	## A figure flips over in a moment and then stands still. Those that change faster than one can read just change.
	func _turn(to: int, dt: float) -> void:
		for k in _flip.keys(): _flip[k] -= dt / 0.14; if _flip[k] <= 0.0: _flip.erase(k)
		if to == _now: return
		var a := str(_now).reverse(); var b := str(to).reverse()
		for k in b.length(): if k >= a.length() or a[k] != b[k]: if _speed / pow(10.0, k) < 5.0 and k < a.length(): _was[k] = a[k]; _flip[k] = 1.0
		_now = to
	func _count(c: float) -> void:
		var t := str(_now); var n := t.length(); var cw := Look.width(Look.display, "0", FS); var gap := Look.width(Look.display, ",", FS); var x := c - (n * cw + ((n - 1) / 3) * gap) / 2.0
		for i in n:
			var place := n - 1 - i; var f: float = 1.0 - _flip.get(place, 0.0); f = f * f * (3.0 - 2.0 * f)
			if f < 1.0: _figure(_was[place], Vector2(x + cw / 2.0, TOP - f * 13.0), 1.0 - f)
			_figure(t[i], Vector2(x + cw / 2.0, TOP + (1.0 - f) * 13.0), f); x += cw
			if place > 0 and place % 3 == 0: _figure(",", Vector2(x + gap / 2.0, TOP), 1.0); x += gap
	func _figure(t: String, at: Vector2, a: float) -> void: Look.write(self, Look.display, t, at, FS, Color(Look.TEXT, a), 0.5, 8, Color(0.05, 0.035, 0.02, 0.6 * a))

## News on a potato peel: it unrolls from the edge of the screen, can be read for a while, rolls up again and drops. The peel is a photograph
## of a long strip and of the roll at its end in 24 positions of one turn (tools/scroll.py), so the roll really rolls.
## It is kept darker, smaller and calmer than it could be: the potato on the board is what one should look at.
class Scroll extends Control:
	const PX := 192.0                     # dots of the photographs for the breadth of a peel
	const ROUND := PX * TAU * 0.27        # as many dots pass in one turn
	const MOST := 280.0                   # as wide as writing gets
	const INK := Color("331a04")
	const OPEN := 0.8
	const SHUT := 0.6
	const DROP := 0.45
	var night := false
	var _head := ""
	var _lines: PackedStringArray = []
	var _pic: Texture2D
	var _plain := false                   # a sign that is written on in the same ink
	var _fs := 19
	var _tall := 60.0
	var _full := 0.0
	var _stay := 3.0
	var _t := 0.0
	var _from := 0.0                      # which piece of the long strip this is
	var _words := Control.new()
	static var _strip: Texture2D = load("res://ui/scroll.webp")
	static var _roll: Texture2D = load("res://ui/scroll_roll.webp")
	func _init(head: String, sub: String, ic: String, stay: float) -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE; texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS; _head = head; _stay = stay
		if ic.begins_with("pin:"): var p := Pin.new(int(ic.substr(4))); _pic = p.pic; p.free(); _plain = true
		else: _pic = Look.tex(ic)
		while _fs > 14 and Look.width(Look.display, head, _fs) > MOST: _fs -= 1
		_lines = _fold(sub); _tall = 68.0 if _lines.size() > 1 else 53.0; var w := Look.width(Look.display, head, _fs)
		for l in _lines: w = maxf(w, Look.width(Look.semi, l, 14))
		_full = 58.0 + w + 28.0; custom_minimum_size = Vector2(0, _tall + 6.0); _from = randf() * maxf(0.0, _strip.get_width() - _full / _scale() - 8.0)
		_words.mouse_filter = Control.MOUSE_FILTER_IGNORE; _words.clip_contents = true; _words.draw.connect(_write); add_child(_words)
	static func _fold(t: String) -> PackedStringArray:      # in two lines of about the same length if one is too long
		if t == "": return []
		if Look.width(Look.semi, t, 14) <= MOST: return [t]
		var words := t.split(" "); var best := 0; var least := INF
		for i in range(1, words.size()): var w := maxf(Look.width(Look.semi, " ".join(words.slice(0, i)), 14), Look.width(Look.semi, " ".join(words.slice(i)), 14)); if w < least: least = w; best = i
		return [" ".join(words.slice(0, best)), " ".join(words.slice(best))]
	func _scale() -> float: return _tall / 172.0
	func life() -> float: return OPEN + _stay + SHUT + DROP
	func _process(dt: float) -> void:
		_t += dt; if _t >= life(): queue_free(); return
		var gone := clampf((_t - life() + DROP) / DROP, 0.0, 1.0); custom_minimum_size.y = (_tall + 6.0) * (1.0 - smoothstep(0.35, 1.0, gone)); queue_redraw(); _words.queue_redraw()
	func _reach() -> float:               # how far it is open
		if _t < OPEN: var u := _t / OPEN; return _full * (1.0 - pow(1.0 - u, 3.0))
		var u := clampf((_t - OPEN - _stay) / SHUT, 0.0, 1.0); return lerpf(_full, 38.0, u * u * (3.0 - 2.0 * u))
	func _draw() -> void:
		var k := _scale(); var x := _reach(); var gone := maxf(0.0, _t - life() + DROP); var left := -get_global_rect().position.x / maxf(0.001, get_global_transform().get_scale().x); var y := _tall / 2.0; var dim := Color(0.66, 0.59, 0.55) if night else Color(0.80, 0.72, 0.62)
		var dots := x / k; var i := int(fposmod((_from + dots) / ROUND, 1.0) * 24.0); var fat := lerpf(1.30, 1.0, clampf(x / _full, 0.0, 1.0)); var part := Rect2((i % 12) * 192.0 + 41.0, (i / 12) * 240.0, 151.0, 240.0)
		for pass_ in 2:
			var c := Color(0, 0, 0, 0.30) if pass_ == 0 else dim; var o := Vector2(3, 6) if pass_ == 0 else Vector2.ZERO
			if gone <= 0.0: draw_set_transform(Vector2(left, y) + o); draw_texture_rect_region(_strip, Rect2(0, -120.0 * k, x, 240.0 * k), Rect2(_from, 0, dots, 240), c); draw_set_transform(Vector2(left + x, y) + o)
			else: c.a *= 1.0 - smoothstep(0.1, 1.0, gone / DROP); draw_set_transform(Vector2(left + x + gone * 60.0, y + gone * gone * 700.0) + o, gone * 1.5)
			draw_texture_rect_region(_roll, Rect2(-55.0 * k * fat, -120.0 * k, 151.0 * k * fat, 240.0 * k), part, c)
		draw_set_transform(Vector2.ZERO); _words.position = Vector2(left, 0); _words.size = Vector2(maxf(0.0, x - 52.0 * k * fat), _tall); _words.visible = gone <= 0.0
	func _write() -> void:
		var y := _tall / 2.0; var low := 0.0 if _lines.is_empty() else 8.5 * _lines.size(); var s := 29.0 if _plain else 36.0; _words.draw_texture_rect(_pic, Rect2(31.0 - s / 2.0, y - s / 2.0, s, s), false, INK if _plain else Color(0.88, 0.86, 0.84))
		Look.write(_words, Look.display, _head, Vector2(58, y + _fs * 0.36 - low), _fs, INK)
		for i in _lines.size(): Look.write(_words, Look.semi, _lines[i], Vector2(59, y + 21.5 - low + i * 15.0 - (1.0 if _lines.size() == 1 else 0.0)), 14, Color(INK, 0.9))

## The soft dark corner behind the money and the stages (shaders/corner.gdshader). It grows with what is written on it.
class Corner extends ColorRect:
	var purse: Purse
	var _wide := 0.0
	func _init(p: Purse) -> void:
		purse = p; mouse_filter = Control.MOUSE_FILTER_IGNORE
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/corner.gdshader"); m.set_shader_parameter("noise_tex", Look.noise); material = m
	func _process(dt: float) -> void:
		var need := maxf(560.0, purse.reach * 1.42)
		_wide = need if _wide == 0.0 else lerpf(_wide, need, 1.0 - exp(-dt * 3.0))
		var s := Vector2(_wide, (purse.custom_minimum_size.y + 24.0) * 2.15)
		if not size.is_equal_approx(s): size = s; (material as ShaderMaterial).set_shader_parameter("size", s)

## Money and the way a potato goes, on nothing but a soft shadow in the corner (Corner): a potato, raw sticks, a carton of fries
## (photographed by tools/stages.py), joined by a tube that is thin and red where the work is slow. What runs along it runs as fast
## as the stage works. With the mouse on it, it also says what a portion pays and how much waits at each stage.
class Purse extends Control:
	const X := 22.0
	const TOP := 73.0
	const MORE := 24.0         # everything moves down this much while the price of a portion is shown
	const REST := 104.0        # room for the stages below the money
	const LINE := 20.0         # and for what waits at them
	const AT := [47.0, 153.0, 259.0]
	const SIZE := [51.0, 48.0, 52.0]
	const SPEED := 18
	const SOFT := Color(0.05, 0.035, 0.02, 0.8)
	const HOT := Color("ff8a66")
	var cash := "$0"
	var per_sec := ""
	var per_portion := ""
	var portions := ""
	var rows := [{}, {}, {}]   # kind, speed, rate, share, slow, own, waiting, mine
	var reach := 0.0           # how far to the right anything is written
	var _tell := 0.0           # prices and queues are only there while the mouse is on the panel
	var _mouse := Vector2(-999, -999)
	var _t := 0.0
	var _share := [0.0, 0.0, 0.0]
	var _run := [0.0, 0.0]     # how far the beads in each tube have come
	var _hand := Look.glyph("hand")
	var _pics := [load("res://ui/stage_spud.webp"), load("res://ui/stage_raw.webp"), load("res://ui/stage_carton.webp")]
	var _tube: Texture2D = load("res://ui/stage_tube.webp")
	var _tube_slow: Texture2D = load("res://ui/stage_tube_slow.webp")
	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		custom_minimum_size = Vector2(286, TOP + REST)
	func _process(dt: float) -> void:
		_t += dt; var on := _mouse.x > 0.0 and _mouse.x < maxf(reach, 300.0) + 8.0 and _mouse.y > 0.0 and _mouse.y < custom_minimum_size.y and not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
		_tell = move_toward(_tell, float(on), dt * 6.0); var tall := TOP + REST + (MORE + LINE) * smoothstep(0.0, 1.0, _tell); if custom_minimum_size.y != tall: custom_minimum_size.y = tall
		for i in 3: if not rows[i].is_empty(): _share[i] = lerpf(_share[i], clampf(rows[i].share, 0.0, 1.0), 1.0 - exp(-dt * 7.0))
		for i in 2: if not rows[i].is_empty() and rows[i].rate > 0.0: _run[i] = fposmod(_run[i] + dt * minf(75.0, 9.0 + 7.0 * log(1.0 + rows[i].rate)), 13.0)
		queue_redraw()
	func _input(e: InputEvent) -> void: if e is InputEventMouseMotion: _mouse = make_input_local(e).position
	func _notification(what: int) -> void: if what == NOTIFICATION_WM_MOUSE_EXIT: _mouse = Vector2(-999, -999)
	func _draw() -> void:
		Look.write(self, Look.display, cash, Vector2(X, 56), 50, Look.TEXT, 0.0, 12, SOFT)
		var w := ceilf(Look.width(Look.display, cash, 50) / 12.0) * 12.0      # in steps, so that running figures do not push it about
		Look.write(self, Look.bold, per_sec, Vector2(X + w + 10, 56), 23, Look.CHIP, 0.0, 8, SOFT); reach = maxf(X + w + 10 + Look.width(Look.bold, per_sec, 23), AT[2] + 45.0)
		var grow := smoothstep(0.0, 1.0, _tell)
		if grow > 0.01:
			var x := X + 1.0; var y := 72.0 + 9.0 * grow; var dark := Color(SOFT, SOFT.a * grow); var more := "(" + portions + " per"; var w1 := Look.width(Look.semi, per_portion, 18) + 7.0; var w2 := Look.width(Look.semi, more, 17) + 4.0
			Look.write(self, Look.semi, per_portion, Vector2(x, y), 18, Color(Look.TEXT, grow), 0.0, 7, dark); Look.write(self, Look.semi, more, Vector2(x + w1, y), 17, Color(Look.PAPER_LO, grow), 0.0, 7, dark)
			draw_texture_rect(_pics[0], Rect2(x + w1 + w2, y - 18, 24, 24), false, Color(1, 1, 1, grow)); Look.write(self, Look.semi, ")", Vector2(x + w1 + w2 + 26, y), 17, Color(Look.PAPER_LO, grow), 0.0, 7, dark)
		var mid := TOP + 27.0 + MORE * grow
		for i in 2: if not rows[i].is_empty(): _pipe(i, rows[i], mid)
		for i in 3: if not rows[i].is_empty(): _stage(i, rows[i], mid, grow)
	func _pipe(i: int, r: Dictionary, y: float) -> void:
		var a: float = AT[i]; var b: float = AT[i + 1]; var h := lerpf(3.5, 11.0, _share[i])
		for k in 4: draw_line(Vector2(a, y + 5), Vector2(b, y + 5), Color(0, 0, 0, 0.10), h + 2.0 + k * 3.0, true)
		draw_texture_rect(_tube_slow if r.slow else _tube, Rect2(a, y - h / 2.0, b - a, h), false, Color(0.92, 0.88, 0.84))
		if r.rate <= 0.0: return
		var x: float = a + 16.0 + _run[i]
		while x < b - 14.0: draw_circle(Vector2(x, y), minf(h * 0.32, 2.8), Color(1, 0.95, 0.8, 0.95), true, -1.0, true); x += 13.0
	func _stage(i: int, r: Dictionary, y: float, grow: float) -> void:
		var hop := absf(sin(_t * 4.2)) * 4.0 if r.mine > 0 else 0.0      # cartons that wait for you to serve them
		var x: float = AT[i]; var s: float = SIZE[i]; var pic: Texture2D = _pics[i]
		for k in 5: var g := s + k * 2.0; draw_texture_rect(pic, Rect2(Vector2(x + 2.5, y + 4.5) - Vector2(g, g) / 2.0, Vector2(g, g)), false, Color(0, 0, 0, 0.13))
		draw_texture_rect(pic, Rect2(Vector2(x, y - hop) - Vector2(s, s) / 2.0, Vector2(s, s)), false)
		var hot: Color = HOT if r.slow else Look.CHIP if r.own else Look.TEXT; var low: Color = hot if r.slow or r.own else Look.PAPER_LO
		if r.own:
			for d in [Vector2(-1.5, 0), Vector2(1.5, 0), Vector2(0, -1.5), Vector2(0, 2)]: draw_texture_rect(_hand, Rect2(Vector2(x - 10, y + 29) + d, Vector2(20, 20)), false, SOFT)
			draw_texture_rect(_hand, Rect2(x - 10, y + 29, 20, 20), false, Look.CHIP)
		else: Look.write(self, Look.display, r.speed, Vector2(x, y + 45), SPEED, hot, 0.5, 7, SOFT)
		Look.write(self, Look.semi, "slowest" if r.slow and grow < 0.5 else Data.KIND_NAMES[r.kind], Vector2(x, y + 62), 15, low, 0.5, 6, SOFT)
		if grow > 0.01 and i > 0: Look.write(self, Look.semi, Game.num(floorf(r.waiting)) + " waiting", Vector2(x, y + 62 + LINE * grow), 15, Color(Look.TEXT, grow), 0.5, 6, Color(SOFT, SOFT.a * grow))

## How warm your hands are: a thin glass tube that fills with light.
class Heat extends Meter:
	func _draw() -> void:
		var h := size.y; var y := h / 2.0; var a := Vector2(y, y); var b := Vector2(size.x - y, y); var f := Vector2(lerpf(a.x, b.x, clampf(value, 0.0, 1.0)), y)
		for l in [[h, Color(0, 0, 0, 0.45)], [h - 2.0, Color("4a3a26")], [h - 3.5, Color("1d150c")]]: draw_line(a, b, l[1], l[0]); draw_circle(a, l[0] / 2.0, l[1], true, -1.0, true); draw_circle(b, l[0] / 2.0, l[1], true, -1.0, true)
		if value > 0.01:
			for l in [[h + 5.0, Color(1.0, 0.6, 0.15, 0.10)], [h + 1.0, Color(1.0, 0.6, 0.15, 0.16)], [h - 3.5, Color("e8962a")], [h - 6.0, Color("ffdf96")]]: draw_line(a, f, l[1], l[0]); draw_circle(a, l[0] / 2.0, l[1], true, -1.0, true); draw_circle(f, l[0] / 2.0, l[1], true, -1.0, true)


## What a visitor says who has a special order (world/visitor.gd): first the wish and two buttons, then only how far it is.
class Speech extends Control:
	const INK := Color("331a04")
	const UNIT := {"sell": "portions", "peel": "potatoes", "hand": "by hand", "speedy": "Speedy Peels"}
	var on := false
	var night := false
	var tip := Vector2(140, 420)      # the head it comes from
	var _k := 0.0
	var _o := {}                      # the order, still readable while the bubble closes
	var _have := 0.0
	var _yes: Button
	var _no: Button
	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE; visible = false
		_yes = _key("Take it", func(): Game.accept_order(), Look.CHIP, INK); _no = _key("No thanks", func(): Game.decline_order(), Color(INK, 0.0), Color(INK, 0.85))
	func _key(t: String, cb: Callable, c: Color, ink: Color) -> Button:
		var b := Look.button(t, cb, Look.QUIET_INK, 16); add_child(b)
		for q in [["normal", c], ["hover", c.lightened(0.14) if c.a > 0.0 else Color(INK, 0.14)], ["pressed", c.darkened(0.2) if c.a > 0.0 else Color(INK, 0.22)]]: var f := StyleBoxFlat.new(); f.bg_color = q[1]; f.set_corner_radius_all(7); f.set_content_margin_all(3); f.anti_aliasing = true; b.add_theme_stylebox_override(q[0], f)
		for q in ["font_color", "font_hover_color", "font_pressed_color"]: b.add_theme_color_override(q, ink)
		b.add_theme_font_override("font", Look.bold); return b
	func _process(dt: float) -> void:
		if not Game.order.is_empty() and on:
			if _o.is_empty() or _o.active != Game.order.active or _o.who != Game.order.who: _have = Game.order.have
			_o = Game.order.duplicate()
		var show_ := on and not Game.order.is_empty(); _k = move_toward(_k, float(show_), dt * (5.0 if show_ else 7.0)); visible = _k > 0.0
		if not visible: _o = {}; return
		if _o.is_empty(): return
		_have = lerpf(_have, _o.have, 1.0 - exp(-dt * 10.0)); var offer: bool = not _o.active; var line2 := "In %d seconds? I'll pay $%s." % [int(_o.secs), Game.num(_o.reward)]
		var w := maxf(214.0, maxf(Look.width(Look.bold, _o.text, 17), Look.width(Look.semi, line2, 16)) + 32.0) if offer else 206.0
		size = Vector2(w, 124.0 if offer else 66.0); position = Vector2(maxf(12.0, tip.x - 62.0), tip.y - 24.0 - size.y); pivot_offset = tip - position
		var u := 1.0 - pow(1.0 - _k, 3.0); scale = Vector2.ONE * (0.6 + 0.4 * u + 0.05 * sin(_k * PI)); modulate.a = u
		_yes.visible = offer; _no.visible = offer; _yes.position = Vector2(14, 76); _yes.size = Vector2(w * 0.5 - 14, 30); _no.position = Vector2(w * 0.5 + 8, 76); _no.size = Vector2(w * 0.5 - 22, 30); _yes.disabled = not on; _no.disabled = not on; queue_redraw()
	func _draw() -> void:
		if _o.is_empty(): return
		var c := Color("e8d8b0") if night else Color("f6ead0"); var w := size.x; var h := size.y; var t := pivot_offset - Vector2(0, 4); var a := clampf(t.x + 8.0, 20.0, w - 50.0)
		var b := StyleBoxFlat.new(); b.bg_color = c; b.set_corner_radius_all(15); b.shadow_color = Color(0, 0, 0, 0.42); b.shadow_size = 9; b.shadow_offset = Vector2(2, 4); b.anti_aliasing = true; draw_style_box(b, Rect2(Vector2.ZERO, size))
		var tail := PackedVector2Array([Vector2(a, h - 1.0), Vector2(a + 24.0, h - 1.0), t]); draw_colored_polygon(tail, c); draw_polyline(PackedVector2Array([tail[1], tail[2], tail[0]]), c, 1.2, true)
		if _o.active:
			var n := Game.num(minf(_o.have, _o.need)); Look.write(self, Look.display, n, Vector2(16, 28), 18, INK); Look.write(self, Look.semi, "of %s %s" % [Game.num(_o.need), UNIT[_o.type]], Vector2(22 + Look.width(Look.display, n, 18), 28), 15, Color(INK, 0.85))
			_line(16, 42, w - 32, _have / _o.need, 6.0, Color("8a4f14")); _line(16, 53, w - 32, _o.t / _o.secs, 2.5, Color("a8321c"))
		else:
			Look.write(self, Look.semi, _o.who, Vector2(16, 23), 14, Color(INK, 0.7)); Look.write(self, Look.bold, _o.text, Vector2(16, 43), 17, INK)
			Look.write(self, Look.semi, "In %d seconds? I'll pay $%s." % [int(_o.secs), Game.num(_o.reward)], Vector2(16, 63), 16, INK); _line(18, 114, w - 36, _o.t / Visitor.PATIENCE, 2.5, Color("a8321c"))
	func _line(x: float, y: float, w: float, v: float, h: float, c: Color) -> void:
		draw_line(Vector2(x, y), Vector2(x + w, y), Color(INK, 0.16), h, true)
		if v > 0.005: draw_line(Vector2(x, y), Vector2(x + w * clampf(v, 0.0, 1.0), y), c, h, true)

## Round kitchen push-button for an ability, with a dial that sweeps while it recharges.
class PushButton extends Button:
	var cool := 0.0
	var live := 0.0
	var time_text := ""
	var _tex: Texture2D
	var _press := 0.0
	func _init(ic: String, name_: String) -> void:
		set_meta("say", name_)
		tooltip_text = name_
		custom_minimum_size = Vector2(92, 112)
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		_tex = Look.tex(ic)
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		for s in ["normal", "hover", "pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	func _process(dt: float) -> void:
		_press = move_toward(_press, 1.0 if button_pressed else 0.0, dt * 14.0)
		queue_redraw()
	func _draw() -> void:
		var c := Vector2(size.x / 2, 45)
		var ready_ := cool <= 0.0
		draw_circle(c + Vector2(0, 7), 43, Color(0.02, 0.06, 0.05, 0.35), true, -1.0, true)
		draw_circle(c, 43, Color("5d6865"), true, -1.0, true)
		draw_circle(c - Vector2(0, 1.5), 41, Look.STEEL, true, -1.0, true)
		draw_circle(c, 36.5, Color("20302c"), true, -1.0, true)
		var lift := Vector2(0, -4.0 + 4.0 * _press) if ready_ else Vector2.ZERO
		var cap := (Look.CHIP if ready_ else Color("4c6059")).lightened(0.12 if is_hovered() and ready_ else 0.0)
		draw_circle(c + Vector2(0, 1), 33, cap.darkened(0.35), true, -1.0, true)
		draw_circle(c + lift, 33, cap, true, -1.0, true)
		draw_arc(c + lift, 29.5, PI * 1.08, PI * 1.72, 20, Color(1, 1, 1, 0.45 if ready_ else 0.12), 3.0, true)
		draw_texture_rect(_tex, Rect2(c + lift - Vector2(23, 24), Vector2(46, 46)), false, Color.WHITE if ready_ else Color(1, 1, 1, 0.4))
		if not ready_: draw_arc(c, 39, -PI / 2, -PI / 2 + TAU * (1.0 - cool), 48, Look.CHIP, 4.0, true)
		if live > 0.0: draw_arc(c, 39, -PI / 2, -PI / 2 + TAU * live, 48, Look.VERM, 5.0, true)
		Look.write(self, Look.bold, get_meta("say") if ready_ else time_text, Vector2(c.x, 107), 17, Look.TEXT, 0.5, 7)

## Grocer's price ticket. Affordable prices sit on a yellow tag; the rest are plain figures with a savings line.
class Price extends Control:
	var text := ""
	var ok := false
	var near := 0.0
	var ink := false
	var _pop := 0.0
	func _init(ink_ := false) -> void:
		ink = ink_
		custom_minimum_size = Vector2(98, 34)
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func put(t: String, afford: bool, share: float) -> void:
		if t == text and afford == ok and absf(share - near) < 0.004: return
		if afford and not ok: _pop = 1.0
		text = t
		ok = afford
		near = share
		queue_redraw()
	func _process(dt: float) -> void:
		if _pop > 0.0: _pop = maxf(0.0, _pop - dt * 4.0); queue_redraw()
	func _draw() -> void:
		var w := size.x
		var h := 32.0
		if ok:
			var y := 1.0 - 3.0 * sin(_pop * PI)
			var pts := PackedVector2Array([Vector2(13, y), Vector2(w - 3, y), Vector2(w, y + 3), Vector2(w, y + h - 3), Vector2(w - 3, y + h), Vector2(13, y + h), Vector2(0, y + h / 2)])
			var sh := PackedVector2Array()
			for p in pts: sh.append(p + Vector2(0, 3))
			draw_colored_polygon(sh, Look.CHIP_LO if ink else Color(0, 0, 0, 0.35))
			draw_colored_polygon(pts, Look.CHIP.lightened(0.5 * _pop))
			draw_circle(Vector2(13, y + h / 2), 3.4, Look.PAPER_LO if ink else Look.BOARD_LO, true, -1.0, true)
			var s := 18 if Look.width(Look.display, text, 18) < w - 30 else 15
			Look.write(self, Look.display, text, Vector2((w + 18) / 2, y + h / 2 + s * 0.36), s, Look.INK, 0.5)
		else:
			Look.write(self, Look.display, text, Vector2(w - 4, 19), 17, Look.INK2 if ink else Look.MUTE, 1.0)
			var bw := w - 26.0
			draw_rect(Rect2(22, 27, bw, 3), Color(Look.INK, 0.14) if ink else Color(0, 0, 0, 0.35))
			draw_rect(Rect2(22, 27, bw * clampf(near, 0.0, 1.0), 3), Look.INK2 if ink else Look.MUTE)

## A plain bar for places that need one.
class Meter extends Control:
	var value := 0.0:
		set(v):
			if absf(v - value) > 0.0005: value = v; queue_redraw()
	var fg := Look.CHIP
	var bg := Color(0, 0, 0, 0.35)
	func _init(h := 8.0) -> void:
		custom_minimum_size = Vector2(30, h)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), bg)
		draw_rect(Rect2(0, 0, size.x * clampf(value, 0.0, 1.0), size.y), fg)

## A sheet of paper. `torn` cuts a zigzag along the bottom edge (receipts, tickets), `both` along the top as well.
class Sheet extends PanelContainer:
	var torn := true
	var both := false
	var tint := Look.PAPER
	func _init(torn_ := true, both_ := false, pad := 18, tint_ := Look.PAPER) -> void:
		torn = torn_
		both = both_
		tint = tint_
		var e := StyleBoxEmpty.new()
		e.content_margin_left = pad
		e.content_margin_right = pad
		e.content_margin_top = pad + (6 if both else 0)
		e.content_margin_bottom = pad + (8 if torn else 0)
		add_theme_stylebox_override("panel", e)
	func _notification(w: int) -> void: if w == NOTIFICATION_RESIZED: queue_redraw()
	func _outline(o: Vector2) -> PackedVector2Array:
		var p := PackedVector2Array()
		var n := maxi(6, int(size.x / 11.0))
		var s := size.x / n
		if both: for i in n + 1: p.append(o + Vector2(i * s, 0.0 if i % 2 else 6.0))
		else: p.append(o); p.append(o + Vector2(size.x, 0))
		if torn: for i in range(n, -1, -1): p.append(o + Vector2(i * s, size.y - (0.0 if i % 2 else 7.0)))
		else: p.append(o + size); p.append(o + Vector2(0, size.y))
		return p
	func _draw() -> void:
		for k in 5: draw_colored_polygon(_outline(Vector2(0, 2 + k * 2.2)), Color(0.02, 0.06, 0.05, 0.075))
		var o := _outline(Vector2.ZERO)
		draw_colored_polygon(o, tint)
		o.append(o[0])
		draw_polyline(o, tint, 1.6, true)   # smooths the edge when the sheet lies at an angle

## Dashed perforation or total line.
class Dashes extends Control:
	var col := Color(Look.INK, 0.35)
	func _init(h := 9.0) -> void:
		custom_minimum_size = Vector2(0, h)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _draw() -> void:
		var x := 0.0
		while x < size.x: draw_line(Vector2(x, size.y / 2), Vector2(minf(x + 6, size.x), size.y / 2), col, 1.4); x += 10.0

class Barcode extends Control:
	func _init() -> void:
		custom_minimum_size = Vector2(190, 34)
		size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	func _draw() -> void:
		var x := 0.0
		var i := 0
		while x < size.x:
			var w := 1.0 + float((i * 7 + i * i * 3) % 4)
			if i % 2 == 0: draw_rect(Rect2(x, 0, w, size.y), Look.INK)
			x += w + (0.6 if i % 2 else 0.0)
			i += 1

## Enamel pin for an award.
class Pin extends Control:
	const FACES := [Color("a83c26"), Color("2c6b5d"), Color("2f4a66"), Color("6d4c91"), Color("9a6a1c")]
	const RIM := [Color("b9653a"), Color("c3ccca"), Color("f6be3b")]
	var on := false
	var tier := 0
	var face := Look.LINE
	var pic: Texture2D
	var hot := false
	## i indexes Data.ACHIEVEMENTS: the rim gets richer up each ladder, the enamel colour follows the kind of award
	func _init(i: int) -> void:
		custom_minimum_size = Vector2(50, 58)
		var stat: String = Data.ACHIEVEMENTS[i][0]
		var stats := []
		var ladder := []
		for a in Data.ACHIEVEMENTS:
			if a[0] not in stats: stats.append(a[0])
			if a[0] == stat: ladder.append(a)
		var rank := ladder.find(Data.ACHIEVEMENTS[i])
		tier = 2 if rank == ladder.size() - 1 and rank > 0 else mini(1, rank)
		face = FACES[stats.find(stat) % FACES.size()]
		pic = Look.glyph({"machines": "machines_n", "upgrades": "upgrades_n"}.get(stat, stat))
		mouse_entered.connect(func(): hot = true; queue_redraw())
		mouse_exited.connect(func(): hot = false; queue_redraw())
	func _draw() -> void:
		var c := size / 2
		if on:
			draw_circle(c + Vector2(0, 3), 25, Color(0, 0, 0, 0.3), true, -1.0, true)
			draw_circle(c, 26 if hot else 25, RIM[tier].darkened(0.25), true, -1.0, true)
			draw_circle(c - Vector2(0, 1), 24, RIM[tier], true, -1.0, true)
			draw_circle(c, 20.5, face, true, -1.0, true)
			draw_texture_rect(pic, Rect2(c - Vector2(13, 13), Vector2(26, 26)), false, Look.PAPER)
			draw_arc(c, 17.5, PI * 1.1, PI * 1.6, 14, Color(1, 1, 1, 0.35), 2.0, true)
		else:
			draw_circle(c, 23, Color(0, 0, 0, 0.26), true, -1.0, true)
			draw_arc(c, 23, 0, TAU, 36, Color(Look.TEXT, 0.35 if hot else 0.10), 1.4, true)
			draw_texture_rect(pic, Rect2(c - Vector2(11, 11), Vector2(22, 22)), false, Color(Look.MUTE, 0.30))

## Produce sticker for a potato variety.
class Sticker extends Control:
	var known := false
	var stars := 0
	var name_ := ""
	var pic: Texture2D
	var col := Look.CHIP
	var hot := false
	func _init(id: String) -> void:
		custom_minimum_size = Vector2(126, 122)
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		pic = Look.tex("spud_" + id)
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		mouse_entered.connect(func(): hot = true; queue_redraw())
		mouse_exited.connect(func(): hot = false; queue_redraw())
	func _draw() -> void:
		var c := Vector2(size.x / 2, 46)
		if hot: draw_style_box(Look.flat(Color(Look.TEXT, 0.08), 8), Rect2(Vector2.ZERO, size))
		if known:
			draw_set_transform(c, 0.0, Vector2(1.18, 1.0))
			draw_circle(Vector2(0, 3), 42, Color(0, 0, 0, 0.28), true, -1.0, true)
			draw_circle(Vector2.ZERO, 42, Look.PAPER, true, -1.0, true)
			draw_circle(Vector2.ZERO, 38, col, true, -1.0, true)
			draw_circle(Vector2.ZERO, 30, Look.PAPER, true, -1.0, true)
			draw_set_transform(Vector2.ZERO)
			draw_texture_rect(pic, Rect2(c - Vector2(35, 35), Vector2(70, 70)), false)
		else:
			draw_set_transform(c, 0.0, Vector2(1.18, 1.0))
			draw_circle(Vector2.ZERO, 40, Color(0, 0, 0, 0.22), true, -1.0, true)
			draw_set_transform(Vector2.ZERO)
			draw_texture_rect(pic, Rect2(c - Vector2(30, 30), Vector2(60, 60)), false, Color(0.02, 0.06, 0.05, 0.55))
		Look.write(self, Look.semi, name_ if known else "Not found yet", Vector2(c.x, 105), 16, Look.TEXT if known else Look.MUTE, 0.5)
		if known: for i in 4: draw_texture_rect(Look.glyph("star" if i < stars else "star_o"), Rect2(c.x - 26 + i * 13.5, 109, 11, 11), false, Look.CHIP if i < stars else Color(Look.MUTE, 0.5))

## Roller shutter that closes over the shop: title screen and moving day.
class Shutter extends Control:
	var paint: Control            # anything added here looks painted onto the slats
	var shut := 1.0
	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_STOP
		clip_contents = true
	func _ready() -> void:
		paint = Control.new()
		paint.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(paint)
		var base := ColorRect.new()
		base.color = Color("2f6b5b")
		base.mouse_filter = Control.MOUSE_FILTER_IGNORE
		paint.add_child(base)
		base.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		var over := ColorRect.new()
		over.name = "Slats"
		over.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/slats.gdshader")
		m.set_shader_parameter("noise_tex", Look.noise)
		over.material = m
		paint.add_child(over)
		over.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		over.resized.connect(func(): m.set_shader_parameter("size", over.size))
		var bar := ColorRect.new()    # the weighted bottom rail
		bar.name = "Rail"
		bar.color = Color("8a9693")
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		paint.add_child(bar)
		bar.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
		bar.offset_top = -16
		var lo := ColorRect.new()
		lo.color = Color("4d5855")
		lo.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bar.add_child(lo)
		lo.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
		lo.offset_top = -7
		resized.connect(_place)
		_place()
	## paint something onto the slats
	func add_paint(c: Control) -> void:
		paint.add_child(c)
		paint.move_child(c, paint.get_node("Slats").get_index())
	func set_shut(v: float) -> void:
		shut = v
		visible = v > 0.0
		_place()
	func _place() -> void:
		if paint == null: return
		paint.size = size
		paint.position.y = -size.y * (1.0 - shut)
	func roll(to: float, secs: float) -> Tween:
		visible = true
		var tw := create_tween()
		if to > shut: tw.tween_method(set_shut, shut, to, secs).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
		else: tw.tween_method(set_shut, shut, to, secs).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
		return tw

## The sign that opens the shop, hung from the top edge. It says what you are saving for, so the shop itself can stay shut.
class ShopSign extends Button:
	var badge := 0
	var goal := ""
	var price := ""
	var near := 0.0
	var ok := false
	var _w := 0.0
	var _t := 0.0
	var _ring := 0.0
	var _glyph := Look.glyph("machines")
	func _init() -> void:
		set_meta("say", "Shop")
		tooltip_text = "Machines, upgrades, franchise, Spud-dex and awards (B)"
		custom_minimum_size = Vector2(272, 88)
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		for s in ["normal", "hover", "pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	func put(d: Dictionary) -> void:
		var can: bool = d.goal != "" and d.near >= 1.0
		if (can and not ok) or d.n > badge: _ring = 1.0
		badge = d.n
		goal = d.name
		price = "$" + Game.num(d.price) if d.goal != "" else ""
		near = d.near
		ok = can
	func _process(dt: float) -> void:
		_t += dt
		_ring = maxf(0.0, _ring - dt * 0.9)
		_w = lerpf(_w, near, 1.0 - exp(-dt * 7.0))
		queue_redraw()
	func _draw() -> void:
		var hot := ok or badge > 0
		var sw := sin(_t * 11.0) * 0.035 * _ring + (0.008 * sin(_t * 7.0) if is_hovered() else 0.0)
		draw_set_transform(Vector2(size.x / 2, -14), sw)
		var o := Vector2(-size.x / 2, 14)
		for x in [34.0, size.x - 34.0]: draw_line(o + Vector2(x, -16), o + Vector2(x, 12), Look.STEEL, 4.0, true)
		var r := Rect2(o + Vector2(0, 10 + (2 if button_pressed else 0)), Vector2(size.x, size.y - 12))
		draw_style_box(Look.shadow(Look.flat(Look.BOARD_LO, 8), 12, 5, 0.4), r)
		draw_style_box(Look.flat(Look.CHIP if hot else Look.LINE, 8), r)
		draw_style_box(Look.flat(Look.BOARD_HI if is_hovered() else Look.BOARD, 6), r.grow(-3))
		var p := r.position
		draw_circle(p + Vector2(39, 38), 25, Look.CHIP, true, -1.0, true)
		draw_texture_rect(_glyph, Rect2(p + Vector2(23, 22), Vector2(32, 32)), false, Look.INK)
		Look.write(self, Look.display, "Shop", p + Vector2(76, 31), 25, Look.TEXT)
		if goal != "":
			Look.write(self, Look.semi, price, p + Vector2(size.x - 14, 51), 16, Look.CHIP if ok else Look.TEXT, 1.0)
			var room := size.x - 14 - 76 - Look.width(Look.semi, price, 16) - 8
			var g := goal
			while g.length() > 4 and Look.width(Look.semi, g, 16) > room: g = g.left(-2).strip_edges() + "…"
			Look.write(self, Look.semi, g, p + Vector2(76, 51), 16, Look.CHIP if ok else Look.MUTE)
			var b := Rect2(p + Vector2(76, 58), Vector2(size.x - 90, 6))
			draw_rect(b, Color(0, 0, 0, 0.4))
			draw_rect(Rect2(b.position, Vector2(maxf(3.0, b.size.x * _w), 6)), Look.CHIP if ok else Look.MUTE)
		if badge > 0:
			var t := str(badge)
			var w := maxf(28.0, Look.width(Look.bold, t, 17) + 16)
			var c := Rect2(p + Vector2(size.x - w - 12, 9), Vector2(w, 25))
			draw_style_box(Look.flat(Look.VERM, 13), c)
			Look.write(self, Look.bold, t, c.position + Vector2(w / 2, 19), 17, Look.PAPER, 0.5)
		draw_set_transform(Vector2.ZERO)

## A small square sign with one glyph on it.
class SmallSign extends Button:
	var _glyph: Texture2D
	func _init(id: String, say: String, tip: String) -> void:
		_glyph = Look.glyph(id)
		set_meta("say", say)
		tooltip_text = tip
		custom_minimum_size = Vector2(62, 88)
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		for s in ["normal", "hover", "pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	func _draw() -> void:
		draw_line(Vector2(size.x / 2, -2), Vector2(size.x / 2, 14), Look.STEEL, 4.0, true)
		var r := Rect2(0, 10 + (2 if button_pressed else 0), size.x, size.y - 12)
		draw_style_box(Look.shadow(Look.flat(Look.BOARD_LO, 8), 12, 5, 0.4), r)
		draw_style_box(Look.flat(Look.LINE, 8), r)
		draw_style_box(Look.flat(Look.BOARD_HI if is_hovered() else Look.BOARD, 6), r.grow(-3))
		draw_texture_rect(_glyph, Rect2(r.position + Vector2(size.x / 2 - 15, 12), Vector2(30, 30)), false, Look.TEXT)
		Look.write(self, Look.semi, get_meta("say"), r.position + Vector2(size.x / 2, 62), 14, Look.MUTE, 0.5)

## The tab you push to slide the shop away again.
class PullTab extends Button:
	const W := 58.0
	func _init() -> void:
		set_meta("say", "Close")
		tooltip_text = "Close the shop (B or Esc)"
		custom_minimum_size = Vector2(W, 92)
		size = custom_minimum_size
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		for s in ["normal", "hover", "pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	func _draw() -> void:
		var s := Look.shadow(Look.flat(Look.BOARD_LO, 10), 12, 4, 0.4)
		s.corner_radius_top_right = 0
		s.corner_radius_bottom_right = 0
		draw_style_box(s, Rect2(0, 0, W, size.y))
		var c := Look.CHIP if is_hovered() else Look.TEXT
		for q in [-1, 1]: draw_line(Vector2(W / 2 - 10, 34 - 10 * q), Vector2(W / 2 + 10, 34 + 10 * q), c, 4.5, true)
		Look.write(self, Look.semi, "Close", Vector2(W / 2, 74), 15, c, 0.5)

## Over the head of whoever is next: how many cartons they want, and whether you have them.
class Wish extends Control:
	var n := 1.0
	var tag := ""        # what you would get, when that is worth saying
	var ready_ := false
	var glad := 0.0
	var _t := 0.0
	var _k := 0.0
	var _pic := Look.tex("carton")
	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	func _process(dt: float) -> void:
		_t += dt
		_k = move_toward(_k, 1.0 if ready_ else 0.0, dt * 5.0)
		queue_redraw()
	func _draw() -> void:
		var many := n > 1.0 or tag != ""
		var t := tag if tag != "" else "×" + Game.num(n)
		var w := 78.0 + (Look.width(Look.display, t, 25) + 8.0 if many else 0.0)
		var hop := absf(sin(_t * 4.2)) * 7.0 * _k
		draw_set_transform(Vector2(0, -hop), 0.0, Vector2.ONE * (0.9 + 0.1 * _k))
		var paper := Look.PAPER_LO.lerp(Color.WHITE, _k)
		var r := Rect2(-w / 2, -92, w, 70)
		draw_style_box(Look.shadow(Look.flat(paper, 16), 9, 4, 0.35), r)
		draw_colored_polygon(PackedVector2Array([Vector2(-11, -23), Vector2(12, -23), Vector2(2, -4)]), paper)
		if _k > 0.01:
			var edge := Look.flat(Color(1, 1, 1, 0), 16)
			edge.border_color = Color(Look.CHIP, _k)
			edge.set_border_width_all(4)
			draw_style_box(edge, r)
		draw_texture_rect(_pic, Rect2(r.position + Vector2(10, 5), Vector2(58, 58)), false, Color(1, 1, 1, 0.45 + 0.55 * _k))
		if many: Look.write(self, Look.display, t, r.position + Vector2(68, 45), 25, Color(Look.INK, 0.45 + 0.55 * _k))
		draw_set_transform(Vector2.ZERO)
