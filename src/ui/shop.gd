class_name Shop extends Paper
## The clipboard picked up: almost the whole screen, with everything on it. The small one (src/world/clipboard.gd) has only what one buys all the time.
## It is a photograph of the same clipboard (tools/clipboard.py), and what stands on it is printed on that paper (shaders/ink.gdshader).
## Names stand here in full and speeds exactly; whatever the pointer is on explains itself on a slip of paper.

signal ask_prestige
signal ask_close
signal down               # it is back where it was

const S := Vector2(1420, 836)
const SHEET := Rect2(26, 40, 1368, 774)             # the page, and the photograph with its air; as in tools/clipboard.py
const PHOTO := Rect2(-70, -60, 1560, 956)
const TABS := [["shop", "Shop"], ["franchise", "Franchise"], ["dex", "Spud-dex"], ["awards", "Awards"]]
const KINDS := ["Peeling", "Frying", "Selling"]
const PERK_ICON := {"fund": "cash", "genes": "peeler", "crew": "timmy", "starter": "grandma", "muscle": "spud", "loyal": "tray", "night": "clock", "bulk": "contract", "nose": "golden_spud", "keep": "ketchup", "flat": "coffee", "manager": "whistle", "fever": "dragon", "starch": "star"}

var tab := "shop"
var buy_n := 1             # 0 buys as many as you can afford
var k := 0.0               # how far it is up, 0..1
var _from := Vector2(1040, 800)
var _tw: Tween
var _photo: Texture2D = load("res://ui/clipboard.webp")
var _back := Control.new()  # the photograph, behind the print
var _slip := Control.new()  # and the slip of paper on top of it
var _pins: Array = []
var _tell: Array = []      # what the pointer is on: headline, text, last line

func _init() -> void:
	super(); visible = false; mouse_filter = Control.MOUSE_FILTER_STOP
	var ink := ShaderMaterial.new(); ink.shader = load("res://shaders/ink.gdshader"); ink.set_shader_parameter("photo", _photo); ink.set_shader_parameter("noise_tex", load("res://shaders/noise.png")); material = ink
	var v := func(q: Rect2) -> Vector4: return Vector4(q.position.x, q.position.y, q.size.x, q.size.y)
	ink.set_shader_parameter("frame", v.call(PHOTO)); ink.set_shader_parameter("sheet", v.call(SHEET)); _back.show_behind_parent = true; _back.draw.connect(_draw_photo); _slip.draw.connect(_note)
	for c: Control in [_back, _slip]: c.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS; add_child(c)
	for i in Data.ACHIEVEMENTS.size(): _pins.append(Parts.Pin.new(i))
func _exit_tree() -> void: for p in _pins: p.free()

func show_tab(t: String) -> void: tab = t; release()
## Up from where the small one is, or back there.
func lift(on: bool, from: Vector2) -> void:
	if _tw: _tw.kill()
	_from = from; release(); mouse = Vector2(-999, -999); if on: visible = true
	Sfx.play("drawer", 1.0 if on else 0.9, -5); _tw = create_tween(); _tw.tween_property(self, "k", 1.0 if on else 0.0, 0.32 if on else 0.20).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	if not on: _tw.tween_callback(func(): visible = false; down.emit())
func _xf() -> Transform2D: var z := lerpf(0.30, 1.0, k); return Transform2D(0.0, Vector2(z, z), 0.0, _from.lerp(size / 2.0 + Vector2(0, 8), k) - S * z / 2.0)
## Where on the screen something is that has a name.
func seen(name_: String) -> Vector2: return get_global_transform() * (_xf() * place(name_))

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouse: mouse = _xf().affine_inverse() * e.position
	if e is InputEventMouseMotion: mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if under(mouse) >= 0 else Control.CURSOR_ARROW
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if not e.pressed: release()
		elif not press(mouse) and not Rect2(Vector2.ZERO, S).has_point(mouse): ask_close.emit()
func _process(dt: float) -> void:
	if visible: _hold(dt); queue_redraw(); _back.queue_redraw(); _slip.queue_redraw()

