class_name Hud extends CanvasLayer
## Everything drawn over the 3D scene. Fixed panels hug the screen edges; the middle belongs to the potato.

const LEFT := 286.0
const TICKER := 30.0
const BUFF_NAMES := {"peelstorm": "Peelstorm: crew ×5", "feast": "Feast: fry and sell ×5", "goldhands": "Golden Hands ×10"}

var world: World
var root: Control
var shop: Shop
var modals: Modals
var overlay: Reticle
var shutter: Parts.Shutter
var title: Title
var counter: Parts.Odometer

var _cash: Label
var _inc: Label
var _price: Label
var _lanes := {}
var _route: Parts.Route
var _here: Label
var _there: Label
var _rail: Control
var _order: PanelContainer
var _order_v := {}
var _ab := {}
var _fries: Parts.FryMeter
var _buffs: HBoxContainer
var _tick: Parts.Ticker
var _tick_i := 0
var _hint: Control
var _hint_l: Label
var _hint_arrow: TextureRect
var _toasts: VBoxContainer
var _curtain: ColorRect
var _card: Label
var _shown_cash := 0.0
var _slow := 0.0
var _floats := 0
var _toast_q: Array = []
var _left_col: VBoxContainer
var _moving: Label

func _ready() -> void:
	layer = 5
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = Look.theme()
	add_child(root)
	overlay = Reticle.new()
	overlay.hero = world.hero
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(overlay)
	_build_bottom()
	_build_ticker()
	_build_left()
	_build_counter()
	shop = Shop.new()
	root.add_child(shop)
	shop.set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
	shop.offset_left = -Shop.WIDTH
	shop.ask_prestige.connect(func(): modals.prestige())
	shop.ask_menu.connect(func(): modals.settings())
	_toasts = Look.vbox(8)
	root.add_child(_toasts)
	_toasts.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	_toasts.offset_left = -Shop.WIDTH - 306
	_toasts.offset_right = -Shop.WIDTH - 16
	_toasts.offset_top = 132
	_build_hint()
	_card = Look.outlined(Look.label("", 62, Look.CHIP, Look.display), Look.BOARD_LO, 16)
	_card.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_card.modulate.a = 0.0
	root.add_child(_card)
	_curtain = ColorRect.new()
	_curtain.color = Color(1, 0.97, 0.85, 0.0)
	_curtain.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_curtain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_curtain)
	shutter = Parts.Shutter.new()
	root.add_child(shutter)
	shutter.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_moving = Look.label("", 150, Look.CHIP, Look.display)
	_moving.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_moving.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_moving.add_theme_color_override("font_shadow_color", Look.VERM_LO)
	_moving.add_theme_constant_override("shadow_offset_x", 5)
	_moving.add_theme_constant_override("shadow_offset_y", 6)
	_moving.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_moving.add_theme_constant_override("line_spacing", -52)
	shutter.add_paint(_moving)
	_moving.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_moving.offset_left = 90
	_moving.offset_right = -90
	shutter.set_shut(0.0)
	title = Title.new()
	title.hud = self
	root.add_child(title)
	title.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	modals = Modals.new()
	modals.hud = self
	root.add_child(modals)
	modals.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_wire()
	_shown_cash = Game.cash
	counter.jump(Game.total())
	_refresh()
	if Game.headless_sim or OS.get_cmdline_user_args().has("--notitle"):
		title.queue_free()
		title = null
		opened()

## The shutter is up: say what happened while it was down.
func opened() -> void:
	if Game.headless_sim: return
	if Game.offline_report.size() and Game.offline_report.cash > 0.0: modals.offline(Game.offline_report)
	elif Game.total() < 1.0: modals.letter(0)

func play_center() -> float: return (LEFT + root.size.x - Shop.WIDTH) / 2.0

