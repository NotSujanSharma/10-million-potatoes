class_name Hud extends CanvasLayer
## Everything drawn over the 3D scene.
var world: World
var root: Control
var shop: Shop
var modals: Modals
var overlay: HeroOverlay
var _cash: Label
var _inc: Label
var _price: Label
var _line := {}
var _total: Label
var _goal_bar: Look.Bar
var _goal_sub: Label
var _era_l: Label
var _order: PanelContainer
var _order_v := {}
var _ab := {}
var _combo: Look.Bar
var _buffs: HBoxContainer
var _tick: Label
var _tick_i := 0
var _hint: PanelContainer
var _hint_l: Label
var _toasts: VBoxContainer
var _curtain: ColorRect
var _card: Label
var _shown_cash := 0.0
var _slow := 0.0
var _floats := 0
var _toast_q: Array = []

func _ready() -> void:
	layer = 5; root = Control.new(); root.set_anchors_preset(Control.PRESET_FULL_RECT); root.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.theme = Look.theme(); add_child(root)
	overlay = HeroOverlay.new(); overlay.hero = world.hero; overlay.set_anchors_preset(Control.PRESET_FULL_RECT); overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(overlay)
	_left(); _top(); _bottom(); _ticker()
	shop = Shop.new(); root.add_child(shop); shop.set_anchors_preset(Control.PRESET_RIGHT_WIDE); shop.offset_left = -460; shop.offset_right = -14; shop.offset_top = 14; shop.offset_bottom = -48; shop.ask_prestige.connect(func(): modals.prestige())
	_toasts = Look.vbox(8); root.add_child(_toasts); _toasts.set_anchors_preset(Control.PRESET_TOP_RIGHT); _toasts.offset_left = -790; _toasts.offset_right = -474; _toasts.offset_top = 124
	_hint = Look.panel(Look.box(Look.PAPER, Look.INK, 3, 12, 12, 4)); _hint_l = Look.wrap("", 19, Look.INK, Look.bold); _hint_l.custom_minimum_size.x = 250; _hint.add_child(_hint_l); _hint.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(_hint); _hint.visible = false
	_curtain = ColorRect.new(); _curtain.color = Color(Look.INK, 0.0); _curtain.set_anchors_preset(Control.PRESET_FULL_RECT); _curtain.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(_curtain)
	_card = Look.outlined(Look.label("", 64, Look.MUSTARD, Look.heavy), Look.INK, 18); _card.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; _card.set_anchors_preset(Control.PRESET_CENTER); _card.grow_horizontal = Control.GROW_DIRECTION_BOTH; _card.grow_vertical = Control.GROW_DIRECTION_BOTH; _card.modulate.a = 0.0; root.add_child(_card)
	modals = Modals.new(); modals.hud = self; root.add_child(modals); modals.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_wire(); _shown_cash = Game.cash; _refresh()
	if not Game.headless_sim:
		if Game.offline_report.size() and Game.offline_report.cash > 0.0: modals.offline(Game.offline_report)
		elif Game.total() < 1.0: modals.letter(0)

func _wire() -> void:
	world.hero.finished_potato.connect(_on_potato)
	world.golden_caught.connect(func(t, p): float_text(p, t, Look.MUSTARD, 34, 1.7))
	Game.cash_popup.connect(func(v): float_text(Vector2(160, 118), "+$" + Game.num(v), Look.MUSTARD, 34, 1.4); Sfx.play("coin"))
	Game.discovered.connect(func(id): if Game.stats.hand > 1: toast("New potato: %s" % Data.SPUDS[id][0], Data.SPUDS[id][7], "spud_" + id); Sfx.play("achieve", 1.1, -6))
	Game.achievement.connect(func(i): toast(Data.ACHIEVEMENTS[i][2], Data.ACHIEVEMENTS[i][3], "crown"); Sfx.play("achieve", 1.0, -6, 0.5))
	Game.toast.connect(func(t, i): toast(t, "", i))
	Game.frenzy_started.connect(func(): banner("PEEL FRENZY!", 1.0); Sfx.play("frenzy"); world.shake = 0.8)
	Game.order_changed.connect(_order_update); Game.order_done.connect(func(ok, r): if ok: float_text(Vector2(160, 560), "+$" + Game.num(r), Look.MUSTARD, 36, 1.6); toast("Order complete!", "Paid $%s" % Game.num(r), "carton"); Sfx.play("coin") else: toast("Order missed", "They went for salad instead.", "clock"); Sfx.play("deny"))
	Game.buff_started.connect(func(id): if Data.ABILITIES.has(id): banner(Data.ABILITIES[id][0].to_upper() + "!", 0.8); Sfx.play("frenzy", 1.25, -4); world.shake = 0.4)
	Game.era_changed.connect(_on_era); Game.prestiged.connect(func(g): banner("NEW FRANCHISE\n+%d GOLDEN SPUD%s" % [g, "" if g == 1 else "S"], 2.0); Sfx.play("prestige"); world.celebrate(); _shown_cash = Game.cash)
	Game.final_ready.connect(func(): Sfx.music("finale"); banner("THE LAST POTATO", 3.0); modals.last_potato())
	Game.finished_game.connect(_finale); Game.reset_done.connect(func(): _shown_cash = Game.cash; _order_update(); _refresh())