static func _divider(i: int) -> Rect2: return Rect2(S.x - 26, 120 + i * 128, 58, 118)
func _draw_photo() -> void:
	_back.draw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.015, 0.01, 0.58 * k)); _back.draw_set_transform_matrix(_xf())
	var b := StyleBoxFlat.new(); b.bg_color = Color("3a2518"); b.set_corner_radius_all(22); b.shadow_color = Color(0, 0, 0, 0.55); b.shadow_size = 30; b.shadow_offset = Vector2(5, 14); _back.draw_style_box(b, Rect2(4, 4, S.x - 8, S.y - 8)); _back.draw_texture_rect(_photo, PHOTO, false)
	for i in 4: if TABS[i][0] != tab: var q := _divider(i); _back.draw_texture_rect_region(_photo, q, _of_photo(q), Color(0.90, 0.89, 0.87) if q.has_point(mouse) else Color(0.80, 0.78, 0.75))      # the others lie further back
func _of_photo(q: Rect2) -> Rect2: var z := _photo.get_size() / PHOTO.size; return Rect2((q.position - PHOTO.position) * z, q.size * z)

func _draw() -> void:
	var where := get_global_transform() * _xf(); (material as ShaderMaterial).set_shader_parameter("at", Vector4(where.origin.x, where.origin.y, where.x.x, where.y.y)); draw_set_transform_matrix(_xf()); spots = []; _tell = []
	var gain := Game.prestige_gain()
	for i in 4:      # dividers that stick out on the right
		var q := _divider(i); var on: bool = TABS[i][0] == tab; spot(q, func(): Sfx.play("click"); show_tab(TABS[i][0]), "tab:" + TABS[i][0])
		draw_set_transform_matrix(_xf() * Transform2D(PI / 2.0, q.position + Vector2(q.size.x / 2.0, q.size.y / 2.0))); mid(Look.menu_b, TABS[i][1], 0, 1, 21, RED if on else INK, 0.5); draw_set_transform_matrix(_xf())
		if i == 1 and gain > 0: sheet(Rect2(q.end.x - 22, q.position.y - 14, 34, 24), RED, 12); mid(Look.menu_b, "+" + Game.num(gain), q.end.x - 5, q.position.y - 1, 15, PAPER, 0.5)
	call("_" + tab)
	var x := Rect2(S.x - 76, 50, 42, 42); var hot := spot(x, func(): ask_close.emit(), "close"); for s: float in [-1.0, 1.0]: draw_line(x.get_center() + Vector2(-9, -9 * s), x.get_center() + Vector2(9, 9 * s), RED if hot else INK, 3.5, true)
	draw_set_transform_matrix(Transform2D())

func _glow(q: Rect2) -> void: sheet(q, Color(SHADE, 0.12), 9)
## A key on the sheet; `on` marks the chosen one of several.
func _key(q: Rect2, t: String, what: Callable, name_: String, on := false, can := true) -> void:
	var hot := spot(q, what if can else func(): Sfx.play("deny", 1.0, -6), name_); sheet(q, RED if on else Color(SHADE, 0.24 if hot and can else 0.13), 8); mid(Look.menu_b, t, q.get_center().x, q.get_center().y + 1, 17, PAPER if on else INK if can else FADED, 0.5)
## The slip beside the pointer.
func _note() -> void:
	if _tell.is_empty(): return
	_slip.draw_set_transform_matrix(_xf()); var w := 330.0; var rows := []; var h := 20.0
	for l in [[Look.menu_b, 20, INK, _tell[0]], [Look.menu, 17, INK, _tell[1]], [Look.menu_b, 17, RED, _tell[2]]]:
		if l[3] != "": for t in lines(l[0], l[3], l[1], w - 32): rows.append([l[0], l[1], l[2], t]); h += l[1] * 1.32
	var at := mouse + Vector2(22, 20); if at.x + w > S.x + 60: at.x = mouse.x - w - 16
	if at.y + h > S.y: at.y = mouse.y - h - 14
	var q := Rect2(at, Vector2(w, h)); var b := StyleBoxFlat.new(); b.bg_color = PAPER; b.shadow_color = Color(0, 0, 0, 0.42); b.shadow_size = 13; b.shadow_offset = Vector2(3, 6); _slip.draw_style_box(b, q); var y := at.y + 10.0
	_slip.draw_texture_rect_region(_photo, q, _of_photo(Rect2(Vector2(180, 470), q.size)), Color(1.08, 1.07, 1.05)); _slip.draw_line(q.position, q.position + Vector2(w, 0), Color(1, 1, 1, 0.35), 1.0)
	for l in rows: Look.write(_slip, l[0], l[3], Vector2(at.x + 16, y + l[1] * 0.66 + (l[0].get_ascent(l[1]) - l[0].get_descent(l[1])) / 2.0), l[1], l[2]); y += l[1] * 1.32

