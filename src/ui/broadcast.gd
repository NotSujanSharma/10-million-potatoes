class_name Broadcast extends Control
## Spud News: what the television at the back shows (src/world/tv.gd). A newsreader, a picture and one headline at a time. Nothing
## runs or flashes, because it plays behind somebody who is peeling. What you do becomes breaking news.

const SIZE := Vector2(512, 288)
const HOLD := 15.0           # seconds for a headline
const LEAST := 5.0           # and that long at least before breaking news cuts in
const TEXT := Rect2(20, 131, 474, 148)
const READER := ["russet", "fingerling", "red", "blue", "purple", "cosmic", "gold"]      # every location has its own
const WALL := ["6d8f86", "6fa7c4", "d98a5f", "5f7d86", "4b3f86", "2f3f6d", "c98a2c"]
const FACE := Transform2D(0.0, Vector2(0.52, 0.52), 0.0, Vector2(74, 66))      # where the newsreader sits
const MARKS := [100, 1000, 10000, 100000, 1000000, 2500000, 5000000, 9000000]

var _now := {"icon": "carton", "text": "", "hot": false}
var _t := 0.0
var _clock := 0.0
var _n := 0
var _bag := []
var _bag_era := -1
var _hot := []               # breaking news that waits its turn
var _told := {}              # when a kind of news may come again
var _mark := -1

func _init() -> void:
	size = SIZE; mouse_filter = Control.MOUSE_FILTER_IGNORE; texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

func _ready() -> void:
	Game.era_changed.connect(func(e): _hot.clear(); breaking("move", "Local fry business has a new address: %s." % Data.ERAS[e].name, "franchise", 0.0))
	Game.bought.connect(func(kind, id): if kind == "building" and Game.owned[id] == 1: breaking(id, "New in the fry business: %s." % Data.BUILDINGS[id][1], id, 600.0))
	Game.order_done.connect(func(ok, _r): if ok: breaking("order", "Big order served on time. Customer speechless, mouth full.", "bell", 240.0))
	Game.frenzy_started.connect(func(): breaking("frenzy", "Witnesses report peeling at illegal speeds.", "peeler", 420.0))
	Game.prestiged.connect(func(_g): breaking("franchise", "New franchise opens. Ribbon was peeled, not cut.", "franchise", 0.0))
	Game.final_ready.connect(func(): _hot.clear(); breaking("last", "One potato left. The whole world is watching.", "golden_spud", 0.0))
	Game.reset_done.connect(func(): _hot.clear(); _told.clear(); _mark = -1; _bag_era = -1; next())
	next()

## `again`: seconds before news of this kind is news again.
func breaking(kind: String, text: String, icon: String, again: float) -> void:
	if _clock < _told.get(kind, -1.0): return
	_told[kind] = _clock + again
	_hot.append({"icon": icon, "text": text, "hot": true})
	if _hot.size() > 2: _hot.pop_front()

func next() -> void:
	_t = 0.0; _n += 1
	if not _hot.is_empty(): _now = _hot.pop_front(); return
	var e: int = Game.era
	if _n % 6 == 0 and Game.stats.hand > 5:
		_now = {"icon": "peeler", "text": "Local peeler has now peeled %s potatoes by hand. Experts: \"Why?\"" % Game.commas(Game.stats.hand), "hot": false}; return
	if _bag.is_empty() or _bag_era != e:
		_bag = Data.NEWS[e].duplicate(); _bag.shuffle(); _bag_era = e
		if _bag.size() > 1 and _bag[-1].ends_with(_now.text): _bag.push_front(_bag.pop_back())      # not the same one twice in a row
	var a: PackedStringArray = _bag.pop_back().split("|")
	_now = {"icon": a[0], "text": a[1], "hot": false}

func _process(dt: float) -> void:
	_t += dt; _clock += dt
	var passed := 0
	for m in MARKS: if Game.total() >= m: passed = m
	if _mark >= 0 and passed > _mark: breaking("mark", "Potato number %s peeled. Only %s to go." % [Game.commas(passed), Game.commas(Data.GOAL - passed)], "spud", 0.0)
	_mark = passed
	if _t > HOLD or _t > LEAST and not _hot.is_empty() and not _now.hot: next()

## The largest size that fits: [size, lines]
static func fit(text: String) -> Array:
	var lines := PackedStringArray()
	for s in [52, 47, 43, 39, 35]:
		lines = PackedStringArray([""])
		for w in text.split(" "):
			var l := lines[-1] + (" " if lines[-1] != "" else "") + w
			if Look.width(Look.semi, l, s) <= TEXT.size.x: lines[-1] = l
			else: lines.append(w)
		if lines.size() * s * 1.02 <= TEXT.size.y: return [s, lines]
	return [35, lines]

