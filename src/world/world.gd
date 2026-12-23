class_name World extends Node3D
## Stage, camera, lights, locations, machines, conveyor and flying golden potatoes. Reads Game, never changes the economy
## except through Game.catch_golden().

signal golden_caught(text: String, pos: Vector2)

const ROWS := 4
const LOOK := [ # sky top, horizon, ground, stars, sun colour, sun energy, ambient colour, ambient energy, terrace colour, trim, sun rotation
	["8ec5e8", "f3e6c8", "caa06a", 0.0, "ffe6c0", 1.15, "ffe9cf", 0.62, "d8a468", "a8733f", Vector3(-52, 34, 0)],
	["3f9fe6", "d9f0fb", "7cb850", 0.0, "fff2d0", 1.45, "cfe6ff", 0.60, "c99a5c", "8a5c30", Vector3(-48, -36, 0)],
	["f3d9b0", "ffe9cc", "d9b98c", 0.0, "ffdcb8", 1.05, "ffe2cf", 0.62, "e9e2d6", "c23b3f", Vector3(-55, 28, 0)],
	["90a6b2", "c5d2d6", "8a8a84", 0.0, "ffeccc", 1.10, "cfdbe6", 0.58, "8d959c", "e6b024", Vector3(-54, -30, 0)],
	["140f33", "5a3479", "2a2342", 0.7, "ffd9c4", 1.0, "c3b2ea", 0.62, "4a4478", "ff5fa2", Vector3(-50, 36, 0)],
	["05040f", "1a1533", "77738a", 1.0, "fff6e6", 1.60, "8d8fd0", 0.42, "a8a4b8", "36d1c0", Vector3(-38, -48, 0)],
	["ee9a3c", "ffd98c", "f2b75e", 0.15, "ffe2ae", 0.95, "ffd9a0", 0.46, "e9c98f", "d7263d", Vector3(-50, 30, 0)],
]

var cam: Camera3D
var hero: Hero
var anim := PropAnim.new()
var env_anim := PropAnim.new()
var env: Environment
var sky: ShaderMaterial
var sun: DirectionalLight3D
var fill: OmniLight3D
var env_node: Node3D
var era := -1
var slots := {}             # building id -> {root, model, count label, base, pedestal, steam}
var terraces: Array[MeshInstance3D] = []
var belts: Array = []
var belt_phase := 0.0
var flyers: Array = []
var shake := 0.0
var cam_base: Transform3D
var t := 0.0
var coins: CPUParticles3D
var confetti: CPUParticles3D
var final_mode := 0.0

func _ready() -> void:
	cam = Camera3D.new(); cam.fov = 47; add_child(cam); cam.position = Vector3(0.64, 4.5, 9.6); cam.look_at(Vector3(0.64, 1.45, 0.0)); cam_base = cam.transform; cam.current = true; cam.far = 120
	var we := WorldEnvironment.new(); env = Environment.new(); we.environment = env; add_child(we)
	sky = ShaderMaterial.new(); sky.shader = load("res://shaders/sky.gdshader"); var s := Sky.new(); s.sky_material = sky; s.radiance_size = Sky.RADIANCE_SIZE_64; s.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	env.background_mode = Environment.BG_SKY; env.sky = s; env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.tonemap_mode = Environment.TONE_MAPPER_FILMIC; env.tonemap_white = 1.6
	env.glow_enabled = true; env.glow_intensity = 0.55; env.glow_strength = 0.9; env.glow_hdr_threshold = 1.05; env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT; env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.adjustment_enabled = true; env.adjustment_saturation = 1.12; env.adjustment_contrast = 1.04
	sun = DirectionalLight3D.new(); sun.shadow_enabled = true; sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL; sun.directional_shadow_max_distance = 26; sun.shadow_blur = 1.4; add_child(sun)
	fill = OmniLight3D.new(); fill.position = Vector3(-1.2, 3.6, 6.4); fill.omni_range = 7; fill.light_energy = 1.1; fill.light_color = Color("fff1d8"); add_child(fill)
	_build_stage()
	hero = Hero.new(); hero.cam = cam; hero.position = Vector3(0, 1.36, 4.0); add_child(hero)
	Game.bought.connect(func(k, id): if k == "building": refresh(id, true) else: refresh_all())
	Game.prestiged.connect(func(_g): refresh_all(); hero.next(Game.pick_spud()))
	Game.reset_done.connect(func(): set_era(Game.era); refresh_all(); hero.enabled = true; hero.body.visible = true; hero.next(Game.pick_spud()))
	Game.golden_spawn.connect(spawn_golden)
	Game.final_ready.connect(func(): hero.next("last"))
	set_era(Game.era); refresh_all(); apply_quality()