func _wire() -> void:
	world.hero.finished_potato.connect(_on_potato)
	world.golden_caught.connect(func(t, p): float_text(p, t, Look.CHIP, 34, 1.7))
	Game.cash_popup.connect(func(v): float_text(Vector2(150, 126), "+$" + Game.num(v), Look.CHIP, 32, 1.4); Sfx.play("coin"))
	Game.discovered.connect(func(id):
		if Game.stats.hand > 1: toast("New variety: %s" % Data.SPUDS[id][0], Data.SPUDS[id][7], "spud_" + id)
		Sfx.play("achieve", 1.1, -6))
	Game.achievement.connect(func(i): toast(Data.ACHIEVEMENTS[i][2], Data.ACHIEVEMENTS[i][3], "pin:%d" % i); Sfx.play("achieve", 1.0, -6, 0.5))
	Game.toast.connect(func(t, i): toast(t, "", i))
	Game.frenzy_started.connect(func(): banner("Peel frenzy!", 1.0); Sfx.play("frenzy"); world.shake = 0.8)
	Game.order_changed.connect(_order_update)
	Game.order_done.connect(func(ok, r):
		if ok: float_text(Vector2(150, 480), "+$" + Game.num(r), Look.CHIP, 36, 1.6); toast("Order served", "Paid $%s." % Game.num(r), "carton"); Sfx.play("coin")
		else: toast("Order missed", "They went for salad instead.", "clock"); Sfx.play("deny"))
	Game.buff_started.connect(func(id):
		if Data.ABILITIES.has(id): banner(Data.ABILITIES[id][0] + "!", 0.8)
		Sfx.play("frenzy", 1.25, -4)
		world.shake = 0.4)
	Game.era_changed.connect(_on_era)
	Game.prestiged.connect(func(g):
		banner("New franchise\n+%d Golden Spud%s" % [g, "" if g == 1 else "s"], 2.0)
		Sfx.play("prestige")
		world.celebrate()
		_shown_cash = Game.cash)
	Game.final_ready.connect(func(): Sfx.music("finale"); banner("The last potato", 3.0); modals.last_potato())
	Game.finished_game.connect(_finale)
	Game.reset_done.connect(func(): _shown_cash = Game.cash; counter.jump(Game.total()); _order_update(); _refresh())

# ------------------------------------------------------------------ construction
func _build_left() -> void:
	_left_col = Look.vbox(0)
	root.add_child(_left_col)
	_left_col.custom_minimum_size.x = LEFT
	var p := Look.panel(Look.shadow(Look.flat(Look.BOARD, 0, 0, 0), 16, 4))
	_left_col.add_child(p)
	p.add_child(Look.board(Vector4(0, 0, 4, 4)))
	var m := Look.margin(20, 12, 22, 14)
	p.add_child(m)
	var v := Look.vbox(0)
	m.add_child(v)
	_cash = Look.label("$0", 45, Look.TEXT, Look.display)
	v.add_child(_cash)
	_inc = Look.label("", 19, Look.CHIP, Look.semi)
	v.add_child(_inc)
	_price = Look.label("", 15, Look.MUTE, Look.medium)
	v.add_child(_price)
	var gap := Look.margin(0, 12, 0, 14)
	gap.add_child(Look.rule())
	v.add_child(gap)
	for k in Data.KINDS:
		var l := Parts.Lane.new(k, k == "sell")
		v.add_child(l)
		_lanes[k] = l
	_build_order()

