class_name Modals extends Control
## Dialogs, one at a time and queued. Each is a real thing: the Baron writes letters, sums come on till receipts,
## and settings live on the same board as the rest of the shop.
var hud: Hud
var _queue: Array = []
var _back: ColorRect
var _mat: ShaderMaterial
var _hold: CenterContainer
var _v: Control
var _tw: Tween

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	_back = ColorRect.new()
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/backdrop.gdshader")
	_back.material = _mat
	add_child(_back)
	_back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_hold = CenterContainer.new()
	_hold.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_hold)
	_hold.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

func is_open() -> bool: return visible
func close() -> void: _next()
func clear() -> void: _queue.clear(); _next()
func _open(build: Callable) -> void:
	_queue.append(build)
	if not visible: _next()
func _next() -> void:
	if _v: _v.queue_free(); _v = null
	if _tw: _tw.kill()
	if _queue.is_empty():
		visible = false
		return
	var fresh := not visible
	visible = true
	_v = Look.vbox(20)
	_hold.add_child(_v)
	var build: Callable = _queue.pop_front()
	build.call(_v)
	_tw = create_tween()
	if fresh:
		_mat.set_shader_parameter("amount", 0.0)
		_tw.tween_method(func(x): _mat.set_shader_parameter("amount", x), 0.0, 1.0, 0.22)
	_v.modulate.a = 0.0
	_tw.parallel().tween_property(_v, "modulate:a", 1.0, 0.16)

func _unhandled_key_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel"):
		if visible: close()
		elif hud.title != null: hud.title.back()
		elif hud.shop_open: hud.show_shop(false)
		else: settings()
		get_viewport().set_input_as_handled()

# ------------------------------------------------------------------ furniture
func _btn(v: Control, t: String, cb: Callable, kind := Look.PRIMARY) -> Button:
	var b := Look.button(t, cb, kind, 21)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	b.custom_minimum_size.x = 260
	v.add_child(b)
	return b
func _drop(n: Control, tilt := 0.0) -> void:   # paper lands on the counter rather than fading in
	await get_tree().process_frame
	if not is_instance_valid(n): return
	n.pivot_offset = n.size / 2
	n.rotation = tilt - 0.05
	n.scale = Vector2.ONE * 1.06
	var tw := n.create_tween().set_parallel()
	tw.tween_property(n, "rotation", tilt, 0.32).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(n, "scale", Vector2.ONE, 0.26).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
func _board(v: Control, w: float) -> VBoxContainer:
	var p := Look.panel(Look.shadow(Look.flat(Look.BOARD, 0, 0, 0), 40, 14, 0.5))
	v.add_child(p)
	p.add_child(Look.board(Vector4(6, 6, 6, 6)))
	var m := Look.margin(36, 28, 36, 32)
	p.add_child(m)
	var b := Look.vbox(14)
	b.custom_minimum_size.x = w
	m.add_child(b)
	return b
func _receipt(v: Control, head: String, sub: String) -> VBoxContainer:
	var s := Parts.Sheet.new(true, true, 28)
	s.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(s)
	var b := Look.vbox(5)
	b.custom_minimum_size.x = 350
	s.add_child(b)
	var t := Look.wrap(head, 27, Look.INK, Look.display)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.add_child(t)
	if sub != "":
		var l := Look.wrap(sub, 14, Look.INK2, Look.mono)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.add_child(l)
	b.add_child(Parts.Dashes.new(16))
	_print(s)
	return b
func _print(s: Control) -> void:   # feeds out of the till line by line
	Sfx.play("print")
	s.clip_contents = true
	await get_tree().process_frame
	if not is_instance_valid(s): return
	s.pivot_offset = Vector2(s.size.x / 2, 0)
	s.scale = Vector2(1, 0.02)
	s.create_tween().tween_property(s, "scale", Vector2.ONE, 0.5).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
func _line(b: Control, a: String, c: String, strong := false) -> void:
	var h := Look.hbox(8)
	b.add_child(h)
	h.add_child(Look.label(a, 17, Look.INK, Look.mono_b if strong else Look.mono))
	h.add_child(Look.spacer())
	h.add_child(Look.label(c, 23 if strong else 17, Look.INK, Look.display if strong else Look.mono_b))

# ------------------------------------------------------------------ the Baron's letters
class Seal extends Control:
	func _init() -> void: custom_minimum_size = Vector2(76, 76)
	func _draw() -> void:
		var c := size / 2
		var pts := PackedVector2Array()
		for i in 40: var a := TAU * i / 40.0; pts.append(c + Vector2(cos(a), sin(a)) * (34.0 + 2.6 * sin(a * 5.0) + 1.8 * sin(a * 9.0 + 1.0)))
		var low := PackedVector2Array()
		for p in pts: low.append(p + Vector2(1, 3))
		draw_colored_polygon(low, Color(0, 0, 0, 0.22))
		draw_colored_polygon(pts, Color("a92f1d"))
		draw_circle(c, 25, Color("8e2414"), true, -1.0, true)
		draw_arc(c, 25, PI * 0.95, PI * 1.75, 24, Color("d65a40"), 2.0, true)
		Look.write(self, Look.display_it, "F", c + Vector2(-1, 13), 37, Color("d65a40"), 0.5)