func _mat(c: Color, r := 0.7, m := 0.0) -> StandardMaterial3D:
	var x := StandardMaterial3D.new(); x.albedo_color = c; x.roughness = r; x.metallic = m; return x

func slot_pos(id: String) -> Vector3:
	var k: String = Data.BUILDINGS[id][0]; var i := Game.of_kind(k).find(id); var row := i / 2; var col := i % 2; var zone := Data.KINDS.find(k)
	var sp := 1.31 * (1.0 + 0.145 * row); var x := (-2.5 + zone * 2 + col) * sp + (zone - 1) * 0.14 * (1 + row)
	if i == 6 and k != "peel": x += 0.5 * sp   # a lone last machine sits centred
	return Vector3(x, 0.32 + row * 0.72, -0.9 - row * 2.15)

func _build_stage() -> void:
	for r in ROWS:
		var m := MeshInstance3D.new(); var b := BoxMesh.new(); var h := 0.32 + r * 0.72; b.size = Vector3(9.6 + r * 1.55, h, 2.15); m.mesh = b; m.position = Vector3(0, h / 2, -0.9 - r * 2.15); add_child(m); terraces.append(m)
		m.visible = r == 0
		var tr := MeshInstance3D.new(); tr.visible = r == 0; var tb := BoxMesh.new(); tb.size = Vector3(b.size.x + 0.04, 0.07, 0.07); tr.mesh = tb; tr.position = Vector3(0, h - 0.02, m.position.z + 1.075); add_child(tr); terraces.append(tr)
	for z in 3:
		var l := Label3D.new(); l.text = ["PEEL", "FRY", "SELL"][z]; l.font = load("res://fonts/FiraSansCondensed-Heavy.otf"); l.font_size = 72; l.pixel_size = 0.0034; l.outline_size = 18; l.modulate = Color("ffe9b8"); l.outline_modulate = Color("4a2413")
		l.position = Vector3((z - 1) * 2.75, 0.33, 1.13); add_child(l)
	var table: Node3D = load("res://models/table.glb").instantiate(); table.position = Vector3(0, -0.5, 4.1); add_child(table)
	var board: Node3D = load("res://models/board.glb").instantiate(); board.position = Vector3(0, 0.5, 4.15); add_child(board)
	var bowl: Node3D = load("res://models/bowl.glb").instantiate(); bowl.position = Vector3(-2.35, 0.5, 3.7); bowl.scale = Vector3.ONE * 0.95; add_child(bowl)
	for i in 6: var sp: Node3D = load("res://models/item_peeled.glb").instantiate(); sp.scale = Vector3.ONE * 1.5; sp.position = Vector3(-2.35 + cos(i * 1.05) * 0.26 * float(i > 0), 0.74 + 0.1 * float(i == 0), 3.7 + sin(i * 1.05) * 0.26 * float(i > 0)); sp.rotation.y = i; add_child(sp)
	var car: Node3D = load("res://models/carton.glb").instantiate(); car.position = Vector3(2.05, 0.5, 3.55); car.scale = Vector3.ONE * 1.15; car.rotation.y = -0.3; add_child(car)
	# conveyor
	var belt := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(10.2, 0.16, 0.66); belt.mesh = bm; belt.material_override = _mat(Color("2b2831"), 0.8); belt.position = Vector3(0, 0.3, 0.72); add_child(belt)
	for s in [-1, 1]: var rail := MeshInstance3D.new(); var rm := BoxMesh.new(); rm.size = Vector3(10.3, 0.2, 0.06); rail.mesh = rm; rail.material_override = _mat(Color("d7263d"), 0.4); rail.position = Vector3(0, 0.31, 0.72 + s * 0.36); add_child(rail)
	for i in 6: var leg := MeshInstance3D.new(); var lm := BoxMesh.new(); lm.size = Vector3(0.12, 0.3, 0.5); leg.mesh = lm; leg.material_override = _mat(Color("55555f"), 0.5, 0.5); leg.position = Vector3(-4.7 + i * 1.88, 0.1, 0.72); add_child(leg)
	for f in ["item_raw", "item_peeled", "item_fries"]:
		var src: Node = load("res://models/%s.glb" % f).instantiate(); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = (src.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh; mm.instance_count = 14; src.free()
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; add_child(mi); belts.append(mm)
	coins = _coin_particles(); add_child(coins); coins.position = Vector3(3.4, 1.0, 0.8)
	confetti = CPUParticles3D.new(); var cb := BoxMesh.new(); cb.size = Vector3(0.09, 0.012, 0.06); var cm := StandardMaterial3D.new(); cm.vertex_color_use_as_albedo = true; cb.material = cm; confetti.mesh = cb; confetti.amount = 220; confetti.lifetime = 4.0; confetti.one_shot = true; confetti.explosiveness = 0.8; confetti.emitting = false
	confetti.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; confetti.emission_box_extents = Vector3(6, 0.4, 2); confetti.position = Vector3(0, 7.5, 1); confetti.gravity = Vector3(0, -2.6, 0); confetti.initial_velocity_max = 1.5; confetti.angular_velocity_max = 400; confetti.particle_flag_rotate_y = true
	var g := Gradient.new(); g.offsets = [0.0, 0.25, 0.5, 0.75, 1.0]; g.colors = [Color("d7263d"), Color("ffc02e"), Color("fff1d0"), Color("5fae4b"), Color("3e8ed0")]; confetti.color_initial_ramp = g; add_child(confetti)
	for id in Data.BUILDINGS: _make_slot(id)

func _coin_particles() -> CPUParticles3D:
	var p := CPUParticles3D.new(); var c := CylinderMesh.new(); c.top_radius = 0.09; c.bottom_radius = 0.09; c.height = 0.03; c.radial_segments = 14; c.rings = 1; var m := _mat(Color("ffc93c"), 0.3, 0.7); m.emission_enabled = true; m.emission = Color("c98a10"); m.emission_energy_multiplier = 0.5; c.material = m
	p.mesh = c; p.amount = 16; p.lifetime = 0.9; p.direction = Vector3(-0.15, 1, 0.2); p.spread = 24; p.initial_velocity_min = 3.0; p.initial_velocity_max = 4.6; p.gravity = Vector3(0, -9.5, 0); p.angle_max = 360; p.angular_velocity_max = 600; p.particle_flag_rotate_y = true; p.emitting = false
	return p

func _make_slot(id: String) -> void:
	var root := Node3D.new(); root.position = slot_pos(id); add_child(root); root.visible = false; root.scale = Vector3.ONE * (0.98 + 0.13 * (Game.of_kind(Data.BUILDINGS[id][0]).find(id) / 2))
	var ped := MeshInstance3D.new(); var cy := CylinderMesh.new(); cy.top_radius = 0.72; cy.bottom_radius = 0.78; cy.height = 0.08; cy.radial_segments = 36; ped.mesh = cy; ped.position.y = 0.02; ped.material_override = _mat(Color("8a7a6a")); root.add_child(ped)
	var l := Label3D.new(); l.font = load("res://fonts/FiraSansCondensed-Heavy.otf"); l.font_size = 64; l.pixel_size = 0.0042; l.outline_size = 18; l.billboard = BaseMaterial3D.BILLBOARD_ENABLED; l.no_depth_test = true; l.render_priority = 5; l.outline_render_priority = 4; l.outline_modulate = Color("3b2314"); l.position = Vector3(0.52, 0.2, 0.72); root.add_child(l)
	slots[id] = {"root": root, "label": l, "ped": ped, "model": null, "steam": null, "tier": -1}

func refresh_all() -> void:
	for r in range(1, ROWS):
		if not Data.BUILDINGS.keys().any(func(id): return Game.owned[id] > 0 and Game.of_kind(Data.BUILDINGS[id][0]).find(id) / 2 == r):
			for i in [r * 2, r * 2 + 1]: terraces[i].visible = false
	for id in Data.BUILDINGS: refresh(id, false)
func refresh(id: String, pop: bool) -> void:
	var s: Dictionary = slots[id]; var n: int = Game.owned[id]; var root: Node3D = s.root
	root.visible = n > 0
	if n == 0: return
	var row := Game.of_kind(Data.BUILDINGS[id][0]).find(id) / 2
	if not terraces[row * 2].visible:   # the bleachers rise as the business grows
		for i in [row * 2, row * 2 + 1]:
			terraces[i].visible = true; var y: float = terraces[i].position.y; terraces[i].position.y = y - 1.6
			create_tween().tween_property(terraces[i], "position:y", y, 0.7).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	if s.model == null:
		var m: Node3D = load("res://models/%s.glb" % id).instantiate(); m.position.y = 0.06; root.add_child(m); s.model = m; anim.add(m, randf() * 5.0)
		if Data.BUILDINGS[id][0] == "fry": s.steam = _steam(); root.add_child(s.steam)
	s.label.text = "×%d" % n
	var tier := 0
	for k in 4: if Game.has("%s_%d" % [id, k]): tier += 1
	if tier != s.tier:
		s.tier = tier; var c: Color = [Color("8a7a6a"), Color("c07a3e"), Color("cfd6de"), Color("ffc93c"), Color("b06cff")][tier]
		var m := _mat(c, 0.35 if tier else 0.7, 0.55 if tier else 0.0)
		if tier >= 3: m.emission_enabled = true; m.emission = c; m.emission_energy_multiplier = 0.35 if tier == 3 else 1.2
		s.ped.material_override = m
	if pop:
		var tw := create_tween(); s.model.scale = Vector3(1.22, 0.72, 1.22) if n > 1 else Vector3(0.1, 0.1, 0.1)
		tw.tween_property(s.model, "scale", Vector3.ONE, 0.45).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)

