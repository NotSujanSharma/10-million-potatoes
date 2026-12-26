class_name Crowd extends Node3D
## The customers: they walk in from the right, queue behind the counter, get their fries and leave with them. Serve them yourself:
## click the customer, the cartons, or hold the button down. The Tray Kid (waiter.gd) and the rest of the crew serve the same queue.
## Figures come from models/folk_*.glb (tools/people.py): body, head, eyes, arm_l, arm_r, leg_l, leg_r, each turning about its joint.

const SPOTS := [Vector3(6.62, 0, 1.18), Vector3(7.95, 0, 0.38), Vector3(9.1, 0, -0.7), Vector3(10.15, 0, -1.8), Vector3(11.1, 0, -2.9)]
const DOOR := Vector3(14.2, 0, -5.2)
const BIG := 1.2
const LANE := 1.52          # served customers walk off along the counter, in front of the queue
const REGULARS := [["farmer", 0], ["lady", 0], ["kid", 0], ["granny", 0], ["hiker", 0], ["raccoons", 0], ["dog", 0], ["viking", 1], ["baron", 1], ["mayor", 2], ["astronaut", 5], ["alien", 5]]     # and the location they first turn up in
const EVERY := 0.26         # holding the button serves this often

class Guest extends Node3D:
	var kind := ""
	var p := {}                 # part name -> node
	var rest := {}              # and where it was built
	var tall := 1.9
	var way: Array = []         # points still to walk to
	var face := 0.0             # which way to look when standing
	var speed := 2.4
	var stride := 3.5
	var cheat := 9.0            # never turns further from the camera than this
	var give := 0.0             # the right arm reaches out
	var step := 0.0
	var walk := 0.0             # 0 standing .. 1 walking
	var hop := 0.0
	var hold := 0.0             # arms up, carrying
	var want_hold := 0.0
	var beg := 0.0              # the fries are ready and so are they
	var shrug := 0.0
	var blink := 2.0
	var gaze := Vector2.ZERO
	var gaze_to := Vector2.ZERO
	var gaze_t := 0.0
	var t := 0.0
	var bag: Node3D

	func _init(k: String, dome: Material) -> void:
		kind = k; t = randf() * 9.0; speed = {"kid": 2.9, "granny": 2.1, "dog": 2.8}.get(k, 2.45); var m: Node3D = load("res://models/folk_%s.glb" % k).instantiate(); PropMat.apply(m); add_child(m); m.scale = Vector3.ONE * BIG
		for c in m.get_children(): p[String(c.name)] = c
		var built := {}; for n in p: built[n] = p[n].transform
		var into := func(n: String, to: String) -> void:
			if p.has(n) and p.has(to): p[n].owner = null; m.remove_child(p[n]); p[to].add_child(p[n]); p[n].transform = built[to].affine_inverse() * built[n]
		for n in ["head", "arm_l", "arm_r", "tail", "nod_mid"]: into.call(n, "body")
		for n in [["eyes", "head"], ["spiny_prop", "head"], ["tray", "arm_l"], ["skate_l", "leg_l"], ["skate_r", "leg_r"], ["sample", "tray"]]: into.call(n[0], n[1])
		for n in p: rest[n] = p[n].transform
		tall = {"kid": 1.62, "granny": 1.85, "mayor": 2.12, "viking": 2.12, "dog": 1.88, "raccoons": 1.92, "alien": 2.05}.get(k, 1.98) * BIG
		if dome and not k in ["astronaut", "alien"]:        # no air out there
			var g := MeshInstance3D.new(); var s := SphereMesh.new(); var r := 0.40 if k != "farmer" else 0.52; s.radius = r; s.height = r * 2.0; g.mesh = s; g.material_override = dome; g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; p.head.add_child(g); g.position = Vector3(0, 0.28 * (0.78 if k == "kid" else 1.0), 0.0)
	func there() -> bool: return way.is_empty()
	func turn(n: String, r: Vector3, shift := Vector3.ZERO) -> void:
		if p.has(n): var b: Transform3D = rest[n]; p[n].transform = Transform3D(b.basis * Basis.from_euler(r), b.origin + shift)
	func tick(dt: float) -> void:
		t += dt; var goal := 0.0; var turn_to := face
		if way.size() > 0:
			var d: Vector3 = way[0] - position; d.y = 0; var l := d.length(); var v := speed * (1.0 if way.size() > 1 else clampf(l * 3.4, 0.35, 1.0)); var s := minf(l, v * dt); goal = clampf(v / speed, 0.3, 1.0)
			if l < 0.03: way.pop_front()
			else: position += d / l * s; step += s * (stride if kind != "kid" else 4.6); turn_to = clampf(atan2(d.x, d.z), -cheat, cheat)
			if way.size() == 1 and l < 0.35: turn_to = lerp_angle(face, turn_to, l / 0.35)
		rotation.y = lerp_angle(rotation.y, turn_to, 1.0 - exp(-dt * 9.0)); walk = move_toward(walk, goal, dt * 6.0); hold = move_toward(hold, want_hold, dt * 7.0); hop = maxf(0.0, hop - dt * 1.7); shrug = maxf(0.0, shrug - dt * 1.6)
		# where the eyes go
		gaze_t -= dt
		if gaze_t <= 0.0: gaze_t = randf_range(0.9, 3.2); gaze_to = Vector2(randf_range(-0.55, 0.45), randf_range(-0.10, 0.14)) if randf() < 0.6 else Vector2.ZERO
		gaze = gaze.lerp(gaze_to * (1.0 - walk) * (1.0 - beg), 1.0 - exp(-dt * 7.0)); blink -= dt; if blink < -0.13: blink = randf_range(1.4, 4.8)
		var s1 := sin(step); var up := absf(cos(step)) * 0.045 * walk; var br := sin(t * 1.9) * (1.0 - walk); var j := 0.0; if hop > 0.0: j = absf(sin(hop * TAU)) * 0.20 * minf(1.0, hop * 2.0)
		if beg > 0.0 and hop <= 0.0: j = maxf(0.0, sin(t * 9.0)) * 0.035 * beg      # can hardly wait
		var lift := Vector3(0, up + j, 0); var lean := 0.05 * walk + 0.07 * beg
		turn("body", Vector3(lean, 0.06 * s1 * walk, 0.045 * s1 * walk + 0.012 * sin(t * 0.8) * (1.0 - walk)), lift); p.body.scale = Vector3(1.0 - br * 0.003, 1.0 + br * 0.006 - 0.05 * j, 1.0 + br * 0.006)
		turn("leg_l", Vector3(-0.62 * s1 * walk, 0, 0), lift + Vector3(0, maxf(0.0, cos(step)) * 0.05 * walk, 0)); turn("leg_r", Vector3(0.62 * s1 * walk, 0, 0), lift + Vector3(0, maxf(0.0, -cos(step)) * 0.05 * walk, 0))
		var swing := 0.55 * s1 * walk; var ex := beg * (0.55 + 0.18 * sin(t * 9.0)) + 1.5 * minf(1.0, hop * 2.2) * (1.0 - hold); var sh := sin(minf(1.0, shrug) * PI)
		turn("arm_l", Vector3(lerpf(swing - ex, -0.95, hold) - 0.35 * sh, 0, lerpf(0.02 + 0.25 * hop, -0.30, hold) + 0.35 * sh)); turn("arm_r", Vector3(lerpf(-swing - ex, -0.95, hold) - 0.35 * sh, 0, lerpf(-0.02 - 0.25 * hop, 0.30, hold) - 0.35 * sh))
		turn("head", Vector3(gaze.y - lean * 0.8 + 0.10 * hold * (1.0 - walk) + 0.03 * sin(step * 2.0) * walk, gaze.x, 0.16 * sh + 0.03 * sin(t * 0.7))); turn("eyes", Vector3.ZERO); if p.has("eyes"): p.eyes.scale.y = 0.08 if blink < 0.0 else 1.0
		if p.has("tail"): turn("tail", Vector3(0, 0, sin(t * (15.0 if beg > 0.3 or hop > 0.0 or hold > 0.5 else 4.0)) * (0.42 if kind == "dog" else 0.16)))
		if p.has("nod_mid"): turn("nod_mid", Vector3(0.05 * sin(t * 1.3), 0.5 * sin(t * 0.55) * (1.0 - beg), 0.10 * sin(t * 0.9)))
		if kind == "server":
			give = maxf(0.0, give - dt * 2.4); turn("arm_l", Vector3(0.04 * s1 * walk - lean, 0, 0.03 * sin(t * 1.1))); turn("tray", Vector3(0, 0, -0.045 * s1 * walk - 0.03 * sin(t * 1.1)))
			turn("arm_r", Vector3(-swing * 0.8 - 1.45 * sin(minf(1.0, give) * PI), 0, -0.05 + 0.25 * sin(minf(1.0, give) * PI)))
		if p.has("spiny_prop"): turn("spiny_prop", Vector3(0, t * (3.0 + 14.0 * walk + 22.0 * minf(1.0, hop)), 0))