func letter(e: int) -> void:
	_open(func(v):
		var s := Parts.Sheet.new(false, false, 0, Color("f8f5ea"))
		s.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		v.add_child(s)
		var m := Look.margin(56, 40, 56, 34)
		s.add_child(m)
		var b := Look.vbox(12)
		b.custom_minimum_size.x = 540
		m.add_child(b)
		var h := Look.vbox(0)
		b.add_child(h)
		var a := Look.label("Schloss Frittenberg", 24, Look.INK, Look.display_it)
		a.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		h.add_child(a)
		var q := Look.label("Purveyors of the second-best fries since 1742", 14, Look.INK2, Look.text_f)
		q.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		h.add_child(q)
		b.add_child(Look.rule(Color(Look.INK, 0.5), 1))
		var body: String = Data.ERAS[e].letter
		var cut := body.rfind("\n\n— ")
		for para in body.substr(0, cut).split("\n\n"):
			var t := Look.wrap(para, 25, Color("22303c"), Look.script_)
			t.add_theme_constant_override("line_spacing", 0)
			b.add_child(t)
		var f := Look.hbox(12)
		b.add_child(f)
		var sg := Look.label(body.substr(cut + 4), 33, Color("22303c"), Look.script_)
		sg.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		f.add_child(sg)
		f.add_child(Look.spacer())
		f.add_child(Seal.new())
		if e > 0:
			var n := Look.wrap("Fries sell for ×%s %s%s." % [Game.mult(Data.ERAS[e].bonus), "here" if Data.moves(e) else "from now on", ", and new potatoes can turn up" if e < 6 else ""], 18, Look.TEXT, Look.text_f)
			n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			v.add_child(n)
		_btn(v, "Start peeling" if e == 0 else "Back to work", close)
		Sfx.play("thud", 1.5, -8)
		_drop(s, -0.012))

func last_potato() -> void:
	_open(func(v):
		var b := _board(v, 500)
		b.add_child(Look.label("9,999,999", 62, Look.CHIP, Look.display))
		b.add_child(Look.wrap("The machines have stopped. Grandma has put down her peeler. Even the robots are quiet.\n\nEverybody agrees this one is yours.", 21))
		_btn(v, "Pick up the peeler", close))

# ------------------------------------------------------------------ receipts
func offline(r: Dictionary) -> void:
	_open(func(v):
		var b := _receipt(v, "While you were out", "away for %s" % Game.clock(r.secs))
		_line(b, "Potatoes peeled", Game.num(r.peeled))
		_line(b, "Crew speed", "%d%%" % int(r.pct * 100))
		b.add_child(Parts.Dashes.new(16))
		_line(b, "Taken at the till", "$" + Game.num(r.cash), true)
		var gap := Look.margin(0, 12, 0, 0)
		b.add_child(gap)
		gap.add_child(Parts.Barcode.new())
		_btn(v, "Nice work, everyone", func(): Sfx.play("coin"); close()))

func prestige() -> void:
	var g := Game.prestige_gain()
	if g < 1: return
	_open(func(v):
		var b := _board(v, 520)
		b.add_child(Look.label("Open a new franchise?", 34, Look.TEXT, Look.display))
		var h := Look.hbox(16)
		b.add_child(h)
		h.add_child(Look.icon("star", 92))
		var i := Look.vbox(0)
		i.alignment = BoxContainer.ALIGNMENT_CENTER
		i.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(i)
		i.add_child(Look.label("+%d Golden Spud%s" % [g, "" if g == 1 else "s"], 29, Look.CHIP, Look.display))
		i.add_child(Look.wrap("Everything runs %d%% better for good, and you can buy perks." % (g * (5 if Game.perk("starch") else 3)), 17))
		b.add_child(Look.rule())
		for r in [["You keep", "%s potatoes, your location, Spud-dex, awards and perks." % Game.commas(Game.total())], ["You sell", "All cash and machines%s." % (", but sauces, cuts and peelers stay" if Game.perk("keep") else " and every upgrade")]]:
			var l := Look.hbox(12)
			b.add_child(l)
			var n := Look.label(r[0], 18, Look.MUTE, Look.semi)
			n.custom_minimum_size.x = 84
			n.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
			l.add_child(n)
			l.add_child(Look.wrap(r[1], 17))
		var bs := Look.hbox(12)
		bs.alignment = BoxContainer.ALIGNMENT_CENTER
		b.add_child(bs)
		bs.add_child(Look.button("Not yet", close, Look.QUIET, 19))
		var y := Look.button("Open it", func(): close(); Game.do_prestige(); hud.shop.show_tab("franchise"); hud.show_shop(true), Look.DANGER, 21)
		y.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bs.add_child(y))

