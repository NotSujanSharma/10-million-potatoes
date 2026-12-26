class_name World extends Node3D
## Stage, camera, lights, locations, machines, conveyor and flying golden potatoes. Reads Game, never changes the economy
## except through Game.catch_golden().

signal golden_caught(text: String, pos: Vector2)

const ROWS := 4
const TIER_H := 0.8
const TIER_STEP := 1.15
const TIER_D := 2.15
const BELT_Z := 0.72
## In every location that is a photograph the stage with the machines stands far back, in the first one at the end of the yard. Vector3.ZERO
## puts it behind the belt, but Cousin Timmy sits there and Grandma next to it (sitter.gd): they would have to be photographed somewhere else first.
const YARD_STAGE := Vector3(-0.8, 0.0, -19.1)
const ROAD_STAGE := Vector3(0.6, 0.0, -20.2)       # and in the second one across the road, between the filling station and the sign (tools/roadside.py, standin)
const MOON_STAGE := Vector3(-2.3, 0.0, -13.4)      # on the Moon on its slabs between the lander and the greenhouse (tools/moon_props.py, pad)
const HEAVEN_STAGE := Vector3(0.15, 0.0, -19.9)      # in heaven on a round of its own beyond the balustrade (tools/heaven.py, landing)
const OPEN := [0, 5]           # locations under the open sky, where the light comes from the place itself: see Backyard.light()
const STAGE_LAYER := -6        # what is see-through on it is drawn first: cars pass in front (roadside.gd)

## Light and construction per location. `face/alt/top/lip` dress the terraces, `shade` tints occlusion, `window` is the cookie light.
const LOOK := [
	{sky = ["7fb0c4", "e9dcc0", "8d6a45"], stars = 0.0, sun = "ffefd9", power = 1.464, dir = Vector3(-36, -70, 0), amb = "b4c6dc", amb_e = 1.0, haze = "b8c6d2", haze_d = 0.0,      # the sun of tools/backyard.py, 4.6 / pi strong; the rest of the light comes from the yard itself (backyard.gd)
		style = 0, face = "3d6b5e", alt = "2f5449", top = "a8703c", lip = "efe8d6", glow = 0.0, shade = "4a3338", window = 0.0},
	{sky = ["0d0f24", "46305f", "1c1a30"], stars = 0.7, sun = "a9b8ff", power = 0.95, dir = Vector3(-48, 40, 0), amb = "8f82c4", amb_e = 0.50, haze = "4b3568", haze_d = 0.45,      # the night of Spudopolis, further out: moon, sky and air have to stay the same as there and as in tools/roadside.py
		style = 1, face = "a87648", alt = "8a5c36", top = "b98652", lip = "ff8a5c", glow = 1.5, shade = "1b1630", window = 0.0},
	{sky = ["c9a888", "e8d3b6", "a5806a"], stars = 0.0, sun = "ffd2a0", power = 1.30, dir = Vector3(-50, 30, 0), amb = "c2b4c4", amb_e = 0.48, haze = "c79f86", haze_d = 0.20,
		style = 2, face = "b9bdbd", alt = "efe3c6", top = "29504a", lip = "d8dcda", glow = 0.0, shade = "4a2c34", window = 9.0},
	{sky = ["7d929a", "b6c0bd", "77766f"], stars = 0.0, sun = "ffe3b8", power = 1.45, dir = Vector3(-50, -34, 0), amb = "a5b8c8", amb_e = 0.46, haze = "9fb0b4", haze_d = 0.38,
		style = 3, face = "5d6f72", alt = "495a5e", top = "7f8b8b", lip = "f4b53a", glow = 0.0, shade = "2c3038", window = 16.0},
	{sky = ["0d0f24", "46305f", "1c1a30"], stars = 0.7, sun = "a9b8ff", power = 0.95, dir = Vector3(-48, 40, 0), amb = "8f82c4", amb_e = 0.50, haze = "4b3568", haze_d = 0.45,
		style = 4, face = "2a3350", alt = "3d2f5c", top = "3a4160", lip = "ff8a5c", glow = 1.5, shade = "1b1630", window = 0.0},
	{sky = ["000000", "000000", "3a3936"], stars = 0.0, sun = "fffbf5", power = 1.846, dir = Vector3(-24, -79, 0), amb = "6f7fb0", amb_e = 1.0, haze = "000000", haze_d = 0.0,      # the sun of tools/moon.py, 5.8 / pi strong; the rest comes from the ground (moon_base.gd)
		style = 5, face = "8f8b84", alt = "77736d", top = "a09c95", lip = "c9c7c1", glow = 0.0, shade = "1c2036", window = 0.0},
	{sky = ["5f86c8", "f2d6ae", "e6dcd6"], stars = 0.0, sun = "ffd69f", power = 1.50, dir = Vector3(-23, 114, 0), amb = "dcd6f2", amb_e = 0.52, haze = "ecd8c6", haze_d = 0.12,      # the sun of tools/heaven_light.py; it stands low, ahead and to the right
		style = 6, face = "7a4630", alt = "f0bb45", top = "9a5f3c", lip = "f6be3b", glow = 0.25, shade = "6a3c28", window = 0.0},
]