func _card_box(w := 300) -> PanelContainer: var p := Look.panel(Look.box(Look.PAPER, Look.INK, 4, 14, 12, 5)); p.custom_minimum_size.x = w; return p

func _left() -> void:
	var v := Look.vbox(12); root.add_child(v); v.position = Vector2(14, 14)
	var c := _card_box(); v.add_child(c); var cv := Look.vbox(-4); c.add_child(cv)
	var h := Look.hbox(8); cv.add_child(h); h.add_child(Look.icon("cash", 46)); _cash = Look.label("$0", 42, Look.INK, Look.heavy); h.add_child(_cash)
	_inc = Look.label("", 20, Look.GREEN); cv.add_child(_inc); _price = Look.label("", 16, Look.FADED, Look.medium); cv.add_child(_price)
	var l := _card_box(); v.add_child(l); var lv := Look.vbox(7); l.add_child(lv)
	for k in Data.KINDS:
		var p := Look.panel(Look.box(Look.PAPER2, Look.INK, 2, 9, 7, 0)); lv.add_child(p); var r := Look.hbox(8); p.add_child(r); r.add_child(Look.icon({"peel": "peeler", "fry": "deepfryer", "sell": "carton"}[k], 40)); var b := Look.vbox(-4); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; r.add_child(b)
		var t := Look.hbox(6); b.add_child(t); t.add_child(Look.label(Data.KIND_NAMES[k], 19, Look.INK, Look.heavy)); t.add_child(Look.spacer()); var rate := Look.label("", 19, Look.INK, Look.heavy); t.add_child(rate); var s := Look.label("", 15, Look.FADED, Look.medium); b.add_child(s); _line[k] = [p, rate, s, false]
	_order = Look.panel(Look.box(Color("fffbef"), Look.INK, 3, 4, 12, 5)); _order.custom_minimum_size.x = 300; v.add_child(_order); _order.visible = false; var o := Look.vbox(3); _order.add_child(o)
	_order_v.head = Look.label("ORDER", 16, Look.RED, Look.heavy); o.add_child(_order_v.head); _order_v.who = Look.wrap("", 21, Look.INK, Look.heavy); o.add_child(_order_v.who); _order_v.what = Look.wrap("", 17); o.add_child(_order_v.what); _order_v.pay = Look.label("", 19, Look.GREEN, Look.heavy); o.add_child(_order_v.pay)
	_order_v.bar = Look.Bar.new(20); o.add_child(_order_v.bar); _order_v.time = Look.Bar.new(10); _order_v.time.fg = Look.RED; o.add_child(_order_v.time)
	var bs := Look.hbox(8); o.add_child(bs); _order_v.btns = bs; var y := Look.button("Take it", func(): Game.accept_order(), Look.MUSTARD, Look.INK, 18); y.size_flags_horizontal = Control.SIZE_EXPAND_FILL; bs.add_child(y); bs.add_child(Look.button("No thanks", func(): Game.decline_order(), Look.PAPER2, Look.INK, 16))

