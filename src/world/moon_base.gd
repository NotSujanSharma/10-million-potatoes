class_name MoonBase extends Node3D
## Mare Frittatis, behind everything in the third location: path-traced photographs of a place on the Moon, taken from exactly where
## the camera stands and laid over a relief, so that they take the shadows of whatever is in front (shaders/moon/moon.gdshader).
## Pictures and light come from tools/moon.sh. Alive on top of that: beacons, a turning Earth, something in orbit now and then, and
## the rover on its round (tools/moon_rover.py), which throws up dust that falls straight back in high arcs, because no air holds it.

const DIR := "res://shaders/moon/"
const WINDOW := Vector4(-1.72, 1.72, -0.26, 0.78)       # what the pictures cover: left, right, bottom, top in tangents
const PICTURES := ["day.webp", "shade.webp", "blink.webp", "earth.webp", "depth.exr", "front.png", "view.exr"]
const DIM := 0.75                  # how far the lights go down for the last potato

var _mat: ShaderMaterial
var _world: World
var _t := 0.0
var _dim := -1.0
var _craft: MeshInstance3D
var _pass := -1.0                  # how far along its orbit it is
var _wait := 9.0
var _rover: Node3D
var _wheels: Array = []
var _dust: Array[CPUParticles3D] = []
var _drive := -1.0                 # metres it has come, less than 0 while it is away
var _next := 5.0
var _speed := 0.0
var _sway := Vector2.ZERO          # how far the springs are from rest, and how fast they move

func _init(world: World) -> void: _world = world

## Called one place earlier, so that moving here does not stop the game.
static func fetch() -> void:
	for f in PICTURES: ResourceLoader.load_threaded_request(DIR + f)
	Sitter.fetch(World.MOON)
static func _get_picture(f: String) -> Texture2D:
	var st := ResourceLoader.load_threaded_get_status(DIR + f)
	return ResourceLoader.load_threaded_get(DIR + f) if st == ResourceLoader.THREAD_LOAD_IN_PROGRESS or st == ResourceLoader.THREAD_LOAD_LOADED else load(DIR + f)

func _ready() -> void:
	var eye := _world.cam_base
	_mat = ShaderMaterial.new(); _mat.shader = load(DIR + "moon.gdshader")
	for f: String in PICTURES: if not f in ["view.exr", "front.png"]: _mat.set_shader_parameter(f.get_basename(), _get_picture(f))
	var from := Basis.from_euler(World.LOOK[World.MOON].dir * PI / 180.0).z      # the sun shines along -z
	_mat.set_shader_parameter("to_sun", (eye.basis.inverse() * from).normalized())
	_mat.set_shader_parameter("eye", Projection(eye)); _mat.set_shader_parameter("eye_inv", Projection(eye.affine_inverse())); _mat.set_shader_parameter("window", WINDOW)
	var p := PlaneMesh.new(); p.size = Vector2.ONE; p.subdivide_width = 511; p.subdivide_depth = 159      # one corner for every dot of depth.exr
	var m := MeshInstance3D.new(); m.mesh = p; m.material_override = _mat; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.custom_aabb = AABB(Vector3(-200, -60, -120), Vector3(400, 160, 240)); add_child(m)
	var q := QuadMesh.new(); q.size = Vector2.ONE * 0.42; var s := StandardMaterial3D.new(); s.albedo_texture = load("res://shaders/puff.png"); s.albedo_color = Color(1.0, 0.97, 0.90)
	s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; s.blend_mode = BaseMaterial3D.BLEND_MODE_ADD; s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; s.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; s.disable_fog = true; q.material = s
	_craft = MeshInstance3D.new(); _craft.mesh = q; _craft.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; _craft.visible = false; add_child(_craft)
	_build_rover(eye)
	for who in Sitter.crew(_world, World.MOON): add_child(who)

func _process(dt: float) -> void:
	_t += dt; var dim := 1.0 - DIM * _world.final_mode
	if dim != _dim: _dim = dim; _mat.set_shader_parameter("dim", dim); RenderingServer.global_shader_parameter_set("outdoors", dim)
	var k := fmod(_t, 2.4); _mat.set_shader_parameter("beacon", smoothstep(0.0, 0.10, k) * smoothstep(0.62, 0.28, k))       # a lamp with a filament: on at once, off a little later
	_orbit(dt); _go(dt)

## The command module goes over: a point of light that flares where its flank faces the sun.
func _orbit(dt: float) -> void:
	if _pass < 0.0:
		_wait -= dt
		if _wait <= 0.0: _pass = 0.0; _craft.visible = true
		return
	_pass += dt / 26.0
	if _pass >= 1.0: _pass = -1.0; _wait = randf_range(40.0, 90.0); _craft.visible = false; return
	var at := Vector3(lerpf(-1.25, 1.35, _pass), 0.435 + 0.16 * sin(_pass * PI), -1.0) * 95.0; _craft.position = _world.cam_base * at
	(_craft.mesh as QuadMesh).size = Vector2.ONE * (0.42 + 0.75 * exp(-pow((_pass - 0.38) * 22.0, 2.0)))