func _build_order() -> void:
	var holder := Look.margin(16, 0, 0, 0)
	_left_col.add_child(holder)
	var v := Look.vbox(-5)
	holder.add_child(v)
	_rail = Look.panel(Look.shadow(Look.flat(Color("7d8986"), 0, 0, 0), 5, 3))   # the steel strip tickets are pushed into
	_rail.custom_minimum_size = Vector2(LEFT - 34, 13)
	var hi := Look.rule(Look.STEEL, 5)
	hi.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	_rail.add_child(hi)
	v.add_child(_rail)
	_order = Parts.Sheet.new(true, false, 16)
	_order.custom_minimum_size.x = LEFT - 34
	v.add_child(_order)
	v.move_child(_rail, 1)
	var o := Look.vbox(3)
	_order.add_child(o)
	_order_v.head = Look.label("", 14, Look.INK2, Look.mono)
	o.add_child(_order_v.head)
	_order_v.who = Look.wrap("", 20, Look.INK, Look.display)
	_order_v.who.add_theme_constant_override("line_spacing", -4)
	o.add_child(_order_v.who)
	_order_v.what = Look.wrap("", 15, Look.INK, Look.mono)
	o.add_child(_order_v.what)
	o.add_child(Parts.Dashes.new())
	var r := Look.hbox(4)
	o.add_child(r)
	r.add_child(Look.label("Pays", 15, Look.INK, Look.mono))
	r.add_child(Look.spacer())
	_order_v.pay = Look.label("", 21, Look.INK, Look.display)
	r.add_child(_order_v.pay)
	_order_v.prog = Look.label("", 14, Look.INK2, Look.mono)
	o.add_child(_order_v.prog)
	_order_v.bar = Parts.Meter.new(11)
	_order_v.bar.bg = Color(Look.INK, 0.14)
	_order_v.bar.fg = Color("3b8a6e")
	o.add_child(_order_v.bar)
	var bs := Look.hbox(8)
	o.add_child(bs)
	_order_v.btns = bs
	var y := Look.button("Take it", func(): Game.accept_order(), Look.PRIMARY, 17)
	y.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bs.add_child(y)
	bs.add_child(Look.button("No thanks", func(): Game.decline_order(), Look.QUIET_INK, 15))
	_order_v.time = Parts.Meter.new(4)
	_order_v.time.bg = Color(Look.INK, 0.14)
	_order_v.time.fg = Look.VERM
	o.add_child(_order_v.time)
	_order.visible = false
	_rail.visible = false

func _build_counter() -> void:
	var c := Look.panel(Look.shadow(Look.flat(Color("55605d"), 0, 0, 0), 14, 5))   # hangs from the top edge
	root.add_child(c)
	c.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	c.offset_left = (LEFT - Shop.WIDTH) / 2.0
	c.offset_right = c.offset_left
	c.grow_horizontal = Control.GROW_DIRECTION_BOTH
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.add_child(Look.board(Vector4(4, 0, 4, 4), Look.BOARD_LO, 0.0))
	var m := Look.margin(14, 9, 14, 11)
	c.add_child(m)
	var v := Look.vbox(5)
	m.add_child(v)
	counter = Parts.Odometer.new()
	counter.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(counter)
	_route = Parts.Route.new()
	v.add_child(_route)
	var h := Look.hbox(8)
	v.add_child(h)
	_here = Look.label("", 16, Look.TEXT, Look.semi)
	h.add_child(_here)
	h.add_child(Look.spacer())
	_there = Look.label("", 16, Look.MUTE, Look.medium)
	h.add_child(_there)

func _build_bottom() -> void:
	var h := Look.hbox(2)
	root.add_child(h)
	h.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	h.offset_left = 10
	h.offset_top = -TICKER - 124
	h.offset_bottom = -TICKER - 10
	for id in Data.ABILITIES:
		var b := Parts.PushButton.new(Data.ABILITIES[id][4], Data.ABILITIES[id][0])
		b.tooltip_text = Data.ABILITIES[id][1]
		b.pressed.connect(func(): Game.use_ability(id))
		h.add_child(b)
		_ab[id] = b
	_fries = Parts.FryMeter.new()
	root.add_child(_fries)
	_fries.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_fries.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_fries.offset_left = (LEFT - Shop.WIDTH) / 2.0
	_fries.offset_right = _fries.offset_left
	_fries.offset_top = -TICKER - 70
	_fries.offset_bottom = -TICKER - 4
	_buffs = Look.hbox(8)
	root.add_child(_buffs)
	_buffs.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_buffs.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_buffs.offset_left = (LEFT - Shop.WIDTH) / 2.0
	_buffs.offset_right = _buffs.offset_left
	_buffs.offset_top = 142

