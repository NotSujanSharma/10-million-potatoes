class_name Backyard extends Node3D
## Grandma's backyard, behind everything in the first location: path-traced photographs taken from exactly where the camera
## stands, laid over a relief of the place so that they shift with the camera and take the shadows of whatever is in front.
## Pictures, distances and wind come from tools/backyard.sh, the material is shaders/yard.gdshader. Alive on top of that:
## butterflies over the flowers, a leaf now and then from the oak, pollen in the sun.

const DIR := "res://shaders/yard/"
const WINDOW := Vector4(-1.72, 1.72, -0.26, 0.78)       # what the pictures cover: left, right, bottom, top in tangents
const SOFT := RenderingServer.SHADOW_QUALITY_SOFT_LOW
const OUT := ["timmy", "grandma", "pan", "deepfryer", "cart"]  # they are out here, not on the stage with the machines
const DIM := 0.75                  # how far the lights go down for the last potato
const FLOWERS := [Vector3(-9.0, 1.15, -7.2), Vector3(-13.6, 1.2, -14.5), Vector3(12.4, 1.35, -9.9), Vector3(-4.0, 1.1, -26.5), Vector3(9.0, 0.9, -9.4)]

var _mat: ShaderMaterial
var _world: World
var _flies: Array = []             # [node, left wing, right wing, home, a number of its own]
var _t := 0.0
var _dim := 1.0

func _init(world: World) -> void: _world = world

func _ready() -> void:
	var eye := _world.cam_base
	_mat = ShaderMaterial.new(); _mat.shader = load("res://shaders/yard.gdshader")
	for f in ["day.webp", "shade.webp", "depth.exr", "wind.png"]: _mat.set_shader_parameter(f.get_basename(), load(DIR + f))
	_mat.set_shader_parameter("noise_tex", load("res://shaders/noise.png"))
	_mat.set_shader_parameter("eye", Projection(eye)); _mat.set_shader_parameter("eye_inv", Projection(eye.affine_inverse())); _mat.set_shader_parameter("window", WINDOW)
	var p := PlaneMesh.new(); p.size = Vector2.ONE; p.subdivide_width = 511; p.subdivide_depth = 159      # one corner for every dot of depth.exr
	var m := MeshInstance3D.new(); m.mesh = p; m.material_override = _mat; m.custom_aabb = AABB(Vector3(-200, -60, -120), Vector3(400, 160, 240)); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)
	for s in Sitter.crew(_world, World.YARD, _mat): add_child(s)
	add_child(Tent.new())
	for i in FLOWERS.size(): _butterfly(i)
	add_child(_drift(5, 9.0, Vector3(-7.0, 5.6, -12.0), Vector3(4.5, 0.6, 3.0), _leaf(), Vector3(0.10, -0.34, 0.02), 1.0))
	add_child(_drift(34, 11.0, Vector3(1.0, 2.2, -9.0), Vector3(11.0, 1.8, 6.0), _speck(), Vector3(0.012, 0.004, 0.0), 0.0))

## The first location is lit and photographed as one: the game's own things get the sun and the sky of the yard (shaders/outdoors.gdshaderinc),
## and one film develops them and the yard together (tools/film.py). The Moon is done the same way, with the light from up there
## (moon_base.gd). Everywhere else things stay as World made them.
static func light(w: World) -> void:
	var on := w.place in World.OPEN; var moon := w.place == World.MOON; var v := w.env; RenderingServer.global_shader_parameter_set("outdoors", float(on)); PropMat.outdoors(on)
	RenderingServer.global_shader_parameter_set("on_moon", float(moon)); RenderingServer.global_shader_parameter_set("yard_view", load("res://shaders/moon/view.exr" if moon else DIR + "view.exr"))
	for m in w.terraces: (m.material_override as ShaderMaterial).shader = load("res://shaders/terrace_yard.gdshader" if on else "res://shaders/terrace.gdshader")
	v.tonemap_mode = Environment.TONE_MAPPER_LINEAR if on else Environment.TONE_MAPPER_ACES; v.tonemap_exposure = 0.5 if on else 1.02      # the film table takes light from 0 to 2
	v.adjustment_saturation = 1.0 if on else 0.94; v.adjustment_contrast = 1.0 if on else 1.03; v.adjustment_color_correction = load(DIR + "film.png") if on else null
	v.ambient_light_source = Environment.AMBIENT_SOURCE_SKY if on else Environment.AMBIENT_SOURCE_COLOR; v.glow_hdr_threshold = 1.7 if on else 1.1
	# out here the sun is small and high, so shadows are crisp and the smallest things cast one: a map of its own for the counter, and more looks at it
	var q: int = Game.settings.quality; var fine := on and q >= 1; w.sun.shadow_opacity = 1.0 if on else 0.88; w.sun.shadow_blur = [0.15, 0.15, 0.3][q] if on else 1.8; w.sun.shadow_normal_bias = 1.4 if on else 2.0; w.sun.shadow_bias = 0.04 if on else 0.1
	w.sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS if fine else DirectionalLight3D.SHADOW_ORTHOGONAL; w.sun.directional_shadow_max_distance = (58.0 if moon else 36.0) if fine else (45.0 if moon else 25.0); w.sun.directional_shadow_split_1 = (0.24 if moon else 0.29) if fine else 0.42; w.sun.directional_shadow_blend_splits = fine
	if w.place == World.HEAVEN: w.sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS if q >= 1 else DirectionalLight3D.SHADOW_ORTHOGONAL; w.sun.directional_shadow_max_distance = 50.0; w.sun.directional_shadow_split_1 = 0.34; w.sun.directional_shadow_blend_splits = q >= 1      # in heaven the stage is far away too
	RenderingServer.directional_shadow_atlas_set_size([1024, 4096, 8192][q] if on else [1024, 2048, 4096][q], true)
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH if on else SOFT)