# ------------------------------------------------------------------ machines and upgrades
func _amount(id: String) -> int: return maxi(1, Game.max_afford(id)) if buy_n == 0 else buy_n
func _more(first: bool, id: String) -> void: buy(first, id, _amount(id))
func _buy_all() -> void:
	var n := 0; for i in upgrades(): n += int(Game.buy_upgrade(i))
	Sfx.play("buy" if n else "deny")
func _shop() -> void:
	mid(Look.menu, "Buy", 50, 76, 18, QUIET); for i in 3: _key(Rect2(90 + i * 62, 60, 56, 32), ["×1", "×10", "Max"][i], func(): Sfx.play("click"); buy_n = [1, 10, 0][i], "n%d" % i, buy_n == [1, 10, 0][i])
	if Game.perk("manager") > 0: _key(Rect2(296, 60, 128, 32), "Auto-buy: " + ("on" if Game.autobuy else "off"), func(): Sfx.play("click"); Game.autobuy = not Game.autobuy, "auto", Game.autobuy)
	for g in 3:
		var kind: String = Data.KINDS[g]; var x := 50.0 + g * 232.0; mid(Look.menu_b, KINDS[g], x, 116, 25, INK); mid(Look.menu, "by hand for now" if Game.hands[kind] else speed(Game.eff(kind)) + "/s", x + 212, 117, 17, QUIET, 1.0); draw_line(Vector2(x, 133), Vector2(x + 214, 133), Color(INK, 0.35), 1.5); var l := machines(kind)
		for i in l.size():
			var id: String = l[i]; var y := 137.0 + i * 83.0; var n := _amount(id); var cost := Game.cost(id, n); var ok: bool = Game.cash >= cost; var o: int = Game.owned[id]; var u := Game.unit_rate(id); var q := Rect2(x - 6, y + 1, 226, 80)
			if spot(q, _more.bind(id), id, true): _glow(q); _tell = [Data.BUILDINGS[id][1], Data.BUILDINGS[id][4], _next(id)]
			pic(Look.tex(id), Vector2(x + 28, y + 40), 62, 1.0 if ok or o > 0 else 0.6); var nm: String = Data.BUILDINGS[id][1]; mid(Look.menu_b, nm, x + 66, y + 17, fit(Look.menu_b, nm, 18, 148), INK)
			mid(Look.menu, speed(u) + " each", x + 66, y + 39, 16, QUIET); if o: mid(Look.menu_b, speed(u * o) + "/s", x + 214, y + 39, 16, INK, 1.0); mid(Look.menu, "×%d" % o, x + 214, y + 62, 16, QUIET, 1.0)
			mid(Look.menu_b, "$" + Game.num(cost) + (" for %d" % n if n > 1 else ""), x + 66, y + 62, 20 if n == 1 else 17, RED if ok else FADED)
	draw_line(Vector2(752, 70), Vector2(752, S.y - 40), Color(INK, 0.14), 1.5); var all := upgrades(); mid(Look.menu_b, "Upgrades", 776, 116, 25, INK); draw_line(Vector2(776, 133), Vector2(1370, 133), Color(INK, 0.35), 1.5)
	_key(Rect2(1168, 98, 202, 30), "Buy everything", _buy_all, "all", false, all.any(func(i): return Game.cash >= price(i))); if all.size() > 16: mid(Look.menu, "and %d more" % (all.size() - 16), 912, 117, 17, QUIET)
	for i in mini(all.size(), 16):
		var id: String = all[i]; var d: Dictionary = Data.upgrades()[id]; var at := Vector2(776.0 + (i % 2) * 302.0, 137.0 + (i >> 1) * 83.0); var ok := Game.cash >= price(id); var q := Rect2(at + Vector2(-6, 1), Vector2(298, 80)); if spot(q, func(): buy(true, id), id): _glow(q)
		pic(Look.tex(d.icon), at + Vector2(28, 40), 58, 1.0 if ok else 0.6); var pay := "$" + Game.num(price(id)); mid(Look.menu_b, d.name, at.x + 66, at.y + 17, fit(Look.menu_b, d.name, 18, 214 - Look.width(Look.menu_b, pay, 20)), INK); mid(Look.menu_b, pay, at.x + 288, at.y + 17, 20, RED if ok else FADED, 1.0)
		var n := 0; for t in lines(Look.menu, d.desc, 16, 222): mid(Look.menu, t, at.x + 66, at.y + 39 + n * 20, 16, QUIET); n += 1
	if all.is_empty(): mid(Look.menu, "Nothing new just now. Earn more, or own 10, 25, 50 or 100", 776, 160, 18, QUIET); mid(Look.menu, "of a machine to unlock its next upgrade.", 776, 184, 18, QUIET)
	var y := 137.0 + ceilf(minf(all.size(), 16) / 2.0) * 83.0 + (70.0 if all.is_empty() else 22.0); var room := int((S.y - 40.0 - y - 26.0) / 42.0); if Game.ups.is_empty() or room < 1: return
	mid(Look.menu_b, "Already yours", 776, y, 18, QUIET); var mine := Game.ups.keys(); mine.reverse()      # the latest first
	for i in mini(mine.size(), room * 14):
		var d: Dictionary = Data.upgrades()[mine[i]]; var c := Vector2(796 + (i % 14) * 42.6, y + 38 + (i / 14) * 42.0); pic(Look.tex(d.icon), c, 36); if Rect2(c - Vector2(21, 21), Vector2(42, 42)).has_point(mouse): _tell = [d.name, d.desc, ""]
