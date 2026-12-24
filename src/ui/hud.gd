class_name Hud extends CanvasLayer
## Everything drawn over the 3D scene. Money and stages stand top left without a board; the middle belongs to the potato and the right to
## the fryer and the customers. The shop waits behind its sign in the corner and slides in over them.

const LEFT := 286.0        # the order tickets hang in a column this wide
const ASIDE := 150.0       # with the shop open the counter keeps clear of the money by this much
const BUFF_NAMES := {"peelstorm": "Peelstorm: crew ×5", "feast": "Feast: fry and sell ×5", "goldhands": "Golden Hands ×10"}

var world: World
var root: Control
var shop: Shop
var modals: Modals
var overlay: Reticle
var shutter: Parts.Shutter
var title: Title
var counter: Parts.Odometer

var _purse: Parts.Purse
var _route: Parts.Route
var _here: Label
var _there: Label
var _rail: Control
var _order: PanelContainer
var _order_v := {}
var _ab := {}
var _fries: Parts.FryMeter
var _buffs: HBoxContainer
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
var _sign: Parts.ShopSign
var _menu: Parts.SmallSign
var _board: Control
var _wish: Parts.Wish
var _k := 0.0              # how far the shop is out, 0..1
var _k_tw: Tween
var shop_open := false
var _taught := false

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
	_wish = Parts.Wish.new()
	root.add_child(_wish)
	_build_bottom()
	_build_left()
	_build_counter()
	_sign = Parts.ShopSign.new()
	root.add_child(_sign)
	_sign.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	_sign.pressed.connect(func(): show_shop(true))
	_menu = Parts.SmallSign.new("menu", "Menu", "Sound, graphics, saves (Esc)")
	root.add_child(_menu)
	_menu.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	_menu.pressed.connect(func(): Sfx.play("click"); modals.settings())
	shop = Shop.new()
	root.add_child(shop)
	shop.set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
	shop.visible = false
	shop.ask_close.connect(func(): show_shop(false))
	shop.ask_prestige.connect(func(): modals.prestige())
	shop.ask_menu.connect(func(): modals.settings())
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
	_layout(0.0)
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

func play_center() -> float: return (ASIDE * _k + root.size.x - Shop.WIDTH * _k) / 2.0

# ------------------------------------------------------------------ the shop drawer
func show_shop(on: bool) -> void:
	if on == shop_open: return
	shop_open = on
	Sfx.play("drawer", 1.0 if on else 0.9, -5)
	if on: shop.visible = true; shop.refresh(true)
	if _k_tw: _k_tw.kill()
	_k_tw = create_tween()
	_k_tw.tween_method(_layout, _k, 1.0 if on else 0.0, 0.34 if on else 0.24).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	if not on: _k_tw.tween_callback(func(): shop.visible = false)

## Everything on the right makes room as the drawer comes out.
func _layout(k: float) -> void:
	_k = k
	var w := Shop.WIDTH * k
	shop.offset_left = -w
	shop.offset_right = Shop.WIDTH - w
	var up := -110.0 * k      # the signs are pulled up out of the way
	_menu.offset_left = -78
	_menu.offset_right = -16
	_sign.offset_left = -78 - 10 - _sign.custom_minimum_size.x
	_sign.offset_right = -78 - 10
	for s: Control in [_menu, _sign]: s.offset_top = up; s.offset_bottom = up + s.custom_minimum_size.y
	for c: Control in [_board, _buffs]: c.offset_left = (ASIDE * k - w) / 2.0; c.offset_right = c.offset_left

func _unhandled_key_input(e: InputEvent) -> void:
	if not e.pressed or e.echo or title != null or modals.is_open(): return
	match (e as InputEventKey).keycode:
		KEY_B, KEY_TAB: show_shop(not shop_open)
		KEY_SPACE, KEY_ENTER: world.crowd.sell()
		_: return
	get_viewport().set_input_as_handled()