func _process(dt: float) -> void:
	_t += dt
	var dim := 1.0 - DIM * _world.final_mode
	if dim != _dim: _dim = dim; _mat.set_shader_parameter("dim", dim); RenderingServer.global_shader_parameter_set("outdoors", dim)
	for f in _flies:
		var k: float = _t * 0.42 + f[4]; var rest := smoothstep(0.55, 0.9, sin(k * 0.31))          # sits on a flower for a while
		var at := func(q: float) -> Vector3: return f[3] + Vector3(sin(q * 1.3) * 1.5 + sin(q * 3.1) * 0.4, (0.35 + sin(q * 2.3) * 0.28 + sin(q * 9.0) * 0.07) * (1.0 - rest), cos(q * 0.9) * 0.9 + sin(q * 4.3) * 0.2)
		var here: Vector3 = at.call(k); var ahead: Vector3 = at.call(k + 0.05) - here; var body: Node3D = f[0]
		body.position = here; body.rotation = Vector3(0.35, atan2(-ahead.x, -ahead.z), 0.0)
		var flap := lerpf(0.35 + 0.95 * sin(_t * 31.0 + f[4]), 1.15 + 0.12 * sin(_t * 1.7), rest)
		f[1].rotation.z = -flap; f[2].rotation.z = flap

func _paint(c: Color, through := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = 0.9; m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.disable_fog = true
	if through > 0.0: m.backlight_enabled = true; m.backlight = c * through
	return m

func _shape(points: PackedVector2Array, mat: Material) -> ArrayMesh:       # a flat outline, lying in x and z
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); st.set_normal(Vector3.UP)
	for i in Geometry2D.triangulate_polygon(points): st.add_vertex(Vector3(points[i].x, 0.0, points[i].y))
	st.set_material(mat); return st.commit()

func _butterfly(i: int) -> void:
	var c: Color = [Color("f3f0e2"), Color("f0c04a"), Color("f3f0e2"), Color("e9e4cf"), Color("d9813a")][i]; var n := Node3D.new(); add_child(n); var w := []
	for s in [-1.0, 1.0]:
		var o := PackedVector2Array(); for q in [[0.0, -0.022], [0.030, -0.052], [0.056, -0.048], [0.058, -0.020], [0.036, 0.004], [0.042, 0.030], [0.022, 0.044], [0.0, 0.016]]: o.append(Vector2(q[0] * s, q[1]))
		var g := MeshInstance3D.new(); g.mesh = _shape(o, _paint(c, 0.5)); g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.add_child(g); w.append(g)
	_flies.append([n, w[0], w[1], FLOWERS[i], i * 7.3])

func _leaf() -> Mesh: return _shape(PackedVector2Array([Vector2(0, -0.055), Vector2(0.022, -0.026), Vector2(0.018, -0.008), Vector2(0.028, 0.012), Vector2(0.014, 0.036), Vector2(0, 0.055), Vector2(-0.014, 0.036), Vector2(-0.028, 0.012), Vector2(-0.018, -0.008), Vector2(-0.022, -0.026)]), _paint(Color("8c8a34"), 0.6))

func _speck() -> Mesh:
	var q := QuadMesh.new(); q.size = Vector2.ONE * 0.035; var m := StandardMaterial3D.new(); m.albedo_texture = load("res://shaders/puff.png"); m.albedo_color = Color(1.0, 0.97, 0.86, 0.5); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; m.vertex_color_use_as_albedo = true; m.disable_fog = true; q.material = m; return q

func _drift(n: int, life: float, at: Vector3, room: Vector3, mesh: Mesh, pull: Vector3, tumble: float) -> CPUParticles3D:
	var p := CPUParticles3D.new(); p.mesh = mesh; p.amount = n; p.lifetime = life; p.preprocess = life; p.randomness = 1.0; p.lifetime_randomness = 0.4; p.position = at; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; p.emission_box_extents = room; p.direction = Vector3(1, 0.1, 0.2); p.spread = 60; p.initial_velocity_min = 0.05; p.initial_velocity_max = 0.22; p.gravity = pull; p.damping_min = 0.12; p.damping_max = 0.2
	if tumble > 0.0: p.particle_flag_rotate_y = true; p.angle_max = 360; p.angular_velocity_min = 40; p.angular_velocity_max = 150; p.scale_amount_min = 0.8; p.scale_amount_max = 1.2
	var g := Gradient.new(); g.offsets = [0.0, 0.2, 0.8, 1.0]; g.colors = [Color(1, 1, 1, 0), Color.WHITE, Color.WHITE, Color(1, 1, 1, 0)]; p.color_ramp = g; return p