func _build_ticker() -> void:
	_tick = Parts.Ticker.new()
	root.add_child(_tick)
	_tick.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	_tick.offset_top = -TICKER
	_tick.offset_right = -Shop.WIDTH
	_tick.finished.connect(func(): _tick.say(_news()))
	(func(): _tick.say(_news())).call_deferred()

func _build_hint() -> void:
	_hint = Control.new()
	_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_hint)
	var s := Parts.Sheet.new(false, false, 16)
	s.name = "Note"
	s.mouse_filter = Control.MOUSE_FILTER_IGNORE
	s.rotation = -0.018
	_hint.add_child(s)
	_hint_l = Look.wrap("", 18, Look.INK, Look.text_f)
	_hint_l.custom_minimum_size.x = 250
	s.add_child(_hint_l)
	_hint_arrow = Look.mark("arrow", 66, Look.PAPER)
	_hint_arrow.pivot_offset = Vector2(33, 33)
	_hint.add_child(_hint_arrow)
	_hint.visible = false

func _news() -> String:
	_tick_i += 1
	if _tick_i % 4 == 0: return Data.TIPS.pick_random()
	if _tick_i % 5 == 0 and Game.stats.hand > 5: return "Local peeler has now peeled %s potatoes by hand. Experts: \"Why?\"" % Game.commas(Game.stats.hand)
	return Data.NEWS[Game.era].pick_random()

# ------------------------------------------------------------------ live values
func _process(dt: float) -> void:
	_shown_cash = lerpf(_shown_cash, Game.cash, 1.0 - exp(-dt * 12.0))
	_cash.text = "$" + Game.num(_shown_cash if absf(_shown_cash - Game.cash) > maxf(0.5, Game.cash * 0.002) else Game.cash)
	counter.value = Game.total()
	world.hero.paused = title != null or modals.is_open()
	_slow += dt
	if _slow > 0.12:
		_slow = 0.0
		_refresh()
		_next_toast()
	if not Game.order.is_empty():
		var o := Game.order
		_order_v.time.value = o.t / (o.secs if o.active else 25.0)
		if o.active:
			_order_v.bar.value = o.have / o.need
			_order_v.prog.text = "%s of %s" % [Game.num(minf(o.have, o.need)), Game.num(o.need)]

func _refresh() -> void:
	_inc.text = "+$%s a second" % Game.num(Game.income_avg)
	_price.text = "$%s a portion, %s per potato" % [Game.num(Game.eff_price()), Game.num(Game.portions)]
	var neck := Game.bottleneck() if Game.rate.peel > 0.0 and not Game.at_cap() else ""
	var top := 0.0001
	for k in _lanes: top = maxf(top, Game.eff(k) / (Game.portions if k == "sell" else 1.0))
	for k in _lanes:
		var note := ""
		if k == neck: note = "Slowest: buy more to earn more"
		elif k == "peel": note = "%s per potato by hand" % Game.num(Game.hand_amount)
		elif k == "fry": note = "%s peeled and waiting" % Game.num(Game.backlog)
		else: note = "%s portions waiting" % Game.num(Game.fries)
		_lanes[k].put(Game.eff(k), Game.eff(k) / (Game.portions if k == "sell" else 1.0) / top, note, k == neck)
	var t := Game.total()
	var e := Game.era
	if Game.at_cap():
		_route.put(6, 1.0)
		_here.text = "One left"
		_there.text = "Peel it yourself"
	elif Game.finished:
		_route.put(6, 1.0)
		_here.text = Data.ERAS[e].name
		_there.text = "Fries sell for ×%s" % Game.mult(Data.ERAS[e].bonus)
	else:
		var a: float = Data.ERAS[e].at
		var b: float = Data.ERAS[e + 1].at
		_route.put(e, (t - a) / (b - a))
		_here.text = Data.ERAS[e].name
		_there.text = "%.1f%% of the way" % (t / Data.GOAL * 100.0) if e + 2 == Data.ERAS.size() else "Next move at %s" % Game.commas(b)
	for id in _ab:
		var b: Parts.PushButton = _ab[id]
		b.visible = Game.has("ab_" + id)
		var cd: float = Game.cooldowns.get(id, 0.0)
		b.disabled = cd > 0.0
		b.cool = clampf(cd / maxf(1.0, Data.ABILITIES[id][3]), 0.0, 1.0)
		b.time_text = Game.clock(cd)
		b.live = Game.buffs.get(id, 0.0) / maxf(1.0, Data.ABILITIES[id][2]) if Game.buff(id) else 0.0
	_fries.visible = Game.stats.hand >= 3 and not Game.at_cap()
	if Game.frenzy > 0.0:
		_fries.value = Game.frenzy / (12.0 * (1.0 + 0.5 * Game.perk("fever")))
		_fries.on = true
		_fries.text = "Frenzy! Hand peeling ×3"
	else:
		_fries.value = Game.combo
		_fries.on = false
		_fries.text = "Peel fast to fill the fryer" if Game.stats.frenzies < 1 else ""
	for c in _buffs.get_children(): if not Game.buff(c.name): c.queue_free()
	for id in Game.buffs:
		if not BUFF_NAMES.has(id): continue
		var c := _buffs.get_node_or_null(NodePath(id))
		if c == null:
			c = Look.panel(Look.shadow(Look.flat(Look.CHIP, 14, 14, 4), 6, 3))
			c.name = id
			c.add_child(Look.label("", 16, Look.INK, Look.bold))
			_buffs.add_child(c)
		c.get_child(0).text = "%s, %ds" % [BUFF_NAMES[id], ceili(Game.buffs[id])]
	_tutorial()

