class_name Shop extends Control
## The menu board that slides in from the right: a rail of tabs and one page each for machines, upgrades, franchise,
## spud-dex and awards. The sign that opens it asks news() what is worth coming in for.

signal ask_prestige
signal ask_menu
signal ask_close

const RAIL := 68.0
const WIDTH := 492.0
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

## Rail tab. The selected one is cut from the same board as the page.
class Tab extends Button:
	var on := false
	var badge := ""
	var _glyph: Texture2D
	func _init(id: String, say: String) -> void:
		_glyph = Look.glyph(id)
		set_meta("say", say)
		custom_minimum_size = Vector2(Shop.RAIL, 84)
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		for s in ["normal", "hover", "pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	func put(o: bool, b: String) -> void:
		if o != on or b != badge: on = o; badge = b; queue_redraw()
	func _draw() -> void:
		if on: draw_rect(Rect2(4, 0, size.x - 4, size.y), Look.BOARD)
		elif is_hovered(): draw_rect(Rect2(4, 0, size.x - 4, size.y), Color(Look.TEXT, 0.05))
		var c := Look.CHIP if on else (Look.TEXT if is_hovered() else Look.MUTE)
		draw_texture_rect(_glyph, Rect2(size.x / 2 - 13, 17, 30, 30), false, c)
		Look.write(self, Look.semi, get_meta("say"), Vector2(size.x / 2 + 2, 65), 13, c, 0.5)
		if badge != "":
			var w := maxf(20.0, Look.width(Look.bold, badge, 13) + 11)
			draw_style_box(Look.flat(Look.CHIP, 10), Rect2(size.x - w - 3, 8, w, 20))
			Look.write(self, Look.bold, badge, Vector2(size.x - w / 2 - 3, 23), 13, Look.INK, 0.5)

## One line on the menu board. Hold to keep buying.
class Row extends Button:
	var nm: Label
	var sub: Label
	var count: Label
	var price: Parts.Price
	var ic: TextureRect
	var steps := 0.0       # how far to the next machine upgrade, 0..4 across the four tiers
	var _flash := 0.0
	func _init(id: String) -> void:
		custom_minimum_size = Vector2(0, 68)
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		for s in [["normal", 0.0], ["hover", 0.06], ["pressed", 0.12], ["disabled", 0.0]]: add_theme_stylebox_override(s[0], Look.flat(Color(Look.TEXT, s[1]), 6, 0, 0))
		add_theme_stylebox_override("focus", StyleBoxEmpty.new())
		var h := Look.hbox(8)
		add_child(h)
		h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		h.offset_left = 2
		h.offset_right = -6
		ic = Look.icon(id, 58)
		h.add_child(ic)
		var v := Look.vbox(-1)
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(v)
		nm = Look.label("", 19, Look.TEXT, Look.semi)
		nm.clip_text = true
		nm.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		v.add_child(nm)
		sub = Look.label("", 14, Look.MUTE, Look.medium)
		sub.clip_text = true
		v.add_child(sub)
		var room := Control.new()
		room.custom_minimum_size.y = 9
		room.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(room)
		count = Look.label("", 25, Look.TEXT, Look.display)
		count.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		count.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(count)
		price = Parts.Price.new()
		h.add_child(price)
	func flash() -> void: _flash = 1.0
	func _process(dt: float) -> void:
		if _flash > 0.0:
			_flash = maxf(0.0, _flash - dt * 4.0)
			ic.scale = Vector2.ONE * (1.0 + 0.14 * sin(_flash * PI))
			ic.pivot_offset = ic.size / 2
			queue_redraw()
	func _draw() -> void:
		draw_line(Vector2(0, size.y - 0.5), Vector2(size.x, size.y - 0.5), Color(Look.LINE, 0.8), 1.0)
		if _flash > 0.0: draw_style_box(Look.flat(Color(Look.CHIP, 0.22 * _flash), 6), Rect2(Vector2.ZERO, size))
		for i in 4:      # four ticks: 10, 25, 50 and 100 owned
			var r := Rect2(68 + i * 25, size.y - 15, 22, 4)
			draw_rect(r, Color(0, 0, 0, 0.32))
			var k := clampf(steps - i, 0.0, 1.0)
			if k > 0.0: draw_rect(Rect2(r.position, Vector2(22 * k, 4)), Look.CHIP if k >= 1.0 else Look.MUTE)

## Upgrades are paper coupons: a coloured stub, a perforation, the offer.
class Coupon extends Button:
	const STUB := {"price": Color("c4452b"), "yield": Color("dca02e"), "brush": Color("3f7f93"), "hand": Color("3f7f93"), "lead": Color("6b8f3f"), "ability": Color("6d4c91"), "all": Color("2f4a66"), "building": Color("3b7565")}
	var price: Parts.Price
	var tint := Look.LINE
	var ok := false
	func _init(u: Dictionary) -> void:
		set_meta("say", u.name)
		tint = STUB.get(u.type, Look.LINE)
		custom_minimum_size = Vector2(0, 90)
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		for s in ["normal", "hover", "pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
		var h := Look.hbox(0)
		add_child(h)
		h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		h.offset_right = -12
		var st := Look.margin(8, 0, 8, 0)
		h.add_child(st)
		st.add_child(Look.icon(u.icon, 56))
		var m := Look.margin(16, 7, 0, 9)
		m.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(m)
		var v := Look.vbox(0)
		m.add_child(v)
		var n := Look.label(u.name, 17, Look.INK, Look.display)
		n.clip_text = true
		n.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		v.add_child(n)
		var r := Look.hbox(10)
		r.size_flags_vertical = Control.SIZE_EXPAND_FILL
		v.add_child(r)
		var d := Look.wrap(u.desc, 14, Look.INK2)
		d.add_theme_constant_override("line_spacing", -1)
		d.max_lines_visible = 3
		d.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		r.add_child(d)
		price = Parts.Price.new(true)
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
		draw_style_box(s, Rect2(0, 0, 72, h))
		for i in int(h / 9.0): draw_circle(Vector2(72, 6 + i * 9.0), 2.3, Look.BOARD, true, -1.0, true)

## Reads out whatever the pointer is on. Shared by the dex, the awards and the perk map.
class Detail extends PanelContainer:
	var pic: TextureRect
	var head: Label
	var body: Label
	var foot: Label
	func _init() -> void:
		add_theme_stylebox_override("panel", Look.flat(Color(0, 0, 0, 0.28), 7, 14, 10))
		custom_minimum_size.y = 118
		var h := Look.hbox(14)
		add_child(h)
		pic = Look.picture(null, 74)
		h.add_child(pic)
		var v := Look.vbox(1)
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(v)
		head = Look.wrap("", 19, Look.TEXT, Look.display)
		head.add_theme_constant_override("line_spacing", -4)
		v.add_child(head)
		body = Look.wrap("", 15, Look.MUTE)
		v.add_child(body)
		foot = Look.wrap("", 15, Look.CHIP, Look.semi)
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
	var rail_bg := Look.board(Vector4(4, 0, 0, 0), Look.BOARD_LO, 0.0)
	add_child(rail_bg)
	rail_bg.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	rail_bg.offset_right = RAIL
	var page_bg := Look.board()
	add_child(page_bg)
	page_bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	page_bg.offset_left = RAIL
	var rail := Look.vbox(0)
	add_child(rail)
	rail.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	rail.offset_right = RAIL
	for t in TABS:
		var b := Tab.new(t[0], t[1])
		b.pressed.connect(func(): Sfx.play("click"); show_tab(t[0]))
		rail.add_child(b)
		_tab_b[t[0]] = b
	var sp := Control.new()
	sp.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rail.add_child(sp)
	var mb := Tab.new("menu", "Menu")
	mb.pressed.connect(func(): Sfx.play("click"); ask_menu.emit())
	rail.add_child(mb)
	var mc := Look.margin(18, 14, 14, 14)
	add_child(mc)
	mc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mc.offset_left = RAIL
	for t in TABS:
		var p := Look.vbox(8)
		mc.add_child(p)
		_pages[t[0]] = p
		call("_build_" + t[0], p)
	var out := Parts.PullTab.new()
	add_child(out)
	out.position = Vector2(-Parts.PullTab.W, 18)
	out.pressed.connect(func(): ask_close.emit())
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

func _title(p: Control, t: String) -> HBoxContainer:
	var h := Look.hbox(8)
	h.custom_minimum_size.y = 40
	p.add_child(h)
	var l := Look.label(t, 27, Look.TEXT, Look.display)
	l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(l)
	h.add_child(Look.spacer())
	return h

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
	var h := _title(p, "Machines")
	_auto = Look.button("Auto-buy: off", func(): Game.autobuy = not Game.autobuy; refresh(true), Look.QUIET, 15)
	_auto.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(_auto)
	var seg := Look.segments(["×1", "×10", "Max"], 0, func(i): buy_n = [1, 10, 0][i]; refresh(true))
	seg.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(seg)
	var v := _scroll(p)
	for k in Data.KINDS:
		var hm := Look.margin(0, 4 if k == "peel" else 16, 0, 2)
		v.add_child(hm)
		var hd := Look.hbox(9)
		hm.add_child(hd)
		hd.add_child(Look.mark(k, 21, Look.MUTE))
		hd.add_child(Look.label(Data.KIND_NAMES[k], 19, Look.TEXT, Look.display))
		var r := Look.label("", 16, Look.MUTE, Look.medium)
		hd.add_child(r)
		hd.add_child(Look.spacer())
		var tag := Look.label("Slowest", 16, Look.VERM.lightened(0.15), Look.semi)
		hd.add_child(tag)
		_heads[k] = [r, tag]
		for id in Game.of_kind(k):
			var row := Row.new(id)
			row.nm.text = Data.BUILDINGS[id][1]
			if row.nm.text.length() > 16: row.nm.add_theme_font_size_override("font_size", 17)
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
	var h := _title(p, "Upgrades")
	_up_all = Look.button("Buy everything", func(): _buy_all(), Look.PRIMARY, 16)
	h.add_child(_up_all)
	var v := _scroll(p, 8)
	_up_list = Look.vbox(9)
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
	_title(p, "Franchise")
	var h := Look.hbox(14)
	p.add_child(h)
	h.add_child(Look.icon("star", 76))
	var v := Look.vbox(-3)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(v)
	_fr.have = Look.label("", 25, Look.CHIP, Look.display)
	v.add_child(_fr.have)
	_fr.bonus = Look.label("", 16, Look.TEXT, Look.medium)
	v.add_child(_fr.bonus)
	p.add_child(Look.wrap("Sell this business and start a bigger one. Cash, machines and upgrades go. Your potato count, location, Spud-dex, awards and perks stay.", 15, Look.MUTE))
	_fr.go = Look.button("", func(): ask_prestige.emit(), Look.DANGER, 16)
	_fr.go.clip_text = true
	p.add_child(_fr.go)
	_fr.next = Look.label("", 15, Look.MUTE, Look.medium)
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
		custom_minimum_size = Vector2(380, 350)
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		for id in Data.PERKS:
			var b := Button.new()
			b.focus_mode = Control.FOCUS_NONE
			b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
			b.size = Vector2(76, 80)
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
	func _layout() -> void: for id in cells: cells[id][0].position = _at(id) - Vector2(38, 32)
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
			var r := 27.0 + (2.0 if _over == id else 0.0)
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
	_fr.go.text = "Open a new franchise: +%d Golden Spud%s" % [g, "" if g == 1 else "s"] if g > 0 else "Not ready to franchise yet"
	_fr.go.disabled = g < 1

# ------------------------------------------------------------------ spud-dex and awards
func _build_dex(p: VBoxContainer) -> void:
	_title(p, "Spud-dex")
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
	_title(p, "Awards")
	_aw_head = Look.wrap("", 15, Look.MUTE)
	p.add_child(_aw_head)
	var v := _scroll(p)
	var g := GridContainer.new()
	g.columns = 7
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
## What the shop has for you: {n: things you can afford that you do not have yet, name, price, near: 0..1}
func news() -> Dictionary:
	var n := 0
	var goal := ""
	var name_ := ""
	var c := INF
	for id in Data.upgrades():
		if not Game.up_available(id): continue
		var u: Dictionary = Data.upgrades()[id]
		if Game.cash >= u.cost: n += 1
		elif u.cost < c: c = u.cost; goal = id; name_ = u.name
	for id in Data.BUILDINGS:
		if not Game.b_visible(id): continue
		var p := Game.cost(id)
		if Game.owned[id] == 0 and Game.cash >= p: n += 1
	# until every stage has somebody, that is all that matters
	var first := INF
	for k in Data.KINDS:
		var id: String = Game.of_kind(k)[0]
		if Game.hands[k] and Game.cost(id) < first: first = Game.cost(id); goal = id; name_ = Data.BUILDINGS[id][1]; c = first
	if first == INF and Game.owned[Game.of_kind("peel")[0]] > 0:
		for id in Game.of_kind(Game.bottleneck()):
			if Game.b_visible(id) and Game.cost(id) < c: c = Game.cost(id); goal = id; name_ = Data.BUILDINGS[id][1]
	return {"n": n, "goal": goal, "name": name_, "price": c, "near": clampf(Game.cash / c, 0.0, 1.0) if c < INF else 0.0}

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
	var neck := Game.neck()
	_auto.visible = Game.perk("manager") > 0
	_auto.text = "Auto-buy: on" if Game.autobuy else "Auto-buy: off"
	for k in _heads:
		_heads[k][0].text = "by hand for now" if Game.hands[k] else "%s/s" % Game.num(Game.eff(k))
		_heads[k][1].visible = k == neck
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
		r.count.text = str(o) if o else ""
		r.nm.text = Data.BUILDINGS[id][1] + ("  +%d" % n if n > 1 else "")
		r.sub.text = "%s/s each, %s/s in all" % [each, Game.num(u * o)] if o else "%s/s each" % each
		r.ic.modulate = Color.WHITE if o or Game.cash >= c else Color(1, 1, 1, 0.55)
		var st := 0.0
		var prev := 0
		for t in 4:
			var q: int = Data.TIER_REQ[t]
			if o >= q: st = t + 1.0
			else:
				st += float(o - prev) / (q - prev)
				break
			prev = q
		if st != r.steps: r.steps = st; r.queue_redraw()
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