func _steam() -> CPUParticles3D:
	var p := CPUParticles3D.new(); var sm := SphereMesh.new(); sm.radius = 0.1; sm.height = 0.2; sm.radial_segments = 10; sm.rings = 5
	var m := StandardMaterial3D.new(); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.albedo_color = Color(1, 1, 1, 0.16); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.vertex_color_use_as_albedo = true; sm.material = m
	p.mesh = sm; p.amount = 7; p.lifetime = 1.8; p.position = Vector3(0, 1.15, 0); p.direction = Vector3.UP; p.spread = 12; p.gravity = Vector3(0, 0.3, 0); p.initial_velocity_min = 0.35; p.initial_velocity_max = 0.7; p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE; p.emission_sphere_radius = 0.22
	var c := Curve.new(); c.add_point(Vector2(0, 0.4)); c.add_point(Vector2(0.4, 1.0)); c.add_point(Vector2(1, 0.0)); p.scale_amount_curve = c; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return p

# ------------------------------------------------------------------ locations
func set_era(e: int) -> void:
	if e == era: return
	era = e
	if env_node: env_anim.parts.clear(); env_node.queue_free()
	env_node = load("res://models/%s.glb" % Data.ERAS[e].model).instantiate(); add_child(env_node); env_anim.add(env_node)
	var l: Array = LOOK[e]
	sky.set_shader_parameter("top", Color.html(l[0])); sky.set_shader_parameter("horizon", Color.html(l[1])); sky.set_shader_parameter("ground", Color.html(l[2])); sky.set_shader_parameter("stars", l[3])
	sun.light_color = Color.html(l[4]); sun.light_energy = l[5]; env.ambient_light_color = Color.html(l[6]); env.ambient_light_energy = l[7]; sun.rotation_degrees = l[10]
	for i in terraces.size(): terraces[i].material_override = _mat(Color.html(l[8] if i % 2 == 0 else l[9]), 0.75)
	if e + 1 < Data.ERAS.size(): ResourceLoader.load_threaded_request("res://models/%s.glb" % Data.ERAS[e + 1].model)
	Sfx.music("finale" if Game.at_cap() else Data.ERAS[e].music)

