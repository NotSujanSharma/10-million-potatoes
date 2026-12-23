class_name Modals extends Control
## Letters, offline report, settings, confirmations and the ending. One at a time, queued.
var hud: Hud
var _queue: Array = []
var _dim: ColorRect
var _box: PanelContainer
var _v: VBoxContainer
func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE; visible = false
	_dim = ColorRect.new(); _dim.color = Color(0.12, 0.06, 0.03, 0.62); add_child(_dim); _dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var cc := CenterContainer.new(); add_child(cc); cc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); _box = Look.panel(Look.box(Look.PAPER, Look.INK, 5, 18, 26, 8)); cc.add_child(_box)
func is_open() -> bool: return visible
func _open(w: float, build: Callable) -> void:
	_queue.append([w, build])
	if not visible: _next()
func _next() -> void:
	if _v: _v.queue_free(); _v = null
	if _queue.is_empty(): visible = false; return
	var j: Array = _queue.pop_front(); visible = true; _v = Look.vbox(12); _v.custom_minimum_size.x = j[0]; _box.add_child(_v); j[1].call(_v); _box.reset_size()
	_box.modulate.a = 0.0; create_tween().tween_property(_box, "modulate:a", 1.0, 0.16)
func close() -> void: _next()
func _unhandled_key_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel"):
		if visible: close()
		else: settings()
		get_viewport().set_input_as_handled()
func _title(v: Control, t: String, size := 36, c := Look.RED) -> void: var l := Look.wrap(t, size, c, Look.heavy); l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(l)
func _row(v: Control, a: String, b: String) -> void: var h := Look.hbox(12); v.add_child(h); h.add_child(Look.label(a, 19, Look.FADED)); h.add_child(Look.spacer()); h.add_child(Look.label(b, 20, Look.INK, Look.heavy))
func _btn(v: Control, t: String, cb: Callable, bg := Look.MUSTARD, fg := Look.INK) -> Button: var b := Look.button(t, cb, bg, fg, 22); v.add_child(b); return b

func letter(e: int) -> void:
	_open(560, func(v):
		var h := Look.hbox(12); v.add_child(h); h.add_child(Look.icon("contract", 64)); var t := Look.vbox(-4); h.add_child(t); t.add_child(Look.label("A letter has arrived", 18, Look.FADED)); t.add_child(Look.label(Data.ERAS[e].name, 32, Look.RED, Look.heavy))
		v.add_child(Look.wrap(Data.ERAS[e].letter, 21, Look.INK, Look.medium))
		if e > 0: v.add_child(Look.wrap("Fries now sell for %s× as much%s." % [Game.mult(Data.ERAS[e].bonus), ", and new potato varieties can turn up" if e < 6 else ""], 18, Look.GREEN, Look.bold))
		_btn(v, "Start peeling" if e == 0 else "Back to work", close))
func last_potato() -> void:
	_open(520, func(v): _title(v, "9,999,999"); v.add_child(Look.wrap("The machines have stopped. Grandma has put down her peeler. Even the robots are quiet.\n\nEverybody agrees this one is yours.", 22)); _btn(v, "Pick up the peeler", close))
func offline(r: Dictionary) -> void:
	_open(460, func(v):
		_title(v, "While you were out"); _row(v, "Away for", Game.clock(r.secs)); _row(v, "Potatoes peeled", "+" + Game.num(r.peeled)); _row(v, "Fries sold", "+$" + Game.num(r.cash)); v.add_child(Look.wrap("The crew works at %d%% speed when nobody is watching." % int(r.pct * 100), 16, Look.FADED)); _btn(v, "Nice work, everyone", func(): Sfx.play("coin"); close()))
func prestige() -> void:
	var g := Game.prestige_gain()
	if g < 1: return
	_open(520, func(v):
		_title(v, "Open a new franchise?"); v.add_child(Look.wrap("You get %d Golden Spud%s: +%d%% to everything, plus perks to buy.\n\nYour cash, machines and upgrades are sold. Your %s potatoes, location, Spud-dex, awards and perks stay." % [g, "" if g == 1 else "s", g * (5 if Game.perk("starch") else 3), Game.commas(Game.total())], 20))
		_btn(v, "Open it: +%d Golden Spud%s" % [g, "" if g == 1 else "s"], func(): close(); Game.do_prestige(); hud.shop.show_tab("franchise"), Look.RED, Look.PAPER); _btn(v, "Not yet", close, Look.PAPER2))