func _next(id: String) -> String:
	for t in 4: if not Game.has("%s_%d" % [id, t]): return "Own %d to unlock %s: twice as fast." % [Data.TIER_REQ[t], Data.upgrades()["%s_%d" % [id, t]].name]
	return ""

# ------------------------------------------------------------------ franchise
func _franchise() -> void:
	var g := Game.prestige_gain(); pic(Look.tex("star"), Vector2(108, 142), 104); mid(Look.menu_b, _spuds(Game.spud_points), 176, 124, 36, INK); mid(Look.menu, "%d earned so far: all runs %d%% better" % [Game.spud_total, roundi((Game.spud_bonus() - 1.0) * 100)] if Game.spud_total > 0 else "They buy perks that last forever", 177, 158, 19, QUIET)
	var row := 0; for t in lines(Look.menu, "Sell this business and start a bigger one. Cash, machines and upgrades go. Your potato count, location, Spud-dex, awards and perks stay.", 20, 390): mid(Look.menu, t, 58, 232 + row * 27, 20, INK); row += 1
	var q := Rect2(58, 372, 390, 60); var hot := spot(q, func(): ask_prestige.emit() if g > 0 else Sfx.play("deny", 1.0, -6), "go"); sheet(q, (RED.lightened(0.08) if hot else RED) if g > 0 else Color("cdbb97"), 8); mid(Look.menu_b, "New franchise: +" + _spuds(g) if g > 0 else "Not ready to franchise yet", q.get_center().x, q.get_center().y + 1, 21, PAPER if g > 0 else QUIET, 0.5)
	var a := Game.PRESTIGE_BASE * pow(g, 1.0 / 0.33) if g > 0 else 0.0; var b := Game.prestige_next(); sheet(Rect2(58, 452, 390, 10), Color(SHADE, 0.18), 5); var f := clampf((Game.run_earned - a) / (b - a), 0.0, 1.0); if f > 0.02: sheet(Rect2(58, 452, 390 * f, 10), Color("c98d1c"), 5)
	mid(Look.menu, "%s at $%s earned." % ["Next Golden Spud" if g > 0 else "First Golden Spud", Game.num(b)], 58, 484, 18, QUIET); mid(Look.menu, "You are at $%s." % Game.num(Game.run_earned), 58, 508, 18, QUIET)
	mid(Look.menu_b, "Perks", 500, 92, 28, INK); var at := func(d: Array) -> Vector2: return Vector2(608 + d[3] * 212, 186 + d[4] * 160)
	for id in Data.PERKS:      # each is a stop, and its line lights up once the stop before is yours
		var d: Array = Data.PERKS[id]; if d[5] == "": continue
		var p: Vector2 = at.call(Data.PERKS[d[5]]); var r: Vector2 = at.call(d); draw_polyline(PackedVector2Array([p, r]) if absf(p.x - r.x) < 1.0 else PackedVector2Array([p, Vector2(r.x - 40, p.y), Vector2(r.x, p.y + 40), r]), RED if Game.perk(d[5]) > 0 else Color(INK, 0.25), 5.0, true)
	for id in Data.PERKS:
		var d: Array = Data.PERKS[id]; var c: Vector2 = at.call(d); var cost := Game.perk_cost(id); var open := Game.perk_open(id); var ok: bool = open and cost >= 0 and Game.spud_points >= cost; var lv := Game.perk(id); var n: int = d[2].size()
		if spot(Rect2(c.x - 90, c.y - 44, 180, 134), func(): Sfx.play("achieve" if Game.buy_perk(id) else "deny"), "perk:" + id): _tell = [d[0], d[1], "Get %s first" % Data.PERKS[d[5]][0] if not open else "Yours" if cost < 0 else ("Level %d of %d, next for " % [lv, n] if n > 1 else "") + _spuds(cost)]
		draw_circle(c, 40, PAPER, true, -1.0, true); draw_circle(c, 37, Color("f6ecd2") if open else Color("d9c9a3"), true, -1.0, true); var gap := 0.10 if n > 1 else 0.0
		for i in n: draw_arc(c, 39, -PI / 2 + TAU * i / n + gap, -PI / 2 + TAU * (i + 1) / n - gap, 24, RED if i < lv else INK if open else Color("b9a684"), 6.0 if i < lv else 3.5, true)
		pic(Look.tex(PERK_ICON[id]), c, 50, 1.0 if open else 0.45); sheet(Rect2(c.x - 86, c.y + 44, 172, 44), PAPER, 4); mid(Look.menu_b, d[0], c.x, c.y + 56, 16, INK if open else FADED, 0.5); mid(Look.menu, "Yours" if cost < 0 else _spuds(cost), c.x, c.y + 77, 15, RED if ok else FADED, 0.5)