func apply_quality() -> void:
	var q: int = Game.settings.quality; var vp := get_viewport()
	vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][q]; vp.scaling_3d_scale = [0.7, 1.0, 1.0][q]
	env.glow_enabled = q >= 1; sun.shadow_enabled = q >= 1
	RenderingServer.directional_shadow_atlas_set_size([1024, 2048, 4096][q], true)

# ------------------------------------------------------------------ golden potatoes
func spawn_golden() -> void:
	var n: Node3D = load("res://models/golden_spud.glb").instantiate(); add_child(n); var dir := 1.0 if randf() < 0.5 else -1.0
	var li := OmniLight3D.new(); li.light_color = Color("ffd257"); li.light_energy = 2.0; li.omni_range = 3.0; n.add_child(li)
	flyers.append({"n": n, "t": 0.0, "dir": dir, "y": randf_range(2.9, 3.5)}); Sfx.play("golden", 0.8, -8)
func _input(e: InputEvent) -> void:
	if flyers.is_empty() or not (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT): return
	for f in flyers:
		var p := cam.unproject_position(f.n.global_position)
		if p.distance_to(e.position) < 72.0:
			f.n.queue_free(); flyers.erase(f); get_viewport().set_input_as_handled(); Sfx.play("golden"); shake = 0.5; golden_caught.emit(Game.catch_golden(), p); return

