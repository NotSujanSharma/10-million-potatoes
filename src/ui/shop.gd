class_name Shop extends PanelContainer
## Right-hand panel: Machines, Upgrades, Franchise, Spud-dex, Awards.
signal ask_prestige
const TABS := [["machines", "Machines", "robot"], ["upgrades", "Upgrades", "ketchup"], ["franchise", "Franchise", "star"], ["dex", "Spud-dex", "spud_russet"], ["awards", "Awards", "crown"]]
var tab := "machines"
var buy_n := 1
var _pages := {}
var _tab_b := {}
var _rows := {}
var _heads := {}
var _up_list: VBoxContainer
var _up_rows := {}
var _up_own: HFlowContainer
var _up_all: Button
var _up_empty: Label
var _buy_b := {}
var _auto: Button
var _fr := {}
var _perks := {}
var _dex := {}
var _dex_head: Label
var _aw := {}
var _aw_head: Label
var _hold: Callable
var _hold_t := 0.0
var _slow := 0.0

## One purchasable line. Hold to repeat.
class Row extends Button:
	var nm: Label; var sub: Label; var cost: Label; var count: Label; var ic: TextureRect; var lit := -1
	func _init(icon_id: String) -> void:
		custom_minimum_size = Vector2(0, 66); size_flags_horizontal = Control.SIZE_EXPAND_FILL; Look.style_button(self, Look.PAPER, Look.INK, 16, 10, 6)
		var h := Look.hbox(8); add_child(h); h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 6); h.offset_right = -10
		ic = Look.icon(icon_id, 52); h.add_child(ic)
		var v := Look.vbox(-2); v.alignment = BoxContainer.ALIGNMENT_CENTER; v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(v)
		nm = Look.label("", 20, Look.INK, Look.heavy); nm.clip_text = true; nm.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS; v.add_child(nm); sub = Look.label("", 15, Look.FADED, Look.medium); sub.clip_text = true; sub.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS; v.add_child(sub)
		var r := Look.vbox(-4); r.alignment = BoxContainer.ALIGNMENT_CENTER; h.add_child(r)
		count = Look.label("", 24, Look.INK, Look.heavy); count.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; r.add_child(count); cost = Look.label("", 18, Look.GREEN, Look.heavy); cost.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; r.add_child(cost)
	func afford(ok: bool) -> void:
		if lit == int(ok): return
		lit = int(ok); cost.add_theme_color_override("font_color", Look.GREEN if ok else Look.DRED); ic.modulate = Color.WHITE if ok else Color(1, 1, 1, 0.72)
		add_theme_stylebox_override("normal", Look.box(Look.PAPER if ok else Color("ecd6ab"), Look.INK if ok else Color(Look.INK, 0.45), 3, 10, 6, 3 if ok else 0))

func _ready() -> void:
	add_theme_stylebox_override("panel", Look.box(Look.PAPER2, Look.INK, 4, 16, 0, 5)); custom_minimum_size.x = 446; clip_contents = false
	var v := Look.vbox(0); add_child(v)
	var m := MarginContainer.new(); for s in ["left", "right", "top"]: m.add_theme_constant_override("margin_" + s, 5)
	v.add_child(m); var hv := Look.vbox(0); m.add_child(hv); hv.add_child(Look.Stripes.new(24))
	var tb := Look.hbox(4); hv.add_child(tb)
	for t in TABS:
		var b := Button.new(); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; b.custom_minimum_size = Vector2(80, 68); Look.style_button(b, Look.PAPER, Look.INK, 14, 10, 3); b.text = t[1]; b.icon = Look.tex(t[2]); b.expand_icon = true; b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER; b.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP; b.add_theme_constant_override("h_separation", 0)
		b.pressed.connect(func(): Sfx.play("click"); show_tab(t[0])); tb.add_child(b); _tab_b[t[0]] = b
	var mc := MarginContainer.new(); mc.size_flags_vertical = Control.SIZE_EXPAND_FILL; for s in ["left", "right", "top", "bottom"]: mc.add_theme_constant_override("margin_" + s, 9)
	v.add_child(mc)
	for t in TABS: var p := Look.vbox(6); mc.add_child(p); _pages[t[0]] = p; call("_build_" + t[0], p)
	for s in [Game.bought, Game.prestiged]: s.connect(func(_a = null, _b = null): rebuild_dynamic())
	Game.reset_done.connect(rebuild_dynamic); Game.discovered.connect(func(_i): _dex_update()); Game.achievement.connect(func(_i): _aw_update())
	show_tab("machines"); rebuild_dynamic()

