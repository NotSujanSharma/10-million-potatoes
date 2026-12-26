class_name Waiter extends Node3D
## The Tray Kid at work: fills the tray from the belt, runs along the terrace and down to the queue, serves, and runs back for more.
## In the locations that are photographs the stage is far away (World.stage_at), so there he stands on the ground behind the end of the belt. There he
## is not a model but a film (tray_kid.gd), and the second half of this file tells it what to play.
## Cartons you left standing on the counter come along on the next round. The money for the crew's fries is counted in Game.produce();
## the kid only decides when your leftovers are collected (Game.clear_counter).

enum {FILL, GO, SERVE, BACK}
const LANE := [Vector3(2.8, 0, 0.0), Vector3(4.5, 0, 0.02), Vector3(5.3, 0, 0.18)]     # along the edge of the terrace, hop, floor
const BIGGER := TrayKid.GROWN  # than the customers are built, and all he carries with him
const POST := Vector3(5.55, 0, 0.84)
const ROOM := 3                # cartons on the tray
const HURRY := 4.0             # seconds he waits for a full tray while somebody is in the queue
const SIZE := 0.47             # and how big they are there
const SPOT := [Vector3(0.0, 0.006, 0.088), Vector3(-0.084, 0.006, -0.055), Vector3(0.084, 0.006, -0.055)]

var world: World
var crowd: Crowd
var fryer: Fryer
var kid: Crowd.Guest
var film: TrayKid
var state := FILL
var home := Vector3.ZERO
var _stage := Vector3.ZERO     # where the stage stood when he took his place
var _tray: Array = []          # cartons standing on it
var _air: Array = []           # [carton, from, size at the start, 0..1]: on their way to the tray
var _t := 0.0
var _rest := 0.0               # a breath between two moves

func _ready() -> void:
	kid = Crowd.Guest.new("server", null); add_child(kid); kid.cheat = 1.05; kid.p.sample.visible = false; visible = false; kid.scale = Vector3.ONE * BIGGER; _reset()
	film = TrayKid.new(world); add_child(film); film.moment.connect(_moment)
	Game.reset_done.connect(_reset); Game.prestiged.connect(func(_g): _reset())

func _reset() -> void:
	_stage = world.stage_at(); home = TrayKid.AT if _yard() else world.slot_pos("tray") + Vector3(0, 0, 0.12); home.y = 0.0
	for c in _tray: c.queue_free()
	for a in _air: a[0].queue_free()
	for c in _load_: c.node.queue_free()
	_load_.clear(); kid.visible = not _yard(); if film: film.play("idle"); if not _yard(): film.forget()
	_tray.clear(); _air.clear(); state = FILL; _t = 0.0; _rest = 0.0; kid.way = []; kid.position = home; kid.face = 0.12; kid.rotation.y = 0.12

static func ground(x: float) -> float:      # the terrace, the hop off its end, the floor
	var u := clampf((x - LANE[1].x) / (LANE[2].x - LANE[1].x), 0.0, 1.0); return World.TIER_H * (1.0 - u * u) + sin(u * PI) * 0.16

func _yard() -> bool: return world.stage_at() != Vector3.ZERO
func _lane() -> Array: return LANE.duplicate()
func _pick() -> bool: _load(Vector3(home.x + 0.35, 0.52, World.BELT_Z), 0.25); return true      # a carton off the belt

func _supply() -> bool: return Game.income_avg > 0.01 and not Game.hands.fry and not Game.at_cap()      # no fries on the belt before somebody fries for the crew
func _load(from: Vector3, size: float) -> void:
	var c := fryer.carton(); add_child(c); c.global_position = from; c.scale = Vector3.ONE * size; _air.append([c, from, size, 0.0])
func _free() -> int: return ROOM - _tray.size() - _air.size()
func _left() -> int: return mini(2, Game.rack.filter(func(r): return r[1] > Game.PATIENCE - 2.5).size())      # what will be waiting for him on the counter: he leaves room for it