var cam: Camera3D
var hero: Hero
var table: Table
var fryer: Fryer
var crowd: Crowd
var visitor: Visitor
var waiter: Waiter
var anim := PropAnim.new()
var env_anim := PropAnim.new()
var env: Environment
var sky: ShaderMaterial
var sun: DirectionalLight3D
var fill: OmniLight3D
var window: SpotLight3D
var env_node: Node3D
var era := -1
var slots := {}             # building id -> {root, model, label, plate, ped, steam, tier}
var terraces: Array[MeshInstance3D] = []
var belts: Array = []
var belt_phase := 0.0
var _fries: Array = []        # where every carton on the belt is just now, null for none
var _lifted := {}             # cartons taken off it: number -> how far along the belt it would be
var flyers: Array = []
var shake := 0.0
var cam_base: Transform3D
var aside := 0.0             # pixels on the right that the shop covers: the whole picture shrinks to fit beside it
const SEE := 52.0            # how wide the camera looks, in degrees from top to bottom
const SEE_MORE := 1.0        # and how much wider with every new terrace
const SEE_MOON := 58.5       # the Earth has to be in the picture
var _see := SEE
var t := 0.0
var coins: CPUParticles3D
var confetti: CPUParticles3D
var final_mode := 0.0
var _slim := 0.0       # how much squarer than 16:9 the window is
var _puff: Texture2D = load("res://shaders/puff.png")

func _ready() -> void:
	_build_camera()
	_build_light()
	_build_stage()
	hero = Hero.new()
	hero.cam = cam
	hero.position = Vector3(0, 1.36, 4.0)
	add_child(hero)
	table.hero = hero
	fryer = Fryer.new(); fryer.hero = hero; fryer.cam = cam; fryer.table = table; add_child(fryer)
	crowd = Crowd.new(); crowd.cam = cam; crowd.fryer = fryer; add_child(crowd)
	visitor = Visitor.new(); visitor.crowd = crowd; add_child(visitor)
	waiter = Waiter.new(); waiter.world = self; waiter.crowd = crowd; waiter.fryer = fryer; add_child(waiter)
	PropMat.apply(hero.tool_node)
	PropMat.apply(hero.crown)
	Game.bought.connect(func(k, id): if k == "building": refresh(id, true) else: refresh_all())
	Game.prestiged.connect(func(_g): refresh_all(); hero.next(Game.pick_spud()))
	Game.reset_done.connect(func(): set_era(Game.era); refresh_all(); hero.enabled = true; hero.body.visible = true; hero.next(Game.pick_spud()))
	Game.golden_spawn.connect(spawn_golden)
	Game.final_ready.connect(func(): hero.next("last"))
	set_era(Game.era)
	refresh_all()
	apply_quality()

func _build_camera() -> void:
	cam = Camera3D.new()
	cam.fov = SEE
	cam.far = 120
	add_child(cam)
	cam.position = Vector3(1.65, 5.35, 9.75)      # left of the middle the potato, right of it the fryer and the customers
	cam.look_at(Vector3(1.65, 1.72, 0.0))
	cam_base = cam.transform
	cam.current = true