func show_tab(t: String) -> void:
	tab = t
	for k in _pages:
		_pages[k].visible = k == t; var on: bool = k == t; var c := Look.MUSTARD if on else Look.PAPER
		for st in ["normal", "hover"]: _tab_b[k].add_theme_stylebox_override(st, Look.box(c if st == "normal" else c.lightened(0.15), Look.INK, 3, 10, 4, 0 if on else 3))
	refresh(true)
func _scroll(p: Control) -> VBoxContainer:
	var s := ScrollContainer.new(); s.size_flags_vertical = Control.SIZE_EXPAND_FILL; s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; p.add_child(s)
	var m := MarginContainer.new(); m.size_flags_horizontal = Control.SIZE_EXPAND_FILL; m.add_theme_constant_override("margin_right", 6); m.add_theme_constant_override("margin_bottom", 6); s.add_child(m); var v := Look.vbox(7); m.add_child(v); return v
func _holdable(b: Button, cb: Callable) -> void:
	b.button_down.connect(func(): cb.call(true); _hold = cb; _hold_t = 0.38); b.button_up.connect(func(): _hold = Callable())

# ------------------------------------------------------------------ machines
func _build_machines(p: VBoxContainer) -> void:
	var h := Look.hbox(6); p.add_child(h); h.add_child(Look.label("Buy", 18))
	for n in [1, 10, 0]:
		var b := Look.button("Max" if n == 0 else "×%d" % n, func(): buy_n = n; _buy_mode(), Look.PAPER, Look.INK, 17); b.custom_minimum_size = Vector2(58, 0); h.add_child(b); _buy_b[n] = b
	h.add_child(Look.spacer()); _auto = Look.button("Auto-buy: off", func(): Game.autobuy = not Game.autobuy; refresh(true), Look.PAPER, Look.INK, 16); h.add_child(_auto); _buy_mode()
	var v := _scroll(p)
	for k in Data.KINDS:
		var hd := Look.hbox(8); v.add_child(hd); hd.add_child(Look.label(Data.KIND_NAMES[k].to_upper(), 21, Look.DRED, Look.heavy)); var r := Look.label("", 17, Look.FADED); hd.add_child(r); hd.add_child(Look.spacer())
		var tag := Look.panel(Look.box(Look.RED, Look.INK, 2, 6, 2, 0)); var tl := Look.label(" SLOWEST ", 14, Look.PAPER, Look.heavy); tag.add_child(tl); hd.add_child(tag); _heads[k] = [r, tag]
		for id in Game.of_kind(k):
			var row := Row.new(id); v.add_child(row); _rows[id] = row; row.nm.text = Data.BUILDINGS[id][1]
			_holdable(row, func(first): _buy(id, first))
func _buy_mode() -> void:
	for n in _buy_b: var on: bool = n == buy_n; _buy_b[n].add_theme_stylebox_override("normal", Look.box(Look.MUSTARD if on else Look.PAPER, Look.INK, 3, 10, 6, 0 if on else 3))
	refresh(true)
func _amount(id: String) -> int: return maxi(1, Game.max_afford(id)) if buy_n == 0 else buy_n
func _buy(id: String, first: bool) -> void:
	if Game.b_visible(id) and Game.buy(id, _amount(id)): Sfx.play("buy", randf_range(0.95, 1.08), -5)
	elif first: Sfx.play("deny", 1.0, -6)

# ------------------------------------------------------------------ upgrades
func _build_upgrades(p: VBoxContainer) -> void:
	_up_all = Look.button("Buy everything affordable", func(): _buy_all(), Look.MUSTARD, Look.INK, 18); p.add_child(_up_all)
	var v := _scroll(p); _up_list = Look.vbox(7); v.add_child(_up_list); _up_empty = Look.wrap("Nothing new on the menu. Earn more, or own 10, 25, 50 or 100 of a machine to unlock its next upgrade.", 17, Look.FADED); v.add_child(_up_empty)
	v.add_child(Look.label("OWNED", 19, Look.DRED, Look.heavy)); _up_own = HFlowContainer.new(); v.add_child(_up_own)