func _process(dt: float) -> void:
	var on: bool = Game.owned.tray > 0
	if _stage != world.stage_at(): film.forget()      # another place, another film
	if on != visible or _stage != world.stage_at(): visible = on; _reset()
	if _yard(): _filmed(dt, on); return
	if not on: return
	var skates := Game.has("tray_1"); kid.speed = 3.0 * (1.0 + 0.12 * float(world.slots.tray.tier if world.slots.has("tray") else 0)) * (1.25 if skates else 1.0); kid.stride = (1.5 if skates else 4.4) / BIGGER
	kid.p.skate_l.visible = skates; kid.p.skate_r.visible = skates
	_t += dt; _rest -= dt
	match state:
		FILL:
			kid.face = 0.12
			if _rest <= 0.0 and _free() > _left() and _supply() and _pick(): _rest = 0.20
			elif _rest <= 0.0 and _air.is_empty() and not Game.at_cap() and (_left() > 0 or _tray.size() == ROOM): state = GO; _t = 0.0; kid.way = _lane() + [POST]
		GO:
			if kid.there(): state = SERVE; _t = 0.0; _rest = 0.12; kid.face = 0.72
		SERVE:
			if _rest <= 0.0 and _air.is_empty():
				if Game.stale() and _free() > 0:
					for at in fryer.take(Game.clear_counter(_free() * (2 if Game.rack.size() > 6 else 1))): _load(at, Fryer.SIZE)      # a crowded counter: two at a time, one on top of the other
					_rest = 0.30; kid.give = 1.0
				elif _tray.is_empty() and not (Game.hands.fry and not Game.rack.is_empty()) or _t > 12.0 and not Game.hands.fry:      # with everything coming over the counter he stays by it
					state = BACK; var r := _lane(); r.reverse(); kid.way = r + [home]
				elif not _tray.is_empty() and crowd.front_ready():
					var c: Node3D = _tray.pop_back(); crowd.hand_over(c.global_position, SIZE * BIGGER); c.queue_free(); crowd.pay(6); kid.give = 1.0; _rest = 0.42
		BACK:
			if kid.there(): state = FILL; _t = 0.0; _rest = 0.15
	kid.tick(dt); kid.position.y = ground(kid.position.x) + (0.075 * BIGGER if skates else 0.0)
	for a in _air.duplicate():
		a[3] += dt / 0.26; var u := minf(1.0, a[3]); var i := mini(ROOM - 1, _tray.size() + _air.find(a)); var to: Vector3 = kid.p.tray.global_transform * SPOT[i]; var c: Node3D = a[0]
		c.global_position = (a[1] as Vector3).lerp(to, u) + Vector3(0, sin(u * PI) * 0.35, 0); c.scale = Vector3.ONE * lerpf(a[2], SIZE * BIGGER, u); c.rotation.y = (1.0 - u) * 4.0
		if u >= 1.0 and _tray.size() >= ROOM: _air.erase(a); c.queue_free()
		elif u >= 1.0:
			_air.erase(a); remove_child(c); kid.p.tray.add_child(c); c.transform = Transform3D(Basis(Vector3.UP, [0.1, -0.2, 0.25][i]).scaled(Vector3.ONE * SIZE / Crowd.BIG), SPOT[i]); _tray.append(c)
			if state == SERVE: Sfx.play("pack", 1.25, -16)

# ------------------------------------------------------------------ in the yard
const BELT_SIZE := 0.67        # a carton on the belt
const TRAY_SIZE := 0.47        # and on his tray, as big as he was filmed
const PLACES := [Vector3(-0.080, 0.004, 0.095), Vector3(0.110, 0.004, -0.030), Vector3(-0.075, 0.004, -0.150)]      # as he looks at it, so that the first one is under his hand
const TURNS := [0.10, -0.16, 0.22]
var _load_: Array = []         # his cartons: {node, where: "belt" | "air" | "hand" | "tray", spot, from, u, secs, size}
var _bored := 0.0
var _seen := 0                 # how many of him there were
var _last := ""                # what he did last to pass the time

func _on(where: String) -> Array: return _load_.filter(func(c): return c.where == where)
func _spot() -> int:           # a free place on the tray
	for i in ROOM: if not _load_.any(func(c): return c.spot == i): return i
	return -1
func _carton(at: Vector3, size: float, where: String, secs: float) -> Dictionary:
	var n := fryer.carton(); add_child(n); n.top_level = true; var b := AABB(); for m in n.get_children(): b = b.merge(m.get_aabb())
	var c := {"node": n, "where": where, "spot": _spot(), "from": Transform3D(Basis.from_scale(Vector3.ONE * size), at), "u": 0.0, "secs": secs, "high": b.size.y}; n.global_transform = c.from; _load_.append(c); return c
func _move_to(c: Dictionary, where: String, secs: float) -> void: c.from = c.node.global_transform; c.where = where; c.u = 0.0; c.secs = secs
func _goal(c: Dictionary) -> Transform3D:
	var s := Basis.from_scale(Vector3.ONE * TRAY_SIZE)
	if c.where == "tray": return film.tray() * Transform3D(film.tray_at("idle", 0).basis.orthonormalized().inverse(), Vector3.ZERO) * Transform3D(Basis(Vector3.UP, TURNS[c.spot]) * s, PLACES[c.spot])
	return film.hand() * Transform3D(s, TrayKid.HELD - Vector3(0, c.high * TRAY_SIZE * 0.5, 0))
func _ride() -> float: return 0.55 + 0.16 * log(1.0 + Game.eff("peel"))      # how fast the belt goes (World._belt)