func _top() -> void:
	var c := Look.panel(Look.box(Look.RED, Look.INK, 4, 16, 10, 5)); root.add_child(c); c.set_anchors_preset(Control.PRESET_TOP_WIDE); c.offset_left = 330; c.offset_right = -532; c.offset_top = 14; c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var v := Look.vbox(0); c.add_child(v); var h := Look.hbox(10); h.alignment = BoxContainer.ALIGNMENT_CENTER; v.add_child(h); _total = Look.outlined(Look.label("0", 44, Look.PAPER, Look.heavy), Look.INK, 10); h.add_child(_total); _goal_sub = Look.outlined(Look.label("/ 10,000,000", 24, Look.MUSTARD, Look.heavy), Look.INK, 8); _goal_sub.size_flags_vertical = Control.SIZE_SHRINK_CENTER; h.add_child(_goal_sub)
	_goal_bar = Look.Bar.new(26); _goal_bar.bg = Color("7a4a25"); _goal_bar.fg = Color("f6df93"); v.add_child(_goal_bar)
	_era_l = Look.label("", 16, Look.PAPER); _era_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(_era_l)
	var g := Button.new(); Look.style_button(g, Look.PAPER, Look.INK, 16, 10, 6); g.text = "Menu"; g.pressed.connect(func(): Sfx.play("click"); modals.settings()); root.add_child(g); g.set_anchors_preset(Control.PRESET_TOP_RIGHT); g.offset_left = -524; g.offset_right = -468; g.offset_top = 14; g.offset_bottom = 56

func _bottom() -> void:
	var v := Look.vbox(6); root.add_child(v); v.set_anchors_preset(Control.PRESET_BOTTOM_WIDE); v.offset_left = 330; v.offset_right = -474; v.offset_top = -150; v.offset_bottom = -44; v.alignment = BoxContainer.ALIGNMENT_END
	_buffs = Look.hbox(8); _buffs.alignment = BoxContainer.ALIGNMENT_CENTER; v.add_child(_buffs)
	var h := Look.hbox(10); h.alignment = BoxContainer.ALIGNMENT_CENTER; v.add_child(h)
	for id in Data.ABILITIES:
		var b := Button.new(); Look.style_button(b, Look.MUSTARD, Look.INK, 17, 12, 6); b.custom_minimum_size = Vector2(150, 52); b.icon = Look.tex(Data.ABILITIES[id][4]); b.expand_icon = true; b.add_theme_constant_override("icon_max_width", 38); b.text = Data.ABILITIES[id][0]; b.tooltip_text = Data.ABILITIES[id][1]; b.pressed.connect(func(): Game.use_ability(id)); h.add_child(b); _ab[id] = b
	_combo = Look.Bar.new(24); _combo.fg = Look.RED; v.add_child(_combo)

func _ticker() -> void:
	var p := ColorRect.new(); p.color = Look.INK; root.add_child(p); p.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE); p.offset_left = 0; p.offset_right = 0; p.offset_bottom = 0; p.offset_top = -32; p.clip_contents = true; p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_tick = Look.label("", 18, Look.PAPER2, Look.medium); p.add_child(_tick); _tick.position = Vector2(-9999, 4)
	var tag := Look.panel(Look.box(Look.RED, Look.INK, 0, 0, 5, 0)); tag.add_child(Look.label("  SPUD NEWS  ", 17, Look.PAPER, Look.heavy)); p.add_child(tag)

func _news() -> String:
	_tick_i += 1
	if _tick_i % 4 == 0: return Data.TIPS.pick_random()
	if _tick_i % 5 == 0 and Game.stats.hand > 5: return "Local peeler has now peeled %s potatoes by hand. Experts: \"Why?\"" % Game.commas(Game.stats.hand)
	return Data.NEWS[Game.era].pick_random()

func _process(dt: float) -> void:
	_shown_cash = lerpf(_shown_cash, Game.cash, 1.0 - exp(-dt * 12.0)); _cash.text = "$" + Game.num(_shown_cash if absf(_shown_cash - Game.cash) > maxf(0.5, Game.cash * 0.002) else Game.cash)
	_total.text = Game.commas(Game.total())
	_tick.position.x -= dt * 85.0
	if _tick.position.x < -_tick.size.x: _tick.text = _news(); _tick.size.x = 0; _tick.position.x = root.size.x
	_slow += dt
	if _slow > 0.12: _slow = 0.0; _refresh(); _next_toast()
	if not Game.order.is_empty():
		var o := Game.order; _order_v.time.value = o.t / (o.secs if o.active else 25.0)
		if o.active: _order_v.bar.value = o.have / o.need; _order_v.bar.text = "%s / %s" % [Game.num(minf(o.have, o.need)), Game.num(o.need)]