func _draw() -> void:
	var e: int = clampi(Game.era, 0, WALL.size() - 1); var k := smoothstep(0.0, 0.7, _t)
	draw_rect(Rect2(Vector2.ZERO, SIZE), Color("101c22")); draw_rect(Rect2(0, 0, SIZE.x, 118), Color(WALL[e]).darkened(0.25))
	_reader(e)
	Look.write(self, Look.display, "Breaking news" if _now.hot else "Spud News", Vector2(140, 58), 32, Look.PAPER)
	Look.write(self, Look.medium, Data.ERAS[e].name.get_slice(",", 0), Vector2(141, 88), 23, Color(Look.PAPER, 0.75))
	draw_texture_rect(Look.tex(_now.icon), Rect2(400, 10, 98, 98), false, Color(1, 1, 1, k))
	var f := fit(_now.text); var s: int = f[0]; var y: float = TEXT.position.y + (TEXT.size.y - f[1].size() * s * 1.02) / 2.0 + s * 0.80
	for l: String in f[1]: Look.write(self, Look.semi, l, Vector2(TEXT.position.x, y), s, Color(Look.PAPER, k)); y += s * 1.02

func _talking() -> bool: return _t < 1.2 + _now.text.length() * 0.055
func _pic(t: Texture2D, c: Vector2, s: float) -> void: draw_texture_rect(t, Rect2(c - Vector2(s, s) / 2.0, Vector2(s, s)), false)
func _oval(c: Vector2, r: Vector2, col: Color) -> void: draw_set_transform_matrix(FACE * Transform2D(0.0, r / 10.0, 0.0, c)); draw_circle(Vector2.ZERO, 10.0, col, true, -1.0, true); draw_set_transform_matrix(FACE)

func _reader(e: int) -> void:
	var c := Vector2(0, sin(_t * 9.0) * 1.5 if _talking() else 0.0)
	draw_set_transform_matrix(FACE)
	# jacket, shirt, tie
	var coat: Color = [Color("2c3a52"), Color("8a4b2e"), Color("b23a3f"), Color("e08a2c"), Color("23243c"), Color("e6e8ec"), Color("7a2f4a")][e]
	_oval(Vector2(0, 124), Vector2(100, 62), coat); draw_colored_polygon(PackedVector2Array([Vector2(-30, 58), Vector2(30, 58), Vector2(0, 100)]), Look.PAPER)
	draw_colored_polygon(PackedVector2Array([Vector2(-9, 66), Vector2(9, 66), Vector2(13, 98), Vector2(-13, 98)]), Look.VERM)
	_pic(Look.tex("spud_" + READER[e]), c, 178.0)
	# the peeled side is the face
	var f := c + Vector2(4, -8); var shut := fmod(_clock, 4.3) < 0.13; var look := Vector2(4.0 if _t > 0.5 and _t < 1.6 else 0.0, 1.0)      # a glance at the picture
	for x in [-23, 23]:
		if shut: draw_line(f + Vector2(x - 13, 0), f + Vector2(x + 13, 0), Look.INK, 5.0, true)
		else: _oval(f + Vector2(x, 0), Vector2(16, 18), Color.WHITE); _oval(f + Vector2(x, 0) + look, Vector2(8, 9), Look.INK); _oval(f + Vector2(x + 3, -4) + look, Vector2(2.6, 2.6), Color.WHITE)
		draw_line(f + Vector2(x - 14, -27 + x * 0.10), f + Vector2(x + 14, -27 - x * 0.10), Color("4a3020"), 6.0, true)
	var open := 3.0 + 9.0 * absf(sin(_clock * 11.0) * sin(_clock * 4.7 + 1.0)) if _talking() else 2.5
	_oval(f + Vector2(0, 36), Vector2(17, open), Color("6b1f1a"))
	match e:
		0: for x in [-23, 23]: draw_arc(f + Vector2(x, 0), 21, 0, TAU, 28, Look.INK, 4.0, true)
		1: _oval(c + Vector2(0, -56), Vector2(94, 15), Color("d9b04c")); _oval(c + Vector2(0, -70), Vector2(48, 26), Color("e6c367")); draw_rect(Rect2(c.x - 46, c.y - 68, 92, 9), Look.VERM)
		2: _oval(c + Vector2(-10, -72), Vector2(44, 20), Color("3b2417")); _oval(c + Vector2(24, -80), Vector2(26, 17), Color("3b2417"))
		3: _oval(c + Vector2(0, -60), Vector2(68, 32), Look.CHIP); draw_rect(Rect2(c.x - 78, c.y - 52, 156, 10), Look.CHIP_LO)
		4: _oval(c + Vector2(0, -60), Vector2(70, 10), Look.INK); draw_rect(Rect2(c.x - 42, c.y - 112, 84, 52), Look.INK); draw_rect(Rect2(c.x - 42, c.y - 74, 84, 10), Look.VERM)
		5: draw_circle(c, 98, Color(0.75, 0.9, 1.0, 0.16), true, -1.0, true); draw_arc(c, 98, 0, TAU, 48, Color(1, 1, 1, 0.75), 5.0, true); draw_arc(c, 82, PI * 1.08, PI * 1.32, 14, Color(1, 1, 1, 0.8), 7.0, true)
		6: _pic(Look.tex("crown"), c + Vector2(0, -78), 78.0)
	draw_set_transform_matrix(Transform2D.IDENTITY)
	draw_rect(Rect2(0, 118, SIZE.x, 5), Look.CHIP if _now.hot else Look.VERM); draw_rect(Rect2(0, 123, SIZE.x, SIZE.y), Color("101c22"))      # everything below the desk belongs to the headline
