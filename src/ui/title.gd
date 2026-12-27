class_name Title extends Control
## The main menu: a carton of fries lying on its side, with what you can do burnt into them. Before the first game there are three
## fries, afterwards five. A screen that needs room (saves, settings, credits) pushes the carton aside; starting a game eats the fry and peels the menu off.
var hud: Hud

const CREAM := Color("fff3dc"); const SOFT := Color("ffd2b8"); const CHIP := Color("ffc233"); const DARK := Color("5a1206")
const NAMES := {"continue": "Continue", "new": "New game", "load": "Load game", "settings": "Settings", "quit": "Quit"}
const PLACES := ["yard", "road", "moon", "heaven"]
## word, picture, where it leaves the carton, how far it sticks out, its angle; then the ones without a word
const FULL := [["continue", 1, 143, 850, -3.2], ["new", 0, 293, 925, -1.4], ["load", 3, 447, 868, 0.4], ["settings", 2, 597, 890, 1.8], ["quit", 4, 748, 660, 3.6]]
const FULL_REST := [[5, 66, 330, -7.0], [6, 214, 570, -4.6], [7, 372, 650, 1.6], [5, 520, 590, -1.4], [6, 676, 560, 4.8], [7, 822, 420, 7.0]]
const FIRST := [["new", 1, 210, 800, -2.8], ["settings", 3, 446, 745, 0.4], ["quit", 0, 676, 600, 3.2]]
const FIRST_REST := [[6, 74, 460, -7.0], [5, 118, 640, -4.4], [7, 322, 610, 1.2], [4, 352, 730, -1.8], [6, 556, 680, -0.8], [2, 582, 520, 2.6], [5, 782, 590, 5.6], [7, 836, 330, 8.0]]

static var text_f: Font = _cut(500)
static var text_b: Font = _cut(700)
static var fat: Font = load("res://fonts/BowlbyOne-Regular.ttf")
static func _cut(w: int) -> Font: var v := FontVariation.new(); v.base_font = load("res://fonts/SchibstedGrotesk.ttf"); v.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): w}; return v

var page := ""              # "" is the carton itself
var _ground: ColorRect; var _salt: MenuParts.Grains; var _crumbs: MenuParts.Grains
var _stage: Control; var _box: Control; var _sticker: MenuParts.Sticker; var _credits: Button; var _panel: Control
var _fries: Array[MenuParts.Fry] = []; var _rest: Array[MenuParts.Fry] = []
var _sel := -1; var _ask := -1; var _busy := true; var _shift := 0.0; var _tw: Tween

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = _theme()
	_ground = ColorRect.new(); _ground.material = MenuParts.material("ground"); _ground.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(_ground); _ground.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_salt = MenuParts.Grains.new(true); add_child(_salt)
	_stage = Control.new(); _stage.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(_stage)
	_box = Control.new(); _box.mouse_filter = Control.MOUSE_FILTER_IGNORE; _box.position.x = -640; _stage.add_child(_box)
	_crumbs = MenuParts.Grains.new(false); add_child(_crumbs)
	_credits = _text_button("Credits", func(): open("credits"), 19); add_child(_credits); _credits.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT); _credits.position -= Vector2(48, 32); _credits.modulate.a = 0.0
	_panel = Control.new(); _panel.mouse_filter = Control.MOUSE_FILTER_IGNORE; _panel.visible = false; add_child(_panel)
	resized.connect(_fit); _fit(); _carton()
	await get_tree().process_frame; await get_tree().process_frame
	_enter()