static func _spuds(n: int) -> String: return "%d Golden Spud%s" % [n, "" if n == 1 else "s"]

# ------------------------------------------------------------------ spud-dex and awards
func _dex() -> void:
	mid(Look.menu_b, "Spud-dex", 58, 90, 30, INK); mid(Look.menu, "%d of %d varieties found. Each star raises fry prices by 2%%, now +%d%%." % [Game.spuds.size(), Data.SPUDS.size(), Game.star_count() * 2], 58, 124, 19, QUIET); var i := 0
	for id in Data.SPUDS:
		var d: Array = Data.SPUDS[id]; var c := Vector2(165 + (i % 6) * 214, 232 + int(i / 6.0) * 214); var n: int = Game.spuds.get(id, 0); var st := Game.stars(id); i += 1; draw_circle(c, 70, Color("f6ecd2") if n else Color("d9c9a3"), true, -1.0, true)
		if n: pic(Look.tex("spud_" + id), c, 112)
		else: draw_texture_rect(Look.tex("spud_" + id), Rect2(c - Vector2(56, 56), Vector2(112, 112)), false, Color(0.30, 0.20, 0.12, 0.35))
		mid(Look.menu_b, d[0] if n else "Not found yet", c.x, c.y + 87, 18, INK if n else FADED, 0.5); if n: for s in 4: draw_texture_rect(Look.glyph("star" if s < st else "star_o"), Rect2(c.x - 34 + s * 17, c.y + 100, 15, 15), false, RED if s < st else QUIET)
		if Rect2(c - Vector2(90, 75), Vector2(180, 195)).has_point(mouse): _tell = [d[0], d[7], "Worth ×%s. Peeled %d%s" % [Game.mult(d[3]), n, "." if st >= 4 else ", next star at %d." % Data.STAR_REQ[st]]] if n else ["Not found yet", "Turns up after %s potatoes." % Game.commas(Data.ERAS[d[1]].at) if d[1] > Game.era else "Out there somewhere. Keep peeling by hand.", ""]
func _awards() -> void:
	mid(Look.menu_b, "Awards", 58, 90, 30, INK); mid(Look.menu, "%d of %d earned. Each one raises fry prices by 1%%." % [Game.ach.size(), Data.ACHIEVEMENTS.size()], 58, 124, 19, QUIET)
	for i in Data.ACHIEVEMENTS.size():
		var a: Array = Data.ACHIEVEMENTS[i]; var c := Vector2(122 + (i % 10) * 130, 190 + int(i / 10.0) * 128); var on := Game.ach_has(i); var p: Parts.Pin = _pins[i]; draw_circle(c, 36, Parts.Pin.RIM[p.tier] if on else Color("c4b189"), true, -1.0, true); draw_circle(c, 32, p.face if on else Color("d9c9a3"), true, -1.0, true)
		draw_texture_rect(p.pic, Rect2(c - Vector2(18, 18), Vector2(36, 36)), false, PAPER if on else Color(INK, 0.35)); var n := 0
		for t in lines(Look.menu, a[2], 15, 126): mid(Look.menu, t, c.x, c.y + 51 + n * 18, 15, INK if on else FADED, 0.5); n += 1
		if Rect2(c - Vector2(62, 40), Vector2(124, 104)).has_point(mouse): _tell = [a[2], a[3], "Earned: fry prices +1%" if on else "Not earned yet"]
