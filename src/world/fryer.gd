class_name Fryer extends Node3D
## The twin fryer and the serving ledge beside it. Game decides what is in which basket and for how long; this shows it: a peeled
## potato leaps off the board, is cut into sticks in the air, drops into a basket, fries, and is tipped into cartons on the ledge.
## Fryer, ledge and oil stand in models/table.glb; the baskets, sticks and cartons that move come from models/fryer.glb (tools/fryer.py).

const AT := Vector3(4.27, 0.5, 2.84)       # as FRYER, LEDGE and TOP in tools/fryer.py
const LEDGE := Vector3(6.60, 1.032, 2.84)
const WIDE := 2.54
const TANKS := [Vector3(-0.455, 0.985, 0.10), Vector3(0.455, 0.985, 0.10)]   # middle of a basket's rim while it is down
const HANG := Vector3(0, 0.29, -0.035)     # from there up to the rail it drains on
const POUR := Vector3(1.50, 1.88, -0.12)
const STICKS := 58
const THIN := 0.72         # they are cut finer than the stick in the model
const CUT := 0.34          # seconds after leaving the board
const LAND := 0.74
const LIFT := 0.95         # a basket comes up this long before Game counts it as done
const ROOM := 17           # cartons on the ledge, as in Game.SHELF

var hero: Hero
var cam: Camera3D
var table: Table
var paused := false
var heat := 0.0            # how much is frying, for the sound
var _tanks: Array = []
var _air: Array = []       # potatoes and sticks on their way
var _spare: Array = []     # sticks not in use
var _rest: Array[Transform3D] = []
var _cells: Array = []     # where each stick sits in the potato: y, z, half length (all in potato radii)
var _shelf: Array = []
var _pop_t := 0.0
var _oil: ShaderMaterial
var _hit := [9.0, 9.0]
var _lamps: Array = []
var _stick: Mesh
var _t := 0.0

func _ready() -> void:
	position = AT
	var kit: Node = load("res://models/fryer.glb").instantiate()
	var part := func(n: String) -> Mesh: return (kit.find_child(n, true, false) as MeshInstance3D).mesh
	_stick = part.call("stick"); _pile()
	var wire := table._mat("metal", {"tone": Color("c0c5c5"), "worn": 0.32}); var grip := table._mat("plain", {"badge": "badge_c"})
	for i in 2:
		var n := Node3D.new(); add_child(n); n.position = TANKS[i] + HANG
		for p in [["wire", wire], ["grip", grip]]: var m := MeshInstance3D.new(); m.mesh = part.call(p[0]); m.material_override = p[1]; n.add_child(m)
		var loads := []
		for h in 2:
			var mi := _sticks(); n.add_child(mi); loads.append({"mi": mi, "on": false, "done": 0.0})
			for k in STICKS: mi.multimesh.set_instance_transform(k, _rest[k] if h == 0 else _rest[k].translated(Vector3(0, 0.03, 0)).rotated_local(Vector3.UP, 0.3))
		var spit := _drops(14, false); add_child(spit); spit.position = TANKS[i] + Vector3(0, -0.16, 0)
		var burst := _drops(26, true); add_child(burst); burst.position = spit.position
		var steam: CPUParticles3D = (get_parent() as World)._steam(); add_child(steam); steam.position = TANKS[i] + Vector3(0, 0.05, 0); steam.amount = 12; steam.lifetime = 1.7; steam.emission_sphere_radius = 0.3; steam.emitting = false; steam.gravity = Vector3(0.05, 0.5, 0); ((steam.mesh as QuadMesh).material as Material).render_priority = TrayKid.LAYER + 2      # it rises in front of the Tray Kid
		_tanks.append({"node": n, "state": 0, "t": 0.0, "loads": loads, "heat": 0.0, "spit": spit, "burst": burst, "steam": steam, "jolt": 0.0})
	for i in 6: _spare.append(_sticks()); (_spare[i] as Node3D).top_level = true; add_child(_spare[i])      # these work in the world's own coordinates
	var card := table._mat("carton", {"print_c": "carton_c"}); var crisp := table._mat("fries", {"crust_c": "fry_c", "crust_n": "fry_n"})
	for i in ROOM + 4:      # the last few are the ones being carried
		var c := Node3D.new()
		for p in [["pack_card", card], ["pack_fries", crisp]]: var m := MeshInstance3D.new(); m.mesh = part.call(p[0]); m.material_override = p[1]; c.add_child(m)
		add_child(c); c.top_level = true; c.visible = false; c.scale = Vector3.ONE * SIZE
		if i < ROOM: c.global_position = _slot(i); c.rotation.y = [0.12, -0.08, 0.05, -0.14, 0.10, -0.04, 0.09, -0.11, 0.06, 0.13, -0.07, 0.08, -0.10, 0.04, -0.06, 0.11, -0.09][i]
		_shelf.append(c)
	kit.free()
	_oil = table.parts.oil.material_override; _oil.set_shader_parameter("middle", Vector3(AT.x + TANKS[0].x, AT.x + TANKS[1].x, AT.z + TANKS[0].z))
	for i in 4:
		var m := StandardMaterial3D.new(); m.albedo_color = Color("2f6b3a") if i % 2 == 0 else Color("7a4a10"); m.roughness = 0.2; m.emission_enabled = true; m.emission = Color("46ff7a") if i % 2 == 0 else Color("ffa028"); m.emission_energy_multiplier = 0.0
		table.parts["lamp%d" % i].material_override = m; _lamps.append(m)
	Game.basket_in.connect(_on_in)

