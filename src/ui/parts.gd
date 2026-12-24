class_name Parts
## The shop's fittings, one class each. All of them draw themselves; none of them know about the economy.

## Mechanical counter: rolling digit drums in a steel housing.
class Odometer extends Control:
	const CW := 41.0
	const CH := 58.0
	const GAP := 13.0
	var value := 0.0
	var digits := 8
	var _shown := 0.0
	var _speed := 0.0
	var _shade: GradientTexture2D
	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		clip_contents = true
		_shade = GradientTexture2D.new()
		_shade.fill_to = Vector2(0, 1)
		var g := Gradient.new()
		g.offsets = [0.0, 0.22, 0.5, 0.78, 1.0]
		g.colors = [Color(0, 0, 0, 0.88), Color(0, 0, 0, 0.18), Color(1, 1, 1, 0.05), Color(0, 0, 0, 0.18), Color(0, 0, 0, 0.88)]
		_shade.gradient = g
		_fit()
	func _fit() -> void: custom_minimum_size = Vector2(digits * CW + ((digits - 1) / 3) * GAP, CH)
	func jump(v: float) -> void: value = v; _shown = v
	func _process(dt: float) -> void:
		var need := maxi(8, str(int(minf(value, 1e15))).length())
		if need != digits: digits = need; _fit()
		var old := _shown
		_shown = lerpf(_shown, value, 1.0 - exp(-dt * 9.0))
		if value - _shown < 0.004: _shown = value
		_speed = lerpf(_speed, (_shown - old) / maxf(dt, 0.001), 0.2)
		if old != _shown or _speed > 0.01: queue_redraw()
	func _draw() -> void:
		var x := 0.0
		var lead := true
		for i in digits:
			var place := digits - 1 - i
			var unit := pow(10.0, place)
			var turn := fposmod(_shown / unit, 10.0)
			var d := floorf(turn)
			# a drum only moves while everything to its right rolls over
			var low := fposmod(_shown, unit) if place > 0 else 0.0
			var f := turn - d if place == 0 else clampf((low - (unit - 1.0)), 0.0, 1.0)
			if d != 0.0 or _shown >= unit: lead = false
			var r := Rect2(x + 1.5, 0, CW - 3, CH)
			draw_rect(r, Color("0d1110"))
			var col := Color(Look.TEXT, 0.20) if lead and place > 0 else Look.TEXT
			var blur := clampf((_speed / unit - 14.0) / 30.0, 0.0, 1.0)
			for k in [-1, 0, 1]:
				var y: float = (k - f) * CH * 0.86
				var c := Color(col, col.a * (1.0 - 0.55 * blur))
				Look.write(self, Look.display, str(posmod(int(d) + k, 10)), Vector2(x + CW / 2, CH / 2 + 17 + y), 47, c, 0.5)
				if blur > 0.05: Look.write(self, Look.display, str(posmod(int(d) + k + 3, 10)), Vector2(x + CW / 2, CH / 2 + 17 + y + CH * 0.42), 47, Color(col, 0.35 * blur), 0.5)
			draw_texture_rect(_shade, r, false)
			x += CW
			if place > 0 and place % 3 == 0:
				draw_circle(Vector2(x + GAP / 2 - 1, CH - 13), 3.4, Look.STEEL)
				draw_line(Vector2(x + GAP / 2 + 0.5, CH - 12), Vector2(x + GAP / 2 - 2.5, CH - 5), Look.STEEL, 3.0, true)
				x += GAP

## The road from the first location to ten million: one stretch per location.
class Route extends Control:
	var stop := 0          # current location
	var part := 0.0        # progress to the next one
	func _init() -> void:
		custom_minimum_size = Vector2(0, 14)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func put(s: int, p: float) -> void:
		if s != stop or absf(p - part) > 0.001: stop = s; part = p; queue_redraw()
	func _draw() -> void:
		var n := 6
		var w := (size.x - 12.0) / n
		var y := size.y / 2
		for i in n:
			var a := Vector2(6 + i * w, y)
			var b := a + Vector2(w, 0)
			draw_line(a, b, Color(0, 0, 0, 0.45), 5.0)
			var k := 1.0 if i < stop else (part if i == stop else 0.0)
			if k > 0.0: draw_line(a, a.lerp(b, k), Look.CHIP, 5.0)
		for i in n + 1:
			var c := Vector2(6 + i * w, y)
			draw_circle(c, 6.0, Look.BOARD_LO, true, -1.0, true)
			draw_circle(c, 4.2, Look.CHIP if i <= stop else Look.LINE, true, -1.0, true)

