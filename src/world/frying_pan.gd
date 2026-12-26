class_name FryingPan extends Sitter
## The frying pan at Grandma's: a big old skillet on a trivet over a wood fire in a ring of stones, on the grass behind Cousin Timmy
## and Grandma. Nobody sits there, but it is filmed the way they are (sitter.gd): it fries and gives itself a shake now and then, and
## every so often, or when you buy another one, it tosses the lot. A slice of log says how many there are. Pictures: tools/pan.sh.
## By the road it burns at night: there it lights up the gravel and whatever is near.
## Alive on top of the film: the light of the fire on the stones, sparks, and the hot air above it (shaders/yard.gdshader).

static var roar := 0.0             # 0..1 while the oil boils over in a toss, for the sound

var _yard: ShaderMaterial
var _sparks: CPUParticles3D
var _light: OmniLight3D
var _t := 0.0

func _init(world: World, at := 0, yard: ShaderMaterial = null) -> void:
	super(world); _yard = yard; id = "pan"; dir = "res://shaders/yard/pan/"; shader = "res://shaders/yard/pan.gdshader"; layer = 0
	window = Vector4(-0.300, -0.026846, -0.059496, 0.200); box = Rect2(34.0 / 640.0, 19.0 / 608.0, 508.0 / 640.0, 416.0 / 608.0)      # tools/pan_render.py
	work = 192; look = 96; seat = Vector3(-1.5, 0.0, -6.0)
	if at == World.ROAD: _sit(at, 0.6, [-0.460, 0.220, 1200, 900, 366, 93, 540, 444]); seat.z = -5.0; _light = OmniLight3D.new()
	if at == World.MOON: _sit(at, 2.4, [-0.300, 0.200, 848, 608, 34, 19, 508, 416])
	if at == World.HEAVEN: _sit(at, 2.4, [-0.460, 0.200, 1032, 608, 409, 19, 508, 416])      # the slice of log is in the shade there
	sign_at = Transform3D(Basis(Vector3.UP, 0.22) * Basis(Vector3.RIGHT, -0.36), Vector3(0.475, 0.128, 0.470)).translated_local(Vector3(0, 0, 0.034)); sign_size = 0.0024; fits = 2.0
	inks = [Color(0.085, 0.036, 0.014), Color(0.36, 0.05, 0.02), Color(0.05, 0.13, 0.28), Color(0.40, 0.20, 0.01), Color(0.22, 0.04, 0.34)]      # burned in, then painted

func _ready() -> void:
	super(); _mat.set_shader_parameter("glow", load(dir + "glow.webp"))
	var q := QuadMesh.new(); q.size = Vector2.ONE * 0.030; var m := StandardMaterial3D.new(); m.albedo_texture = load("res://shaders/puff.png"); m.albedo_color = Color(2.0, 0.85, 0.22); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD; m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; m.vertex_color_use_as_albedo = true; m.disable_fog = true; m.render_priority = 1; q.material = m
	var p := CPUParticles3D.new(); p.mesh = q; p.amount = 14; p.lifetime = 1.7; p.lifetime_randomness = 0.6; p.randomness = 1.0; p.position = seat + Vector3(0.05, 0.62, 0.25); p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; p.emission_box_extents = Vector3(0.72, 0.10, 0.25); p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.direction = Vector3(0.12, 1.0, 0.0); p.spread = 26.0; p.initial_velocity_min = 0.5; p.initial_velocity_max = 1.5; p.gravity = Vector3(0.22, 0.35, 0.0); p.tangential_accel_min = -0.8; p.tangential_accel_max = 0.8; p.damping_min = 0.2; p.damping_max = 0.6; p.scale_amount_min = 0.35; p.scale_amount_max = 1.0
	var g := Gradient.new(); g.offsets = [0.0, 0.08, 0.55, 1.0]; g.colors = [Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 0.55, 0.3, 0.8), Color(0.8, 0.2, 0.1, 0)]; p.color_ramp = g; add_child(p); _sparks = p
	if _light: _light.position = seat + Vector3(0.0, 0.9, 0.7); _light.light_color = Color(1.0, 0.50, 0.20); _light.omni_range = 9.0; _light.omni_attenuation = 1.2; _light.light_specular = 0.4; add_child(_light)

func _process(dt: float) -> void:
	super(dt); _t += dt; if not visible: roar = 0.0; _sparks.emitting = false; _heat(0.0); return
	var leap := smoothstep(10.0, 16.0, _f) * smoothstep(44.0, 24.0, _f) if _clip == 1 else 0.0; roar = leap * _here
	var flicker := 1.0 + 0.17 * sin(_t * 19.9) * sin(_t * 7.3) + 0.12 * sin(_t * 31.0 + 1.0) + 0.10 * sin(_t * 11.7 + 2.0) + 0.08 * sin(_t * 4.1)
	_mat.set_shader_parameter("fire", flicker * (1.0 + 1.5 * leap)); _sparks.emitting = _here > 0.9; _sparks.speed_scale = 1.0 + 0.9 * leap
	_heat(_here * (1.0 + 0.8 * leap)); if _light: _light.light_energy = 1.5 * flicker * (1.0 + 0.8 * leap) * _here * (1.0 - Backyard.DIM * _world.final_mode)

func _heat(k: float) -> void: if _yard: _yard.set_shader_parameter("heat", Vector4(-0.200, 0.082, 0.040, k))

func _exit_tree() -> void: roar = 0.0