const SIZE := 0.84
func _slot(n: int) -> Vector3: return LEDGE + SLOTS[n]
const SLOTS := [Vector3(-0.15, 0, 0.45), Vector3(0.24, 0, 0.47), Vector3(-0.54, 0, 0.44), Vector3(-0.93, 0, 0.46), Vector3(0.63, 0, 0.45),       # three rows, the front one shares its place with the bell
	Vector3(-0.15, 0, 0.0), Vector3(0.25, 0, 0.02), Vector3(-0.53, 0, 0.01), Vector3(-0.93, 0, 0.0), Vector3(0.63, 0, 0.02), Vector3(1.02, 0, 0.0),
	Vector3(-0.15, 0, -0.45), Vector3(0.24, 0, -0.43), Vector3(-0.54, 0, -0.44), Vector3(-0.93, 0, -0.43), Vector3(0.62, 0, -0.44), Vector3(1.01, 0, -0.43)]

func _sticks() -> MultiMeshInstance3D:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; mm.mesh = _stick; mm.instance_count = STICKS
	for k in STICKS: mm.set_instance_custom_data(k, Color(fmod(k * 0.381 + 0.02, 1.0), fmod(k * 0.618, 1.0), fmod(k * 0.271, 1.0), 0))
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.material_override = table._mat("frying", {"crust_c": "fry_c", "crust_n": "fry_n"}); mi.visible = false; mi.custom_aabb = AABB(Vector3.ONE * -12, Vector3.ONE * 24); return mi

## How the sticks lie in a basket, and where in the potato each was.
func _pile() -> void:
	var r := RandomNumberGenerator.new(); r.seed = 11
	for k in STICKS:
		var j := k % 9; var lay := k / 9
		var yaw := r.randf_range(-0.42, 0.42) * (1.0 if lay % 2 else 0.7); var b := Basis(Vector3.UP, PI / 2 + yaw) * Basis(Vector3.BACK, r.randf_range(-0.16, 0.16)) * Basis(Vector3.RIGHT, r.randi_range(0, 3) * PI / 2 + r.randf_range(-0.3, 0.3))
		var w := 0.054 + 0.004 * lay; var ln := r.randf_range(0.72, 0.96); var side := 0.225 + 0.010 * lay - absf(sin(yaw)) * 0.3 * ln      # nothing sticks out through the wire
		_rest.append(Transform3D(b.scaled_local(Vector3(ln, THIN, THIN)), Vector3(clampf((j - 4) * w + r.randf_range(-0.012, 0.012), -side, side), -0.385 + lay * 0.047 + r.randf_range(-0.010, 0.010), r.randf_range(-1.0, 1.0) * (0.345 - 0.3 * ln))))
	var all := []
	for y in 9: for z in 9: var p := Vector2(y - 4, z - 4) / 4.5; if p.length() < 0.97: all.append([p.x, p.y, sqrt(1.0 - p.length_squared())])
	all.sort_custom(func(a, b): return a[2] > b[2]); _cells = all.slice(0, STICKS)
	while _cells.size() < STICKS: _cells.append(_cells[_cells.size() - 30])