func _refresh() -> void:
	_inc.text = "+$%s per second" % Game.num(Game.income_avg); _price.text = "$%s a portion · %s portion%s per potato" % [Game.num(Game.eff_price()), Game.num(Game.portions), "" if Game.portions == 1.0 else "s"]
	var neck := Game.bottleneck() if Game.rate.peel > 0.0 and not Game.at_cap() else ""
	for k in _line:
		var l: Array = _line[k]; l[1].text = Game.num(Game.eff(k)) + "/s"
		if (k == neck) != l[3]: l[3] = k == neck; l[0].add_theme_stylebox_override("panel", Look.box(Color("ffd3c4") if l[3] else Look.PAPER2, Look.RED if l[3] else Look.INK, 3 if l[3] else 2, 9, 7 if not l[3] else 6, 0)); l[2].add_theme_color_override("font_color", Look.RED if l[3] else Look.FADED)
	_line.peel[2].text = ("Slowest stage: get more peelers" if neck == "peel" else "by hand: %s per potato" % Game.num(Game.hand_amount)); _line.fry[2].text = ("Slowest! " if neck == "fry" else "") + "%s peeled, waiting" % Game.num(Game.backlog); _line.sell[2].text = ("Slowest! " if neck == "sell" else "") + "%s portions, waiting" % Game.num(Game.fries)
	var t := Game.total(); var e := Game.era
	if Game.at_cap(): _goal_bar.value = 0.999; _goal_bar.text = "one left"; _era_l.text = "Peel it yourself. All of it."
	elif Game.finished:
		var m := pow(10.0, floor(log(maxf(t, 1e7)) / log(10.0) + 1e-9) + 1.0); _goal_sub.text = "potatoes"; _goal_bar.value = t / m; _goal_bar.text = "endless: %s of %s" % [Game.num(t), Game.num(m)]; _era_l.text = "%s · fries sell for %s× here" % [Data.ERAS[e].name, Game.mult(Data.ERAS[e].bonus)]
	else:
		var a: float = Data.ERAS[e].at; var b: float = Data.ERAS[e + 1].at; var last := e + 1 == Data.ERAS.size() - 1; _goal_sub.text = "/ 10,000,000"; _goal_bar.value = (t - a) / (b - a); _goal_bar.text = "%.1f%% to the goal" % (t / Data.GOAL * 100.0) if last else "next location at %s" % Game.commas(b)
		_era_l.text = Data.ERAS[e].name + ("" if e == 0 else " · fries sell for %s× here" % Game.mult(Data.ERAS[e].bonus))
	for id in _ab:
		var b: Button = _ab[id]; b.visible = Game.has("ab_" + id); var cd: float = Game.cooldowns.get(id, 0.0); b.disabled = cd > 0.0; b.text = Data.ABILITIES[id][0] if cd <= 0.0 else Game.clock(cd)
	_combo.visible = Game.stats.hand >= 3 and not Game.at_cap()
	if Game.frenzy > 0.0: _combo.value = Game.frenzy / (12.0 * (1.0 + 0.5 * Game.perk("fever"))); _combo.fg = Look.MUSTARD; _combo.text = "PEEL FRENZY: hand peeling ×3"
	else: _combo.value = Game.combo; _combo.fg = Look.RED; _combo.text = "Frenzy"
	var names := {"turbo": "Crew ×3", "rush": "Selling ×3, price ×2", "peelstorm": "Peelstorm ×5", "feast": "Fry and sell ×5", "goldhands": "Golden Hands ×10"}
	for c in _buffs.get_children(): if not Game.buff(c.name): c.queue_free()
	for id in Game.buffs:
		if not names.has(id): continue
		var c := _buffs.get_node_or_null(NodePath(id))
		if c == null: c = Look.panel(Look.box(Look.MUSTARD, Look.INK, 3, 10, 6, 3)); c.name = id; c.add_child(Look.label("", 17, Look.INK, Look.heavy)); _buffs.add_child(c)
		c.get_child(0).text = "%s  %ds" % [names[id], ceili(Game.buffs[id])]
	_tutorial()