func _tutorial() -> void:
	if Game.tutorial >= 3 or modals.is_open() or title != null:
		_hint.visible = false
		return
	var s := Game.tutorial
	var hand: float = Game.stats.hand
	var txt := ""
	var pos := Vector2.ZERO
	var arrow := Vector2.ZERO
	var ang := 0.0
	if s == 0:
		if hand >= 2: Game.tutorial = 1
		txt = "Hold the mouse button and drag across the potato. It turns by itself."
		pos = world.hero.screen_pos() + Vector2(-400, -230)
		arrow = Vector2(270, 60)
		ang = 0.7
	elif s == 1:
		if Game.owned.timmy > 0: Game.tutorial = 2
		txt = "Your fries sell themselves. Keep peeling until you have $15, then hire Cousin Timmy."
		pos = Vector2(root.size.x - Shop.WIDTH - 380, 160)
		arrow = Vector2(292, 10)
	elif s == 2:
		if Game.owned.pan + Game.owned.tray > 0 or Game.total() > 200:
			Game.tutorial = 3
			toast("You're in business", "Now peel ten million of them.", "carton")
		txt = "Potatoes get peeled, fried, then sold. The red stage is the slowest. Speed it up to earn more."
		pos = Vector2(LEFT + 86, 190)
		arrow = Vector2(-76, 20)
		ang = PI
	_hint_l.text = txt
	_hint.visible = true
	(_hint.get_node("Note") as Control).reset_size()
	_hint.position = pos
	_hint_arrow.position = arrow
	_hint_arrow.rotation = ang
	_hint_arrow.flip_v = s == 2

func _order_update() -> void:
	var o := Game.order
	_order.visible = not o.is_empty()
	_rail.visible = _order.visible
	if o.is_empty(): return
	if not o.active:
		Sfx.play("order", 1.0, -6)
		_order.pivot_offset = Vector2(130, 0)
		_order.rotation = -0.07
		create_tween().tween_property(_order, "rotation", 0.0, 0.7).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	_order_v.head.text = "NOW FRYING" if o.active else "NEW ORDER"
	_order_v.who.text = o.who
	_order_v.what.text = "%s in %d seconds" % [o.text, int(o.secs)]
	_order_v.pay.text = "$" + Game.num(o.reward)
	_order_v.btns.visible = not o.active
	_order_v.bar.visible = o.active
	_order_v.prog.visible = o.active
	_order_v.bar.value = 0.0