func _drops(n: int, once: bool) -> CPUParticles3D:
	var p := CPUParticles3D.new(); var s := SphereMesh.new(); s.radius = 0.0075; s.height = 0.015; s.radial_segments = 6; s.rings = 3
	var m := StandardMaterial3D.new(); m.albedo_color = Color("ffc864"); m.roughness = 0.08; m.emission_enabled = true; m.emission = Color("7a4208"); s.material = m; p.mesh = s
	p.amount = n; p.lifetime = 0.55; p.one_shot = once; p.explosiveness = 0.92 if once else 0.0; p.emitting = false; p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; p.emission_box_extents = Vector3(0.26, 0.01, 0.34)
	p.direction = Vector3.UP; p.spread = 28 if once else 18; p.gravity = Vector3(0, -7.5, 0); p.initial_velocity_min = 1.2 if once else 0.7; p.initial_velocity_max = 2.7 if once else 1.5; p.scale_amount_min = 0.5; p.scale_amount_max = 1.2 if once else 0.8; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return p

# ------------------------------------------------------------------ what Game says
func _on_in(i: int, _n: float, id: String, by_hand: bool) -> void:
	var raw := Color.html(Data.SPUDS.get(id, Data.SPUDS.yukon)[5]); var ghost: Node3D = null; var from := Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.3), Vector3(4.9, 0.55, World.BELT_Z)); var r := Vector3(1.3, 0.9, 0.9)
	if by_hand and hero and is_instance_valid(hero.gone):
		ghost = hero.gone; hero.gone = null; from = ghost.global_transform; r = hero.gone_size
	elif not by_hand:           # one of the crew's, off the end of the belt
		var m := MeshInstance3D.new(); m.mesh = shape_of_belt(); m.material_override = PropMat.pick(m.mesh.surface_get_material(0), false); add_child(m); m.top_level = true; m.global_transform = from.scaled_local(Vector3.ONE * 6.0); ghost = m
	if ghost: ghost.top_level = true
	if _air.size() > 5 or _spare.is_empty():
		if ghost: ghost.queue_free()
		return
	var tk: Dictionary = _tanks[i]; var h := 0 if not tk.loads[0].on else 1; var mi: MultiMeshInstance3D = _spare.pop_back(); (mi.material_override as ShaderMaterial).set_shader_parameter("raw", raw); (mi.material_override as ShaderMaterial).set_shader_parameter("done", 0.0)
	_air.append({"in": true, "t": 0.0, "tank": i, "half": h, "mi": mi, "ghost": ghost, "from": from, "r": r, "raw": raw, "spin": Vector3(randf_range(-0.4, 0.4), randf_range(-0.6, 0.6), -1.0).normalized(), "cut": false, "small": not by_hand})

