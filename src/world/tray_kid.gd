class_name TrayKid extends Node3D
## The Tray Kid in Grandma's yard, as a film: a boy of ten in a paper hat who picks the cartons off the end of the belt, walks round to the
## queue, hands them out, catches what you left on the counter, and hurries back. With nothing to carry he calls "Fries!" across the lawn,
## spins the tray on a finger, wipes his forehead, or helps himself to a fry when he thinks nobody is looking.
## One long take cut into clips that all begin and end in one of two poses, HOME or POST, so that any can follow any (tools/kid_act.py).
## The cartons are real: they stand on his tray and in his hand by the numbers in take.res. So is his shadow. shaders/yard/kid.gdshader puts
## every dot of him at its own distance. waiter.gd decides what he does; this only plays it.

## By the road he does the same at night: another film, taken there (tools/roadside_crew.sh).

signal moment(clip: String, second: bool)      # the carton comes into his hand, and leaves it

const FPS := 24.0
const AT := Vector3(4.2, 0.0, -0.12)           # where HOME is; a film cannot be moved, only taken again
const POST := Vector3(5.495, 0.0, 0.25)
const GROWN := 1.15                            # he is shown this much bigger than he was filmed, from the ground up, with all he carries,
const HOME_NOW := Vector3(4.2, 0.0, -0.25)     # and stands back a little for it, so that his hands still come down on the belt
const POST_NOW := Vector3(5.41, 0.0, 0.17)     # and reach the customer
const LOOKS := 0.80
const LAYER := 5                               # drawn over Grandma and her sign
const HELD := Vector3(0.10, 0.0, 0.0)          # middle of a carton, from the middle of his hand
const INKS := [Color(0.93, 0.90, 0.84), Color(1.0, 0.86, 0.40), Color(0.72, 0.92, 1.0), Color(0.80, 1.0, 0.70), Color(1.0, 0.78, 0.92)]      # the number on his apron, one for every upgrade
const FREE := ["idle", "wait"]                 # these can be broken off anywhere

var clip := "idle"
var pace := 1.0
var skates := false
var ready_ := false                            # the pictures are there

var _world: World
var _take: KidTake
var _mat: ShaderMaterial
var _count: Label3D
var _shade: MeshInstance3D
var _shade_mat: ShaderMaterial
var _under: MeshInstance3D                     # the dark under his feet, where not even the sky gets in
var _f := 0.0
var _fade := 0.0
var _here := 0.0
var _hit := 0                                  # how many of the clip's two moments have been
var _sheets := {}                              # path -> texture, once loaded
var _dir := ""                                 # the film he is to be in
var _worn := ""                                # and the one he is in until that has come
var _want: Array = []                          # still to fetch
var _got := {}                                 # fetched so far
var _pause := 0
var _dome: MeshInstance3D                      # on the Moon he needs air like everybody else
var _body: Image                               # where the points of his figure are
var _head := PackedInt32Array()                # and which of them are his head and hat

func _init(world: World) -> void: _world = world

func _ready() -> void:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/yard/kid.gdshader"); m.render_priority = LAYER; m.set_shader_parameter("eye", Projection(_world.cam_base)); _mat = m
	var p := PlaneMesh.new(); p.size = Vector2.ONE; var q := MeshInstance3D.new(); q.mesh = p; q.material_override = m; q.custom_aabb = AABB(Vector3(2, -1, -3), Vector3(6, 7, 6)); q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(q)
	var l := Label3D.new(); l.font = Look.script_; l.font_size = 132; l.pixel_size = 0.0022; l.outline_size = 0; l.render_priority = LAYER + 1; l.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; l.double_sided = false; add_child(l); _count = l
	var s := MeshInstance3D.new(); s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY; s.custom_aabb = AABB(Vector3(2, -1, -3), Vector3(6, 7, 6)); _shade_mat = ShaderMaterial.new(); _shade_mat.shader = load("res://shaders/yard/kid_shadow.gdshader"); s.material_override = _shade_mat; add_child(s); _shade = s
	var g := MeshInstance3D.new(); var f := PlaneMesh.new(); f.size = Vector2(1.15, 0.80) * GROWN; g.mesh = f; g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; var d := StandardMaterial3D.new(); d.albedo_texture = load("res://shaders/puff.png"); d.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; d.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; d.disable_fog = true; d.render_priority = LAYER - 1; g.material_override = d; add_child(g); _under = g
	visible = false