## Saves come and go, so the carton is filled anew whenever that changes what there is to choose from.
func _carton() -> void:
	for c in _box.get_children(): _box.remove_child(c); c.queue_free()
	_fries.clear(); _rest.clear(); _sel = -1
	var any := Game.latest() >= 0
	var under := MenuParts.image("carton_shade.png", Vector2(1041, 1041)); under.position = Vector2(-92 - 58 + 10, -12 - 58 + 26); under.modulate = Color(0.18, 0, 0, 0.7); _box.add_child(under)
	var back := MenuParts.image("carton.webp", Vector2(924, 924)); back.position = Vector2(-92, -12); _box.add_child(back)
	for r in (FULL_REST if any else FIRST_REST): var f := MenuParts.Fry.new(r[0], r[1], r[2], r[3]); _box.add_child(f); _rest.append(f)
	for r in (FULL if any else FIRST):
		var f := MenuParts.Fry.new(r[1], r[2], r[3], r[4], r[0], 1.0 if any else 1.12); f.set_meta("id", r[0]); f.set_meta("say", NAMES[r[0]]); f.tooltip_text = ""
		var i := _fries.size(); f.pointed.connect(func(): if page == "" and not _busy: f.grab_focus()); f.focus_entered.connect(func(): _choose(i)); f.pressed.connect(func(): _choose(i); _press(r[0])); _box.add_child(f); _fries.append(f)
	for i in _fries.size():
		var up := _fries[posmod(i - 1, _fries.size())].get_path(); var down := _fries[(i + 1) % _fries.size()].get_path(); var f := _fries[i]
		f.focus_neighbor_top = up; f.focus_neighbor_bottom = down; f.focus_previous = up; f.focus_next = down; f.focus_neighbor_left = f.get_path(); f.focus_neighbor_right = f.get_path()
	var lip := MenuParts.image("carton_shade.png", Vector2(1041, 1041)); lip.position = Vector2(-92 - 58 + 13, -12 - 58 + 5); lip.modulate = Color(0.16, 0, 0, 0.55); _box.add_child(lip)
	var front := MenuParts.image("carton_front.webp", Vector2(924, 924)); front.position = Vector2(-92, -12); _box.add_child(front)
	_sticker = MenuParts.Sticker.new(322); _sticker.position = Vector2(38, 290); _sticker.rotation = -0.12; _box.add_child(_sticker)
	_sticker.peeled.connect(func(): for f in _fries + _rest: f.knock(randf_range(60, 260), randf_range(-0.35, 0.35)))
func _fit() -> void:
	_stage.position = Vector2(0, (size.y - 900) / 2); _panel.position = Vector2(760 + maxf(0.0, size.x - 1600) * 0.4, maxf(0.0, size.y - 900) / 2 + 84); (_ground.material as ShaderMaterial).set_shader_parameter("size", size)

func _enter() -> void:
	Sfx.play("strip", 0.8, -9)
	var tw := create_tween().set_parallel(); _tw = tw
	tw.tween_property(_box, "position:x", 0.0, 0.62).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_sticker.scale = Vector2.ONE * 1.9; _sticker.modulate.a = 0.0
	for i in _rest.size(): tw.tween_callback(func(): _rest[i].goal = 0.0).set_delay(0.26 + 0.03 * i)
	for i in _fries.size(): tw.tween_callback(func(): _fries[i].goal = 0.0; Sfx.play("fry", 0.86 + 0.09 * i, 0, 0.0)).set_delay(0.34 + 0.075 * i)
	tw.tween_property(_sticker, "scale", Vector2.ONE, 0.17).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN).set_delay(0.74)
	tw.tween_property(_sticker, "modulate:a", 1.0, 0.08).set_delay(0.74)
	tw.tween_callback(func(): Sfx.play("thud", 1.25); for f in _fries + _rest: f.knock(randf_range(40, 190), randf_range(-0.25, 0.25))).set_delay(0.91)
	tw.tween_callback(func(): _busy = false; if page == "": _fries[0].grab_focus()).set_delay(0.80)
	tw.tween_callback(func(): _salt.sprinkle(130, size.x, size.y)).set_delay(0.55)
	tw.tween_property(_credits, "modulate:a", 1.0, 0.4).set_delay(0.9)
	tw.tween_callback(func(): get_viewport().disable_3d = true).set_delay(1.4)      # nobody sees the shop now; it has been drawn once, so it is ready
func _exit_tree() -> void: get_viewport().disable_3d = false

