class_name Heaven extends Node3D
## Heaven, behind everything in the last location: path-traced photographs of a marble terrace above a sea of clouds, taken from
## exactly where the camera stands and laid over a relief of the place, so that the terrace takes the shadows of whatever stands on it.
## Pictures and distances come from tools/heaven.sh, the material is shaders/heaven/heaven.gdshader, which also moves the clouds, the
## mist and the shafts of light. Alive on top of that: doves, petals off the roses, and gold dust in the sun.

const DIR := "res://shaders/heaven/"
const WINDOW := Vector4(-1.72, 1.72, -0.26, 0.78)       # what the pictures cover: left, right, bottom, top in tangents
const DIM := 0.75
const PICTURES := ["clouds.webp", "place.webp", "sun.webp", "depth.exr", "wind.png", "view.exr"]
## Where the doves circle: the middle, how wide and how deep, seconds for a round, how many
const FLOCKS := [[Vector3(15.0, 3.4, -27.0), Vector2(11.0, 7.0), 31.0, 5], [Vector3(-13.0, 1.6, -21.0), Vector2(7.0, 6.0), 26.0, 4], [Vector3(6.0, 6.5, -58.0), Vector2(34.0, 12.0), 58.0, 7]]

var _mat: ShaderMaterial
var _world: World
var _birds: Array = []             # [node, inner wings, outer wings, flock, a number of its own]
var _t := 0.0
var _dim := -1.0
var _rows := -1.0

func _init(world: World) -> void: _world = world

## Called one place earlier, so that moving here does not stop the game.
static func fetch() -> void:
	for f in PICTURES: ResourceLoader.load_threaded_request(DIR + f)
	Sitter.fetch(World.HEAVEN)
static func picture(f: String) -> Texture2D:
	var st := ResourceLoader.load_threaded_get_status(DIR + f); return ResourceLoader.load_threaded_get(DIR + f) if st == ResourceLoader.THREAD_LOAD_IN_PROGRESS or st == ResourceLoader.THREAD_LOAD_LOADED else load(DIR + f)

func _ready() -> void:
	var eye := _world.cam_base; _mat = ShaderMaterial.new(); _mat.shader = load(DIR + "heaven.gdshader")
	for f: String in PICTURES: if f != "view.exr": _mat.set_shader_parameter(f.get_basename(), picture(f))
	_mat.set_shader_parameter("noise_tex", load("res://shaders/noise.png")); _mat.set_shader_parameter("eye", Projection(eye)); _mat.set_shader_parameter("eye_inv", Projection(eye.affine_inverse())); _mat.set_shader_parameter("window", WINDOW)
	var p := PlaneMesh.new(); p.size = Vector2.ONE; p.subdivide_width = 511; p.subdivide_depth = 159      # one corner for every dot of depth.exr
	var m := MeshInstance3D.new(); m.mesh = p; m.material_override = _mat; m.custom_aabb = AABB(Vector3(-200, -60, -120), Vector3(400, 160, 240)); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m)
	for who in Sitter.crew(_world, World.HEAVEN): add_child(who)
	var body := _body(); var inner := _wing(0.0, 0.17, 0.115, 0.125); var outer := _wing(0.0, 0.23, 0.125, 0.015)
	for f in FLOCKS.size(): for i in int(FLOCKS[f][3]): _dove(f, i, body, inner, outer)
	add_child(_drift(16, 14.0, Vector3(-3.0, 3.4, -5.0), Vector3(12.0, 1.8, 5.0), _petal(), Vector3(-0.05, -0.20, 0.01), 1.0))
	add_child(_drift(70, 12.0, Vector3(2.0, 2.6, -6.0), Vector3(12.0, 2.4, 7.0), _dust(), Vector3(-0.010, 0.006, 0.0), 0.0))