func _tutorial() -> void:
	if Game.tutorial >= 3 or modals.is_open(): _hint.visible = false; return
	var s := Game.tutorial; var hand: float = Game.stats.hand; var txt := ""; var pos := world.hero.screen_pos() + Vector2(150, -215)
	if s == 0:
		if hand >= 2: Game.tutorial = 1
		txt = "Hold the mouse button and drag across the potato to peel it. It turns by itself."
	elif s == 1:
		if Game.owned.timmy > 0: Game.tutorial = 2
		txt = "Your fries sell themselves. Keep peeling until you have $15, then hire Cousin Timmy over there →"; pos = Vector2(root.size.x - 770, 220)
	elif s == 2:
		if Game.owned.pan + Game.owned.tray > 0 or Game.total() > 200: Game.tutorial = 3; toast("You're in business", "Now peel ten million of them.", "carton")
		txt = "← Potatoes get peeled, fried, then sold. The red stage is the slowest. Speed it up to earn more."; pos = Vector2(330, 210)
	_hint_l.text = txt; _hint.visible = true; _hint.reset_size(); _hint.position = Vector2(minf(pos.x, root.size.x - 474 - _hint.size.x), pos.y)

func _order_update() -> void:
	var o := Game.order; _order.visible = not o.is_empty()
	if o.is_empty(): return
	if not o.active: Sfx.play("order", 1.0, -6); _order.pivot_offset = Vector2(150, 0); _order.rotation = -0.06; create_tween().tween_property(_order, "rotation", 0.0, 0.5).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	_order_v.head.text = "ORDER IN PROGRESS" if o.active else "NEW ORDER"; _order_v.who.text = o.who; _order_v.what.text = o.text + " in %ds" % int(o.secs); _order_v.pay.text = "Pays $" + Game.num(o.reward); _order_v.btns.visible = not o.active; _order_v.bar.visible = o.active; _order_v.bar.value = 0.0

# ------------------------------------------------------------------ feedback
func float_text(p: Vector2, t: String, c := Look.PAPER, size := 28, life := 0.9) -> void:
	if _floats > 14: return
	_floats += 1; var l := Look.outlined(Look.label(t, size, c, Look.heavy), Look.INK, 10); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; root.add_child(l); root.move_child(l, _curtain.get_index()); l.reset_size(); l.position = p - l.size / 2; l.pivot_offset = l.size / 2; l.scale = Vector2.ONE * 0.4
	var tw := create_tween(); tw.tween_property(l, "scale", Vector2.ONE, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT); tw.parallel().tween_property(l, "position:y", l.position.y - 90, life).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD); tw.parallel().tween_property(l, "modulate:a", 0.0, life * 0.4).set_delay(life * 0.6); tw.tween_callback(func(): _floats -= 1; l.queue_free())
func _on_potato(id: String, p: Vector2, i: Dictionary) -> void:
	if id == "last": return
	var col := Color.html(Data.SPUDS[id][5]).lerp(Color.WHITE, 0.25); var s := "+" + Game.num(i.n)
	if i.failed: s = "BOOM! +" + Game.num(i.n); world.shake = 1.0
	elif Data.SPUDS[id][3] > 1.0: s = "%s! %s" % [Data.SPUDS[id][0], s]
	float_text(p + Vector2(randf_range(-40, 40), -120), s, col, 30 if Data.SPUDS[id][3] < 4 else 40)
	if i.speedy: float_text(p + Vector2(0, -175), "SPEEDY ×2", Look.MUSTARD, 26, 0.8)
	if id == "gold": world.celebrate(); Sfx.play("golden"); world.shake = 0.7
func toast(t: String, sub: String, ic: String) -> void:
	if _toast_q.size() < 12: _toast_q.append([t, sub, ic])
