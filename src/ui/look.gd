class_name Look
## The interface is built from the shop's own fittings: grooved menu boards, steel trim, paper tickets, enamel.
## Yellow means "you can have this". Red means "this is holding you up". Nothing else gets those two colours.

const BOARD := Color("2b211a")
const BOARD_HI := Color("40322a")
const BOARD_LO := Color("1a130f")
const LINE := Color("54433a")
const TEXT := Color("f3f0e4")
const MUTE := Color("b9a898")
const CHIP := Color("ffc845")
const CHIP_LO := Color("c98d1c")
const VERM := Color("ef5a37")
const VERM_LO := Color("a83419")
const PAPER := Color("f6f4ec")
const PAPER_LO := Color("d9d8cc")
const INK := Color("1b2522")
const INK2 := Color("5b6862")
const STEEL := Color("bcc6c3")

static var display: Font = load("res://fonts/texgyrebonum-bold.otf")
static var display_it: Font = load("res://fonts/texgyrebonum-bolditalic.otf")
static var script_: Font = load("res://fonts/texgyrechorus-mediumitalic.otf")
static var bold: Font = _tabular("FiraSansCondensed-Bold")
static var semi: Font = _tabular("FiraSansCondensed-SemiBold")
static var medium: Font = _tabular("FiraSansCondensed-Medium")
static var text_f: Font = _tabular("FiraSans-Medium")
static var menu: Font = load("res://fonts/Baloo2-SemiBold.ttf")      # everything on the clipboard
static var menu_b: Font = load("res://fonts/Baloo2-Bold.ttf")
static var mono: Font = load("res://fonts/FiraMono-Medium.otf")
static var mono_b: Font = load("res://fonts/FiraMono-Bold.otf")
static var noise: Texture2D = load("res://shaders/noise.png")

static func _tabular(f: String) -> Font:   # equal-width figures, so running numbers don't wobble
	var v := FontVariation.new()
	v.base_font = load("res://fonts/%s.otf" % f)
	v.opentype_features = {TextServerManager.get_primary_interface().name_to_tag("tnum"): 1}
	return v

# ------------------------------------------------------------------ style boxes
static func flat(bg: Color, rad := 4, pad_x := 12, pad_y := 8) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.set_corner_radius_all(rad)
	s.content_margin_left = pad_x
	s.content_margin_right = pad_x
	s.content_margin_top = pad_y
	s.content_margin_bottom = pad_y
	s.anti_aliasing_size = 0.7
	return s
## A key with a visible thickness: the darker edge below is what gets pressed in.
static func key(bg: Color, low: Color, depth := 4, rad := 7, pad_x := 16, pad_y := 8) -> StyleBoxFlat:
	var s := flat(bg, rad, pad_x, pad_y)
	s.border_color = low
	s.border_width_bottom = depth
	s.content_margin_top = pad_y + 4 - depth
	s.content_margin_bottom = pad_y + depth
	s.expand_margin_top = depth - 4
	return s
static func shadow(s: StyleBoxFlat, size := 14, y := 6, a := 0.35) -> StyleBoxFlat:
	s.shadow_color = Color(0.02, 0.06, 0.05, a)
	s.shadow_size = size
	s.shadow_offset = Vector2(0, y)
	return s

# ------------------------------------------------------------------ text and boxes
static func label(t: String, size := 18, c := TEXT, f: Font = null) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_override("font", f if f else semi)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", c)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l
static func wrap(t: String, size := 16, c := TEXT, f: Font = null) -> Label:
	var l := label(t, size, c, f if f else text_f)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return l
static func outlined(l: Label, c := BOARD_LO, w := 8) -> Label:
	l.add_theme_color_override("font_outline_color", c)
	l.add_theme_constant_override("outline_size", w)
	return l
static var _pics := {}   # kept alive: textures used inside _draw() must outlive the call
static func _pic(path: String) -> Texture2D:
	if not _pics.has(path): _pics[path] = load(path)
	return _pics[path]
static func tex(id: String) -> Texture2D: return _pic("res://icons/%s.png" % id)
static func glyph(id: String) -> Texture2D: return _pic("res://ui/g_%s.svg" % id)
static func icon(id: String, size := 48) -> TextureRect: return picture(tex(id), size)
static func mark(id: String, size := 24, c := TEXT) -> TextureRect:
	var t := picture(glyph(id), size)
	t.modulate = c
	return t
static func picture(tx: Texture2D, size: int) -> TextureRect:
	var t := TextureRect.new()
	t.texture = tx
	t.custom_minimum_size = Vector2(size, size)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	t.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	return t
static func panel(s: StyleBox) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", s)
	return p
static func margin(l: int, t: int, r: int, b: int) -> MarginContainer:
	var m := MarginContainer.new()
	m.add_theme_constant_override("margin_left", l)
	m.add_theme_constant_override("margin_top", t)
	m.add_theme_constant_override("margin_right", r)
	m.add_theme_constant_override("margin_bottom", b)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return m
static func hbox(sep := 8) -> HBoxContainer:
	var b := HBoxContainer.new()
	b.add_theme_constant_override("separation", sep)
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return b
static func vbox(sep := 4) -> VBoxContainer:
	var b := VBoxContainer.new()
	b.add_theme_constant_override("separation", sep)
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return b
static func spacer() -> Control:
	var c := Control.new()
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c
static func rule(c := LINE, h := 1) -> ColorRect:
	var r := ColorRect.new()
	r.color = c
	r.custom_minimum_size = Vector2(0, h)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r
