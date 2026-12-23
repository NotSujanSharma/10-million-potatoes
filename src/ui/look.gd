class_name Look
## Visual language of the HUD: diner-menu paper, ketchup red, mustard, thick ink outlines.
const INK := Color("3b2314")
const PAPER := Color("fff4dc")
const PAPER2 := Color("f8e3b6")
const RED := Color("d7263d")
const DRED := Color("a01a2e")
const MUSTARD := Color("ffc02e")
const GREEN := Color("3f9a4b")
const FADED := Color("8c6b4f")
static var heavy: Font = load("res://fonts/FiraSansCondensed-Heavy.otf")
static var bold: Font = load("res://fonts/FiraSansCondensed-Bold.otf")
static var medium: Font = load("res://fonts/FiraSansCondensed-Medium.otf")

static func box(bg: Color, border := INK, bw := 3, rad := 12, pad := 10, drop := 4) -> StyleBoxFlat:
	var s := StyleBoxFlat.new(); s.bg_color = bg; s.border_color = border; s.set_border_width_all(bw); s.set_corner_radius_all(rad); s.set_content_margin_all(pad); s.anti_aliasing_size = 0.7
	if drop > 0: s.shadow_color = Color(0.16, 0.08, 0.04, 0.55); s.shadow_size = 1; s.shadow_offset = Vector2(0, drop)
	return s
static func label(t: String, size := 18, c := INK, f: Font = null) -> Label:
	var l := Label.new(); l.text = t; l.add_theme_font_override("font", f if f else bold); l.add_theme_font_size_override("font_size", size); l.add_theme_color_override("font_color", c); l.mouse_filter = Control.MOUSE_FILTER_IGNORE; return l
static func wrap(t: String, size := 16, c := INK, f: Font = null) -> Label:
	var l := label(t, size, c, f if f else medium); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.size_flags_horizontal = Control.SIZE_EXPAND_FILL; return l
static func outlined(l: Label, c := INK, w := 8) -> Label: l.add_theme_color_override("font_outline_color", c); l.add_theme_constant_override("outline_size", w); return l
static func icon(id: String, size := 48) -> TextureRect:
	var t := TextureRect.new(); t.texture = tex(id); t.custom_minimum_size = Vector2(size, size); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; t.mouse_filter = Control.MOUSE_FILTER_IGNORE; t.size_flags_vertical = Control.SIZE_SHRINK_CENTER; return t
static func tex(id: String) -> Texture2D: return load("res://icons/%s.png" % id)
static func panel(s: StyleBox) -> PanelContainer: var p := PanelContainer.new(); p.add_theme_stylebox_override("panel", s); return p
static func hbox(sep := 8) -> HBoxContainer: var b := HBoxContainer.new(); b.add_theme_constant_override("separation", sep); b.mouse_filter = Control.MOUSE_FILTER_IGNORE; return b
static func vbox(sep := 4) -> VBoxContainer: var b := VBoxContainer.new(); b.add_theme_constant_override("separation", sep); b.mouse_filter = Control.MOUSE_FILTER_IGNORE; return b
static func spacer() -> Control: var c := Control.new(); c.size_flags_horizontal = Control.SIZE_EXPAND_FILL; c.mouse_filter = Control.MOUSE_FILTER_IGNORE; return c
static func style_button(b: Button, bg := MUSTARD, fg := INK, size := 18, rad := 10, pad := 8) -> Button:
	b.add_theme_font_override("font", heavy); b.add_theme_font_size_override("font_size", size); b.focus_mode = Control.FOCUS_NONE; b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	for k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_focus_color"]: b.add_theme_color_override(k, fg)
	b.add_theme_color_override("font_disabled_color", Color(fg, 0.45))
	b.add_theme_stylebox_override("normal", box(bg, INK, 3, rad, pad, 3)); b.add_theme_stylebox_override("hover", box(bg.lightened(0.18), INK, 3, rad, pad, 3))
	var p := box(bg.darkened(0.12), INK, 3, rad, pad, 0); p.content_margin_top += 3; p.content_margin_bottom -= 3; b.add_theme_stylebox_override("pressed", p)
	b.add_theme_stylebox_override("disabled", box(bg.lerp(PAPER2, 0.7), Color(INK, 0.4), 3, rad, pad, 0)); b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	return b