func _process(dt: float) -> void:
	_t += dt; var dim := 1.0 - DIM * _world.final_mode; var rows := 0.0
	if dim != _dim: _dim = dim; _mat.set_shader_parameter("dim", dim)
	for r in _world.terraces: rows += float(r.visible)
	if rows != _rows: _rows = rows; _mat.set_shader_parameter("rows", rows)
	for b in _birds: _fly(b)

func _fly(b: Array) -> void:
	var f: Array = FLOCKS[b[3]]; var own: float = b[4]; var way := 1.0 if int(b[3]) % 2 == 0 else -1.0; var body: Node3D = b[0]
	var at := func(t: float) -> Vector3:
		var a: float = way * t * TAU / f[2]; return f[0] + Vector3(cos(a) * f[1].x + sin(a * 2.0 + own) * 0.9 + sin(own * 9.1) * 1.6, sin(a * 1.7 + own * 2.0) * 0.8 + sin(own * 5.3) * 0.9 + sin(t * 0.9 + own) * 0.12, sin(a) * f[1].y + cos(own * 7.7) * 1.5)
	var t := _t + own * 1.25; var here: Vector3 = at.call(t); var ahead: Vector3 = (at.call(t + 0.15) - here).normalized(); var later: Vector3 = (at.call(t + 0.9) - at.call(t + 0.75)).normalized()
	var bank := clampf(ahead.cross(later).y * 3.0, -0.7, 0.7); body.transform = Transform3D(Basis.looking_at(ahead, Vector3.UP).rotated(ahead, -bank).scaled(Vector3.ONE * 1.25), here)
	# a few strokes, then a glide
	var beat := smoothstep(-0.35, 0.15, sin(t * 0.83 + own * 3.0) + 0.25 * sin(t * 0.31)); var k := t * 17.0 + own * 5.0; var up := lerpf(0.16, 0.10 + 0.72 * sin(k), beat); var tip := lerpf(-0.10, -0.12 + 0.62 * sin(k - 1.15), beat)
	b[1][0].rotation.z = up; b[1][1].rotation.z = -up; b[2][0].rotation.z = tip; b[2][1].rotation.z = -tip

func _feathers() -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.96, 0.95, 0.93); m.roughness = 0.85; m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.backlight_enabled = true; m.backlight = Color(0.55, 0.48, 0.38); m.disable_fog = true; return m

func _dove(flock: int, i: int, body: Mesh, inner: Array, outer: Array) -> void:
	var n := Node3D.new(); add_child(n); var a := []; var o := []; var b := _part(body); n.add_child(b)
	for s in 2: var w := _part(inner[s]); w.position = Vector3(-0.025 if s else 0.025, 0.018, -0.02); n.add_child(w); a.append(w); var e := _part(outer[s]); e.position = Vector3(-0.17 if s else 0.17, 0.0, 0.0); w.add_child(e); o.append(e)
	_birds.append([n, a, o, flock, i * 1.7 + flock * 3.1])

func _part(mesh: Mesh) -> MeshInstance3D: var m := MeshInstance3D.new(); m.mesh = mesh; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; return m

## Head, breast and a fanned tail, flying towards -z.
func _body() -> ArrayMesh:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var rings := [[-0.185, 0.002, 0.004], [-0.165, 0.016, 0.010], [-0.140, 0.026, 0.012], [-0.115, 0.024, 0.008], [-0.075, 0.040, -0.004], [-0.020, 0.052, -0.010], [0.045, 0.043, -0.004], [0.100, 0.024, 0.004], [0.135, 0.012, 0.008]]; var k := 10; var v: Array = []
	for r in rings: for j in k: var a := TAU * j / k; v.append(Vector3(cos(a) * r[1], sin(a) * r[1] * 0.92 + r[2], r[0]))
	for i in rings.size() - 1: for j in k: for q in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]: st.add_vertex(v[(i + q[0]) * k + (j + q[1]) % k])
	for j in 6: var x0 := lerpf(-0.075, 0.075, j / 6.0); var x1 := lerpf(-0.075, 0.075, (j + 1) / 6.0); for q in [Vector3(x0 * 0.16, 0.010, 0.11), Vector3(x0, 0.006, 0.255 - absf(x0) * 0.25), Vector3(x1, 0.006, 0.255 - absf(x1) * 0.25), Vector3(x0 * 0.16, 0.010, 0.11), Vector3(x1, 0.006, 0.255 - absf(x1) * 0.25), Vector3(x1 * 0.16, 0.010, 0.11)]: st.add_vertex(q)
	st.index(); st.generate_normals(); st.set_material(_feathers()); return st.commit()