func _wire() -> void:
	world.hero.finished_potato.connect(_on_potato)
	world.golden_caught.connect(func(t, p): float_text(p, t, Look.CHIP, 34, 1.7); world.tv.show_.breaking("golden", "Golden potato seen over the counter, then in somebody's pocket.", "golden_spud", 300.0))
	Game.served.connect(_on_served)
	Game.cleared.connect(func(_n, paid): float_text(world.cam.unproject_position(Fryer.LEDGE + Vector3(0, 0.75, 0)), "+$" + Game.num(paid), Look.TEXT, 23, 0.9))
	Game.bought.connect(_on_hired)
	Game.cash_popup.connect(func(v): float_text(Vector2(330, 100), "+$" + Game.num(v), Look.CHIP, 32, 1.4); Sfx.play("coin"))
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
	_purse = Parts.Purse.new()
	_left_col.add_child(_purse)
	_build_order()
	var under := Look.margin(16, 10, 0, 0); _left_col.add_child(under); _toasts = Look.vbox(8); _toasts.custom_minimum_size.x = LEFT - 34; _toasts.mouse_filter = Control.MOUSE_FILTER_IGNORE; under.add_child(_toasts)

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
	_board = c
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
	h.offset_top = -134
	h.offset_bottom = -20
	for id in Data.ABILITIES:
		var b := Parts.PushButton.new(Data.ABILITIES[id][4], Data.ABILITIES[id][0])
		b.tooltip_text = Data.ABILITIES[id][1]
		b.pressed.connect(func(): Game.use_ability(id))
		h.add_child(b)
		_ab[id] = b
	_fries = Parts.FryMeter.new()
	root.add_child(_fries)
	_fries.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	_fries.offset_top = -82
	_fries.offset_bottom = -16
	_buffs = Look.hbox(8)
	root.add_child(_buffs)
	_buffs.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_buffs.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_buffs.offset_top = 142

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

# ------------------------------------------------------------------ live values
func _process(dt: float) -> void:
	_shown_cash = lerpf(_shown_cash, Game.cash, 1.0 - exp(-dt * 12.0))
	_purse.cash = "$" + Game.num(_shown_cash if absf(_shown_cash - Game.cash) > maxf(0.5, Game.cash * 0.002) else Game.cash)
	counter.value = Game.total()
	world.hero.paused = title != null or modals.is_open()
	world.crowd.paused = world.hero.paused
	_fries.position.x = world.hero.screen_pos().x - _fries.size.x / 2.0
	_wish.visible = world.crowd.next_up() and title == null
	if _wish.visible:
		_wish.position = world.crowd.wish_pos()
		_wish.n = Game.want
		_wish.tag = "$" + Game.num(Game.worth(Game.rack[0][0])) if not Game.hands.sell and not Game.rack.is_empty() else ""
		_wish.ready_ = Game.can_serve()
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
	_purse.per_sec = "$%s/sec" % Game.num(Game.income_avg if Game.income_avg > 0.005 else 0.0)
	_purse.per_portion = "$%s/portion" % Game.num(Game.hand_price() if Game.hands.sell else Game.eff_price())
	_purse.portions = Game.num(Game.portions)
	_sign.put(shop.news())
	var neck := Game.neck()
	var top := 0.0001
	for k in Data.KINDS: if not Game.hands[k]: top = maxf(top, Game.eff(k) / (Game.portions if k == "sell" else 1.0))
	for i in 3:
		var k: String = Data.KINDS[i]
		var own: bool = Game.hands[k]
		var mine: int = Game.rack.size() if k == "sell" else 0
		var done: float = {"peel": world.hero.progress(), "fry": world.fryer.progress(), "sell": minf(1.0, Game.fries / Game.want)}[k]
		_purse.rows[i] = {"kind": k, "speed": Game.num(Game.eff(k)) + "/s", "slow": k == neck, "own": own, "mine": mine,
			"share": done if own else Game.eff(k) / (Game.portions if k == "sell" else 1.0) / top,
			"waiting": 0.0 if k == "peel" else Game.backlog + Game.raw if k == "fry" else Game.fries + mine}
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

func _count(n: float, one: String, many := "") -> String: return "%s %s" % [Game.num(n), one if Game.num(n) == "1" else many if many != "" else one + "s"]

