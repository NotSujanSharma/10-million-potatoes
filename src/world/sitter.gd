class_name Sitter extends Node3D
## Somebody who sits and peels out in Grandma's yard: Cousin Timmy (timmy.gd) and Grandma herself (grandma.gd). Like the yard they are
## photographed, not modelled: a picture of their corner without them and a film of them, laid over the yard by shaders/yard/timmy.gdshader.
## Two clips: they work round and round, and now and then, or when you hire another one, they look up at you. A sign says how many there are.
## They come along to every place, and are filmed again in the light of each: by the road at night with its lamps
## (tools/roadside_crew.sh), on the Moon, where the two of them wear glass helmets, and in heaven (tools/far_crew.sh).
## A photograph cannot be moved, only taken again: seat, turn and size are those of tools/timmy_light.py.

const FPS := 24.0
const BIG := 1.35 * 1.5            # people here are bigger than life
const DOTS := 2343.0               # of a picture for every tangent
const PLACES := ["yard", "road", "moon", "heaven"]      # their folders, in the order of Data.PLACES
const PICTURES := ["timmy/station.webp", "timmy/film.webp", "grandma/station.webp", "grandma/film.webp", "pan/station.webp", "pan/film.webp", "pan/glow.webp", "deepfryer/station.webp", "deepfryer/film.webp", "deepfryer/flame.webp", "deepfryer/glow.webp", "cart/station.webp", "cart/film.webp"]

var id := ""                       # who it is, in Data.BUILDINGS
var dir := ""                      # where the pictures are
var window := Vector4()            # the corner in the picture, in tangents: left, right, bottom, top
var box := Rect2()                 # and the film's place in it
var split := 1.0                   # right of this (0..1) there is only shadow on the ground, and people may walk through it
var work := 0                      # frames of the first clip, the second follows it
var look := 0
var seat := Vector3.ZERO
var turn := 0.0
var sign_at := Transform3D()       # where the number goes, from the seat
var sign_size := 0.0021
var fits := 2.4                    # digits at full size
var inks: Array = []               # one colour for every upgrade

var shader := "res://shaders/yard/timmy.gdshader"
var lamp := 1.0                    # how bright the number is: less at night
var layer := 1                     # who stands further back is drawn first

var _world: World
var _mat: ShaderMaterial
var _count: Label3D
var _n := 0
var _here := 0.0
var _clip := 0
var _f := 0.0                      # where in the clip
var _was := 0.0                    # the frame we are fading from
var _fade := 0.0
var _rounds := 0                   # of work since the last look up
var _dice := RandomNumberGenerator.new()

func _init(world: World) -> void: _world = world

## Everybody who is out there, for a location to add. `yard` is the material of the backyard, whose air shimmers over the fire.
static func crew(world: World, at: int, yard: ShaderMaterial = null) -> Array[Sitter]:
	var all: Array[Sitter] = [FryingPan.new(world, at, yard), DeepFryer.new(world, at), Timmy.new(world, at), Grandma.new(world, at)]
	if ResourceLoader.exists(_folder(at) + "cart/film.webp"): all.push_front(FryCart.new(world, at))      # not filmed everywhere yet
	return all
## Their pictures, called one location earlier like those of the place itself.
static func fetch(at: int) -> void:
	for f in PICTURES: if ResourceLoader.exists(_folder(at) + f): ResourceLoader.load_threaded_request(_folder(at) + f)
static func _folder(at: int) -> String: return "res://shaders/%s/" % PLACES[at]

## Another location, another film. `corner` is what tools/timmy_light.py (CORNERS) and the script that films it say: left and top in tangents,
## width and height in dots, and in those the film's place: left, top, width, height.
func _sit(at: int, bright: float, corner: Array) -> void:
	dir = _folder(at) + id + "/"; lamp = bright; var w: float = corner[2]; var h: float = corner[3]
	window = Vector4(corner[0], corner[0] + w / DOTS, corner[1] - h / DOTS, corner[1]); box = Rect2(corner[4] / w, corner[5] / h, corner[6] / w, corner[7] / h)

func _ready() -> void:
	var eye := _world.cam_base; var mat := ShaderMaterial.new(); mat.shader = load(shader); mat.render_priority = layer; _mat = mat
	mat.set_shader_parameter("station", load(dir + "station.webp")); mat.set_shader_parameter("film", load(dir + "film.webp"))
	mat.set_shader_parameter("eye", Projection(eye)); mat.set_shader_parameter("eye_inv", Projection(eye.affine_inverse())); mat.set_shader_parameter("window", window); mat.set_shader_parameter("card", seat.z + 0.1); mat.set_shader_parameter("split", split)
	mat.set_shader_parameter("box", Vector4(box.position.x, box.position.y, box.size.x, box.size.y))
	var p := PlaneMesh.new(); p.size = Vector2.ONE; p.subdivide_width = 2; p.subdivide_depth = 47
	var m := MeshInstance3D.new(); m.mesh = p; m.material_override = mat; m.custom_aabb = AABB(Vector3(-14, -2, -14), Vector3(28, 11, 17)); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m)
	var l := Label3D.new(); l.font = Look.script_; l.font_size = 132; l.pixel_size = sign_size; l.outline_size = 0; l.render_priority = layer + 2; l.outline_render_priority = layer + 1; l.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	add_child(l); l.transform = Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * BIG), seat) * sign_at; _count = l
	_n = Game.owned[id]; _here = float(_n > 0); _f = _dice.randf() * work; _show()

func _cut(clip: int) -> void:       # goes over to the start of a clip, softly
	_was = _frame(); _fade = 1.0; _clip = clip; _f = 0.0; _rounds = 0
func _frame() -> float: return floorf(_f) + (work if _clip == 1 else 0)

func _process(dt: float) -> void:
	var n: int = Game.owned[id]
	if n != _n:
		if n > _n and _clip == 0:      # somebody was hired: time to look up
			_cut(1)
			if _n == 0: _fade = 0.0     # there was nobody here to fade from
		_n = n
	_here = move_toward(_here, float(n > 0), dt * 2.2); _fade = move_toward(_fade, 0.0, dt * 4.5); _f += dt * FPS
	if _clip == 1 and _f >= look: _clip = 0; _f -= look
	elif _clip == 0 and _f >= work:
		_f = fmod(_f, work); _rounds += 1
		if _rounds > 1 or _dice.randf() < 0.45: _clip = 1; _rounds = 0
	_show()

func _show() -> void:
	visible = _here > 0.0
	if not visible: return
	var dim := 1.0 - Backyard.DIM * _world.final_mode; var tier := 0
	for k in 4: if Game.has("%s_%d" % [id, k]): tier += 1
	_mat.set_shader_parameter("frame", _frame()); _mat.set_shader_parameter("other", _was); _mat.set_shader_parameter("fade", smoothstep(0.0, 1.0, _fade)); _mat.set_shader_parameter("here", smoothstep(0.0, 1.0, _here)); _mat.set_shader_parameter("dim", dim)
	var t := str(_n); _count.text = t; _count.scale = Vector3.ONE * minf(1.0, fits / maxf(fits, t.length())); var c: Color = inks[tier] * (dim * lamp); c.a = 0.92 * _here; _count.modulate = c