func _moment(clip: String, second: bool) -> void:
	match [clip, second]:
		["pick", false], ["take", false]:
			for c in _on("belt" if clip == "pick" else "air").slice(0, 1): _move_to(c, "hand", 0.10)
		["pick", true], ["take", true]:
			for c in _on("hand"): _move_to(c, "tray", 0.16); Sfx.play("pack", 1.25, -17)
		["give", false]:
			var c: Array = _on("tray"); if not c.is_empty(): c.sort_custom(func(a, b): return a.spot < b.spot); _move_to(c[0], "hand", 0.14)
		["give", true]:
			for c in _on("hand"):
				if crowd.front_ready(): crowd.hand_over(c.node.global_position, TRAY_SIZE * BIGGER); crowd.pay(6); c.node.queue_free(); _load_.erase(c)
				else: _move_to(c, "tray", 0.25)      # somebody else was quicker

func _filmed(dt: float, on: bool) -> void:
	film.pace = 1.0 + 0.12 * float(world.slots.tray.tier if world.slots.has("tray") else 0); if Game.has("tray_1"): film.pace *= 1.25
	if on: film.wear(Game.has("tray_1"))
	film.tick(dt, on); kid.position = film.stands(); _t += dt
	if not film.ready_ or not on: _seen = 0 if not on else _seen; return
	if film.over(): _next(dt)
	state = {"go": GO, "back": BACK, "wait": SERVE, "give": SERVE, "take": SERVE}.get(film.clip, FILL)
	for c in _load_:
		c.u = minf(1.0, c.u + dt / c.secs); var n: Node3D = c.node; var u: float = c.u
		match c.where:
			"belt":           # it rides on, and his hand is there when it comes by
				c.from.origin.x += _ride() * dt; var to := film.hand_at("pick", film.mark("pick", 0)) * (TrayKid.HELD - Vector3(0, c.high * TRAY_SIZE * 0.5, 0)); var p: Vector3 = c.from.origin.lerp(Vector3(to.x, c.from.origin.y, to.z), smoothstep(0.55, 1.0, u)); p.y = lerpf(p.y, to.y, smoothstep(0.8, 1.0, u)); n.global_transform = Transform3D(c.from.basis, p)      # and the last bit up into it
			"air":            # over from the counter in an arc, and caught
				var to: Transform3D = film.hand_at("take", film.mark("take", 0)) * Transform3D(Basis.from_scale(Vector3.ONE * TRAY_SIZE), TrayKid.HELD - Vector3(0, c.high * TRAY_SIZE * 0.5, 0)); var q: Transform3D = (c.from as Transform3D).interpolate_with(to, u); q.origin.y += sin(u * PI) * 0.55; q.basis = Basis(Vector3.RIGHT, u * (1.0 - u) * 1.6) * q.basis; n.global_transform = q
			_: n.global_transform = _goal(c) if u >= 1.0 else (c.from as Transform3D).interpolate_with(_goal(c), smoothstep(0.0, 1.0, u))

## What comes next: he is at the end of a clip, or standing about.
func _next(dt: float) -> void:
	var at_queue := film.clip in ["go", "wait", "give", "take"]; var full := _load_.size(); var hired := _seen; _seen = Game.owned.tray
	if at_queue:
		if film.clip == "go": _t = 0.0
		if Game.stale() and full < ROOM:
			var from: Array = fryer.take(Game.clear_counter(1)); film.play("take"); _carton(from[0], Fryer.SIZE, "air", film.until("take", film.mark("take", 0)))
		elif full == 0 and not (Game.hands.fry and not Game.rack.is_empty()) or _t > 12.0 and not Game.hands.fry: film.play("back"); _t = 0.0      # with everything coming over the counter he stays by it
		elif full > 0 and crowd.front_ready(): film.play("give")
		elif film.clip != "wait": film.play("wait")
		return
	if film.clip == "back": _t = 0.0
	if hired < _seen: film.play("wave"); _last = "wave"; _bored = 0.0; return
	if full < ROOM - _left() and _supply():
		var secs := film.until("pick", film.mark("pick", 0)); var x: float = (film.hand_at("pick", film.mark("pick", 0)) * TrayKid.HELD).x - _ride() * secs; var at: Variant = world.take_fries(x, 0.17)
		if at != null: film.play("pick"); _carton(at, BELT_SIZE, "belt", secs); _bored = 0.0; return
	if not Game.at_cap() and (_left() > 0 or full == ROOM or full > 0 and _t > HURRY and crowd.front_ready()): film.play("go"); _bored = 0.0; return
	_bored += dt
	if film.clip != "idle": film.play("idle")
	elif _bored > 3.6 - 0.8 * float(Game.has("tray_0")) - 0.8 * float(Game.has("tray_3")): _pastime(full)
func _pastime(full: int) -> void:
	var can := ["shout", "brow"]; if full == 0: can.append("spin")
	if full > 0: can.append("sneak")
	can.erase(_last)
	for up in ["tray_0", "tray_3"]: if Game.has(up): can.append("shout")      # louder, and with legendary lungs
	_last = can.pick_random(); _bored = 0.0; film.play(_last)
	if _last == "shout": crowd.cheer(film.until("shout", 14))