## Money and the three stages, written straight onto the scene: no board behind them, so nothing is covered.
## Whatever waits for a stage stands in line beside it: peeled potatoes for the fryer, cartons for the customers. The ring round a
## stage's sign is its speed next to the fastest one, or how far along you are where you still do the work yourself.
class Purse extends Control:
	const X := 22.0
	const TOP := 97.0
	const STEP := 29.0
	const ROOM := 6            # that many are drawn one by one, after that the line only hints and a number says it
	var cash := "$0"
	var per_sec := ""
	var per_portion := ""
	var portions := ""
	var rows := [{}, {}, {}]   # kind, speed, share, slow, own, waiting, mine
	var _t := 0.0
	var _ring := [0.0, 0.0, 0.0]
	var _line := [0.0, 0.0, 0.0]
	var _col := 0.0
	var _hand := Look.glyph("hand")
	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		custom_minimum_size = Vector2(286, TOP + STEP * 3 + 12)
	func _process(dt: float) -> void:
		_t += dt
		for i in 3:
			if rows[i].is_empty(): continue
			_ring[i] = lerpf(_ring[i], rows[i].share, 1.0 - exp(-dt * 7.0))
			_line[i] = move_toward(_line[i], _icons(rows[i].waiting), dt * maxf(5.0, absf(_line[i] - _icons(rows[i].waiting)) * 5.0))
		queue_redraw()
	static func _icons(n: float) -> float: return floorf(n + 0.001) if n < ROOM + 1.0 else ROOM + minf(5.0, floorf(log(n / ROOM) / log(10.0) * 2.5))
	func _draw() -> void:
		Look.write(self, Look.display, cash, Vector2(X, 56), 50, Look.TEXT, 0.0, 12)
		var w := ceilf(Look.width(Look.display, cash, 50) / 12.0) * 12.0      # in steps, so that running figures do not push it about
		Look.write(self, Look.bold, per_sec, Vector2(X + w + 10, 56), 23, Look.CHIP, 0.0, 8)
		var x := X + 1.0
		x = _say(per_portion, x, 82, 18, Look.TEXT) + 7.0
		x = _say("(" + portions + " per", x, 82, 17, Look.PAPER_LO) + 4.0
		draw_texture_rect(Look.tex("spud"), Rect2(x - 1, 63, 25, 25), false)
		_say(")", x + 23, 82, 17, Look.PAPER_LO)
		var wide := 24.0
		for r: Dictionary in rows: if not r.is_empty() and not r.own: wide = maxf(wide, Look.width(Look.display, r.speed, 18))
		_col = wide if _col == 0.0 else lerpf(_col, wide, 0.2)
		for i in 3: if not rows[i].is_empty(): _row(i, rows[i], TOP + i * STEP)
	func _say(t: String, x: float, y: float, size_: int, c: Color, f: Font = null) -> float:
		var fo: Font = f if f else Look.semi
		Look.write(self, fo, t, Vector2(x, y), size_, c, 0.0, 7)
		return x + Look.width(fo, t, size_)
	func _row(i: int, r: Dictionary, y: float) -> void:
		var hot := Color("ff9070") if r.slow else Look.CHIP if r.own else Look.TEXT
		var c := Vector2(X + 12, y + 13)
		draw_circle(c, 13.5, Color(Look.BOARD_LO, 0.82), true, -1.0, true)
		draw_arc(c, 11.5, 0, TAU, 32, Color(1, 1, 1, 0.16), 2.6, true)
		if _ring[i] > 0.01: draw_arc(c, 11.5, -PI / 2, -PI / 2 + TAU * minf(1.0, _ring[i]), 32, hot, 2.8, true)
		draw_texture_rect(Look.glyph(r.kind), Rect2(c - Vector2(7.5, 7.5), Vector2(15, 15)), false, Look.TEXT)
		var x := X + 34.0
		if r.own:
			for d in [Vector2(-1.5, 0), Vector2(1.5, 0), Vector2(0, -1.5), Vector2(0, 2)]: draw_texture_rect(_hand, Rect2(Vector2(x + 1, y + 2) + d, Vector2(21, 21)), false, Look.BOARD_LO)
			draw_texture_rect(_hand, Rect2(x + 1, y + 2, 21, 21), false, Look.CHIP)
		else: _say(r.speed, x, y + 19, 18, hot, Look.display)
		x = _say(Data.KIND_NAMES[r.kind], x + _col + 10.0, y + 19, 18, hot) + 5.0
		if r.slow: x = _say("(slowest)", x, y + 19, 16, hot) + 5.0
		elif r.own: x = _say("(you)", x, y + 19, 16, hot) + 5.0
		# the line of what waits
		var pic := Look.tex("carton" if r.kind == "sell" else "spud_yukon")
		var n := int(ceilf(_line[i] - 0.001))
		x += 3.0
		for k in n:
			var grow := clampf(_line[i] - k, 0.0, 1.0)
			var yours: bool = k < r.mine
			var up := (2.0 if k % 2 else 0.0) + (absf(sin(_t * 4.2 - k * 0.5)) * 4.0 if yours else 0.0)
			var at := Vector2(x + k * 11.0 + 11.0, y + 13.0 - up)
			draw_texture_rect(pic, Rect2(at - Vector2(11, 11) * grow + Vector2(1, 2), Vector2(22, 22) * grow), false, Color(0.02, 0.07, 0.06, 0.55))
			draw_texture_rect(pic, Rect2(at - Vector2(11, 11) * grow, Vector2(22, 22) * grow), false)
		if r.waiting >= ROOM + 1.0: _say(Game.num(floorf(r.waiting)), x + n * 11.0 + 16.0, y + 19, 17, Look.TEXT, Look.bold)

