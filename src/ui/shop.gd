class_name Shop extends Control
## The thin menu board on the right: tabs along the top and one page each for machines, upgrades, franchise, spud-dex and
## awards. It stays open until it is shut, and the world moves over for it. The sign that opens it asks news() how much is new.

signal ask_prestige
signal ask_menu
signal ask_close

const BAR := 60.0
const WIDTH := 304.0
const TABS := [["machines", "Machines"], ["upgrades", "Upgrades"], ["franchise", "Franchise"], ["dex", "Spud-dex"], ["awards", "Awards"]]

var tab := "machines"
var buy_n := 1
var _pages := {}
var _tab_b := {}
var _rows := {}
var _heads := {}
var _up_list: VBoxContainer
var _up_rows := {}
var _up_own: HFlowContainer
var _up_own_l: Label
var _up_all: Button
var _up_empty: Label
var _auto: Button
var _fr := {}
var _dex := {}
var _dex_head: Label
var _aw := {}
var _aw_head: Label
var _hold: Callable
var _hold_t := 0.0
var _slow := 0.0

## A tab along the top. The selected one is cut from the same board as the page. Without a word under it, it is a small key.
class Tab extends Button:
	var on := false
	var badge := ""
	var _glyph: Texture2D
	var _word := ""
	func _init(id: String, say: String, word := true) -> void:
		if id != "close": _glyph = Look.glyph(id)
		if word: _word = "Spuds" if id == "dex" else say
		set_meta("say", say)
		custom_minimum_size = Vector2(Look.width(Look.semi, _word, 12) + 5.0 if word else 23.0, Shop.BAR)
		if word: size_flags_horizontal = Control.SIZE_EXPAND_FILL
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		for s in ["normal", "hover", "pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	func put(o: bool, b: String) -> void:
		if o != on or b != badge: on = o; badge = b; queue_redraw()
	func _draw() -> void:
		var c := Look.CHIP if on else (Look.TEXT if is_hovered() else Look.MUTE)
		var m := size.x / 2
		if on: draw_rect(Rect2(0, 4, size.x, size.y - 4), Look.BOARD); draw_rect(Rect2(0, 0, size.x, 4), Look.CHIP)
		elif is_hovered(): draw_rect(Rect2(0, 0, size.x, size.y), Color(Look.TEXT, 0.05))
		if _word == "":
			if _glyph: draw_texture_rect(_glyph, Rect2(m - 9, size.y / 2 - 9, 18, 18), false, c)
			else: for q: float in [-1.0, 1.0]: draw_line(Vector2(m - 7, size.y / 2 - 7 * q), Vector2(m + 7, size.y / 2 + 7 * q), c, 3.2, true)
			return
		draw_texture_rect(_glyph, Rect2(m - 12, 11, 24, 24), false, c)
		Look.write(self, Look.semi, _word, Vector2(m, 51), 12, c, 0.5)
		if badge != "":
			var w := maxf(17.0, Look.width(Look.bold, badge, 12) + 9)
			draw_style_box(Look.flat(Look.CHIP, 8), Rect2(size.x - w - 1, 6, w, 17))
			Look.write(self, Look.bold, badge, Vector2(size.x - w / 2 - 1, 19), 12, Look.INK, 0.5)

## One line on the menu board. Hold to keep buying.
class Row extends Button:
	const X := 54.0        # where the words begin
	var id := ""
	var nm := ""
	var each := ""
	var all := ""          # what all of them do together
	var count := ""
	var dim := false
	var price: Parts.Price
	var steps := 0.0       # how far to the next machine upgrade, 0..4 across the four tiers
	var _flash := 0.0
	func _init(id_: String) -> void:
		id = id_
		custom_minimum_size = Vector2(0, 56)
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		for s in [["normal", 0.0], ["hover", 0.06], ["pressed", 0.12], ["disabled", 0.0]]: add_theme_stylebox_override(s[0], Look.flat(Color(Look.TEXT, s[1]), 6, 0, 0))
		add_theme_stylebox_override("focus", StyleBoxEmpty.new())
		price = Parts.Price.new(false, 82)
		add_child(price)
		price.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
		price.offset_top = -8
		price.offset_bottom = 26
	func put(n: String, e: String, a: String, c: String, d: bool, st: float) -> void:
		if n == nm and e == each and a == all and c == count and d == dim and st == steps: return
		nm = n; each = e; all = a; count = c; dim = d; steps = st; queue_redraw()
	func flash() -> void: _flash = 1.0
	func _process(dt: float) -> void:
		if _flash > 0.0: _flash = maxf(0.0, _flash - dt * 4.0); queue_redraw()
	func _draw() -> void:
		draw_line(Vector2(0, size.y - 0.5), Vector2(size.x, size.y - 0.5), Color(Look.LINE, 0.6), 1.0)
		if _flash > 0.0: draw_style_box(Look.flat(Color(Look.CHIP, 0.22 * _flash), 6), Rect2(Vector2.ZERO, size))
		var z := 46.0 * (1.0 + 0.14 * sin(_flash * PI))
		draw_texture_rect(Look.tex(id), Rect2(Vector2(24, 26) - Vector2(z, z) / 2, Vector2(z, z)), false, Color(1, 1, 1, 0.55) if dim else Color.WHITE)
		if count != "": Look.write(self, Look.bold, count, Vector2(48, 49), 15, Look.TEXT, 1.0, 6, Look.BOARD_LO)
		Look.write(self, Look.semi, nm, Vector2(X, 18), 15, Look.TEXT)
		Look.write(self, Look.bold, each, Vector2(X, 37), 14, Look.TEXT)
		Look.write(self, Look.medium, all, Vector2(X + maxf(54.0, Look.width(Look.bold, each, 14) + 7.0), 37), 13, Look.MUTE)
		for i in 4:      # four ticks: 10, 25, 50 and 100 owned
			var q := Rect2(X + i * 23, size.y - 11, 20, 3)
			draw_rect(q, Color(0, 0, 0, 0.32))
			var k := clampf(steps - i, 0.0, 1.0)
			if k > 0.0: draw_rect(Rect2(q.position, Vector2(20 * k, 3)), Look.CHIP if k >= 1.0 else Look.MUTE)

## Upgrades are paper coupons: a coloured stub, a perforation, the offer.
class Coupon extends Button:
	const STUB := {"price": Color("c4452b"), "yield": Color("dca02e"), "brush": Color("3f7f93"), "hand": Color("3f7f93"), "lead": Color("8a7434"), "ability": Color("6d4c91"), "all": Color("2f4a66"), "building": Color("94552c")}
	var price: Parts.Price
	var tint := Look.LINE
	var ok := false
	func _init(u: Dictionary) -> void:
		set_meta("say", u.name)
		tint = STUB.get(u.type, Look.LINE)
		custom_minimum_size = Vector2(0, 38.0 + maxf(2.0, ceilf(Look.text_f.get_multiline_string_size(u.desc, HORIZONTAL_ALIGNMENT_LEFT, 112, 13).y / Look.text_f.get_height(13))) * 14.0)
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		for s in ["normal", "hover", "pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
		var h := Look.hbox(0)
		add_child(h)
		h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		h.offset_right = -6
		var st := Look.margin(5, 0, 5, 0)
		h.add_child(st)
		st.add_child(Look.icon(u.icon, 42))
		var m := Look.margin(9, 5, 0, 7)
		m.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(m)
		var v := Look.vbox(0)
		m.add_child(v)
		var n := Look.label(u.name, 15, Look.INK, Look.display)
		n.clip_text = true
		n.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		v.add_child(n)
		var r := Look.hbox(4)
		r.size_flags_vertical = Control.SIZE_EXPAND_FILL
		v.add_child(r)
		var d := Look.wrap(u.desc, 13, Look.INK2)
		d.add_theme_constant_override("line_spacing", -3)
		d.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		r.add_child(d)
		price = Parts.Price.new(true, 82)
		r.add_child(price)
	func put(t: String, afford: bool, near: float) -> void:
		price.put(t, afford, near)
		if afford != ok: ok = afford; queue_redraw()
	func _draw() -> void:
		var w := size.x
		var h := size.y - 3.0
		var paper := Look.PAPER if ok else Look.PAPER.lerp(Look.MUTE, 0.42)
		if is_hovered() and ok: paper = Color.WHITE
		draw_style_box(Look.flat(Color(0, 0, 0, 0.28), 5), Rect2(0, 4, w, h))
		draw_style_box(Look.flat(paper, 5), Rect2(0, 0, w, h))
		var s := Look.flat(tint if ok else tint.lerp(Look.BOARD, 0.45), 5)
		s.corner_radius_top_right = 0
		s.corner_radius_bottom_right = 0
		draw_style_box(s, Rect2(0, 0, 52, h))
		for i in int(h / 9.0): draw_circle(Vector2(52, 6 + i * 9.0), 2.3, Look.BOARD, true, -1.0, true)

## Reads out whatever the pointer is on. Shared by the dex, the awards and the perk map.
class Detail extends PanelContainer:
	var pic: TextureRect
	var head: Label
	var body: Label
	var foot: Label
	func _init() -> void:
		add_theme_stylebox_override("panel", Look.flat(Color(0, 0, 0, 0.28), 7, 9, 7))
		custom_minimum_size.y = 112
		var h := Look.hbox(9)
		add_child(h)
		pic = Look.picture(null, 54)
		h.add_child(pic)
		var v := Look.vbox(1)
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(v)
		head = Look.wrap("", 16, Look.TEXT, Look.display)
		head.add_theme_constant_override("line_spacing", -4)
		v.add_child(head)
		body = Look.wrap("", 14, Look.MUTE)
		v.add_child(body)
		foot = Look.wrap("", 14, Look.CHIP, Look.semi)
		v.add_child(foot)
	func put(p: Texture2D, h: String, b: String, f := "", col := Color.WHITE) -> void:
		pic.visible = p != null
		pic.texture = p
		pic.modulate = col
		head.text = h
		head.visible = h != ""
		body.text = b
		foot.text = f
		foot.visible = f != ""

# ------------------------------------------------------------------ frame
func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	var sh := Look.panel(Look.shadow(Look.flat(Look.BOARD_LO, 0, 0, 0), 22, 0, 0.45))
	add_child(sh)
	sh.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var page_bg := Look.board(Vector4(4, 0, 0, 0))
	add_child(page_bg)
	page_bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var bar_bg := Look.board(Vector4(4, 0, 0, 0), Look.BOARD_LO, 0.0)
	add_child(bar_bg)
	bar_bg.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	bar_bg.offset_bottom = BAR
	var bar := Look.hbox(0)
	add_child(bar)
	bar.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	bar.offset_left = 4
	bar.offset_bottom = BAR
	for t in TABS:
		var b := Tab.new(t[0], t[1])
		b.pressed.connect(func(): Sfx.play("click"); show_tab(t[0]))
		bar.add_child(b)
		_tab_b[t[0]] = b
	var mb := Tab.new("menu", "Menu", false)
	mb.tooltip_text = "Sound, graphics, saves"
	mb.pressed.connect(func(): Sfx.play("click"); ask_menu.emit())
	bar.add_child(mb)
	var out := Tab.new("close", "Close", false)
	out.tooltip_text = "Close the shop (B or Esc)"
	out.pressed.connect(func(): ask_close.emit())
	bar.add_child(out)
	var mc := Look.margin(12, 10, 6, 8)
	add_child(mc)
	mc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mc.offset_top = BAR
	for t in TABS:
		var p := Look.vbox(8)
		mc.add_child(p)
		_pages[t[0]] = p
		call("_build_" + t[0], p)
	for s in [Game.bought, Game.prestiged]: s.connect(func(_a = null, _b = null): rebuild_dynamic())
	Game.reset_done.connect(rebuild_dynamic)
	Game.discovered.connect(func(_i): _dex_update())
	Game.achievement.connect(func(_i): _aw_update())
	show_tab("machines")
	rebuild_dynamic()

func show_tab(t: String) -> void:
	tab = t
	for k in _pages: _pages[k].visible = k == t
	refresh(true)

func _scroll(p: Control, sep := 0) -> VBoxContainer:
	var s := ScrollContainer.new()
	s.size_flags_vertical = Control.SIZE_EXPAND_FILL
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	p.add_child(s)
	var m := Look.margin(0, 0, 10, 8)
	m.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.add_child(m)
	var v := Look.vbox(sep)
	m.add_child(v)
	return v

func _holdable(b: Button, cb: Callable) -> void:
	b.button_down.connect(func(): cb.call(true); _hold = cb; _hold_t = 0.38)
	b.button_up.connect(func(): _hold = Callable())

# ------------------------------------------------------------------ machines
func _build_machines(p: VBoxContainer) -> void:
	var h := Look.hbox(6)
	p.add_child(h)
	var seg := Look.segments(["×1", "×10", "Max"], 0, func(i): buy_n = [1, 10, 0][i]; refresh(true), 14)
	h.add_child(seg)
	h.add_child(Look.spacer())
	_auto = Look.button("Auto: off", func(): Game.autobuy = not Game.autobuy; refresh(true), Look.QUIET, 14)
	h.add_child(_auto)
	var v := _scroll(p)
	for k in Data.KINDS:
		var hm := Look.margin(0, 0 if k == "peel" else 12, 0, 1)
		v.add_child(hm)
		var hd := Look.hbox(7)
		hm.add_child(hd)
		hd.add_child(Look.mark(k, 18, Look.MUTE))
		hd.add_child(Look.label(Data.KIND_NAMES[k], 17, Look.TEXT, Look.display))
		hd.add_child(Look.spacer())
		_heads[k] = Look.label("", 15, Look.MUTE, Look.semi)
		hd.add_child(_heads[k])
		for id in Game.of_kind(k):
			var row := Row.new(id)
			v.add_child(row)
			_rows[id] = row
			_holdable(row, func(first): _buy(id, first))

func _amount(id: String) -> int: return maxi(1, Game.max_afford(id)) if buy_n == 0 else buy_n
func _buy(id: String, first: bool) -> void:
	if Game.b_visible(id) and Game.buy(id, _amount(id)):
		Sfx.play("buy", randf_range(0.95, 1.08), -5)
		_rows[id].flash()
	elif first: Sfx.play("deny", 1.0, -6)

# ------------------------------------------------------------------ upgrades
func _build_upgrades(p: VBoxContainer) -> void:
	_up_all = Look.button("Buy everything", func(): _buy_all(), Look.PRIMARY, 14)
	p.add_child(_up_all)
	var v := _scroll(p, 8)
	_up_list = Look.vbox(6)
	v.add_child(_up_list)
	_up_empty = Look.wrap("Nothing new on the menu. Earn more, or own 10, 25, 50 or 100 of a machine to unlock its next upgrade.", 16, Look.MUTE)
	v.add_child(_up_empty)
	var m := Look.margin(0, 12, 0, 0)
	v.add_child(m)
	_up_own_l = Look.label("Already yours", 19, Look.TEXT, Look.display)
	m.add_child(_up_own_l)
	_up_own = HFlowContainer.new()
	_up_own.add_theme_constant_override("h_separation", 7)
	_up_own.add_theme_constant_override("v_separation", 7)
	v.add_child(_up_own)

func _affordable() -> Array:
	var l: Array = Data.upgrades().keys().filter(func(i): return Game.up_available(i))
	l.sort_custom(func(a, b): return Data.upgrades()[a].cost < Data.upgrades()[b].cost)
	return l
func _buy_all() -> void:
	var n := 0
	for i in _affordable(): if Game.buy_upgrade(i): n += 1
	Sfx.play("buy" if n else "deny")
func _up_refresh() -> void:
	var want := _affordable()
	if want != _up_rows.keys():
		for r in _up_rows.values(): r.queue_free()
		_up_rows = {}
		for id in want:
			var row := Coupon.new(Data.upgrades()[id])
			row.pressed.connect(func(): Sfx.play("buy" if Game.buy_upgrade(id) else "deny"))
			_up_list.add_child(row)
			_up_rows[id] = row
	var can := false
	for id in _up_rows:
		var c: float = Data.upgrades()[id].cost
		_up_rows[id].put("$" + Game.num(c), Game.cash >= c, Game.cash / c)
		can = can or Game.cash >= c
	_up_all.disabled = not can
	_up_empty.visible = _up_rows.is_empty()
	_up_own_l.visible = Game.ups.size() > 0

# ------------------------------------------------------------------ franchise
func _build_franchise(p: VBoxContainer) -> void:
	var h := Look.hbox(14)
	p.add_child(h)
	h.add_child(Look.icon("star", 54))
	var v := Look.vbox(-3)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(v)
	_fr.have = Look.label("", 20, Look.CHIP, Look.display)
	v.add_child(_fr.have)
	_fr.bonus = Look.wrap("", 14, Look.TEXT, Look.medium)
	v.add_child(_fr.bonus)
	p.add_child(Look.wrap("Sell this business and start a bigger one. Cash, machines and upgrades go. Your potato count, location, Spud-dex, awards and perks stay.", 14, Look.MUTE))
	_fr.go = Look.button("", func(): ask_prestige.emit(), Look.DANGER, 14)
	_fr.go.clip_text = true
	p.add_child(_fr.go)
	_fr.next = Look.wrap("", 14, Look.MUTE, Look.medium)
	p.add_child(_fr.next)
	_fr.bar = Parts.Meter.new(6)
	p.add_child(_fr.bar)
	var m := Look.margin(0, 8, 0, 0)
	p.add_child(m)
	m.add_child(Look.label("Perks", 19, Look.TEXT, Look.display))
	_fr.tree = PerkMap.new()
	_fr.tree.size_flags_vertical = Control.SIZE_EXPAND_FILL
	p.add_child(_fr.tree)
	_fr.detail = Detail.new()
	p.add_child(_fr.detail)
	_fr.tree.detail = _fr.detail

## Perks drawn as a transit map: each is a stop, lines light up once the stop before is yours.
class PerkMap extends Control:
	const ICON := {"fund": "cash", "genes": "peeler", "crew": "timmy", "starter": "grandma", "muscle": "spud", "loyal": "tray", "night": "clock", "bulk": "contract", "nose": "golden_spud", "keep": "ketchup", "flat": "coffee", "manager": "whistle", "fever": "dragon", "starch": "star"}
	const LINES := [Color("ffc845"), Color("7fc4d6"), Color("ef7a56"), Color("a9d177")]
	var cells := {}
	var detail: Detail
	var _t := 0.0
	var _over := ""
	func _init() -> void:
		custom_minimum_size = Vector2(270, 330)
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		for id in Data.PERKS:
			var b := Button.new()
			b.focus_mode = Control.FOCUS_NONE
			b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
			b.size = Vector2(68, 80)
			for s in ["normal", "hover", "pressed", "disabled", "focus"]: b.add_theme_stylebox_override(s, StyleBoxEmpty.new())
			b.pressed.connect(func(): Sfx.play("achieve" if Game.buy_perk(id) else "deny"); _tell(id))
			b.mouse_entered.connect(func(): _over = id; _tell(id); queue_redraw())
			b.mouse_exited.connect(func(): _over = ""; queue_redraw())
			add_child(b)
			cells[id] = [b]
		resized.connect(_layout)
	func _at(id: String) -> Vector2:
		var d: Array = Data.PERKS[id]
		return Vector2((d[3] + 0.5) * size.x / 4.0, 30.0 + d[4] * (size.y - 24.0) / 4.0)
	func _layout() -> void: for id in cells: cells[id][0].position = _at(id) - Vector2(34, 32)
	func _process(dt: float) -> void:
		_t += dt
		if is_visible_in_tree(): queue_redraw()
	func _tell(id: String) -> void:
		var d: Array = Data.PERKS[id]
		var lv := Game.perk(id)
		var n: int = d[2].size()
		var cost := Game.perk_cost(id)
		var f := ""
		if not Game.perk_open(id): f = "Get %s first" % Data.PERKS[d[5]][0]
		elif cost < 0: f = "Yours"
		else: f = "%s%d Golden Spud%s" % ["Level %d of %d, next for " % [lv, n] if n > 1 else "", cost, "" if cost == 1 else "s"]
		detail.put(Look.tex(ICON[id]), d[0], d[1], f)
	func _draw() -> void:
		for id in Data.PERKS:
			var d: Array = Data.PERKS[id]
			if d[5] == "": continue
			var a := _at(d[5])
			var b := _at(id)
			var col: Color = LINES[d[3]] if Game.perk(d[5]) > 0 else Look.LINE
			var pts := PackedVector2Array([a, b])
			if absf(a.x - b.x) > 1.0: pts = PackedVector2Array([a, Vector2(b.x - 34, a.y), Vector2(b.x, a.y + 34), b])
			draw_polyline(pts, Look.BOARD_LO, 13.0, true)
			draw_polyline(pts, col, 8.0, true)
		for id in Data.PERKS:
			var d: Array = Data.PERKS[id]
			var c := _at(id)
			var lv := Game.perk(id)
			var n: int = d[2].size()
			var cost := Game.perk_cost(id)
			var open := Game.perk_open(id)
			var can: bool = open and cost >= 0 and Game.spud_points >= cost
			var r := 25.0 + (2.0 if _over == id else 0.0)
			draw_circle(c + Vector2(0, 3), r + 3, Color(0, 0, 0, 0.3), true, -1.0, true)
			draw_circle(c, r + 3, Look.TEXT if open else Look.LINE, true, -1.0, true)
			draw_circle(c, r - 1, Look.BOARD_HI if open else Look.BOARD_LO, true, -1.0, true)
			if can: draw_arc(c, r + 6.5, 0, TAU, 40, Color(Look.CHIP, 0.55 + 0.45 * sin(_t * 4.0)), 2.5, true)
			for i in n:
				var g := 0.10 if n > 1 else 0.0
				var a0 := -PI / 2 + TAU * i / n + g
				var a1 := -PI / 2 + TAU * (i + 1) / n - g
				if i < lv: draw_arc(c, r + 1.2, a0, a1, 24, LINES[d[3]], 5.5, true)
			draw_texture_rect(Look.tex(ICON[id]), Rect2(c - Vector2(20, 20), Vector2(40, 40)), false, Color.WHITE if open else Color(1, 1, 1, 0.28))
			var t := "Yours" if cost < 0 else str(cost)
			var w := Look.width(Look.bold, t, 15) + (0.0 if cost < 0 else 14.0)
			var p := c + Vector2(-w / 2, 46)
			var tc := Look.MUTE if cost < 0 or not open else (Look.CHIP if can else Look.TEXT)
			if cost >= 0: draw_texture_rect(Look.glyph("star"), Rect2(p.x, p.y - 11.5, 12, 12), false, tc)
			Look.write(self, Look.bold, t, p + Vector2(0.0 if cost < 0 else 15.0, 0), 15, tc, 0.0, 5, Look.BOARD)

func _fr_refresh() -> void:
	var g := Game.prestige_gain()
	_fr.have.text = "%d Golden Spud%s" % [Game.spud_points, "" if Game.spud_points == 1 else "s"]
	_fr.bonus.text = "%d earned so far: everything runs %d%% better" % [Game.spud_total, roundi((Game.spud_bonus() - 1.0) * 100)] if Game.spud_total > 0 else "Spend them on perks that last forever"
	var a := Game.PRESTIGE_BASE * pow(g, 1.0 / 0.33) if g > 0 else 0.0
	var b := Game.prestige_next()
	_fr.bar.value = clampf((Game.run_earned - a) / (b - a), 0, 1)
	_fr.next.text = "%s at $%s earned. You are at $%s." % ["Next Golden Spud" if g > 0 else "First Golden Spud", Game.num(b), Game.num(Game.run_earned)]
	_fr.go.text = "New franchise: +%d Golden Spud%s" % [g, "" if g == 1 else "s"] if g > 0 else "Not ready to franchise yet"
	_fr.go.disabled = g < 1

# ------------------------------------------------------------------ spud-dex and awards
func _build_dex(p: VBoxContainer) -> void:
	_dex_head = Look.wrap("", 15, Look.MUTE)
	p.add_child(_dex_head)
	var v := _scroll(p)
	var g := GridContainer.new()
	g.columns = 3
	g.add_theme_constant_override("h_separation", 4)
	g.add_theme_constant_override("v_separation", 3)
	v.add_child(g)
	var det := Detail.new()
	p.add_child(det)
	_dex.detail = det
	for id in Data.SPUDS:
		var s := Parts.Sticker.new(id)
		s.name_ = Data.SPUDS[id][0]
		s.col = Color.html(Data.SPUDS[id][4]).lerp(Color.html(Data.SPUDS[id][5]), 0.35)
		s.mouse_entered.connect(func(): _dex_tell(id))
		g.add_child(s)
		_dex[id] = s
func _dex_tell(id: String) -> void:
	var d: Array = Data.SPUDS[id]
	var n: int = Game.spuds.get(id, 0)
	if n == 0:
		_dex.detail.put(Look.glyph("spuds"), "Not found yet", "Turns up from %s onward." % Data.ERAS[d[1]].name if d[1] > Game.era else "Out there somewhere. Keep peeling by hand.", "", Look.MUTE)
		return
	var st := Game.stars(id)
	_dex.detail.put(Look.tex("spud_" + id), d[0], d[7], "Worth ×%s. Peeled %d%s" % [Game.mult(d[3]), n, "." if st >= 4 else ", next star at %d." % Data.STAR_REQ[st]])
func _dex_update() -> void:
	_dex_head.text = "%d of %d varieties found. Each star raises fry prices by 2%%, now +%d%%." % [Game.spuds.size(), Data.SPUDS.size(), Game.star_count() * 2]
	for id in Data.SPUDS:
		_dex[id].known = Game.spuds.get(id, 0) > 0
		_dex[id].stars = Game.stars(id)
		_dex[id].queue_redraw()

func _build_awards(p: VBoxContainer) -> void:
	_aw_head = Look.wrap("", 15, Look.MUTE)
	p.add_child(_aw_head)
	var v := _scroll(p)
	var g := GridContainer.new()
	g.columns = 5
	g.add_theme_constant_override("h_separation", 5)
	g.add_theme_constant_override("v_separation", 8)
	v.add_child(g)
	var det := Detail.new()
	p.add_child(det)
	_aw.detail = det
	_aw.pins = []
	for i in Data.ACHIEVEMENTS.size():
		var pin := Parts.Pin.new(i)
		pin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		pin.mouse_entered.connect(func(): _aw_tell(i))
		g.add_child(pin)
		_aw.pins.append(pin)
func _aw_tell(i: int) -> void:
	var a: Array = Data.ACHIEVEMENTS[i]
	var on := Game.ach_has(i)
	_aw.detail.put(_aw.pins[i].pic, a[2], a[3], "Earned: fry prices +1%" if on else "Not earned yet", Look.CHIP if on else Look.MUTE)
func _aw_update() -> void:
	_aw_head.text = "%d of %d earned. Each one raises fry prices by 1%%." % [Game.ach.size(), Data.ACHIEVEMENTS.size()]
	for i in _aw.pins.size(): _aw.pins[i].on = Game.ach_has(i); _aw.pins[i].queue_redraw()

# ------------------------------------------------------------------ the sign outside
## How many things you can afford that you do not have yet. Which one is worth it is for the player to find out.
func news() -> int:
	return Data.upgrades().keys().filter(func(i): return Game.up_available(i) and Game.cash >= Data.upgrades()[i].cost).size() + Data.BUILDINGS.keys().filter(func(i): return Game.owned[i] == 0 and Game.b_visible(i) and Game.cash >= Game.cost(i)).size()

# ------------------------------------------------------------------ refresh
func rebuild_dynamic() -> void:
	if not is_inside_tree(): return
	for c in _up_own.get_children(): c.queue_free()
	for id in Game.ups:
		var u: Dictionary = Data.upgrades()[id]
		var sl := Look.panel(Look.flat(Color(0, 0, 0, 0.22), 6, 4, 4))
		sl.tooltip_text = "%s\n%s" % [u.name, u.desc]
		sl.add_child(Look.icon(u.icon, 36))
		_up_own.add_child(sl)
	_dex_update()
	_aw_update()
	refresh(true)

func refresh(full := false) -> void:
	if _rows.is_empty() or not _aw.has("pins"): return
	var ups_n: int = Data.upgrades().keys().filter(func(i): return Game.up_available(i) and Game.cash >= Data.upgrades()[i].cost).size()
	var gain := Game.prestige_gain()
	for k in _tab_b: _tab_b[k].put(k == tab, str(ups_n) if k == "upgrades" and ups_n else "+%d" % gain if k == "franchise" and gain > 0 else "")
	if tab == "machines": _machines_refresh(full)
	elif tab == "upgrades": _up_refresh()
	elif tab == "franchise":
		_fr_refresh()
		if full and _fr.detail.head.text == "": _fr.detail.put(Look.tex("star"), "Point at a perk", "Perks survive every franchise. Follow a line to unlock the next stop.")
	elif tab == "dex" and full:
		_dex_update()
		if _dex.detail.head.text == "": _dex_tell("russet")
	elif tab == "awards" and full and _aw.detail.head.text == "": _aw_tell(0)

func _machines_refresh(full: bool) -> void:
	_auto.visible = Game.perk("manager") > 0
	_auto.text = "Auto: on" if Game.autobuy else "Auto: off"
	for k in _heads:
		_heads[k].text = "by hand for now" if Game.hands[k] else "%s/s" % Game.num(Game.eff(k))
	for id in _rows:
		var r: Row = _rows[id]
		r.visible = Game.b_visible(id)
		if not r.visible: continue
		var n := _amount(id)
		var c := Game.cost(id, n)
		var o: int = Game.owned[id]
		var u := Game.unit_rate(id)
		var each := Game.num(u) if u >= 1.0 else "%.2f" % u
		r.price.put("$" + Game.num(c), Game.cash >= c, Game.cash / c)
		var st := 0.0
		var prev := 0
		for t in 4:
			var q: int = Data.TIER_REQ[t]
			if o >= q: st = t + 1.0
			else:
				st += float(o - prev) / (q - prev)
				break
			prev = q
		r.put(Data.BUILDINGS[id][1] + ("  +%d" % n if n > 1 else ""), "+%s/s" % each, "%s/s total" % Game.num(u * o) if o else "", str(o) if o else "", o == 0 and Game.cash < c, st)
		if full:
			var nx := ""
			for t in 4:
				if not Game.has("%s_%d" % [id, t]):
					nx = "\nOwn %d to unlock %s: twice as fast." % [Data.TIER_REQ[t], Data.upgrades()["%s_%d" % [id, t]].name]
					break
			r.tooltip_text = Data.BUILDINGS[id][4] + nx

func _process(dt: float) -> void:
	if not visible: _hold = Callable(); return
	_slow += dt
	if _slow > 0.15:
		_slow = 0.0
		refresh()
	if _hold.is_valid():
		_hold_t -= dt
		if _hold_t <= 0.0:
			_hold_t = 0.07
			_hold.call(false)