func _choose(i: int) -> void:
	if i == _sel: return
	_sel = i; Sfx.play("fry", 1.0 + 0.05 * i, -3)
	for k in _fries.size():
		var f := _fries[k]; f.light(k == i); f.goal = 118.0 if k == i else 0.0
		if absi(k - i) == 1: f.knock(randf_range(-160, -60), 0.16 * (k - i))
	var t := _fries[i].tip()
	for k in 7: _salt.drop(t + Vector2(randf_range(-260, 0), randf_range(-60, 60)), Vector2(randf_range(80, 420), randf_range(-160, 160)), randf_range(8, 30), randf_range(0.9, 2.1), MenuParts.Grains.COLS.pick_random())
	if _salt.g.size() > 260: _salt.g = _salt.g.slice(-260)

func _press(id: String) -> void:
	if _busy: return
	match id:
		"continue": _start(func(): return Game.play_slot(Game.latest()))
		"new":
			if Game.free_slot() >= 0: _start(func(): Game.new_game(Game.free_slot()); return true)
			else: open("new")
		_: open(id)

# ------------------------------------------------------------------ starting a game
func _start(play: Callable) -> void:
	if _busy: return
	_busy = true; get_viewport().gui_release_focus()
	var f := _fries[_sel] if page == "" and _sel >= 0 else null
	if f:
		for i in 3:
			f.bite([150.0, 310.0, 480.0][i]); Sfx.play("crunch", [1.0, 1.1, 0.92][i], 0, 0.0); _crumbs.crumbs(f.tip(), 26); await get_tree().create_timer(0.19).timeout
		await get_tree().create_timer(0.10).timeout
	if _tw: _tw.kill()
	get_viewport().disable_3d = false
	if not play.call(): _busy = false; push_warning("save could not be read"); _carton(); _enter(); return
	await RenderingServer.frame_post_draw; await RenderingServer.frame_post_draw      # the game gets ready behind the last picture of the menu
	var peel := MenuParts.PeelAway.new(ImageTexture.create_from_image(get_viewport().get_texture().get_image()))
	var up := get_parent(); up.add_child(peel); up.move_child(peel, get_index() + 1); peel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); visible = false
	await peel.done
	hud.title = null; hud.opened(); queue_free()

# ------------------------------------------------------------------ screens
## Esc, or B on a controller.
func back() -> void:
	if _busy or page == "": return
	if page == "new" and _ask >= 0: _ask = -1; _draw_page(); return
	if page == "erase": page = "load"; _ask = -1; _draw_page(); return
	Game.save_settings(); page = ""; Sfx.play("fry", 0.8)
	if (Game.latest() >= 0) != (_fries.size() == FULL.size()): _carton(); _sel = -1; for f in _fries + _rest: f.goal = -f.reach + 120.0; f.slide = f.goal
	if _tw: _tw.kill()
	_tw = create_tween().set_parallel(); _tw.tween_property(_panel, "modulate:a", 0.0, 0.14); _tw.tween_property(_box, "position:x", 0.0, 0.5).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT); _tw.tween_property(_credits, "modulate:a", 1.0, 0.3).set_delay(0.3)
	_tw.tween_callback(func(): _panel.visible = false).set_delay(0.15); _credits.disabled = false
	for i in _rest.size(): _tw.tween_callback(func(): _rest[i].goal = 0.0).set_delay(0.03 * i)
	for i in _fries.size(): _tw.tween_callback(func(): _fries[i].goal = 118.0 if i == _sel else 0.0).set_delay(0.05 * i)
	_tw.tween_callback(func(): _salt.sprinkle(120, size.x, size.y)).set_delay(0.25)
	var s := maxi(_sel, 0); _sel = -1; for f in _fries: f.light(false)
	_fries[s].grab_focus()
func _unhandled_input(e: InputEvent) -> void:
	if hud.modals.is_open(): return
	if e.is_action_pressed("ui_cancel"): back(); get_viewport().set_input_as_handled()
	elif page == "" and not _busy and get_viewport().gui_get_focus_owner() == null and (e.is_action_pressed("ui_down") or e.is_action_pressed("ui_up")): _fries[maxi(_sel, 0)].grab_focus()