## Which film: on foot or on roller skates. Both are big, so they are fetched when somebody buys him, one sheet every
## few pictures. Not with load_threaded_request: two dozen uploads at once hang the compute queue of some graphics chips (seen on an AMD Barcelo
## with RADV: "ring comp timeout"), and then sheets stay empty and he blinks out, or the game goes down.
func wear(on_skates: bool) -> void:
	var at := "res://shaders/road/" if _world.place == World.ROAD else "res://shaders/yard/"; var d := at + ("kid_skates/" if on_skates and ResourceLoader.exists(at + "kid_skates/take.res") else "kid/")
	if d == _dir: return
	_dir = d; _want = [d + "take.res"]; for c in ["idle", "pick", "shout", "spin", "sneak", "wave", "brow", "go", "wait", "give", "take", "back"]: _want.append(d + c + ".webp"); _want.append(d + c + "_z.png")
	_got = {}; _pause = 0
func forget() -> void: _sheets.clear(); _take = null; _dir = ""; _worn = ""; ready_ = false; _want.clear(); _got = {}; visible = false; _here = 0.0

func _fetch() -> void:
	if _want.is_empty(): return
	_pause -= 1; if _pause > 0: return
	_pause = 3; var next: String = _want.pop_front(); _got[next] = load(next); if not _want.is_empty(): return
	_sheets = _got; _got = {}; _worn = _dir; _take = _sheets[_worn + "take.res"]; ready_ = true; skates = _worn.contains("skates"); _fade = 0.0
	_body = null; _shade.mesh = _take.figure; _shade_mat.set_shader_parameter("moves", _take.moves); _mat.set_shader_parameter("span", _take.span); _dress("film", "far", clip)

func _dress(film: String, far: String, c: String) -> void:
	_mat.set_shader_parameter(film, _sheets[_worn + c + ".webp"]); if far != "": _mat.set_shader_parameter(far, _sheets[_worn + c + "_z.png"])

func frame() -> int: return int(_take.clips[clip][0]) + mini(int(_f), int(_take.clips[clip][1]) - 1)
func at_post() -> bool: return clip in ["wait", "give", "take"]
func over() -> bool: return clip in FREE or _f >= float(_take.clips[clip][1])
## Goes over to another clip: straight on from the end of one, softly out of the middle of standing about.
func play(c: String) -> void:
	if not ready_: clip = c; _f = 0.0; return
	var n: int = _take.clips[clip][1]; var rest := maxf(0.0, _f - n) if not clip in FREE else 0.0
	if clip in FREE and _f > 1.0 and _f < n - 2.0:
		var k := frame(); _fade = 1.0; _mat.set_shader_parameter("frame_b", float(k - int(_take.clips[clip][0]))); _mat.set_shader_parameter("box_b", _box(k)); _dress("film_b", "", clip)
	clip = c; _f = minf(rest, 1.5); _hit = 0; _dress("film", "far", c); _show()
func _box(k: int) -> Vector4: return Vector4(_take.corner[k].x, _take.corner[k].y, _take.size.x, _take.size.y)

## The glass helmet, wherever his head is in this picture of the film.
func _breathe(k: int) -> void:
	if _world.place != World.MOON:
		if _dome: _dome.visible = false
		return
	if _dome == null:
		var s := SphereMesh.new(); s.radius = 0.31 * GROWN; s.height = 0.62 * GROWN; var g: StandardMaterial3D = _world.crowd._dome.duplicate(); g.render_priority = LAYER + 2
		_dome = MeshInstance3D.new(); _dome.mesh = s; _dome.material_override = g; _dome.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(_dome)
	if _body == null:
		_body = _take.moves.get_image(); if _body.is_compressed(): _body.decompress()
		var top := -INF; _head.clear(); for i in _body.get_width(): top = maxf(top, _body.get_pixel(i, 0).g)
		for i in _body.get_width(): if _body.get_pixel(i, 0).g > top - 0.30: _head.append(i)
	var lo := Vector3.INF; var hi := -Vector3.INF
	for i in _head: var c := _body.get_pixel(i, k); var at := Vector3(c.r, c.g, c.b); lo = lo.min(at); hi = hi.max(at)
	_dome.visible = _here > 0.5; _dome.position = _grow((lo + hi) * 0.5 + Vector3(0.0, -0.075, 0.0), k)