func _build_light() -> void:
	env = Environment.new()
	sky = ShaderMaterial.new()
	sky.shader = load("res://shaders/sky.gdshader")
	var s := Sky.new()
	s.sky_material = sky
	s.radiance_size = Sky.RADIANCE_SIZE_64
	s.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	env.background_mode = Environment.BG_SKY
	env.sky = s
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_white = 5.0
	env.tonemap_exposure = 1.02
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_strength = 0.95
	env.glow_hdr_threshold = 1.1
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_depth_begin = 13.0
	env.fog_depth_end = 34.0
	env.fog_depth_curve = 0.8
	env.fog_sky_affect = 0.0
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.94
	env.adjustment_contrast = 1.03
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 25
	sun.shadow_blur = 1.8
	sun.shadow_opacity = 0.88
	add_child(sun)
	fill = OmniLight3D.new()   # keeps the potato in the player's hands readable in every location
	fill.position = Vector3(-1.6, 3.9, 6.6)
	fill.omni_range = 6.5
	fill.light_color = Color("fff0d6")
	add_child(fill)
	window = SpotLight3D.new()
	window.light_projector = load("res://shaders/window.png")
	window.spot_range = 24
	window.spot_angle = 30
	window.light_color = Color("ffdca0")
	window.light_specular = 0.2
	add_child(window)
	window.position = Vector3(8.5, 9.5, 9.0)
	window.look_at(Vector3(-1.2, 0.8, -0.5))

func _mat(c: Color, r := 0.7, m := 0.0) -> StandardMaterial3D:
	var x := StandardMaterial3D.new()
	x.albedo_color = c
	x.roughness = r
	x.metallic = m
	return x

func _prop(model: String, pos := Vector3.ZERO) -> Node3D:
	var n: Node3D = load("res://models/%s.glb" % model).instantiate()
	PropMat.apply(n)
	n.position = pos
	add_child(n)
	return n

static func tier_y(row: int) -> float: return TIER_H + row * TIER_STEP
func row_of(id: String) -> int: return Game.of_kind(Data.BUILDINGS[id][0]).find(id) / 2

func slot_pos(id: String) -> Vector3:
	var k: String = Data.BUILDINGS[id][0]
	var i := Game.of_kind(k).find(id)
	var row := i / 2
	var zone := Data.KINDS.find(k)
	var sp := 1.31 * (1.0 + 0.145 * row)
	var x := (-2.5 + zone * 2 + i % 2) * sp + (zone - 1) * 0.14 * (1 + row)
	if i == 6 and k != "peel": x += 0.5 * sp   # a lone last machine sits centred
	return Vector3(x, tier_y(row), -0.9 - row * TIER_D) + stage_at()

func stage_at() -> Vector3: return YARD_STAGE if era == 0 else ROAD_STAGE if era == 1 else MOON_STAGE if era == 5 else HEAVEN_STAGE if era == 6 else Vector3.ZERO
func sits_out(id: String) -> bool: return era in [0, 1, 5, 6] and id in Backyard.OUT      # photographed in front of the place, not on the stage: see sitter.gd
func _place_stage() -> void:
	for r in ROWS: var at := Vector3(0, 0, -0.9 - r * TIER_D) + stage_at(); terraces[r].position.x = at.x; terraces[r].position.z = at.z
	for id in slots: slots[id].root.position = slot_pos(id)