static func button(t: String, cb: Callable, bg := MUSTARD, fg := INK, size := 18) -> Button:
	var b := Button.new(); b.text = t; style_button(b, bg, fg, size); b.pressed.connect(func(): Sfx.play("click"); cb.call()); return b
static func theme() -> Theme:
	var t := Theme.new(); t.default_font = bold; t.default_font_size = 17
	var tp := box(INK, MUSTARD, 2, 8, 10, 0); t.set_stylebox("panel", "TooltipPanel", tp); t.set_color("font_color", "TooltipLabel", PAPER); t.set_font("font", "TooltipLabel", medium); t.set_font_size("font_size", "TooltipLabel", 17)
	for k in ["VScrollBar", "HScrollBar"]:
		var g := StyleBoxFlat.new(); g.bg_color = FADED; g.set_corner_radius_all(5); g.set_content_margin_all(5); var tr := StyleBoxFlat.new(); tr.bg_color = Color(INK, 0.12); tr.set_corner_radius_all(5); tr.set_content_margin_all(5)
		for s in ["grabber", "grabber_highlight", "grabber_pressed"]: t.set_stylebox(s, k, g)
		t.set_stylebox("scroll", k, tr)
	var sl := StyleBoxFlat.new(); sl.bg_color = Color(INK, 0.25); sl.set_corner_radius_all(6); sl.content_margin_top = 6; sl.content_margin_bottom = 6; t.set_stylebox("slider", "HSlider", sl)
	var sa := sl.duplicate(); sa.bg_color = RED; t.set_stylebox("grabber_area", "HSlider", sa); t.set_stylebox("grabber_area_highlight", "HSlider", sa)
	return t

## A progress bar with an ink outline. value 0..1
class Bar extends Control:
	var value := 0.0:
		set(v):
			if absf(v - value) > 0.0005: value = v; queue_redraw()
	var fg := MUSTARD
	var bg := Color("6b4a30")
	var ticks: Array = []
	var text := "":
		set(v):
			if v != text: text = v; queue_redraw()
	func _init(h := 18.0) -> void: custom_minimum_size = Vector2(40, h); mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size); var rad := int(size.y / 2)
		draw_style_box(_s(INK, rad), r); draw_style_box(_s(bg, rad - 3), r.grow(-3))
		var w := (size.x - 6) * clampf(value, 0, 1)
		if w > 1.0: var q := Rect2(3, 3, maxf(w, size.y - 6), size.y - 6); draw_style_box(_s(fg, rad - 3), q); draw_style_box(_s(Color(1, 1, 1, 0.28), rad - 4), Rect2(q.position + Vector2(3, 1.5), Vector2(maxf(0, q.size.x - 6), q.size.y * 0.32)))
		for k in ticks: draw_line(Vector2(size.x * k, 3), Vector2(size.x * k, size.y - 3), Color(INK, 0.5), 2)
		if text != "":
			var fs := int(size.y * 0.72); var ts := Look.heavy.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs); var p := Vector2((size.x - ts.x) / 2, size.y / 2 + fs * 0.35)
			draw_string_outline(Look.heavy, p, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 6, INK); draw_string(Look.heavy, p, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, PAPER)
	func _s(c: Color, rad: int) -> StyleBoxFlat: var s := StyleBoxFlat.new(); s.bg_color = c; s.set_corner_radius_all(maxi(rad, 0)); return s

## Red and white fry-carton stripes with a scalloped lower edge.
class Stripes extends Control:
	var n := 14
	func _init(h := 26.0) -> void: custom_minimum_size = Vector2(0, h); mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _draw() -> void:
		var w := size.x / n
		for i in n:
			var c := RED if i % 2 == 0 else PAPER; draw_rect(Rect2(i * w, 0, w + 0.5, size.y - w * 0.4), c); draw_circle(Vector2((i + 0.5) * w, size.y - w * 0.42), w * 0.5, c)