## One half of a wing for each side, from the joint outwards; c0 and c1 are how deep it is there and at its end.
func _wing(from: float, to: float, c0: float, c1: float) -> Array:
	var both := []; var hand := c1 < 0.05
	for s in [1.0, -1.0]:
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var n := 7; var e: Array = []
		for i in n + 1: var u := float(i) / n; var lead := -0.055 - (0.030 * sin(u * PI * 0.5) if not hand else 0.030 - 0.085 * u * u); var deep := lerpf(c0, c1, u * u if hand else u) * (1.0 + (0.05 if i % 2 else -0.05) * float(hand)); e.append([Vector3(lerpf(from, to, u) * s, 0.010 * sin(u * PI), lead), Vector3(lerpf(from, to, u) * s, 0.0, lead + deep)])
		for i in n: for q in [e[i][0], e[i + 1][0], e[i + 1][1], e[i][0], e[i + 1][1], e[i][1]]: st.add_vertex(q)
		st.index(); st.generate_normals(); st.set_material(_feathers()); both.append(st.commit())
	return both

func _petal() -> Mesh:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var o := [Vector3(0, 0, -0.030), Vector3(0.022, 0.006, -0.016), Vector3(0.027, 0.010, 0.008), Vector3(0.012, 0.007, 0.028), Vector3(-0.012, 0.007, 0.028), Vector3(-0.027, 0.010, 0.008), Vector3(-0.022, 0.006, -0.016)]
	for i in o.size(): for q in [Vector3.ZERO, o[i], o[(i + 1) % o.size()]]: st.add_vertex(q)
	st.generate_normals(); var m := _feathers(); m.albedo_color = Color(1.0, 0.95, 0.90); m.vertex_color_use_as_albedo = true; st.set_material(m); return st.commit()

func _dust() -> Mesh:
	var q := QuadMesh.new(); q.size = Vector2.ONE * 0.034; var m := StandardMaterial3D.new(); m.albedo_texture = load("res://shaders/puff.png"); m.albedo_color = Color(1.0, 0.86, 0.56, 0.75); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD; m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; m.vertex_color_use_as_albedo = true; m.disable_fog = true; q.material = m; return q

func _drift(n: int, life: float, at: Vector3, room: Vector3, mesh: Mesh, pull: Vector3, tumble: float) -> CPUParticles3D:
	var p := CPUParticles3D.new(); p.mesh = mesh; p.amount = n; p.lifetime = life; p.preprocess = life; p.randomness = 1.0; p.lifetime_randomness = 0.4; p.position = at; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; p.emission_box_extents = room; p.direction = Vector3(-1, 0.1, 0.2); p.spread = 60; p.initial_velocity_min = 0.05; p.initial_velocity_max = 0.25; p.gravity = pull * 0.35; p.damping_min = 0.05; p.damping_max = 0.12
	if tumble > 0.0: p.particle_flag_rotate_y = true; p.angle_max = 360; p.angular_velocity_min = 30; p.angular_velocity_max = 120; p.scale_amount_min = 0.8; p.scale_amount_max = 1.3
	var g := Gradient.new(); g.offsets = [0.0, 0.2, 0.8, 1.0]; g.colors = [Color(1, 1, 1, 0), Color.WHITE, Color.WHITE, Color(1, 1, 1, 0)]; p.color_ramp = g; return p