## Frenzy meter: a row of fries that turn golden one by one.
class FryMeter extends Control:
	const N := 18
	var value := 0.0
	var on := false
	var text := ""
	var _t := 0.0
	var _v := 0.0
	func _init() -> void:
		custom_minimum_size = Vector2(N * 17 + 20, 66)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _process(dt: float) -> void:
		_t += dt
		_v = lerpf(_v, value, 1.0 - exp(-dt * 12.0))
		queue_redraw()
	func _draw() -> void:
		var lit := _v * N
		for i in N:
			var k := clampf(lit - i, 0.0, 1.0)
			var h := 30.0 + 7.0 * sin(i * 2.4) + 4.0 * sin(i * 5.1)
			var x := 12.0 + i * 17.0
			var y := 62.0
			if k > 0.0: y -= 5.0 * k
			if on and k > 0.0: y -= absf(sin(_t * 13.0 + i * 1.3)) * 7.0
			var lean := sin(i * 1.7) * 2.6
			var a := Vector2(x, y)
			var b := Vector2(x + lean, y - h)
			var body := Color("e6d9a3").lerp(Color("ffbe32"), k)
			var side := Color("b3a36c").lerp(Color("c9781a"), k)
			draw_line(a + Vector2(2, 3), b + Vector2(2, 3), Color(0.02, 0.06, 0.05, 0.35), 12.0)
			draw_line(a, b, side, 11.0)
			draw_line(a - Vector2(2, 0), b - Vector2(2, 1), body, 7.0)
			draw_line(a - Vector2(4, 2), b - Vector2(4, -3), Color(1, 1, 1, 0.22 + 0.25 * k), 1.6)
		# the scoop they stand in
		draw_style_box(Look.shadow(Look.flat(Color("3a4744"), 6), 8, 4), Rect2(0, 50, size.x, 15))
		draw_style_box(Look.flat(Look.VERM if on else Look.STEEL, 3), Rect2(0, 47, size.x, 6))
		if text != "": Look.write(self, Look.display, text, Vector2(size.x / 2, 12), 17, Look.TEXT, 0.5, 7)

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