func _buy_all() -> void:
	var l: Array = Data.upgrades().keys().filter(func(i): return Game.up_available(i)); l.sort_custom(func(a, b): return Data.upgrades()[a].cost < Data.upgrades()[b].cost); var n := 0
	for i in l: if Game.buy_upgrade(i): n += 1
	Sfx.play("buy" if n else "deny")
func _up_refresh() -> void:
	var want: Array = Data.upgrades().keys().filter(func(i): return Game.up_available(i)); want.sort_custom(func(a, b): return Data.upgrades()[a].cost < Data.upgrades()[b].cost)
	if want != _up_rows.keys():
		for r in _up_rows.values(): r.queue_free()
		_up_rows = {}
		for id in want:
			var u: Dictionary = Data.upgrades()[id]; var row := Row.new(u.icon); row.nm.text = u.name; row.sub.text = u.desc; row.sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; row.sub.clip_text = false; row.sub.text_overrun_behavior = TextServer.OVERRUN_NO_TRIMMING; row.custom_minimum_size.y = 78; row.sub.max_lines_visible = 2
			row.pressed.connect(func(): Sfx.play("buy" if Game.buy_upgrade(id) else "deny")); _up_list.add_child(row); _up_rows[id] = row
	var can := false
	for id in _up_rows: var c: float = Data.upgrades()[id].cost; _up_rows[id].cost.text = "$" + Game.num(c); _up_rows[id].afford(Game.cash >= c); can = can or Game.cash >= c
	_up_all.disabled = not can; _up_empty.visible = _up_rows.is_empty()

# ------------------------------------------------------------------ franchise
func _build_franchise(p: VBoxContainer) -> void:
	var c := Look.panel(Look.box(Look.PAPER, Look.INK, 3, 12, 10, 0)); p.add_child(c); var v := Look.vbox(5); c.add_child(v)
	var h := Look.hbox(8); v.add_child(h); h.add_child(Look.icon("star", 58)); var hv := Look.vbox(-3); hv.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(hv); _fr.have = Look.label("", 24, Look.INK, Look.heavy); hv.add_child(_fr.have); _fr.bonus = Look.label("", 16, Look.GREEN); hv.add_child(_fr.bonus)
	v.add_child(Look.wrap("Sell this business and start a bigger one. Cash, machines and upgrades reset. Your potato count, location, Spud-dex, awards and perks stay.", 15, Look.FADED))
	_fr.bar = Look.Bar.new(22); v.add_child(_fr.bar); _fr.go = Look.button("", func(): ask_prestige.emit(), Look.RED, Look.PAPER, 20); v.add_child(_fr.go)
	p.add_child(Look.label("PERKS", 20, Look.DRED, Look.heavy)); var sv := _scroll(p); var t := PerkTree.new(); sv.add_child(t); _fr.tree = t
class PerkTree extends Control:
	const CW := 104.0
	const CH := 114.0
	const ICON := {"fund": "cash", "genes": "peeler", "crew": "timmy", "starter": "grandma", "muscle": "spud", "loyal": "tray", "night": "clock", "bulk": "contract", "nose": "golden_spud", "keep": "ketchup", "flat": "coffee", "manager": "whistle", "fever": "dragon", "starch": "star"}
	var cells := {}
	func _init() -> void:
		custom_minimum_size = Vector2(CW * 4, CH * 4)
		for id in Data.PERKS:
			var d: Array = Data.PERKS[id]; var b := Button.new(); Look.style_button(b, Look.PAPER, Look.INK, 14, 10, 4); b.position = Vector2(d[3] * CW + 2, d[4] * CH + 2); b.size = Vector2(CW - 8, CH - 12); b.tooltip_text = "%s\n%s" % [d[0], d[1]]; add_child(b)
			var v := Look.vbox(-2); b.add_child(v); v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 4); v.alignment = BoxContainer.ALIGNMENT_CENTER
			var ic := Look.icon(ICON[id], 40); ic.size_flags_horizontal = Control.SIZE_SHRINK_CENTER; v.add_child(ic); var n := Look.wrap(d[0], 14, Look.INK, Look.bold); n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; n.add_theme_constant_override("line_spacing", -3); v.add_child(n)
			var c := Look.label("", 15, Look.DRED, Look.heavy); c.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(c); cells[id] = [b, c, ic]
			b.pressed.connect(func(): Sfx.play("achieve" if Game.buy_perk(id) else "deny"))
	func _draw() -> void:
		for id in Data.PERKS:
			var d: Array = Data.PERKS[id]
			if d[5] == "": continue
			var q: Array = Data.PERKS[d[5]]; var a := Vector2(q[3] * CW + CW / 2 - 2, q[4] * CH + CH - 14); var b := Vector2(d[3] * CW + CW / 2 - 2, d[4] * CH + 4); draw_line(a, b, Look.INK, 8); draw_line(a, b, Look.MUSTARD if Game.perk(d[5]) > 0 else Look.FADED, 4)
	func update() -> void:
		for id in cells:
			var c: Array = cells[id]; var l: Array = Data.PERKS[id][2]; var lv := Game.perk(id); var cost := Game.perk_cost(id); var open := Game.perk_open(id)
			c[1].text = ("%d/%d  " % [lv, l.size()] if l.size() > 1 else "") + ("DONE" if cost < 0 else "%d ★" % cost); var can: bool = open and cost >= 0 and Game.spud_points >= cost
			c[1].add_theme_color_override("font_color", Look.GREEN if can or cost < 0 else Look.DRED); c[0].modulate = Color.WHITE if open else Color(1, 1, 1, 0.55)
			c[0].add_theme_stylebox_override("normal", Look.box(Color("ffe08a") if cost < 0 else Look.PAPER if can else Color("ecd6ab"), Look.INK, 3, 10, 4, 3 if can else 0))
		queue_redraw()