## Notes about whom to hire, nothing about the controls. Steps: 0 peel, 1 fry and sell, 2 hire Timmy, 3 hire somebody for the other two, 4 done.
func _tutorial() -> void:
	if Game.tutorial >= 4 or modals.is_open() or title != null:
		_hint.visible = false
		return
	if Game.tutorial == 1 and (Game.owned.timmy > 0 or Game.cash >= Game.cost("timmy")): Game.tutorial = 2
	var s := Game.tutorial
	if s < 2:
		_hint.visible = false
		if s == 0 and Game.stats.hand >= 1: Game.tutorial = 1
		elif s == 1 and (Game.stats.sold >= 2 or not Game.hands.sell): Game.tutorial = 2
		return
	var txt := ""
	var pos := Vector2.ZERO
	var arrow := Vector2.ZERO
	var ang := 0.0
	if s == 2:
		var c := Game.cost("timmy")
		if Game.owned.timmy > 0 or not Game.hands.peel: Game.tutorial = 3
		if shop_open:
			txt = "Cousin Timmy peels potatoes by himself."
			pos = Vector2(root.size.x - Shop.WIDTH - 420, 130)
			arrow = Vector2(292, 6)
		elif Game.cash >= c:
			txt = "You can afford Cousin Timmy. Open the shop and he will peel for you."
		else:
			txt = "At $%s you can hire Cousin Timmy to do the peeling." % Game.num(c)
	elif s == 3:
		if not Game.hands.fry and not Game.hands.sell:
			Game.tutorial = 4
			if _taught: toast("You're in business", "The line runs itself. Now peel ten million of them.", "carton")
			return
		_taught = true
		txt = "Now hire the Frying Pan and the Tray Kid, and the line runs without you." if Game.hands.fry and Game.hands.sell else "Only the Frying Pan is missing. Until then the counter fryer does it." if Game.hands.fry else "Only the Tray Kid is missing. Until then you sell the fries."
		pos = Vector2(root.size.x - Shop.WIDTH - 420, 130)
		arrow = Vector2(290, 2)
	_hint_l.text = txt
	_hint.visible = true
	var note := _hint.get_node("Note") as Control
	_hint_l.custom_minimum_size.x = 250.0 if shop_open else 196.0
	_hint_arrow.visible = shop_open
	note.reset_size()
	if not shop_open: pos = Vector2(_sign.position.x - note.size.x - 10.0, 14.0)      # pinned up right beside the shop's sign
	_hint.position = pos
	_hint_arrow.position = arrow
	_hint_arrow.rotation = ang

## Fries sold over the counter: the money jumps out where the customer stands.
func _on_served(_n: float, paid: float, tip: bool) -> void:
	var p: Vector2 = world.crowd.wish_pos() + Vector2(randf_range(-26, 26), -40)
	float_text(p, "+$" + Game.num(paid), Look.CHIP, 36 if tip else 31, 1.0)
	if tip: float_text(p + Vector2(0, -44), ["Keep the change!", "Nice tip!", "Delicious!"].pick_random(), Look.TEXT, 23, 1.1)

## The first one hired for a stage takes it off your hands.
func _on_hired(kind: String, id: String) -> void:
	if kind != "building" or Game.owned[id] <= 0: return
	var k: String = Data.BUILDINGS[id][0]
	var n := 0
	for q in Game.of_kind(k): n += Game.owned[q]
	if n > 1 or Game.stats.prestiges > 0: return
	var say: Array = {"peel": ["%s peels for you now", "Keep peeling too: yours still count."], "fry": ["%s does the frying now", "The potatoes you peel still go in the counter fryer."], "sell": ["%s sells the fries now", "Sell your own fries at the counter for double."]}[k]
	toast(say[0] % Data.BUILDINGS[id][1], say[1], id)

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
	if _toast_q.is_empty() or _toasts.get_child_count() >= (3 if Game.order.is_empty() else 2) or modals.is_open() or title != null: return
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
	func _arc(c: Vector2, r: float, a: float, b: float, k: float, col: Color, w: float) -> void:
		if k <= 0.004: return
		var e := lerpf(a, b, k)
		draw_arc(c, r, a, e, 28, col, w, true)
		for q in [a, e]: draw_circle(c + Vector2(cos(q), sin(q)) * r, w / 2.0, col, true, -1.0, true)
