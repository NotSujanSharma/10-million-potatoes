class_name Roadside extends Node3D
## The road at night, behind everything in the second location: a path-traced photograph taken from exactly where the camera stands,
## laid over a relief of the place. It comes apart by lamp (shaders/road/road.gdshader), so that it can live: the neon buzzes and
## stumbles, the arrow runs, the moon throws the shadows of whatever stands in front, mist drifts, and now and then a car goes by,
## which is a film of its own. Everything comes from tools/roadside.sh. Light and sky are those of Spudopolis (World.LOOK).

const DIR := "res://shaders/road/"
const WINDOW := Vector4(-1.72, 1.72, -0.26, 0.78)       # what the pictures cover: left, right, bottom, top in tangents
const DIM := 0.75
const LAMP := 7.0
const PICTURES := ["lit.webp", "moon.webp", "live.webp", "bulbs.webp", "colour.webp", "depth.exr", "wind.png", "pickup.webp", "pickup_beam.webp", "van.webp", "van_beam.webp"]
const CREW := ["timmy/station.webp", "timmy/film.webp", "grandma/station.webp", "grandma/film.webp", "pan/station.webp", "pan/film.webp", "pan/glow.webp", "deepfryer/station.webp", "deepfryer/film.webp", "deepfryer/flame.webp", "deepfryer/glow.webp"]      # who sits here: sitter.gd
const SPEED := [12.5, 11.0]        # metres a second: the pickup, the van
const TALL := [2.2, 2.9]

var _mat: ShaderMaterial
var _front: ShaderMaterial         # the same picture on a card between the road and the stage
var _world: World
var _eye: Transform3D              # from the world to what the camera sees
var _t := 0.0
var _dim := -1.0
var _neon := 1.0
var _stumble: Array = []           # the next few moments of a tube that will not catch: [seconds, brightness]
var _calm := 6.0                   # until it does that again
var _dots: MultiMesh
var _lamp: SpotLight3D
var _road := [{at = -1.0, wait = 2.5}, {at = -1.0, wait = 15.0}]        # how far along each car is, and how long until it comes
var _car := PackedVector4Array()
var _glare: Array[OmniLight3D] = []

func _init(world: World) -> void: _world = world

## Called one location earlier, so that moving here does not stop the game.
static func fetch() -> void: for f in PICTURES + CREW: ResourceLoader.load_threaded_request(DIR + f)
static func _get_picture(f: String) -> Texture2D:
	var st := ResourceLoader.load_threaded_get_status(DIR + f); return ResourceLoader.load_threaded_get(DIR + f) if st == ResourceLoader.THREAD_LOAD_IN_PROGRESS or st == ResourceLoader.THREAD_LOAD_LOADED else load(DIR + f)

func _ready() -> void:
	var eye := _world.cam_base; _eye = eye.affine_inverse(); var l: Dictionary = World.LOOK[1]; _car.resize(26)
	_mat = ShaderMaterial.new(); _mat.shader = load(DIR + "road.gdshader")
	for f: String in PICTURES: _mat.set_shader_parameter({"pickup": "body_a", "pickup_beam": "beam_a", "van": "body_b", "van_beam": "beam_b"}.get(f.get_basename(), f.get_basename()), _get_picture(f))
	_mat.set_shader_parameter("noise_tex", load("res://shaders/noise.png")); _mat.set_shader_parameter("top", Color(l.sky[0])); _mat.set_shader_parameter("horizon", Color(l.sky[1])); _mat.set_shader_parameter("haze", Color(l.haze)); _mat.set_shader_parameter("stars", l.stars)
	_mat.set_shader_parameter("eye", Projection(eye)); _mat.set_shader_parameter("eye_inv", Projection(eye.affine_inverse())); _mat.set_shader_parameter("window", WINDOW); _mat.set_shader_parameter("car", _car)
	var p := PlaneMesh.new(); p.size = Vector2.ONE; p.subdivide_width = 511; p.subdivide_depth = 159      # one corner for every dot of depth.exr
	var m := MeshInstance3D.new(); m.mesh = p; m.material_override = _mat; m.custom_aabb = AABB(Vector3(-200, -60, -120), Vector3(400, 160, 240)); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m)
	_front = _mat.duplicate(); _front.shader = load(DIR + "road_front.gdshader"); _front.render_priority = World.STAGE_LAYER + 1; _front.set_shader_parameter("cut", Vector4(-0.36, 0.30, 0.06, 0.46)); _front.set_shader_parameter("card", World.ROAD_STAGE.z + 1.6); _front.set_shader_parameter("behind", (_eye * (World.ROAD_STAGE + Vector3(0, 0.4, 0.2))).z * -1.0)
	var c := PlaneMesh.new(); c.size = Vector2.ONE; var k := MeshInstance3D.new(); k.mesh = c; k.material_override = _front; k.custom_aabb = AABB(Vector3(-20, -4, World.ROAD_STAGE.z), Vector3(40, 20, 3)); k.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(k)
	_lamp = SpotLight3D.new(); _lamp.light_color = Color("ffcb55"); _lamp.spot_range = 24.0; _lamp.spot_angle = 80.0; _lamp.spot_attenuation = 0.7; _lamp.position = Vector3(0.6, 7.2, -14.5); _lamp.light_specular = 0.3; add_child(_lamp); _lamp.look_at_from_position(_lamp.position, World.ROAD_STAGE + Vector3(0, 1.0, -2.0))      # the street lamp shines on the stage as well
	add_child(FryingPan.new(_world, null, true)); add_child(DeepFryer.new(_world, true)); add_child(Timmy.new(_world, true)); add_child(Grandma.new(_world, true))
	_arrow(eye.origin)
	add_child(_flies(16, Vector3(-9.0, 0.75, -7.4), Vector3(6.5, 0.55, 0.9))); add_child(_flies(12, Vector3(9.0, 0.8, -7.6), Vector3(5.5, 0.6, 0.9))); add_child(_flies(26, Vector3(-1.0, 1.2, -21.5), Vector3(11.0, 0.9, 3.5)))
	for at: Vector3 in RoadFilm.GLOBES: add_child(_moths(at))
	for i in 2: var o := OmniLight3D.new(); o.omni_range = 15.0; o.light_color = Color("ffe2ae"); o.light_energy = 0.0; o.omni_attenuation = 0.8; o.light_specular = 0.6; o.visible = false; add_child(o); _glare.append(o)