func _build_stage() -> void:
	for r in ROWS:
		var m := MeshInstance3D.new()
		var b := BoxMesh.new()
		b.size = Vector3(9.7 + r * 1.6, tier_y(r), TIER_D)
		m.mesh = b
		m.position = Vector3(0, tier_y(r) / 2, -0.9 - r * TIER_D)
		var mt := ShaderMaterial.new()
		mt.shader = load("res://shaders/terrace.gdshader")
		mt.set_shader_parameter("noise_tex", load("res://shaders/noise.png"))
		mt.set_shader_parameter("size", b.size)
		m.material_override = mt
		m.visible = r == 0
		add_child(m)
		terraces.append(m)
	table = Table.new(); table.position = Vector3(0, 0.5, 0); table.cam = cam; add_child(table)
	_prop("conveyor", Vector3(0, 0, BELT_Z))
	for f in ["item_raw", "item_peeled", "item_fries"]:
		var src: Node = load("res://models/%s.glb" % f).instantiate()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = (src.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
		mm.instance_count = 14
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = PropMat.pick(mm.mesh.surface_get_material(0), false)
		add_child(mi)
		belts.append(mm)
		src.free()
	coins = _coin_particles()
	add_child(coins)
	coins.position = Vector3(3.6, 1.0, 0.8)
	confetti = _confetti()
	add_child(confetti)
	for id in Data.BUILDINGS: _make_slot(id)

func _coin_particles() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	var c := CylinderMesh.new()
	c.top_radius = 0.085
	c.bottom_radius = 0.085
	c.height = 0.025
	c.radial_segments = 16
	c.rings = 1
	var m := _mat(Color("f6be3b"), 0.28, 0.75)
	m.emission_enabled = true
	m.emission = Color("8a5c10")
	c.material = m
	p.mesh = c
	p.amount = 14
	p.lifetime = 0.9
	p.direction = Vector3(-0.15, 1, 0.2)
	p.spread = 22
	p.initial_velocity_min = 3.0
	p.initial_velocity_max = 4.4
	p.gravity = Vector3(0, -9.5, 0)
	p.angle_max = 360
	p.angular_velocity_max = 600
	p.particle_flag_rotate_y = true
	p.emitting = false
	return p

func _confetti() -> CPUParticles3D:   # paper scraps, not party glitter: the shop's own colours
	var p := CPUParticles3D.new()
	var b := BoxMesh.new()
	b.size = Vector3(0.09, 0.008, 0.06)
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	b.material = m
	p.mesh = b
	p.amount = 220
	p.lifetime = 4.0
	p.one_shot = true
	p.explosiveness = 0.8
	p.emitting = false
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(6, 0.4, 2)
	p.position = Vector3(0, 7.5, 1)
	p.gravity = Vector3(0, -2.6, 0)
	p.initial_velocity_max = 1.5
	p.angular_velocity_max = 400
	p.particle_flag_rotate_y = true
	var g := Gradient.new()
	g.offsets = [0.0, 0.3, 0.6, 1.0]
	g.colors = [Color("d9482f"), Color("ffc845"), Color("f4f1e6"), Color("2c7566")]
	p.color_initial_ramp = g
	return p

func _make_slot(id: String) -> void:
	var row := row_of(id)
	var root := Node3D.new()
	root.position = slot_pos(id)
	root.visible = false
	root.scale = Vector3.ONE * (0.98 + 0.13 * row)
	add_child(root)
	var ped := MeshInstance3D.new()
	var cy := CylinderMesh.new()
	cy.top_radius = 0.66
	cy.bottom_radius = 0.69
	cy.height = 0.035
	cy.radial_segments = 40
	ped.mesh = cy
	ped.position.y = 0.016
	root.add_child(ped)
	# the count lives on an enamel plate screwed to the lip of the terrace
	var plate: Node3D = load("res://models/plate.glb").instantiate()
	PropMat.apply(plate)
	plate.position = Vector3(0, -0.15, TIER_D * 0.5 / root.scale.z + 0.02)
	root.add_child(plate)
	var l := Label3D.new()
	l.font = Look.display
	l.font_size = 72
	l.pixel_size = 0.0021
	l.outline_size = 0
	l.modulate = Color("f4f1e6")
	l.position = Vector3(0, -0.004, 0.022)
	l.render_priority = STAGE_LAYER; l.outline_render_priority = STAGE_LAYER
	plate.add_child(l)
	slots[id] = {"root": root, "label": l, "plate": plate, "ped": ped, "model": null, "steam": null, "tier": -1}

func refresh_all() -> void:
	for r in range(1, ROWS):
		if not Data.BUILDINGS.keys().any(func(id): return Game.owned[id] > 0 and row_of(id) == r): terraces[r].visible = false
	for id in Data.BUILDINGS: refresh(id, false)

func refresh(id: String, pop: bool) -> void:
	var s: Dictionary = slots[id]
	var n: int = Game.owned[id]
	var root: Node3D = s.root
	root.visible = n > 0 and not sits_out(id)
	if n == 0: return
	var tr := terraces[row_of(id)]
	if not tr.visible:   # the tiers rise as the business grows
		tr.visible = true
		var y := tr.position.y
		tr.position.y = y - 1.6
		create_tween().tween_property(tr, "position:y", y, 0.7).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	if s.model == null:
		var m: Node3D = load("res://models/%s.glb" % id).instantiate()
		PropMat.apply(m)
		m.position.y = 0.034
		root.add_child(m)
		s.model = m; m.visible = id != "tray"      # the Tray Kid is out and about: see waiter.gd
		anim.add(m, randf() * 5.0)
		if Data.BUILDINGS[id][0] == "fry":
			s.steam = _steam(); ((s.steam.mesh as QuadMesh).material as Material).render_priority = STAGE_LAYER
			root.add_child(s.steam)
	s.label.text = str(n)
	var tier := 0
	for k in 4: if Game.has("%s_%d" % [id, k]): tier += 1
	if tier != s.tier:
		s.tier = tier
		var c: Color = [Color("2b2d2e"), Color("b9653a"), Color("c3ccca"), Color("f6be3b"), Color("a77cff")][tier]
		var m := _mat(c, 0.32 if tier else 0.9, 0.6 if tier else 0.0)
		if tier >= 3:
			m.emission_enabled = true
			m.emission = c
			m.emission_energy_multiplier = 0.25 if tier == 3 else 0.9
		s.ped.material_override = m
	if pop:
		var tw := create_tween()
		s.model.scale = Vector3(1.18, 0.76, 1.18) if n > 1 else Vector3(0.1, 0.1, 0.1)
		tw.tween_property(s.model, "scale", Vector3.ONE, 0.45).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
		s.plate.scale = Vector3.ONE * 1.25
		create_tween().tween_property(s.plate, "scale", Vector3.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _steam() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(0.5, 0.5)
	var m := StandardMaterial3D.new()
	m.albedo_texture = _puff
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.billboard_keep_scale = true
	m.vertex_color_use_as_albedo = true
	q.material = m
	p.mesh = q
	p.amount = 6
	p.lifetime = 2.2
	p.position = Vector3(0, 1.1, 0)
	p.direction = Vector3.UP
	p.spread = 10
	p.gravity = Vector3(0.05, 0.25, 0)
	p.initial_velocity_min = 0.25
	p.initial_velocity_max = 0.5
	p.angle_max = 360
	p.angular_velocity_max = 25
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = 0.16
	var c := Curve.new()
	c.add_point(Vector2(0, 0.35))
	c.add_point(Vector2(1, 1.0))
	p.scale_amount_curve = c
	var g := Gradient.new()
	g.offsets = [0.0, 0.25, 1.0]
	g.colors = [Color(1, 0.98, 0.94, 0.0), Color(1, 0.98, 0.94, 0.34), Color(1, 1, 1, 0.0)]
	p.color_ramp = g
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return p

# ------------------------------------------------------------------ locations
func set_era(e: int) -> void:
	if e == era: return
	era = e
	if env_node:
		env_anim.parts.clear()
		env_node.queue_free()
	if e == 0: env_node = Backyard.new(self); Roadside.fetch()       # photographs instead of a model
	elif e == 1: env_node = Roadside.new(self)
	elif e == 5: env_node = MoonBase.new(self)
	elif e == 6: env_node = Heaven.new(self)
	else: env_node = load("res://models/%s.glb" % Data.ERAS[e].model).instantiate(); PropMat.apply(env_node, true)
	add_child(env_node)
	env_anim.add(env_node)
	if e == 4: MoonBase.fetch()
	Backyard.light(self)
	_place_stage()
	for id in Backyard.OUT: if slots.has(id): slots[id].root.visible = Game.owned[id] > 0 and not sits_out(id)
	var l: Dictionary = LOOK[e]
	sky.set_shader_parameter("top", Color(l.sky[0]))
	sky.set_shader_parameter("horizon", Color(l.sky[1]))
	sky.set_shader_parameter("ground", Color(l.sky[2]))
	sky.set_shader_parameter("stars", l.stars)
	sky.set_shader_parameter("pano", load("res://shaders/yard/view.exr") if e == 0 else load("res://shaders/moon/view.exr") if e == 5 else Heaven.picture("view.exr") if e == 6 else null); sky.set_shader_parameter("real", float(e in OPEN or e == 6))
	sun.light_color = Color(l.sun)
	sun.light_energy = l.power
	sun.rotation_degrees = l.dir
	env.ambient_light_color = Color(l.amb)
	env.ambient_light_energy = l.amb_e
	env.fog_light_color = Color(l.haze)
	env.fog_density = l.haze_d
	window.visible = l.window > 0.0
	window.light_energy = l.window
	PropMat.set_mood(Color(l.shade), Color(l.sun)); table.mood(Color(l.shade))
	for m in terraces:
		var mt: ShaderMaterial = m.material_override
		mt.set_shader_parameter("style", l.style)
		mt.set_shader_parameter("lip_glow", l.glow)
		for k in ["face", "alt", "top", "lip"]: mt.set_shader_parameter(k, Color(l[k]))
	if e == 5: Heaven.fetch()
	elif e > 0 and e != 4 and e + 1 < Data.ERAS.size(): ResourceLoader.load_threaded_request("res://models/%s.glb" % Data.ERAS[e + 1].model)
	Sfx.music("finale" if Game.at_cap() else Data.ERAS[e].music)

func apply_quality() -> void:
	var q: int = Game.settings.quality
	var vp := get_viewport()
	vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][q]
	vp.scaling_3d_scale = [0.7, 1.0, 1.0][q]
	env.glow_enabled = q >= 1
	sun.shadow_enabled = q >= 1
	window.visible = q >= 1 and LOOK[era].window > 0.0
	table.quality(q); Backyard.light(self)

# ------------------------------------------------------------------ golden potatoes
func spawn_golden() -> void:
	var n: Node3D = load("res://models/golden_spud.glb").instantiate()
	PropMat.apply(n)
	add_child(n)
	var li := OmniLight3D.new()
	li.light_color = Color("ffd257")
	li.light_energy = 2.0
	li.omni_range = 3.0
	n.add_child(li)
	flyers.append({"n": n, "t": 0.0, "dir": 1.0 if randf() < 0.5 else -1.0, "y": randf_range(2.9, 3.5)})
	Sfx.play("golden", 0.8, -8)

func _input(e: InputEvent) -> void:
	if flyers.is_empty() or not (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT): return
	for f in flyers:
		var p := cam.unproject_position(f.n.global_position)
		if p.distance_to(e.position) < 72.0:
			f.n.queue_free()
			flyers.erase(f)
			get_viewport().set_input_as_handled()
			Sfx.play("golden")
			shake = 0.5
			golden_caught.emit(Game.catch_golden(), p)
			return

func celebrate() -> void:
	confetti.restart()
	confetti.emitting = true

func _process(dt: float) -> void:
	t += dt
	var busy := 0.0 if Game.at_cap() else 1.8 if Game.buff("turbo") or Game.buff("peelstorm") else 1.0
	anim.update(t, busy)
	env_anim.update(t, 0.35)
	for f in flyers.duplicate():
		f.t += dt
		var k: float = f.t / 11.0
		f.n.position = Vector3(f.dir * lerpf(-4.6, 4.6, k), f.y + sin(f.t * 2.3) * 0.35, 2.4)
		f.n.rotation = Vector3(sin(f.t) * 0.4, f.t * 2.4, 0.2)
		if k >= 1.0:
			f.n.queue_free()
			flyers.erase(f)
	_belt(dt)
	var active := 0.0 if Game.income_avg <= 0.01 else clampf(log(1.0 + Game.income_avg) / 14.0 + 0.12, 0.1, 1.0)
	coins.emitting = fmod(t, 1.0) < active
	Sfx.loop_level(Sfx.sizzle, 0.0 if Game.hands.fry or Game.at_cap() else 0.10 + 0.14 * FryingPan.roar)
	Sfx.loop_level(Sfx.boil, minf(1.0, fryer.heat * 0.72), 0.96 + 0.05 * minf(1.5, fryer.heat))
	shake = maxf(0.0, shake - dt * 1.8)
	final_mode = move_toward(final_mode, 1.0 if Game.at_cap() else 0.0, dt * 0.5)
	var l: Dictionary = LOOK[era]
	sun.light_energy = l.power * (1.0 - 0.85 * final_mode)
	env.ambient_light_energy = l.amb_e * (1.0 - 0.6 * final_mode)
	window.light_energy = l.window * (1.0 - final_mode)
	fill.light_energy = (0.0 if era in OPEN else 0.9) + 1.8 * final_mode      # nobody holds a lamp over the potato out in the garden
	var s := shake * shake * 0.12 * float(Game.settings.shake)
	var sway := Vector3(sin(t * 0.31) * 0.05, sin(t * 0.43) * 0.03, 0)
	var rows := 0.0
	for r in range(1, ROWS): rows += float(terraces[r].visible)
	var see := SEE + rows * SEE_MORE if era != 5 else SEE_MOON; var vs := get_viewport().get_visible_rect().size; var slim := maxf(1.0, (16.0 / 9.0) / maxf(0.5, vs.x / maxf(1.0, vs.y)))
	see = rad_to_deg(2.0 * atan(tan(deg_to_rad(see) / 2.0) * slim))      # on a squarer screen the fryer and the queue still fit
	_see = lerpf(_see, see, 1.0 - exp(-dt * 1.5)) if absf(slim - _slim) < 0.01 else see; _slim = slim   # pull back gently as the business grows, but fit a new window at once
	_frame(vs)
	cam.transform = cam_base
	cam.position += sway + Vector3(randf_range(-s, s), randf_range(-s, s), 0) + Vector3(-0.1, -1.1, -1.9) * smoothstep(0.0, 1.0, final_mode) * 0.8

## Like a shift lens: the camera stays where every backdrop was painted from, only its frame moves.
func _frame(vs: Vector2) -> void:
	var was := tan(deg_to_rad(_see) / 2.0); var high := was / (1.0 - aside / maxf(1.0, vs.x)); cam.fov = rad_to_deg(2.0 * atan(high))
	if aside < 0.5: cam.frustum_offset = Vector2.ZERO; cam.projection = Camera3D.PROJECTION_PERSPECTIVE; return
	# half of the shop to the left, and up, so that no more of the counter shows below than its edge allows
	cam.set_frustum(2.0 * high * cam.near, Vector2(aside / vs.y * high, (high - was) * 0.5) * cam.near, cam.near, cam.far)

## Where the pointer looks. Camera3D.project_ray_normal knows nothing about a moved frame.
static func ray(c: Camera3D, m: Vector2) -> Vector3:
	var vs := c.get_viewport().get_visible_rect().size; var high := tan(deg_to_rad(c.fov) / 2.0); var q := (m * 2.0 - vs) / vs.y * high
	return (c.global_basis * Vector3(q.x + c.frustum_offset.x / c.near, c.frustum_offset.y / c.near - q.y, -1.0)).normalized()

## Lifts the carton nearest to x off the belt and says where it was; null if there is none within reach.
func take_fries(x: float, reach: float) -> Variant:
	var best := -1
	for i in _fries.size(): if _fries[i] != null and absf(_fries[i].x - x) < reach: best = i; reach = absf(_fries[i].x - x)
	if best < 0: return null
	var at: Vector3 = _fries[best]; _fries[best] = null; _lifted[best] = 0.0; return at

func _belt(dt: float) -> void:
	var pr := Game.eff("peel")
	var act := [pr > 0.0, pr > 0.0 or Game.backlog > 0.5 and not Game.hands.fry, not Game.hands.fry and (Game.income_avg > 0.01 or pr > 0.0)]
	if Game.at_cap(): act = [false, false, false]
	belt_phase = fmod(belt_phase + dt * (0.55 + 0.16 * log(1.0 + pr)), 1000.0)
	var ranges := [[-5.0, -1.55], [-1.55, 5.0 if Game.hands.fry else 1.55], [1.55, 5.0]]      # with nobody frying the potatoes ride on to the counter fryer
	_fries.resize(14); _fries.fill(null)
	for k in 3:
		var a: float = ranges[k][0]
		var len_: float = ranges[k][1] - a
		var n := clampi(int(2.0 + log(1.0 + pr) * 1.5), 2, 10)
		for i in 14:
			if i >= n or not act[k]:
				belts[k].set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.001), Vector3(0, -5, 0)))
				continue
			var q := fposmod(belt_phase / len_ + float(i) / n, 1.0)
			var sc := maxf(0.01, minf(1.0, minf(q, 1.0 - q) * 12.0) * 1.2)
			if k == 2 and i in _lifted:      # its place on the belt stays empty until the next one comes in at the start
				if q >= _lifted[i]: _lifted[i] = q; sc = 0.001
				else: _lifted.erase(i)
			if k == 2 and sc > 1.0: _fries[i] = Vector3(a + q * len_, 0.37, BELT_Z + sin(i * 4.7) * 0.1)
			belts[k].set_instance_transform(i, Transform3D(Basis(Vector3.UP, i * 2.1 if k < 2 else 0.0).scaled(Vector3.ONE * sc), Vector3(a + q * len_, 0.37, BELT_Z + sin(i * 4.7) * 0.1)))