static var _belt_mesh: Mesh
static func shape_of_belt() -> Mesh:
	if _belt_mesh == null: var n: Node = load("res://models/item_peeled.glb").instantiate(); _belt_mesh = (n.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh; n.free()
	return _belt_mesh

## Give away n cartons: hides them on the ledge and says where they stood.
func take(n: int) -> Array:
	var out := []
	for i in ROOM:
		if out.size() < n and _shelf[i].visible and _shelf[i].scale.x > 0.3 * SIZE: _shelf[i].visible = false; out.append(_shelf[i].global_position)
	while out.size() < n: out.append(_slot(1) + Vector3(randf_range(-0.2, 0.2), 0.1, 0))
	return out
## A carton to put into somebody's hand.
func carton() -> Node3D:
	var c: Node3D = _shelf[ROOM].duplicate(); c.top_level = false; c.visible = true; return c

func progress() -> float:
	var k := 0.0
	for b in Game.baskets: if b[1] > 0.0: k = maxf(k, 1.0 - b[1] / Game.FRY_SECS)
	return k
func screen_pos() -> Vector2: return cam.unproject_position(AT + Vector3(0, 1.1, 0))

func _basket_at(m: Vector2) -> int:      # which basket the mouse is on, -1 for none
	for i in 2:
		var c := cam.unproject_position(AT + TANKS[i]); var w := c.distance_to(cam.unproject_position(AT + TANKS[i] + Vector3(0.46, 0, 0)))
		if absf(m.x - c.x) <= w and m.y >= c.y - w * 1.5 and m.y <= c.y + w * 2.2: return i
	return -1
func frying_at(m: Vector2) -> bool: var i := _basket_at(m); return i >= 0 and _tanks[i].state == 1      # it stands in front of the customers, so it gets the click (Crowd._over)

func _unhandled_input(e: InputEvent) -> void:      # a cook who shakes the basket gets golden fries sooner
	if paused or not (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT): return
	var i := _basket_at(e.position); if i < 0: return
	get_viewport().set_input_as_handled(); var tk: Dictionary = _tanks[i]
	if tk.state == 1 and Game.baskets[i][1] > LIFT + 0.05: Game.baskets[i][1] = maxf(LIFT, Game.baskets[i][1] - 0.4); tk.jolt = 1.0; _hit[i] = 0.0; Sfx.play("rattle", randf_range(1.0, 1.15), -7)

# ------------------------------------------------------------------ every frame
func _process(dt: float) -> void:
	_t += dt; heat = 0.0
	for i in 2: _tank(i, dt); heat += _tanks[i].heat
	for a in _air.duplicate(): if _fly(a, dt): _air.erase(a)
	_stock(dt)
	_oil.set_shader_parameter("boil", Vector2(_tanks[0].heat, _tanks[1].heat)); _oil.set_shader_parameter("hit", Vector2(_hit[0], _hit[1]))

func _tank(i: int, dt: float) -> void:
	var tk: Dictionary = _tanks[i]; var n: Node3D = tk.node; var left: float = Game.baskets[i][1]; tk.t += dt; _hit[i] += dt; var t: float = tk.t
	match tk.state:
		0:      # on the rail
			n.position = n.position.lerp(TANKS[i] + HANG, 1.0 - exp(-dt * 16.0)); n.rotation = n.rotation.lerp(Vector3.ZERO, 1.0 - exp(-dt * 16.0))
		1:      # down it goes, and stays until golden
			var k := clampf(t / 0.13, 0.0, 1.0); tk.jolt = maxf(0.0, tk.jolt - dt * 4.0); var j: float = tk.jolt
			n.position = TANKS[i] + HANG * (1.0 - k * k) + Vector3(sin(_t * 61.0) * 0.022 * j, absf(sin(_t * 24.0)) * 0.05 * j + sin(_t * 21.0 + i) * 0.0025, 0); n.rotation = Vector3(0, 0, sin(_t * 47.0) * 0.03 * j)
			for l in tk.loads:
				if not l.on: continue
				l.done = minf(1.0, l.done + dt * (1.0 - l.done) / maxf(0.02, left - LIFT)); var m: ShaderMaterial = l.mi.material_override; m.set_shader_parameter("done", l.done); m.set_shader_parameter("boil", 1.0)
			if left <= LIFT and t > 0.2 and not _air.any(func(a): return a["in"] and a.tank == i): tk.state = 2; tk.t = 0.0; Sfx.play("rattle", randf_range(0.92, 1.04), -6)
		2:      # up, two shakes, over to the ledge, tip
			for l in tk.loads: l.mi.material_override.set_shader_parameter("boil", 0.0)
			var up := smoothstep(0.0, 0.20, t); var sh := smoothstep(0.14, 0.2, t) * smoothstep(0.50, 0.42, t); var go := smoothstep(0.44, 0.70, t); var tip := smoothstep(0.52, 0.74, t)
			n.position = (TANKS[i] + Vector3(sin(t * 52.0) * 0.035 * sh, 0.66 * up + sin(t * 40.0) * 0.03 * sh, 0)).lerp(POUR, go); n.rotation = Vector3(0, 0, -2.0 * tip + sin(t * 52.0) * 0.05 * sh)
			if t > 0.56:
				for l in tk.loads:
					if l.on: l.on = false; l.mi.visible = false; _tip(i, l)
			if t > 0.86: tk.state = 0
	var goal := 0.0
	if tk.state == 1 and t > 0.08: goal = 0.72 + 0.65 * exp(-t * 2.2) - 0.25 * smoothstep(1.6, LIFT, left)
	tk.heat = move_toward(tk.heat, goal, dt * (9.0 if goal > tk.heat else 1.6)); tk.spit.emitting = tk.heat > 0.4; tk.steam.emitting = tk.heat > 0.15
	(_lamps[i * 2] as StandardMaterial3D).emission_energy_multiplier = 0.25 if tk.heat > 0.3 else 1.6; (_lamps[i * 2 + 1] as StandardMaterial3D).emission_energy_multiplier = 2.0 if tk.heat > 0.3 else 0.1

func _give_back(mi: MultiMeshInstance3D) -> void: mi.visible = false; _spare.append(mi)

func _tip(i: int, l: Dictionary) -> void:
	if _spare.is_empty(): return
	var mi: MultiMeshInstance3D = _spare.pop_back(); var m: ShaderMaterial = mi.material_override; m.set_shader_parameter("raw", l.mi.material_override.get_shader_parameter("raw")); m.set_shader_parameter("done", 1.0); m.set_shader_parameter("boil", 0.0)
	var from := []; var g: Transform3D = _tanks[i].node.global_transform
	for k in STICKS: from.append(g * l.mi.multimesh.get_instance_transform(k))
	var to := 0
	for q in ROOM: if not _shelf[q].visible: to = q; break
	_air.append({"in": false, "t": 0.0, "mi": mi, "from": from, "to": _slot(to) + Vector3(0, 0.30, 0)})

## One bunch in the air. True when it has arrived.
func _fly(a: Dictionary, dt: float) -> bool:
	a.t += dt; var t: float = a.t; var mm: MultiMesh = a.mi.multimesh
	if not a["in"]:             # out of the basket, into a carton
		a.mi.visible = true
		for k in STICKS:
			var u := clampf((t - 0.10 * fmod(k * 0.618, 1.0)) / 0.27, 0.0, 1.0); var f: Transform3D = a.from[k]; var p: Vector3 = f.origin.lerp(a.to, u); p.y += 0.42 * u * (1.0 - u) * 2.0 - 0.10 * u * u
			mm.set_instance_transform(k, Transform3D(f.basis.rotated(Vector3.BACK, u * 1.4).scaled(Vector3.ONE * maxf(0.001, (1.0 - 0.45 * u) * (1.0 - smoothstep(0.86, 1.0, u)))), p))
		if t > 0.38: _give_back(a.mi); return true
		return false
	var tk: Dictionary = _tanks[a.tank]; var mouth: Vector3 = AT + TANKS[a.tank] + HANG + Vector3(0, 0.34, 0); var s: Vector3 = a.from.origin
	var u := clampf(t / (LAND - 0.12), 0.0, 1.0); var c := Vector3(lerpf(s.x, mouth.x, 0.45), maxf(s.y, mouth.y) + (1.75 if not a.small else 0.9), lerpf(s.z, mouth.z, 0.5)); var at := s.lerp(c, u).lerp(c.lerp(mouth, u), u)
	var sz: float = a.from.basis.get_scale().x * lerpf(1.0, 0.47 if not a.small else 1.0, smoothstep(0.0, CUT, t)); var turn: Basis = Basis(a.spin, 4.2 * smoothstep(0.0, LAND, t) * (1.0 if not a.small else 0.6)) * (a.from.basis as Basis).orthonormalized()
	if t < CUT:
		if a.ghost: var q: float = sz * (6.0 if a.small else 1.0) * (1.0 + 0.10 * sin(minf(1.0, t / 0.12) * PI)); a.ghost.global_transform = Transform3D(turn.scaled(Vector3.ONE * q), at)
		return false
	if not a.cut:
		a.cut = true; a.mi.visible = true; Sfx.play("slice", randf_range(0.94, 1.08), -5)
		if a.ghost: a.ghost.queue_free(); a.ghost = null
	var open := smoothstep(CUT, LAND, t); var g: Transform3D = tk.node.global_transform; var qa := turn.get_rotation_quaternion(); var all := true
	for k in STICKS:
		var d: Array = _cells[k]; var w := clampf((t - CUT - 0.10 * fmod(k * 0.618, 1.0)) / 0.30, 0.0, 1.0); all = all and w >= 1.0; w *= w
		var r: Vector3 = a.r * sz; var off := qa * Vector3((fmod(k * 0.417, 1.0) - 0.5) * 0.22 * open, d[0] * r.y * (1.0 + 0.55 * open), d[1] * r.z * (1.0 + 0.55 * open)); var rest: Transform3D = g * (tk.loads[a.half].mi.multimesh.get_instance_transform(k) as Transform3D)
		var th := lerpf(r.y / 4.5 / 0.082 * 0.93, THIN, w); var ln := lerpf(r.x * d[2] * 2.0 / 0.60, 1.0, w)
		mm.set_instance_transform(k, Transform3D(Basis(qa.slerp(rest.basis.get_rotation_quaternion(), w)).scaled_local(Vector3(ln, th, th)), (at + off).lerp(rest.origin, w)))
	if not all: return false
	_give_back(a.mi); var l: Dictionary = tk.loads[a.half]; l.on = true; l.done = 0.0; l.mi.visible = true; var m: ShaderMaterial = l.mi.material_override; m.set_shader_parameter("raw", a.raw); m.set_shader_parameter("done", 0.0)
	if tk.state != 1: tk.state = 1; tk.t = 0.0
	_hit[a.tank] = -0.10; tk.burst.restart(); tk.burst.emitting = true; Sfx.play("plunge", randf_range(0.93, 1.07), -4)
	return true

## The ledge holds what Game.fries says: new cartons drop in, sold ones are gone already.
func _stock(dt: float) -> void:
	var n := mini(ROOM, int(Game.fries + 0.001)) if Game.hands.sell else mini(ROOM, Game.rack.size()); var on := 0; _pop_t -= dt
	for i in ROOM: on += int(_shelf[i].visible)
	if on < n and _pop_t <= 0.0:
		for i in ROOM:
			if _shelf[i].visible: continue
			var c: Node3D = _shelf[i]; c.visible = true; _pop_t = 0.07; c.global_position = _slot(i) + Vector3(0, 0.16, 0); c.scale = Vector3.ONE * SIZE * 0.3; Sfx.play("pack", randf_range(0.92, 1.1), -9, 0.05)
			var tw := c.create_tween(); tw.tween_property(c, "scale", Vector3(0.94, 1.1, 0.94) * SIZE, 0.09); tw.parallel().tween_property(c, "global_position", _slot(i), 0.13).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
			tw.tween_property(c, "scale", Vector3(1.10, 0.88, 1.10) * SIZE, 0.05); tw.tween_property(c, "scale", Vector3.ONE * SIZE, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT); break
	elif on > n:
		for i in range(ROOM - 1, -1, -1): if _shelf[i].visible: _shelf[i].visible = false; break