func _both(what: String, v: Variant) -> void: _mat.set_shader_parameter(what, v); _front.set_shader_parameter(what, v)

func _process(dt: float) -> void:
	_t += dt; var dim := 1.0 - DIM * _world.final_mode
	if dim != _dim: _dim = dim; _both("dim", dim); _lamp.light_energy = LAMP * dim
	# a tube that is getting old: it hums, and every so often it goes out for a moment
	if _stumble.is_empty():
		_calm -= dt; _neon = 0.97 + 0.03 * sin(_t * 47.0)
		if _calm <= 0.0: _calm = randf_range(8.0, 22.0); for i in randi_range(2, 5): _stumble.append([randf_range(0.03, 0.09), randf_range(0.12, 0.55)]); _stumble.append([randf_range(0.04, 0.16), randf_range(0.8, 1.0)])
	else:
		_neon = _stumble[0][1]; _stumble[0][0] -= dt
		if _stumble[0][0] <= 0.0: _stumble.pop_front()
	var run := fmod(_t * 13.0, float(RoadFilm.DOTS.size() + 9)); _both("burn", Vector3(_neon, 0.80 + 0.12 * sin(_t * 2.1), 0.97 + 0.03 * sin(_t * 1.3)))
	for i in RoadFilm.DOTS.size(): var on := smoothstep(6.0, 0.0, absf(run - i - 3.0)); _dots.set_instance_color(i, Color(1.0, 0.72, 0.36) * ((0.10 + 1.15 * on) * _dim))
	for i in RoadFilm.FILMS.size(): _drive(i, dt)
	_both("car", _car)

## Moves one car along and says where in its film it is.
func _drive(i: int, dt: float) -> void:
	var c: Dictionary = _road[i]; var f: Dictionary = RoadFilm.FILMS[i]; var o := i * 13; var n: int = f.s.size()
	if c.at < 0.0:
		c.wait -= dt; _car[o] = Vector4.ZERO; _glare[i].visible = false
		if c.wait > 0.0: return
		c.at = 0.0
	c.at += SPEED[i] * dt; var way := signf(f.s[n - 1] - f.s[0]); var s: float = f.s[0] + way * c.at
	if (s - f.s[n - 1]) * way >= 0.0: c.at = -1.0; c.wait = randf_range(13.0, 34.0); _car[o] = Vector4.ZERO; _glare[i].visible = false; return
	var k := 0; while (f.s[k + 1] - s) * way < 0.0: k += 1
	var u := inverse_lerp(f.s[k], f.s[k + 1], s); var a: Vector3 = f.at[k]; var b: Vector3 = f.at[k + 1]; var far := 1.0 / lerpf(1.0 / a.z, 1.0 / b.z, u); var here := a.lerp(b, u)
	_car[o] = Vector4(here.x, here.y, far, u)
	var p: Vector3 = (f.place[k] as Vector3).lerp(f.place[k + 1], u); var ahead: Vector3 = (f.ahead[k] as Vector3).lerp(f.ahead[k + 1], u).normalized(); var box := _box(i, p, ahead); var t: Array[Vector2] = []
	for j in 2: var b_ := _bend(box, _box(i, f.place[k + j], f.ahead[k + j]), Vector2(here.x, here.y)); _car[o + 1 + j] = b_[0]; t.append(b_[1]); _car[o + 3 + j] = f.win[k + j]; _car[o + 5 + j] = f.uv[k + j]
	_car[o + 12] = Vector4(t[0].x, t[0].y, t[1].x, t[1].y)
	# its headlights were filmed with every other frame
	var h := mini(k / 2, f.beam_win.size() - 2); _car[o + 7] = Vector4(clampf(inverse_lerp(f.s[h * 2], f.s[mini(h * 2 + 2, n - 1)], s), 0.0, 1.0), 0, 0, 0)
	for j in 2: _car[o + 8 + j] = f.beam_win[h + j]; _car[o + 10 + j] = f.beam_uv[h + j]
	var g := _glare[i]; g.visible = p.z > -30.0 and _dim > 0.5; g.position = p + ahead * 4.0 + Vector3(0, 0.9, 0); g.light_energy = 1.1 * smoothstep(-26.0, -14.0, p.z)