func open(p: String) -> void:
	if _busy: return
	var first := page == ""; page = p; _ask = -1; Sfx.play("click"); _draw_page()
	if not first: return
	Sfx.play("strip", 1.2, -9); _salt.sweep(); _credits.disabled = true; _panel.visible = true; _panel.modulate.a = 0.0
	if _tw: _tw.kill()
	_tw = create_tween().set_parallel(); _tw.tween_property(_box, "position:x", -330.0, 0.5).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT); _tw.tween_property(_credits, "modulate:a", 0.0, 0.12); _tw.tween_property(_panel, "modulate:a", 1.0, 0.25).set_delay(0.16)
	for i in _fries.size(): _tw.tween_callback(func(): _fries[i].goal = -_fries[i].reach + 120.0 + 34.0 * sin(i * 2.4)).set_delay(0.025 * i)
	for i in _rest.size(): _tw.tween_callback(func(): _rest[i].goal = -_rest[i].reach + 175.0 + 40.0 * sin(i * 1.9)).set_delay(0.02 * i)

func _draw_page() -> void:
	for c in _panel.get_children(): _panel.remove_child(c); c.queue_free()
	var v := Look.vbox(0); v.custom_minimum_size.x = 700; v.size.x = 700; _panel.add_child(v)
	var b := _text_button("Back", back, 20); b.icon = MenuParts.pic("back.svg"); b.add_theme_constant_override("h_separation", 10); var m := Look.margin(-12, 0, 0, 0); m.add_child(b); v.add_child(m); b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	var h := Look.label({"erase": "Erase it?", "quit": "Quit"}.get(page, NAMES.get(page, "Credits")), 58, CREAM, fat); v.add_child(h); _gap(v, 14)
	var first: Control = null
	match page:
		"load": for i in Game.SLOTS: var s := _slot(v, i); first = first if first else s
		"new":
			if _ask < 0:
				_words(v, "All three slots are taken. Which one should make room?"); for i in Game.SLOTS: var s := _slot(v, i); first = first if first else s
			else:
				_words(v, "Slot %d holds a game at %s. Starting here replaces it for good." % [_ask + 1, _place_name(Game.peek(_ask))]); var i := _ask
				first = _acts(v, [["Pick another slot", back], ["Replace it", func(): _start(func(): Game.new_game(i); return true)]])
		"erase": _words(v, "The game at %s in slot %d will be gone for good." % [_place_name(Game.peek(_ask)), _ask + 1]); var i := _ask; first = _acts(v, [["Keep it", back], ["Erase it", func(): Game.erase_slot(i); Sfx.play("crunch"); back()]])
		"settings": first = _settings(v)
		"credits": _credit_lines(v)
		"quit": _words(v, "Your game is saved. The potatoes will wait." if Game.latest() >= 0 else "The potatoes will wait."); first = _acts(v, [["Stay", back], ["Quit to desktop", func(): Game.save_settings(); get_tree().quit()]])
	(first if first else b).grab_focus.call_deferred()

func _gap(v: Control, h: float) -> void: var c := Control.new(); c.custom_minimum_size.y = h; c.mouse_filter = Control.MOUSE_FILTER_IGNORE; v.add_child(c)
func _words(v: Control, t: String) -> void: var l := Look.wrap(t, 22, SOFT, text_f); l.custom_minimum_size.x = 560; v.add_child(l); _gap(v, 22)
func _place_name(p: Dictionary) -> String: return Data.PLACES[p.place].name if p else "?"
func _acts(v: Control, list: Array) -> Button:      # the last one is what you came for, the first one is safe
	var h := Look.hbox(12); v.add_child(h); var out: Button
	for i in list.size():
		var b := Button.new(); b.text = list[i][0]; b.pressed.connect(func(): Sfx.play("click"); list[i][1].call()); b.custom_minimum_size = Vector2(0, 58); b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND; h.add_child(b)
		var go := i == list.size() - 1; var c := CHIP if go else Color(CREAM, 0.15)
		for s in ["normal", "hover", "pressed"]: b.add_theme_stylebox_override(s, Look.flat(c if s != "hover" else (c.lightened(0.25) if go else Color(CREAM, 0.26)), 12, 28, 8))
		for s in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]: b.add_theme_color_override(s, DARK if go else CREAM)
		b.add_theme_font_override("font", text_b); b.add_theme_font_size_override("font_size", 21)
		if i == 0: out = b
	return out