var cam: Camera3D
var fryer: Fryer
var paused := false
var _q: Array[Guest] = []
var _gone: Array[Guest] = []
var _bags: Array = []         # cartons on their way into somebody's hands
var _held := -1.0
var _auto := 0.0
var _was := false
var _last: Vector3 = SPOTS[0] + Vector3(0, 2.4, 0)
var _recent: Array = []
var _coins: CPUParticles3D
var _dome: StandardMaterial3D
var _cast: Array = REGULARS.map(func(r): return load("res://models/folk_%s.glb" % r[0]))     # kept at hand, so a new face never makes the game stutter

func _ready() -> void:
	_dome = StandardMaterial3D.new(); _dome.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; _dome.albedo_color = Color(0.75, 0.9, 1.0, 0.13); _dome.roughness = 0.03; _dome.metallic_specular = 0.9; _dome.rim_enabled = true; _dome.rim = 1.0; _dome.rim_tint = 0.0
	_coins = (get_parent() as World)._coin_particles(); _coins.one_shot = true; _coins.emitting = false; _coins.amount = 9; _coins.explosiveness = 0.95; _coins.lifetime = 0.8; add_child(_coins)
	Game.served.connect(_on_served); Game.era_changed.connect(func(_e): _fill(true)); Game.reset_done.connect(func(): _fill(true)); _fill(true)