# ------------------------------------------------------------------ feedback
func float_text(p: Vector2, t: String, c := Look.TEXT, size := 28, life := 0.9) -> void:
	if _floats > 14: return
	_floats += 1
	var l := Look.outlined(Look.label(t, size, c, Look.display), Look.BOARD_LO, 9)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	root.add_child(l)
	root.move_child(l, _curtain.get_index())
	l.reset_size()
	l.position = p - l.size / 2
	l.pivot_offset = l.size / 2
	l.scale = Vector2.ONE * 0.4
	l.rotation = randf_range(-0.06, 0.06)
	var tw := create_tween()
	tw.tween_property(l, "scale", Vector2.ONE, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(l, "position:y", l.position.y - 90, life).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	tw.parallel().tween_property(l, "modulate:a", 0.0, life * 0.4).set_delay(life * 0.6)
	tw.tween_callback(func(): _floats -= 1; l.queue_free())

func _on_potato(id: String, p: Vector2, i: Dictionary) -> void:
	if id == "last": return
	var col := Color.html(Data.SPUDS[id][5]).lerp(Color.WHITE, 0.25)
	var s := "+" + Game.num(i.n)
	if i.failed:
		s = "Boom! +" + Game.num(i.n)
		world.shake = 1.0
	elif Data.SPUDS[id][3] > 1.0: s = "%s %s" % [Data.SPUDS[id][0], s]
	float_text(p + Vector2(randf_range(-40, 40), -120), s, col, 30 if Data.SPUDS[id][3] < 4 else 40)
	if i.speedy: float_text(p + Vector2(0, -175), "Speedy ×2", Look.CHIP, 25, 0.8)
	if id == "gold":
		world.celebrate()
		Sfx.play("golden")
		world.shake = 0.7

func toast(t: String, sub: String, ic: String) -> void:
	if _toast_q.size() < 12: _toast_q.append([t, sub, ic])

func _next_toast() -> void:
	if _toast_q.is_empty() or _toasts.get_child_count() >= 3 or modals.is_open() or title != null: return
	var d: Array = _toast_q.pop_front()
	var stay := 3.4 if _toast_q.size() < 3 else 1.6
	var p := Look.panel(Look.shadow(Look.flat(Look.BOARD_LO, 6, 12, 9), 12, 4))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := Look.hbox(11)
	p.add_child(h)
	if d[2].begins_with("pin:"):
		var pin := Parts.Pin.new(int(d[2].substr(4)))
		pin.on = true
		pin.mouse_filter = Control.MOUSE_FILTER_IGNORE
		h.add_child(pin)
	else: h.add_child(Look.icon(d[2], 46))
	var v := Look.vbox(0)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_child(v)
	var n := Look.wrap(d[0], 17, Look.TEXT, Look.display)
	n.add_theme_constant_override("line_spacing", -3)
	v.add_child(n)
	if d[1] != "": v.add_child(Look.wrap(d[1], 14, Look.MUTE))
	_toasts.add_child(p)
	p.modulate.a = 0.0
	var tw := p.create_tween()
	tw.tween_property(p, "modulate:a", 1.0, 0.18)
	tw.tween_interval(stay)
	tw.tween_property(p, "modulate:a", 0.0, 0.3)
	tw.tween_callback(p.queue_free)

func banner(t: String, hold: float) -> void:
	_card.text = t
	_card.reset_size()
	_card.position = Vector2(play_center() - _card.size.x / 2, root.size.y * 0.28)
	_card.pivot_offset = _card.size / 2
	_card.scale = Vector2.ONE * 1.5
	_card.rotation = -0.035
	_card.modulate.a = 0.0
	var tw := _card.create_tween()
	tw.tween_property(_card, "modulate:a", 1.0, 0.12)
	tw.parallel().tween_property(_card, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(hold)
	tw.tween_property(_card, "modulate:a", 0.0, 0.35)

## Moving day: the shutter comes down with the new address painted on it.
func _on_era(e: int) -> void:
	_moving.text = Data.ERAS[e].name
	Sfx.play("shutter")
	var tw := shutter.roll(1.0, 0.75)
	tw.tween_callback(func(): world.set_era(e); world.shake = 0.6; Sfx.play("era"))
	tw.tween_interval(1.0)
	tw.tween_callback(func(): Sfx.play("shutter", 1.15, -3))
	tw.tween_method(shutter.set_shut, 1.0, 0.0, 0.8).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	tw.tween_callback(world.celebrate)
	tw.tween_interval(1.0)
	tw.tween_callback(func(): modals.letter(e))

func _finale() -> void:
	Sfx.music("")
	world.shake = 1.6
	world.celebrate()
	var tw := create_tween()
	tw.tween_interval(0.7)
	tw.tween_property(_curtain, "color:a", 1.0, 1.2)
	tw.tween_callback(func(): world.set_era(6); world.refresh_all(); Sfx.music("finale"); Sfx.play("prestige"))
	tw.tween_interval(0.5)
	tw.tween_property(_curtain, "color:a", 0.0, 1.4)
	tw.tween_callback(func():
		world.celebrate()
		modals.finale()
		world.hero.enabled = true
		world.hero.body.visible = true
		world.hero.next(Game.pick_spud()))

## Two arcs that bracket the potato: skin removed on the left, time left for a Speedy Peel on the right.
class Reticle extends Control:
	var hero: Hero
	var _p := 0.0
	var _fade := 0.0
	func _process(dt: float) -> void:
		if hero == null: return
		var goal := clampf(hero.progress(), 0.0, 1.0)
		_p = goal if goal < _p else lerpf(_p, goal, 1.0 - exp(-dt * 16.0))
		_fade = move_toward(_fade, 1.0 if hero.enabled and hero._touched else 0.0, dt * 5.0)
		queue_redraw()
	func _draw() -> void:
		if hero == null or not hero.enabled: return
		var c := hero.screen_pos()
		var r := c.distance_to(hero.cam.unproject_position(hero.global_position + hero.cam.global_basis.x * 1.42))
		if _fade > 0.01:
			_arc(c, r, PI - 0.62, PI + 0.62, 1.0, Color(Look.BOARD_LO, 0.55 * _fade), 13)
			_arc(c, r, PI - 0.60, PI + 0.60, _p, Color(Look.TEXT, _fade), 7)
			var a := Vector2(c.x + cos(PI - 0.62) * r, c.y + sin(PI - 0.62) * r)
			Look.write(self, Look.display, "%d%%" % int(_p * 100), a + Vector2(2, 30), 20, Color(Look.TEXT, _fade), 0.5, 7, Color(Look.BOARD_LO, _fade))
			var left := hero.time_left()
			if hero.spud != "last" and left > 0.0:
				_arc(c, r, 0.62, -0.62, 1.0, Color(Look.BOARD_LO, 0.55 * _fade), 13)
				_arc(c, r, 0.60, -0.60, left, Color(Look.CHIP, _fade), 7)
				var b := Vector2(c.x + cos(0.62) * r, c.y + sin(0.62) * r)
				Look.write(self, Look.display, "×2", b + Vector2(0, 30), 20, Color(Look.CHIP, _fade), 0.5, 7, Color(Look.BOARD_LO, _fade))
		if hero.spud not in ["russet", "last"]:
			Look.write(self, Look.display, Data.SPUDS[hero.spud][0], c + Vector2(0, -r * 0.80), 24, Look.CHIP, 0.5, 9)
		if hero.spud == "couch" and Game.perk("muscle") == 0:
			Look.write(self, Look.semi, "Right-drag to roll it over", c + Vector2(0, -r * 0.80 + 24), 18, Look.TEXT, 0.5, 7)
	func _arc(c: Vector2, r: float, a: float, b: float, k: float, col: Color, w: float) -> void:
		if k <= 0.004: return
		var e := lerpf(a, b, k)
		draw_arc(c, r, a, e, 28, col, w, true)
		for q in [a, e]: draw_circle(c + Vector2(cos(q), sin(q)) * r, w / 2.0, col, true, -1.0, true)