## Grooved board surface. `edge` is the steel trim per side (left, top, right, bottom).
static func board(edge := Vector4.ZERO, base := BOARD, groove := 1.0) -> ColorRect:
	var r := ColorRect.new()
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/board.gdshader")
	m.set_shader_parameter("noise_tex", noise)
	m.set_shader_parameter("base", base)
	m.set_shader_parameter("edge", edge)
	m.set_shader_parameter("groove", groove)
	r.material = m
	r.resized.connect(func(): m.set_shader_parameter("size", r.size))
	return r

# ------------------------------------------------------------------ buttons
enum { PRIMARY, DANGER, QUIET, QUIET_INK }
static func button(t: String, cb: Callable, kind := PRIMARY, size := 19) -> Button:
	var b := Button.new()
	b.text = t
	dress(b, kind, size)
	b.pressed.connect(func(): Sfx.play("click"); cb.call())
	return b
static func dress(b: Button, kind := PRIMARY, size := 19) -> void:
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_size_override("font_size", size)
	var fg := INK
	if kind == PRIMARY or kind == DANGER:
		var c := CHIP if kind == PRIMARY else VERM
		var lo := CHIP_LO if kind == PRIMARY else VERM_LO
		fg = INK if kind == PRIMARY else PAPER
		b.add_theme_font_override("font", display)
		b.add_theme_stylebox_override("normal", key(c, lo))
		b.add_theme_stylebox_override("hover", key(c.lightened(0.16), lo))
		b.add_theme_stylebox_override("pressed", key(c.darkened(0.06), lo, 1))
		b.add_theme_stylebox_override("disabled", key(Color(MUTE, 0.18), Color(0, 0, 0, 0.2), 4))
		b.add_theme_color_override("font_disabled_color", Color(MUTE, 0.75))
	else:
		fg = TEXT if kind == QUIET else INK
		b.add_theme_font_override("font", semi)
		for s in [["normal", 0.0], ["hover", 0.10], ["pressed", 0.18], ["disabled", 0.0]]:
			var f := flat(Color(fg, s[1]), 6, 14, 8)
			f.border_color = Color(fg, 0.34)
			f.set_border_width_all(1)
			b.add_theme_stylebox_override(s[0], f)
		b.add_theme_color_override("font_disabled_color", Color(fg, 0.4))
	for k in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_focus_color"]: b.add_theme_color_override(k, fg)
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
## Mutually exclusive choices in one track.
static func segments(opts: Array, cur: int, cb: Callable, size := 16) -> PanelContainer:
	var track := flat(Color(0, 0, 0, 0.28), 7, 3, 3)
	var p := panel(track)
	var h := hbox(2)
	p.add_child(h)
	var bs: Array[Button] = []
	var paint := func(i: int) -> void:
		for k in bs.size():
			var on := k == i
			for s in ["normal", "hover", "pressed"]: bs[k].add_theme_stylebox_override(s, flat(TEXT if on else Color(TEXT, 0.10 if s == "hover" else 0.0), 5, 12, 5))
			for s in ["font_color", "font_hover_color", "font_pressed_color"]: bs[k].add_theme_color_override(s, INK if on else TEXT)
	for i in opts.size():
		var b := Button.new()
		b.text = opts[i]
		dress(b, QUIET, size)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(func(): Sfx.play("click"); paint.call(i); cb.call(i))
		h.add_child(b)
		bs.append(b)
	paint.call(cur)
	return p

static func theme() -> Theme:
	var t := Theme.new()
	t.default_font = semi
	t.default_font_size = 17
	t.set_stylebox("panel", "TooltipPanel", shadow(flat(INK, 5, 12, 8), 8, 3))
	t.set_color("font_color", "TooltipLabel", PAPER)
	t.set_font("font", "TooltipLabel", text_f)
	t.set_font_size("font_size", "TooltipLabel", 15)
	for s in ["grabber", "grabber_highlight", "grabber_pressed"]:
		var g := flat(Color(MUTE, 0.45 if s == "grabber" else 0.8), 3, 3, 3)
		t.set_stylebox(s, "VScrollBar", g)
	t.set_stylebox("scroll", "VScrollBar", flat(Color(0, 0, 0, 0.22), 3, 3, 3))
	var sl := flat(Color(0, 0, 0, 0.35), 4, 0, 4)
	t.set_stylebox("slider", "HSlider", sl)
	for s in ["grabber_area", "grabber_area_highlight"]: t.set_stylebox(s, "HSlider", flat(CHIP, 4, 0, 4))
	var knob := GradientTexture2D.new()
	knob.width = 22
	knob.height = 22
	knob.fill = GradientTexture2D.FILL_RADIAL
	knob.fill_from = Vector2(0.5, 0.5)
	knob.fill_to = Vector2(1.0, 0.5)
	var g := Gradient.new()
	g.offsets = [0.0, 0.84, 0.95, 1.0]
	g.colors = [TEXT, TEXT, Color(TEXT, 0.0), Color(TEXT, 0.0)]
	knob.gradient = g
	for s in ["grabber", "grabber_highlight", "grabber_disabled"]: t.set_icon(s, "HSlider", knob)
	return t

# ------------------------------------------------------------------ drawing helpers
static func width(f: Font, s: String, size: int) -> float: return f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
## Baseline-positioned text; ax 0 = left, 0.5 = centre, 1 = right.
static func write(c: CanvasItem, f: Font, s: String, p: Vector2, size: int, col: Color, ax := 0.0, outline := 0, ocol := BOARD_LO) -> void:
	var q := p - Vector2(width(f, s, size) * ax, 0) if ax > 0.0 else p
	if outline > 0: c.draw_string_outline(f, q, s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, outline, ocol)
	c.draw_string(f, q, s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, col)