func _pick() -> String:
	var pool := REGULARS.filter(func(r): return r[1] <= Game.era and not r[0] in _recent).map(func(r): return r[0])
	if Game.era == 5: for k in ["astronaut", "alien"]: if not k in _recent: pool.append(k); pool.append(k)
	var k: String = pool.pick_random(); _recent.append(k); if _recent.size() > SPOTS.size(): _recent.pop_front()
	return k
func _face(i: int) -> float: return -0.50 if i == 0 else [-0.78, -0.86, -0.92, -0.9][i - 1] as float
func _come(i: int, now: bool) -> void:
	var g := Guest.new(_pick(), _dome if Game.era == 5 else null); add_child(g); _q.append(g); g.face = _face(i); g.position = SPOTS[i] if now else DOOR + Vector3(randf_range(0, 0.6), 0, 0); g.rotation.y = g.face
	if not now: g.way = [SPOTS[i] + _jig()]
func _jig() -> Vector3: return Vector3(randf_range(-0.05, 0.05), 0, randf_range(-0.05, 0.05))
## Everybody new: at the start and in a new location.
func _fill(now: bool) -> void:
	for g in _q + _gone: g.queue_free()
	_q.clear(); _gone.clear(); _recent.clear()
	for i in SPOTS.size(): _come(i, now)

func next_up() -> bool: return (Game.hands.sell or Game.can_serve()) and not _q.is_empty() and _q[0].position.distance_to(SPOTS[0]) < 0.35 and not Game.at_cap()
func front_ready() -> bool: return not _q.is_empty() and _q[0].there() and _q[0].get_meta("wait", 0.0) <= 0.0
func wish_pos() -> Vector2: return cam.unproject_position(_last)
func _head(g: Guest) -> Vector3: return g.position + Vector3(0, g.tall + 0.10, 0)

## You, handing over the next portion.
func sell() -> void:
	if paused or not next_up(): return
	if Game.can_serve(): Game.serve()
	elif _q[0].shrug <= 0.0: _q[0].shrug = 1.0; Sfx.play("flop", 1.25, -12)

func _on_served(n: float, _paid: float, tip: bool) -> void:
	hand_over(fryer.take(clampi(roundi(n), 1, 3) if Game.hands.sell else 1)[0]); Sfx.play("sale", randf_range(0.97, 1.05) * (1.12 if tip else 1.0), -3, 0.05)
	pay(16 if tip else 9)
func pay(n: int) -> void: _coins.position = SPOTS[0] + Vector3(-0.5, 1.5, 0.45); _coins.amount = n; _coins.restart(); _coins.emitting = true
func hand_over(from: Vector3, size := Fryer.SIZE) -> void:
	if _q.is_empty(): return
	var g: Guest = _q.pop_front(); _gone.append(g); g.beg = 0.0; g.hop = 1.0; g.want_hold = 1.0; var bag := fryer.carton(); add_child(bag); bag.position = from; bag.scale = Vector3.ONE * size; _bags.append([bag, g, from, 0.0, size])
	g.way = [g.position + Vector3(0.02, 0, 0.0), Vector3(7.45, 0, LANE), Vector3(9.9, 0, LANE + 0.05), Vector3(13.8, 0, LANE - 0.3)]; g.set_meta("wait", 0.55)
	for i in _q.size(): _q[i].face = _face(i); _q[i].way = [SPOTS[i] + _jig()]; _q[i].set_meta("wait", 0.10 + 0.13 * i)
	_come(_q.size(), false)