func celebrate() -> void: confetti.restart(); confetti.emitting = true

func _process(dt: float) -> void:
	t += dt
	var busy: float = 1.0 + 0.8 * float(Game.buff("turbo") or Game.buff("peelstorm")) if not Game.at_cap() else 0.0
	anim.update(t if busy == 1.0 else t * 1.0, busy) if busy != 1.8 else anim.update(t, 1.8)
	env_anim.update(t, 0.35)
	for f in flyers.duplicate():
		f.t += dt; var k: float = f.t / 11.0; f.n.position = Vector3(f.dir * lerpf(-4.6, 4.6, k), f.y + sin(f.t * 2.3) * 0.35, 2.4); f.n.rotation = Vector3(sin(f.t) * 0.4, f.t * 2.4, 0.2)
		if k >= 1.0: f.n.queue_free(); flyers.erase(f)
	_belt(dt)
	var active := 0.0 if Game.income_avg <= 0.01 else clampf(log(1.0 + Game.income_avg) / 14.0 + 0.12, 0.1, 1.0)
	coins.emitting = fmod(t, 1.0) < active
	Sfx.loop_level(Sfx.sizzle, 0.0 if Game.eff("fry") <= 1.0 or Game.at_cap() else 0.10)
	shake = maxf(0.0, shake - dt * 1.8)
	final_mode = move_toward(final_mode, 1.0 if Game.at_cap() else 0.0, dt * 0.5)
	if final_mode > 0.0 or sun.light_energy != LOOK[era][5]: sun.light_energy = LOOK[era][5] * (1.0 - 0.8 * final_mode); env.ambient_light_energy = LOOK[era][7] * (1.0 - 0.6 * final_mode); fill.light_energy = 1.1 + 1.6 * final_mode
	var s := shake * shake * 0.12 * float(Game.settings.shake); var sway := Vector3(sin(t * 0.31) * 0.05, sin(t * 0.43) * 0.03, 0)
	var rows := 0.0
	for r in range(1, ROWS): rows += float(terraces[r * 2].visible)
	cam.fov = lerpf(cam.fov, 46.0 + rows * 3.4, 1.0 - exp(-dt * 1.5))   # pull back as the business grows
	cam.transform = cam_base; cam.position += sway + Vector3(randf_range(-s, s), randf_range(-s, s), 0) + Vector3(-0.1, -1.1, -1.9) * smoothstep(0.0, 1.0, final_mode) * 0.8

func _belt(dt: float) -> void:
	var pr := Game.eff("peel"); var act := [pr > 0.0, pr > 0.0 or Game.backlog > 0.5, Game.income_avg > 0.01]
	if Game.at_cap(): act = [false, false, false]
	belt_phase = fmod(belt_phase + dt * (0.55 + 0.16 * log(1.0 + pr)), 1000.0)
	var ranges := [[-5.0, -1.55], [-1.55, 1.55], [1.55, 5.0]]
	for k in 3:
		var a: float = ranges[k][0]; var len_: float = ranges[k][1] - a; var n := clampi(int(2.0 + log(1.0 + pr) * 1.5), 2, 10)
		for i in 14:
			if i >= n or not act[k]: belts[k].set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.001), Vector3(0, -5, 0))); continue
			var q := fposmod(belt_phase / len_ + float(i) / n, 1.0); var sc := minf(1.0, minf(q, 1.0 - q) * 12.0) * 1.25
			belts[k].set_instance_transform(i, Transform3D(Basis(Vector3.UP, i * 2.1 if k < 2 else 0.0).scaled(Vector3.ONE * maxf(0.01, sc)), Vector3(a + q * len_, 0.38, 0.72 + sin(i * 4.7) * 0.12)))