func _text_button(t: String, cb: Callable, s: int) -> Button:
	var b := Button.new(); b.text = t; b.pressed.connect(func(): Sfx.play("click"); cb.call()); b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND; b.custom_minimum_size.y = 44
	for k in ["normal", "hover", "pressed", "disabled"]: b.add_theme_stylebox_override(k, Look.flat(Color(CREAM, 0.14 if k == "hover" else 0.0), 10, 12, 6))
	for k in ["font_color", "icon_normal_color", "icon_focus_color"]: b.add_theme_color_override(k, SOFT)
	for k in ["font_hover_color", "font_pressed_color", "icon_hover_color", "icon_pressed_color", "font_focus_color"]: b.add_theme_color_override(k, CREAM)
	b.add_theme_font_override("font", text_f); b.add_theme_font_size_override("font_size", s); return b

# ---- saves
func _when(t: float) -> String:
	var z: int = Time.get_time_zone_from_system().bias * 60; var d := int(floor((Time.get_unix_time_from_system() + z) / 86400.0)) - int(floor((t + z) / 86400.0))
	if d <= 0: return "today"
	if d == 1: return "yesterday"
	if d < 30: return "%d days ago" % d
	var q := Time.get_date_dict_from_unix_time(int(t + z)); return "%d %s %d" % [q.day, ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][q.month], q.year]
func _long(s: float) -> String: return "%d h %02d min" % [int(s) / 3600, int(s) / 60 % 60] if s >= 3600.0 else "%d min" % maxi(1, int(s) / 60)
func _slot(v: Control, i: int) -> Button:
	var p := Game.peek(i); var row := Look.hbox(6); var m := Look.margin(-13, 0, 0, 4); m.add_child(row); v.add_child(m)
	var b := Button.new(); b.custom_minimum_size = Vector2(0, 112); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND; b.set_meta("say", "Slot %d" % (i + 1)); row.add_child(b)
	for k in ["normal", "hover", "pressed"]: b.add_theme_stylebox_override(k, Look.flat(Color(CREAM, 0.13 if k != "normal" else 0.0), 14, 12, 12))
	var h := Look.hbox(22); b.add_child(h); h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 13)
	var frame := Panel.new(); frame.custom_minimum_size = Vector2(153, 86); frame.mouse_filter = Control.MOUSE_FILTER_IGNORE; h.add_child(frame); var box := Look.flat(Color(CREAM, 0.0 if p.is_empty() else 1.0), 9, 0, 0); frame.add_theme_stylebox_override("panel", box)
	if p: frame.clip_children = CanvasItem.CLIP_CHILDREN_ONLY; var t := MenuParts.image("at_%s.webp" % PLACES[p.place], Vector2(153, 86)); frame.add_child(t)
	else: box.border_color = Color(CREAM, 0.4); box.set_border_width_all(2); var plus := Look.label("+", 34, SOFT, text_f); frame.add_child(plus); plus.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	var w := Look.vbox(2); w.alignment = BoxContainer.ALIGNMENT_CENTER; h.add_child(w)
	w.add_child(Look.label(_place_name(p) if p else "Empty", 23, CREAM, fat)); w.add_child(Look.label("Slot %d, %s, %s" % [i + 1, _long(p.played), _when(p.time)] if p else "Slot %d, start a new game here" % (i + 1), 18, SOFT, text_f))
	b.pressed.connect(func():
		if page == "new": _ask = i; Sfx.play("click"); _draw_page()
		elif p: _start(func(): return Game.play_slot(i))
		else: _start(func(): Game.new_game(i); return true))
	if p and page == "load": var x := _text_button("Erase", func(): page = "erase"; _ask = i; _draw_page(), 18); x.size_flags_vertical = Control.SIZE_SHRINK_CENTER; row.add_child(x)
	return b

# ---- settings
func _settings(v: Control) -> Control:
	var s := Game.settings; var first := _slider(v, "Sound effects", "sfx"); _slider(v, "Music", "music")
	_choice(v, "Graphics", ["Low", "Medium", "High"], int(s.quality), func(i): s.quality = i; s.auto_quality = false; hud.world.apply_quality())
	_choice(v, "Window", ["Windowed", "Fullscreen"], int(s.fullscreen), func(i): s.fullscreen = i == 1; DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if i else DisplayServer.WINDOW_MODE_WINDOWED))
	_choice(v, "Peel by", ["Hold and drag", "Hover only"], int(s.hover), func(i): s.hover = i == 1)
	_choice(v, "Screen shake", ["Off", "On"], int(s.shake), func(i): s.shake = i == 1)
	_choice(v, "Big numbers", ["1.23M", "1.23e6"], int(s.sci), func(i): s.sci = i == 1)
	v.add_child(Look.rule(Color(CREAM, 0.25))); return first