func finale() -> void:
	_open(func(v):
		var l := TextureRect.new()
		l.texture = load("res://ui/logo.png")
		l.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		l.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		l.custom_minimum_size = Vector2(560, 240)
		v.add_child(l)
		var s := Game.stats
		var b := _receipt(v, "Paid in full", "one bet, settled")
		for r in [["Time taken", Game.clock(s.finish_time)], ["Peeled by hand", Game.commas(s.hand)], ["Portions sold", Game.num(s.sold)], ["Franchises", Game.commas(s.prestiges)], ["Orders served", Game.commas(s.orders)], ["Awards", "%d of %d" % [Game.ach.size(), Data.ACHIEVEMENTS.size()]]]: _line(b, r[0], r[1])
		b.add_child(Parts.Dashes.new(16))
		_line(b, "Money earned", "$" + Game.num(s.earned), true)
		_btn(v, "Read the Baron's last letter", func(): close(); letter(6)))

# ------------------------------------------------------------------ settings
func settings() -> void:
	_open(func(v):
		var b := _board(v, 540)
		b.add_child(Look.label("Settings", 34, Look.TEXT, Look.display))
		_slider(b, "Sound effects", "sfx")
		_slider(b, "Music", "music")
		_choice(b, "Graphics", ["Low", "Medium", "High"], Game.settings.quality, func(i): Game.settings.quality = i; Game.settings.auto_quality = false; hud.world.apply_quality())
		_choice(b, "Window", ["Windowed", "Fullscreen"], int(Game.settings.fullscreen), func(i): Game.settings.fullscreen = i == 1; DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if i else DisplayServer.WINDOW_MODE_WINDOWED))
		_choice(b, "Peel by", ["Hold and drag", "Hover only"], int(Game.settings.hover), func(i): Game.settings.hover = i == 1)
		_choice(b, "Screen shake", ["Off", "On"], int(Game.settings.shake), func(i): Game.settings.shake = i == 1)
		_choice(b, "Big numbers", ["1.23M", "1.23e6"], int(Game.settings.sci), func(i): Game.settings.sci = i == 1)
		_choice(b, "Money (cheat)", ["Normal", "Unlimited"], int(Game.settings.cheat), func(i): Game.settings.cheat = i == 1)
		b.add_child(Look.rule())
		var h := Look.hbox(8)
		b.add_child(h)
		var msg := Look.label("Saves every 15 seconds. Played for %s." % Game.clock(Game.stats.played), 15, Look.MUTE, Look.medium)
		for x in [["Copy save", func(): DisplayServer.clipboard_set(Game.export_string()); msg.text = "Save copied to the clipboard."], ["Paste save", func(): msg.text = "Save loaded." if Game.import_string(DisplayServer.clipboard_get()) else "The clipboard doesn't hold a potato save."], ["Erase save", func(): close(); wipe()]]:
			var q := Look.button(x[0], x[1], Look.QUIET, 16)
			q.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			h.add_child(q)
		b.add_child(msg)
		var bs := Look.hbox(12)
		b.add_child(bs)
		bs.add_child(Look.button("Main menu", func(): hud.leave(), Look.QUIET, 18))
		bs.add_child(Look.button("Save and quit", func(): Game.save_game(); get_tree().quit(), Look.QUIET, 18))
		var y := Look.button("Back to the potatoes", func(): Game.save_game(); close(), Look.PRIMARY, 20)
		y.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bs.add_child(y))

func wipe() -> void:
	_open(func(v):
		var b := _board(v, 480)
		b.add_child(Look.label("Erase everything?", 34, Look.TEXT, Look.display))
		b.add_child(Look.wrap("All %s potatoes, every franchise, perk and award will be gone. This cannot be undone." % Game.commas(Game.total()), 19))
		var bs := Look.hbox(12)
		b.add_child(bs)
		bs.add_child(Look.button("Erase it all", func(): Game.wipe(); close(); letter(0), Look.DANGER, 18))
		var y := Look.button("Keep my potatoes", close, Look.PRIMARY, 20)
		y.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bs.add_child(y))

func _slider(v: Control, t: String, key: String) -> void:
	var h := Look.hbox(14)
	v.add_child(h)
	var l := Look.label(t, 18, Look.TEXT, Look.semi)
	l.custom_minimum_size.x = 150
	h.add_child(l)
	var s := HSlider.new()
	s.max_value = 1.0
	s.step = 0.05
	s.value = Game.settings[key]
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	s.focus_mode = Control.FOCUS_NONE
	h.add_child(s)
	var n := Look.label("%d" % roundi(s.value * 100), 17, Look.MUTE, Look.semi)
	n.custom_minimum_size.x = 34
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	h.add_child(n)
	s.value_changed.connect(func(x): Game.settings[key] = x; n.text = "%d" % roundi(x * 100); Sfx.apply())
func _choice(v: Control, t: String, opts: Array, cur: int, cb: Callable) -> void:
	var h := Look.hbox(14)
	v.add_child(h)
	var l := Look.label(t, 18, Look.TEXT, Look.semi)
	l.custom_minimum_size.x = 150
	h.add_child(l)
	var s := Look.segments(opts, cur, cb, 16)
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(s)