func _fr_refresh() -> void:
	var g := Game.prestige_gain(); _fr.have.text = "%d Golden Spud%s to spend" % [Game.spud_points, "" if Game.spud_points == 1 else "s"]; _fr.bonus.text = "%d earned in total: everything +%d%%" % [Game.spud_total, roundi((Game.spud_bonus() - 1.0) * 100)]
	var a := Game.PRESTIGE_BASE * pow(g, 1.0 / 0.33); var b := Game.prestige_next(); _fr.bar.value = clampf((Game.run_earned - (a if g > 0 else 0.0)) / (b - (a if g > 0 else 0.0)), 0, 1); _fr.bar.text = "next Golden Spud: $%s / $%s" % [Game.num(Game.run_earned), Game.num(b)]
	_fr.go.text = "Open a new franchise: +%d Golden Spud%s" % [g, "" if g == 1 else "s"] if g > 0 else "Earn $%s in this franchise first" % Game.num(b); _fr.go.disabled = g < 1

# ------------------------------------------------------------------ spud-dex and awards
func _build_dex(p: VBoxContainer) -> void:
	_dex_head = Look.wrap("", 16, Look.INK, Look.bold); p.add_child(_dex_head); var v := _scroll(p)
	for id in Data.SPUDS:
		var c := Look.panel(Look.box(Look.PAPER, Look.INK, 3, 10, 7, 0)); v.add_child(c); var h := Look.hbox(10); c.add_child(h); var ic := Look.icon("spud_" + id, 62); h.add_child(ic); var b := Look.vbox(-2); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(b)
		var n := Look.label("", 20, Look.INK, Look.heavy); b.add_child(n); var d := Look.wrap("", 15, Look.FADED); b.add_child(d); var s := Look.label("", 16, Look.DRED); b.add_child(s); _dex[id] = [ic, n, d, s]
func _dex_update() -> void:
	_dex_head.text = "Discovered %d of %d. Every ★ raises fry prices by 2%% (now +%d%%)." % [Game.spuds.size(), Data.SPUDS.size(), Game.star_count() * 2]
	for id in _dex:
		var d: Array = Data.SPUDS[id]; var c: Array = _dex[id]; var n: int = Game.spuds.get(id, 0); var st := Game.stars(id); var known := n > 0
		c[0].modulate = Color.WHITE if known else Color(0.1, 0.05, 0.02, 0.55); c[1].text = d[0] if known else "???"; c[2].text = d[7] if known else ("Found from %s onward." % Data.ERAS[d[1]].name if d[1] > Game.era else "Out there somewhere. Keep peeling by hand.")
		c[3].text = "%s%s   worth %s×   %s" % ["★".repeat(st), "☆".repeat(4 - st), Game.mult(d[3]), "%d peeled%s" % [n, "" if st >= 4 else ", next ★ at %d" % Data.STAR_REQ[st]]] if known else "☆☆☆☆"