## How far he is on his way from HOME to POST in a picture, 0..1. `deep` is the distance of his middle, and it changes with nothing else.
func _way(k: int) -> float: var a := _take.deep[int(_take.clips.idle[0])]; return clampf((_take.deep[k] - a) / (_take.deep[int(_take.clips.wait[0])] - a), 0.0, 1.0)
func _filmed(k: int) -> Vector3: return AT.lerp(POST, _way(k))
func _stands(k: int) -> Vector3: return HOME_NOW.lerp(POST_NOW, _way(k))
## From where something was in the film to where it is now that he is bigger. The picture is enlarged as an upright card through the spot he
## stands on (kid.gdshader), so this ends up exactly in front of the same dot of him, at its own distance.
func _grow(p: Vector3, k: int) -> Vector3:
	var o := _filmed(k); var to := _stands(k); var e := _world.cam_base.origin; var n := Vector3(e.x - o.x, 0.0, e.z - o.z); var ahead := -_world.cam_base.basis.z
	var card := to + (e + (p - e) * ((o - e).dot(n) / (p - e).dot(n)) - o) * GROWN - e; return e + card * ((to + (p - o) * GROWN - e).dot(ahead) / card.dot(ahead))
func _grown(a: PackedFloat32Array, k: int) -> Transform3D: var t := KidTake.at(a, k); return Transform3D(t.basis * GROWN, _grow(t.origin, k))      # things in it are bigger too

func tray() -> Transform3D: return _grown(_take.tray, frame())
func hand() -> Transform3D: return _grown(_take.hand, frame())
func hand_at(c: String, k: int) -> Transform3D: return _grown(_take.hand, int(_take.clips[c][0]) + k)
func tray_at(c: String, k: int) -> Transform3D: return _grown(_take.tray, int(_take.clips[c][0]) + k)
func until(c: String, k: int) -> float: return maxf(0.001, (float(k) - (_f if c == clip else 0.0)) / (FPS * _speed(c)))      # seconds to a picture of a clip
func mark(c: String, i: int) -> int: return _take.marks[c][i]
func _speed(c: String) -> float: return pace * (1.35 if c in ["pick", "give", "take"] else 1.1 if c in ["go", "back"] else 1.0) if not c in ["idle", "wait", "shout", "spin", "sneak", "wave", "brow"] else 1.0
## Where he stands just now, for whoever wants to walk round him.
func stands() -> Vector3:
	return _stands(frame()) if ready_ else HOME_NOW

func tick(dt: float, on: bool) -> void:
	_fetch(); _here = move_toward(_here, float(on and ready_), dt * 2.5); visible = _here > 0.0
	if not ready_: return
	_fade = move_toward(_fade, 0.0, dt * 7.0); _f += dt * FPS * _speed(clip)
	if clip in FREE: _f = fmod(_f, float(_take.clips[clip][1]))
	elif _take.marks.has(clip):
		while _hit < 2 and _f >= float(_take.marks[clip][_hit]): _hit += 1; moment.emit(clip, _hit == 2)
	_show()

func _show() -> void:
	if not visible: return
	var k := frame(); var dim := 1.0 - Backyard.DIM * _world.final_mode; var show := smoothstep(0.0, 1.0, _here); var tier := 0
	for i in 4: if Game.has("tray_%d" % i): tier += 1
	_mat.set_shader_parameter("frame", float(k - int(_take.clips[clip][0]))); _mat.set_shader_parameter("box", _box(k)); _mat.set_shader_parameter("mid", _take.deep[k]); _mat.set_shader_parameter("fade", smoothstep(0.0, 1.0, _fade)); _mat.set_shader_parameter("here", show); _mat.set_shader_parameter("dim", dim)
	_under.position = stands() + Vector3(0.0, 0.03, 0.0); (_under.material_override as StandardMaterial3D).albedo_color = Color(0.03, 0.03, 0.05, 0.62 * show)
	for m in [_mat, _shade_mat]: m.set_shader_parameter("was", _filmed(k)); m.set_shader_parameter("now", _stands(k)); m.set_shader_parameter("grown", GROWN)
	_shade_mat.set_shader_parameter("row", k); _shade.visible = _here > 0.5
	_breathe(k)
	var t := str(Game.owned.tray); _count.text = t; _count.transform = _grown(_take.bib, k); _count.position += (_world.cam_base.origin - _count.position).normalized() * 0.05; _count.scale = Vector3.ONE * GROWN * minf(1.0, 1.7 / maxf(1.7, t.length())); var c: Color = INKS[tier] * ((0.32 if _world.place == World.ROAD else 0.72) * dim); c.a = 0.95 * show; _count.modulate = c
