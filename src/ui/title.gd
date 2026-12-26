class_name Title extends Control
## Before opening time: the shop's shutter, painted with its sign. Opening it starts the game.
var hud: Hud
var _shutter: Parts.Shutter
var _ui: Control
var _sign: HangingSign
var _going := false

## The board on the shutter's handle. Flips from CLOSED to OPEN when pressed.
class HangingSign extends Button:
	var flip := 0.0
	var _t := 0.0
	func _init() -> void:
		set_meta("say", "Open the shop")
		custom_minimum_size = Vector2(330, 150)
		size = custom_minimum_size
		focus_mode = Control.FOCUS_NONE
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		for s in ["normal", "hover", "pressed", "disabled", "focus"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
	func _process(dt: float) -> void:
		_t += dt
		queue_redraw()
	func _draw() -> void:
		var sw := sin(_t * 1.1) * 0.012 + (0.02 * sin(_t * 9.0) if is_hovered() and flip == 0.0 else 0.0)
		draw_set_transform(Vector2(size.x / 2, 0), sw, Vector2(1, 1))
		draw_line(Vector2(0, -6), Vector2(-96, 40), Color("c9b48a"), 3.0, true)
		draw_line(Vector2(0, -6), Vector2(96, 40), Color("c9b48a"), 3.0, true)
		draw_circle(Vector2(0, -6), 7, Look.STEEL, true, -1.0, true)
		var k := cos(flip * PI)
		draw_set_transform(Vector2(size.x / 2, 0) + Vector2(0, 88).rotated(sw), sw, Vector2(maxf(0.02, absf(k)), 1))
		var opened := k < 0.0
		draw_style_box(Look.shadow(Look.flat(Color("0a1b17"), 12), 16, 10, 0.5), Rect2(-160, -50, 320, 100))
		draw_style_box(Look.flat(Look.PAPER, 12), Rect2(-160, -50, 320, 100))
		draw_style_box(Look.flat(Look.VERM if not opened else Color("2c8a68"), 8), Rect2(-153, -43, 306, 86))
		if is_hovered() and flip == 0.0: draw_style_box(Look.flat(Color(1, 1, 1, 0.10), 8), Rect2(-153, -43, 306, 86))
		Look.write(self, Look.display, "Open" if opened else "Open the shop", Vector2(0, 13), 52 if opened else 36, Look.PAPER, 0.5)
		for s in [-1, 1]: draw_circle(Vector2(96 * s, -46), 5, Color("3a4643"), true, -1.0, true)
		draw_set_transform(Vector2.ZERO)

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	_shutter = Parts.Shutter.new()
	add_child(_shutter)
	_shutter.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var logo := TextureRect.new()
	logo.texture = load("res://ui/logo.png")
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shutter.add_paint(logo)
	logo.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	logo.offset_left = 180
	logo.offset_right = -180
	logo.anchor_top = 0.08
	logo.anchor_bottom = 0.60
	_ui = Control.new()
	_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_ui)
	_ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_sign = HangingSign.new()
	_ui.add_child(_sign)
	_sign.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_sign.anchor_top = 0.66
	_sign.anchor_bottom = 0.66
	_sign.offset_left = -165
	_sign.offset_top = 0
	_sign.pressed.connect(open)
	var v := Look.vbox(12)
	_ui.add_child(v)
	v.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	v.grow_horizontal = Control.GROW_DIRECTION_BOTH
	v.grow_vertical = Control.GROW_DIRECTION_BEGIN
	v.offset_bottom = -34
	if Game.total() >= 1.0:
		var l := Look.label("%s potatoes peeled so far. Current address: %s." % [Game.commas(Game.total()), Data.PLACES[Game.place()].name], 18, Look.TEXT, Look.text_f)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(Look.outlined(l, Look.BOARD_LO, 6))
	var h := Look.hbox(10)
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_child(h)
	for b in [["Settings", func(): hud.modals.settings()], ["Quit", func(): Game.save_game(); get_tree().quit()]]:
		var x := Look.button(b[0], b[1], Look.QUIET, 17)
		for s in [["normal", 0.55], ["hover", 0.8], ["pressed", 0.9]]:
			var f := Look.flat(Color(Look.BOARD_LO, s[1]), 6, 20, 8)
			x.add_theme_stylebox_override(s[0], f)
		h.add_child(x)
	_ui.modulate.a = 0.0
	create_tween().tween_property(_ui, "modulate:a", 1.0, 0.5).set_delay(0.25)

func open() -> void:
	if _going: return
	_going = true
	Sfx.play("coin", 0.9)
	var tw := create_tween()
	tw.tween_property(_sign, "flip", 1.0, 0.38).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	tw.tween_interval(0.22)
	tw.tween_property(_ui, "modulate:a", 0.0, 0.18)
	tw.tween_callback(func(): Sfx.play("shutter"))
	tw.tween_method(_shutter.set_shut, 1.0, 0.0, 0.95).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	tw.tween_callback(func(): hud.title = null; hud.opened(); queue_free())