func _row(v: Control, t: String) -> HBoxContainer:
	v.add_child(Look.rule(Color(CREAM, 0.25))); var h := Look.hbox(12); h.custom_minimum_size.y = 62; v.add_child(h); var l := Look.label(t, 21, CREAM, text_f); l.custom_minimum_size.x = 200; l.size_flags_vertical = Control.SIZE_SHRINK_CENTER; h.add_child(l); return h
func _slider(v: Control, t: String, key: String) -> Control:
	var h := _row(v, t); var s := HSlider.new(); s.max_value = 1.0; s.step = 0.05; s.value = Game.settings[key]; s.size_flags_horizontal = Control.SIZE_EXPAND_FILL; s.size_flags_vertical = Control.SIZE_FILL; h.add_child(s); s.set_meta("say", t)
	s.value_changed.connect(func(x): Game.settings[key] = x; Sfx.apply(); if key == "sfx": Sfx.play("fry", 0.8 + 0.5 * x, 0, 0.06)); return s
func _choice(v: Control, t: String, opts: Array, cur: int, cb: Callable) -> void:
	var h := _row(v, t); h.add_theme_constant_override("separation", 4); h.add_child(Look.spacer()); var bs: Array[Button] = []
	var paint := func(k: int) -> void:
		for i in bs.size():
			for s in ["normal", "hover", "pressed"]: bs[i].add_theme_stylebox_override(s, Look.flat(CHIP if i == k else Color(CREAM, 0.15 if s == "hover" else 0.0), 9, 16, 6))
			for s in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]: bs[i].add_theme_color_override(s, DARK if i == k else (SOFT if s == "font_color" else CREAM))
	for i in opts.size():
		var b := Button.new(); b.text = opts[i]; b.custom_minimum_size.y = 42; b.size_flags_vertical = Control.SIZE_SHRINK_CENTER; b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND; b.add_theme_font_override("font", text_f); b.add_theme_font_size_override("font_size", 20)
		b.pressed.connect(func(): Sfx.play("click"); paint.call(i); cb.call(i)); h.add_child(b); bs.append(b)
	paint.call(cur)
func _credit_lines(v: Control) -> void:
	for r in [["Made with", "Godot and Blender"], ["People", "MakeHuman and MPFB (CC0)"], ["Scans", "Poly Haven (CC0), NASA 3D Resources"], ["The Earth", "Solar System Scope, CC BY 4.0"], ["Type", "Bowlby One, Schibsted Grotesk, Baloo 2, Fira, TeX Gyre"], ["Thanks to", "every potato involved"]]:
		var h := _row(v, r[0]); (h.get_child(0) as Label).add_theme_color_override("font_color", SOFT); (h.get_child(0) as Label).custom_minimum_size.x = 150; h.add_child(Look.label(r[1], 21, CREAM, text_f))
	v.add_child(Look.rule(Color(CREAM, 0.25)))

func _theme() -> Theme:
	var t := Look.theme(); var ring := Look.flat(Color(0, 0, 0, 0), 12, 0, 0); ring.border_color = Color(CREAM, 0.85); ring.set_border_width_all(2); ring.draw_center = false; ring.set_expand_margin_all(3); t.set_stylebox("focus", "Button", ring); t.set_stylebox("focus", "HSlider", ring)
	t.set_stylebox("slider", "HSlider", Look.flat(Color(CREAM, 0.28), 4, 0, 3)); for s in ["grabber_area", "grabber_area_highlight"]: t.set_stylebox(s, "HSlider", Look.flat(CHIP, 4, 0, 3))
	for s in ["grabber", "grabber_highlight", "grabber_disabled"]: t.set_icon(s, "HSlider", MenuParts.pic("knob.svg"))
	return t