# ------------------------------------------------------------------ the rover
const SPEED := 3.1                 # metres a second, as fast as the real one dared to go
const PULL := 1.62                 # gravity up here

func _build_rover(eye: Transform3D) -> void:
	_rover = load("res://models/moon_rover.glb").instantiate(); add_child(_rover); _rover.visible = false; var made := {}
	for m: MeshInstance3D in _rover.find_children("*", "MeshInstance3D", true, false):
		for i in m.mesh.get_surface_count():
			var src := m.mesh.surface_get_material(i) as BaseMaterial3D
			if not made.has(src):
				var k := ShaderMaterial.new(); k.shader = load(DIR + "rover.gdshader"); k.set_shader_parameter("rough", src.roughness); k.set_shader_parameter("metal", src.metallic)
				k.set_shader_parameter("front", _get_picture("front.png")); k.set_shader_parameter("eye_inv", Projection(eye.affine_inverse())); k.set_shader_parameter("window", WINDOW); made[src] = k
			m.set_surface_override_material(i, made[src])
	for i in 4: _wheels.append(_rover.find_child("wheel%d" % i, true, false))
	for i in 4:
		var d := _spray(120 if i < 2 else 45); _rover.add_child(d); var at: Vector3 = _wheels[i].position; d.position = Vector3(at.x - 0.30, 0.06, at.z); _dust.append(d)

func _spray(n: int) -> CPUParticles3D:
	var q := QuadMesh.new(); q.size = Vector2.ONE * 0.11; var s := ShaderMaterial.new(); s.shader = load(DIR + "dust.gdshader"); s.set_shader_parameter("puff", load("res://shaders/puff.png")); q.material = s
	var p := CPUParticles3D.new(); p.mesh = q; p.amount = n; p.lifetime = 1.7; p.randomness = 1.0; p.lifetime_randomness = 0.6; p.direction = Vector3(-0.75, 1.0, 0.0); p.spread = 16.0; p.initial_velocity_min = 0.5; p.initial_velocity_max = 1.7; p.gravity = Vector3(0, -PULL, 0)
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; p.emission_box_extents = Vector3(0.05, 0.02, 0.11); p.scale_amount_min = 0.35; p.scale_amount_max = 1.5; p.angle_max = 360.0; p.emitting = false; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var g := Gradient.new(); g.offsets = [0.0, 0.08, 0.75, 1.0]; var c := Color("bdb8af"); g.colors = [Color(c, 0.0), Color(c, 0.30), Color(c, 0.18), Color(c, 0.0)]; p.color_ramp = g; return p

## Where the rover is `s` metres along its way: x, z, and the ground under its left and right wheels.
func _spot(s: float) -> Vector4:
	var n := MoonWay.WAY.size(); var f := clampf(s, 0.0, n - 1.001); var i := int(f); return MoonWay.WAY[i].lerp(MoonWay.WAY[i + 1], f - i)

func _go(dt: float) -> void:
	if _drive < 0.0:
		_next -= dt
		if _next > 0.0: return
		_drive = 1.5; _speed = SPEED
	var last := float(MoonWay.WAY.size()) - 3.0
	if _drive >= last: _drive = -1.0; _next = randf_range(35.0, 80.0); _rover.visible = false; for d in _dust: d.emitting = false; return
	_rover.visible = true; var a := _spot(_drive - 1.14); var b := _spot(_drive + 1.14); var bend := Vector2(b.x - a.x, b.y - a.y).normalized().angle_to(Vector2(_spot(_drive + 5.0).x - b.x, _spot(_drive + 5.0).y - b.y).normalized())
	_speed = move_toward(_speed, SPEED * (1.0 - 0.45 * minf(1.0, absf(bend) * 1.6)), dt * 0.8); _drive += _speed * dt
	var high := (a.z + a.w + b.z + b.w) * 0.25; var ahead := Vector3(b.x - a.x, (b.z + b.w - a.z - a.w) * 0.5, b.y - a.y).normalized(); var roll := ((a.w + b.w) - (a.z + b.z)) * 0.5 / 1.83
	# soft springs and little weight: it floats over every bump
	var bump := 0.030 * sin(_drive * 2.9) * sin(_drive * 1.13 + 1.0) + 0.012 * sin(_drive * 7.3); _sway.y += (-34.0 * (_sway.x - bump) - 3.6 * _sway.y) * dt; _sway.x += _sway.y * dt
	var side := ahead.cross(Vector3.UP).normalized(); var up := (side.cross(ahead) + side * -(roll + bend * _speed * 0.03)).normalized(); side = ahead.cross(up).normalized()
	_rover.transform = Transform3D(Basis(ahead, up, side), Vector3((a.x + b.x) * 0.5, high + 0.02 + maxf(_sway.x, -0.02), (a.y + b.y) * 0.5))
	for i in 4: _wheels[i].rotation.z = -_drive / 0.41; _dust[i].emitting = true