func _next_toast() -> void:
	if _toast_q.is_empty() or _toasts.get_child_count() >= 3 or modals.is_open(): return
	var d: Array = _toast_q.pop_front(); var t: String = d[0]; var sub: String = d[1]; var ic: String = d[2]; var stay := 3.4 if _toast_q.size() < 3 else 1.6
	var p := Look.panel(Look.box(Look.PAPER, Look.INK, 3, 12, 8, 4)); p.mouse_filter = Control.MOUSE_FILTER_IGNORE; var h := Look.hbox(8); p.add_child(h); h.add_child(Look.icon(ic, 42)); var v := Look.vbox(-3); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(v); v.add_child(Look.wrap(t, 19, Look.INK, Look.heavy))
	if sub != "": v.add_child(Look.wrap(sub, 15, Look.FADED))
	_toasts.add_child(p); p.modulate.a = 0.0; var tw := p.create_tween(); tw.tween_property(p, "modulate:a", 1.0, 0.18); tw.tween_interval(stay); tw.tween_property(p, "modulate:a", 0.0, 0.3); tw.tween_callback(p.queue_free)
func banner(t: String, hold: float) -> void:
	_card.text = t; _card.reset_size(); _card.position = Vector2((330 + root.size.x - 474) / 2 - _card.size.x / 2, root.size.y * 0.3); _card.pivot_offset = _card.size / 2; _card.scale = Vector2.ONE * 1.6; _card.modulate.a = 0.0
	var tw := _card.create_tween(); tw.tween_property(_card, "modulate:a", 1.0, 0.12); tw.parallel().tween_property(_card, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT); tw.tween_interval(hold); tw.tween_property(_card, "modulate:a", 0.0, 0.35)
func _on_era(e: int) -> void:
	Sfx.play("era"); var tw := create_tween(); tw.tween_property(_curtain, "color:a", 1.0, 0.35)
	tw.tween_callback(func(): world.set_era(e); banner(Data.ERAS[e].name.to_upper(), 1.5)); tw.tween_interval(0.25); tw.tween_property(_curtain, "color:a", 0.0, 0.5); tw.tween_callback(world.celebrate); tw.tween_interval(1.5); tw.tween_callback(func(): modals.letter(e))
func _finale() -> void:
	Sfx.music(""); world.shake = 1.6; world.celebrate(); _curtain.color = Color(1, 0.97, 0.85, 0.0); var tw := create_tween(); tw.tween_interval(0.7); tw.tween_property(_curtain, "color:a", 1.0, 1.2)
	tw.tween_callback(func(): world.set_era(6); world.refresh_all(); Sfx.music("finale"); Sfx.play("prestige")); tw.tween_interval(0.5); tw.tween_property(_curtain, "color:a", 0.0, 1.4)
	tw.tween_callback(func(): world.celebrate(); _curtain.color = Color(Look.INK, 0.0); modals.finale(); world.hero.enabled = true; world.hero.body.visible = true; world.hero.next(Game.pick_spud()))

## Ring around the potato: how much is peeled, and time left for a Speedy Peel.
class HeroOverlay extends Control:
	var hero: Hero
	func _process(_d: float) -> void: queue_redraw()
	func _draw() -> void:
		if hero == null or not hero.enabled: return
		var c := hero.screen_pos() + Vector2(-238, 24); var p := clampf(hero.progress(), 0, 1)
		draw_circle(c, 40, Look.INK); draw_circle(c, 35, Color("7a4a25"))
		if p > 0.01: draw_arc(c, 25, -PI / 2, -PI / 2 + TAU * p, 40, Color("f6df93"), 15, true)
		draw_circle(c, 18, Look.PAPER)
		if hero._touched and hero.spud != "last" and hero.time_left() > 0.0: draw_arc(c, 45, -PI / 2, -PI / 2 + TAU * hero.time_left(), 40, Look.MUSTARD, 7, true)
		var s := "%d" % int(p * 100); var w := Look.heavy.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x; draw_string(Look.heavy, c + Vector2(-w / 2, 7), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Look.INK)
		if hero.spud not in ["russet", "last"]: var nm: String = Data.SPUDS[hero.spud][0]; var q := Look.heavy.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x; draw_string_outline(Look.heavy, c + Vector2(-q / 2, 72), nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, 8, Look.INK); draw_string(Look.heavy, c + Vector2(-q / 2, 72), nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Look.MUSTARD)
		if hero.spud == "couch" and Game.perk("muscle") == 0: var tip := "right-drag to roll it over"; var tw := Look.bold.get_string_size(tip, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x; draw_string_outline(Look.bold, c + Vector2(-tw / 2, 95), tip, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, 8, Look.INK); draw_string(Look.bold, c + Vector2(-tw / 2, 95), tip, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Look.PAPER)