## The Tray Kid calls "Fries!", and whoever is not up yet looks over and hops.
func cheer(secs: float) -> void:
	await get_tree().create_timer(secs, false).timeout
	for i in range(1, _q.size()): if _q[i].there(): _q[i].hop = 0.5; _q[i].gaze_to = Vector2(-0.5, 0.0); _q[i].gaze_t = 1.6

func _over(at: Vector2) -> bool:      # the customer in front, their bubble, the cartons and the bell
	if fryer.frying_at(at): return false
	var foot := cam.unproject_position(SPOTS[0] + Vector3(0, 0.3, 0)); var top := wish_pos(); var w := absf(foot.y - top.y) * 0.24
	if Rect2(top.x - w, top.y - 100.0, w * 2.0, foot.y - top.y + 100.0).has_point(at): return true
	var a := cam.unproject_position(Fryer.LEDGE + Vector3(-0.86, 0.60, -0.64)); var b := cam.unproject_position(Fryer.LEDGE + Vector3(0.88, -0.45, 0.76)); return Rect2(a, b - a).has_point(at)
func _unhandled_input(e: InputEvent) -> void:
	if not (e is InputEventMouseButton) or e.button_index != MOUSE_BUTTON_LEFT: return
	if not e.pressed: _held = -1.0; return
	if paused or not (Game.hands.sell or Game.can_serve()) or Game.at_cap() or not _over(e.position): return
	get_viewport().set_input_as_handled(); _held = EVERY * 1.5; sell()

func _process(dt: float) -> void:
	if _held >= 0.0:
		if paused or not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT): _held = -1.0
		else:
			_held -= dt
			if _held < 0.0: _held = 0.0; if next_up() and Game.can_serve(): _held = EVERY; sell()
	var ready := next_up() and Game.can_serve()
	if ready and not _was: Sfx.play("ding", 1.0, -13, 1.5)
	_was = ready
	if not Game.hands.sell and not Game.at_cap():      # carts, trucks and drones send something over now and then; without a Tray Kid people help themselves to what you left
		_auto -= dt
		if _auto <= 0.0 and front_ready():
			if Game.owned.tray == 0 and Game.stale(): _auto = 0.9; Game.clear_counter(1); hand_over(fryer.take(1)[0]); pay(6)
			elif Game.income_avg > 0.01 and _from_crew() != Vector3.ZERO: _auto = clampf(3.4 - 0.35 * log(1.0 + Game.income_avg) / log(10.0), 1.3, 3.0); hand_over(_from_crew(), 0.5)
	for i in _q.size(): _q[i].beg = move_toward(_q[i].beg, 1.0 if i == 0 and ready else 0.0, dt * 4.0)
	for g in _q + _gone:
		var w: float = g.get_meta("wait", 0.0)
		if w > 0.0: g.set_meta("wait", w - dt); var keep := g.way; g.way = []; g.tick(dt); g.way = keep
		else: g.tick(dt)
	if not _q.is_empty() and _q[0].position.distance_to(SPOTS[0]) < 0.4: _last = _last.lerp(_head(_q[0]), 1.0 - exp(-dt * 14.0))
	for i in range(_gone.size() - 1, -1, -1): if _gone[i].there(): _gone[i].queue_free(); _gone.remove_at(i)
	for b in _bags.duplicate():
		b[3] += dt / 0.30; var bag: Node3D = b[0]
		if not is_instance_valid(b[1]): bag.queue_free(); _bags.erase(b); continue
		var g: Guest = b[1]; if g.bag == null: g.bag = bag
		var k: float = 0.78 if g.kind == "kid" else (0.9 if g.kind == "granny" else 1.0); var to: Vector3 = g.p.body.global_transform * (Vector3(0, 0.44, 0.44) * k if g.p.body.position.y > 0.3 else Vector3(0, 0.98, 0.44) * k); var u := minf(1.0, b[3])
		bag.scale = Vector3.ONE * lerpf(b[4], Fryer.SIZE, u); bag.global_position = (b[2] as Vector3).lerp(to, u) + Vector3(0, sin(u * PI) * 0.45, 0); bag.rotation.y = lerp_angle(0.0, g.rotation.y, u) + (1.0 - u) * u * 5.0
		if u >= 1.0: _bags.erase(b); Sfx.play("pack", 1.2, -14); bag.reparent(g.p.body, true); g.bag = bag
func _from_crew() -> Vector3:
	var l := Game.of_kind("sell").filter(func(k): return k != "tray" and Game.owned[k] > 0)
	return Vector3.ZERO if l.is_empty() else (get_parent() as World).slot_pos(l.pick_random()) + Vector3(0.2, 0.6, 0)