func _build_awards(p: VBoxContainer) -> void:
	_aw_head = Look.wrap("", 16, Look.INK, Look.bold); p.add_child(_aw_head); var v := _scroll(p)
	for i in Data.ACHIEVEMENTS.size():
		var a: Array = Data.ACHIEVEMENTS[i]; var c := Look.panel(Look.box(Look.PAPER, Look.INK, 3, 10, 6, 0)); v.add_child(c); var h := Look.hbox(8); c.add_child(h); var ic := Look.icon("crown", 40); h.add_child(ic); var b := Look.vbox(-3); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(b); b.add_child(Look.label(a[2], 18, Look.INK, Look.heavy)); b.add_child(Look.wrap(a[3], 15, Look.FADED)); _aw[i] = [c, ic]
func _aw_update() -> void:
	_aw_head.text = "%d of %d earned. Each one raises fry prices by 1%%." % [Game.ach.size(), Data.ACHIEVEMENTS.size()]
	for i in _aw: var on := Game.ach_has(i); _aw[i][0].modulate = Color.WHITE if on else Color(1, 1, 1, 0.6); _aw[i][1].modulate = Color.WHITE if on else Color(0.1, 0.05, 0.02, 0.5); _aw[i][0].add_theme_stylebox_override("panel", Look.box(Color("ffe08a") if on else Color("ecd6ab"), Look.INK if on else Color(Look.INK, 0.4), 3, 10, 6, 0))

# ------------------------------------------------------------------ refresh
func rebuild_dynamic() -> void:
	if not is_inside_tree(): return
	for c in _up_own.get_children(): c.queue_free()
	for id in Game.ups: var u: Dictionary = Data.upgrades()[id]; var t := Look.icon(u.icon, 38); t.mouse_filter = Control.MOUSE_FILTER_STOP; t.tooltip_text = "%s\n%s" % [u.name, u.desc]; _up_own.add_child(t)
	_dex_update(); _aw_update(); _fr.tree.update(); refresh(true)
func refresh(full := false) -> void:
	if _rows.is_empty() or not _fr.has("tree"): return
	var ups_n: int = Data.upgrades().keys().filter(func(i): return Game.up_available(i) and Game.cash >= Data.upgrades()[i].cost).size()
	_tab_b.upgrades.text = "Upgrades (%d)" % ups_n if ups_n else "Upgrades"; var gain := Game.prestige_gain(); _tab_b.franchise.text = "Franchise" if gain < 1 else "Fran. +%d★" % gain
	if tab == "machines":
		var neck := Game.bottleneck() if Game.rate.peel > 0.0 and not Game.at_cap() else ""; _auto.visible = Game.perk("manager") > 0; _auto.text = "Auto-buy: on" if Game.autobuy else "Auto-buy: off"
		for k in _heads: _heads[k][0].text = "%s/s" % Game.num(Game.eff(k)); _heads[k][1].visible = k == neck
		for id in _rows:
			var r: Row = _rows[id]; r.visible = Game.b_visible(id)
			if not r.visible: continue
			var n := _amount(id); var c := Game.cost(id, n); var o: int = Game.owned[id]; var u := Game.unit_rate(id); r.cost.text = "$" + Game.num(c); r.count.text = str(o) if n == 1 else "%d +%d" % [o, n]; r.sub.text = "%s/s each%s" % [Game.num(u) if u >= 1.0 else "%.2f" % u, "  ·  %s/s" % Game.num(u * o) if o else ""]; r.afford(Game.cash >= c)
			if full:
				var nx := ""
				for t in 4: if not Game.has("%s_%d" % [id, t]): nx = "\nNext upgrade: %s (own %d)" % [Data.upgrades()["%s_%d" % [id, t]].name, Data.TIER_REQ[t]]; break
				r.tooltip_text = Data.BUILDINGS[id][4] + nx
	elif tab == "upgrades": _up_refresh()
	elif tab == "franchise": _fr_refresh(); _fr.tree.update() if full else null
	elif tab == "dex": if full: _dex_update()
func _process(dt: float) -> void:
	_slow += dt
	if _slow > 0.15: _slow = 0.0; refresh()
	if _hold.is_valid():
		_hold_t -= dt
		if _hold_t <= 0.0: _hold_t = 0.07; _hold.call(false)