func finale() -> void:
	_open(620, func(v):
		_title(v, "TEN MILLION POTATOES", 50); var s := Game.stats
		_row(v, "Time taken", Game.clock(s.finish_time)); _row(v, "Peeled by hand", Game.commas(s.hand)); _row(v, "Portions of fries sold", Game.num(s.sold)); _row(v, "Money earned", "$" + Game.num(s.earned)); _row(v, "Franchises opened", Game.commas(s.prestiges)); _row(v, "Orders filled", Game.commas(s.orders)); _row(v, "Awards", "%d of %d" % [Game.ach.size(), Data.ACHIEVEMENTS.size()])
		v.add_child(Look.wrap("The bet is won. The fryers, naturally, are still on.", 20)); _btn(v, "Read the Baron's last letter", func(): close(); letter(6)))

func settings() -> void:
	_open(560, func(v):
		_title(v, "Menu"); _slider(v, "Sound effects", "sfx"); _slider(v, "Music", "music")
		_choice(v, "Graphics", ["Low", "Medium", "High"], Game.settings.quality, func(i): Game.settings.quality = i; Game.settings.auto_quality = false; hud.world.apply_quality())
		_choice(v, "Window", ["Windowed", "Fullscreen"], int(Game.settings.fullscreen), func(i): Game.settings.fullscreen = i == 1; DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if i else DisplayServer.WINDOW_MODE_WINDOWED))
		_choice(v, "Peel by", ["Hold and drag", "Hover only"], int(Game.settings.hover), func(i): Game.settings.hover = i == 1)
		_choice(v, "Screen shake", ["Off", "On"], int(Game.settings.shake), func(i): Game.settings.shake = i == 1)
		_choice(v, "Big numbers", ["1.23M", "1.23e6"], int(Game.settings.sci), func(i): Game.settings.sci = i == 1)
		var msg := Look.label("Saves every 15 seconds. Time played: %s" % Game.clock(Game.stats.played), 16, Look.FADED); msg.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(msg)
		var h := Look.hbox(8); v.add_child(h)
		for b in [["Copy save", func(): DisplayServer.clipboard_set(Game.export_string()); msg.text = "Save copied to the clipboard."], ["Paste save", func(): msg.text = "Save loaded." if Game.import_string(DisplayServer.clipboard_get()) else "The clipboard doesn't hold a potato save."], ["Erase save", func(): close(); wipe()]]: var x := Look.button(b[0], b[1], Look.PAPER2, Look.INK, 17); x.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(x)
		_btn(v, "Back to the potatoes", func(): Game.save_game(); close()); var q := Look.button("Save and quit", func(): Game.save_game(); get_tree().quit(), Look.PAPER2, Look.INK, 17); v.add_child(q))
func wipe() -> void:
	_open(480, func(v): _title(v, "Erase everything?"); v.add_child(Look.wrap("All %s potatoes, every franchise, perk and award will be gone. This cannot be undone." % Game.commas(Game.total()), 20)); _btn(v, "Keep my potatoes", close); _btn(v, "Erase it all", func(): Game.wipe(); close(); letter(0), Look.RED, Look.PAPER))
func _slider(v: Control, t: String, key: String) -> void:
	var h := Look.hbox(12); v.add_child(h); var l := Look.label(t, 19); l.custom_minimum_size.x = 160; h.add_child(l); var s := HSlider.new(); s.max_value = 1.0; s.step = 0.05; s.value = Game.settings[key]; s.size_flags_horizontal = Control.SIZE_EXPAND_FILL; s.size_flags_vertical = Control.SIZE_SHRINK_CENTER; s.focus_mode = Control.FOCUS_NONE; h.add_child(s); s.value_changed.connect(func(x): Game.settings[key] = x; Sfx.apply())
func _choice(v: Control, t: String, opts: Array, cur: int, cb: Callable) -> void:
	var h := Look.hbox(8); v.add_child(h); var l := Look.label(t, 19); l.custom_minimum_size.x = 160; h.add_child(l); var bs := []
	var paint := func(i): for k in bs.size(): bs[k].add_theme_stylebox_override("normal", Look.box(Look.MUSTARD if k == i else Look.PAPER2, Look.INK, 3, 10, 6, 0 if k == i else 3))
	for i in opts.size(): var b := Look.button(opts[i], func(): cb.call(i); paint.call(i), Look.PAPER2, Look.INK, 17); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(b); bs.append(b)
	paint.call(cur)