## The corners of a car in the picture; z is how far away.
func _box(i: int, at: Vector3, ahead: Vector3) -> PackedVector3Array:
	var side := ahead.cross(Vector3.UP).normalized(); var up := side.cross(ahead); var r := PackedVector3Array()
	for c in 8: var v: Vector3 = _eye * (at + ahead * (2.95 if c & 1 else -2.95) + side * (1.05 if c & 2 else -1.05) + up * (TALL[i] if c & 4 else 0.0)); r.append(Vector3(v.x / -v.z, v.y / -v.z, -v.z))
	return r

## What takes a point of the car as it is now (from `mid`) to the same point of the car in a frame of its film, [two rows, shift]: the nearest corners count.
func _bend(now: PackedVector3Array, then: PackedVector3Array, mid: Vector2) -> Array:
	var near := INF; for c in now: near = minf(near, c.z)
	var m := Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO); var x := Vector3.ZERO; var y := Vector3.ZERO
	for c in 8:
		var w := exp((near - now[c].z) * 0.8) + 0.0005; var q := Vector3(now[c].x - mid.x, now[c].y - mid.y, 1.0)
		m.x += q * (q.x * w); m.y += q * (q.y * w); m.z += q * w; x += q * (then[c].x * w); y += q * (then[c].y * w)
	m = m.inverse(); x = m * x; y = m * y; return [Vector4(x.x, x.y, y.x, y.y), Vector2(x.z, y.z)]

## The bulbs of the arrow run towards the stand. They hang a little nearer than the sign, so that the relief cannot cover them.
func _arrow(eye: Vector3) -> void:
	var q := QuadMesh.new(); q.size = Vector2.ONE * 0.30; q.material = _spark(Color.WHITE); _dots = MultiMesh.new(); _dots.transform_format = MultiMesh.TRANSFORM_3D; _dots.use_colors = true; _dots.mesh = q; _dots.instance_count = RoadFilm.DOTS.size()
	for i in RoadFilm.DOTS.size(): var at := eye.lerp(RoadFilm.DOTS[i], 0.90); _dots.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.90), at)); _dots.set_instance_color(i, Color.BLACK)
	var m := MultiMeshInstance3D.new(); m.multimesh = _dots; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m)

func _spark(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_texture = load("res://shaders/puff.png"); m.albedo_color = c; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD; m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; m.billboard_keep_scale = true; m.vertex_color_use_as_albedo = true; m.disable_fog = true; return m

func _swarm(n: int, life: float, at: Vector3, room: Vector3, size: float, c: Color) -> CPUParticles3D:
	var q := QuadMesh.new(); q.size = Vector2.ONE * size; var s := _spark(c); s.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; q.material = s
	var p := CPUParticles3D.new(); p.mesh = q; p.amount = n; p.lifetime = life; p.preprocess = life; p.randomness = 1.0; p.lifetime_randomness = 0.5; p.position = at; p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; p.emission_box_extents = room; p.direction = Vector3(1, 0.3, 0.2); p.spread = 180.0; p.gravity = Vector3.ZERO; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; return p

## Fireflies: each glows up two or three times on its way.
func _flies(n: int, at: Vector3, room: Vector3) -> CPUParticles3D:
	var p := _swarm(n, 9.0, at, room, 0.115, Color(0.80, 1.0, 0.34)); p.initial_velocity_min = 0.06; p.initial_velocity_max = 0.30; p.tangential_accel_min = -0.05; p.tangential_accel_max = 0.05
	var g := Gradient.new(); g.offsets = [0.0, 0.14, 0.19, 0.30, 0.44, 0.49, 0.62, 0.74, 0.79, 0.92, 1.0]; var o := Color.BLACK; g.colors = [o, o, Color.WHITE, o, o, Color.WHITE, o, o, Color.WHITE, o, o]; p.color_ramp = g; return p

## And what circles the lamps.
func _moths(at: Vector3) -> CPUParticles3D:
	var p := _swarm(5, 5.0, at + Vector3(0, -0.12, 0.25), Vector3(0.30, 0.22, 0.20), 0.07, Color(1.0, 0.86, 0.62, 0.8)); p.initial_velocity_min = 0.25; p.initial_velocity_max = 0.7; p.radial_accel_min = -2.6; p.radial_accel_max = -1.2; p.tangential_accel_min = -1.6; p.tangential_accel_max = 1.6; return p
