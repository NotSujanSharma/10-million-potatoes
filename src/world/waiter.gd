class_name Waiter extends Node3D
## The Tray Kid at work: stands on the ground behind the end of the belt, fills the tray from it, walks to the queue, serves, and goes back for more.
## He is a film (tray_kid.gd), and this tells it what to play.
## Cartons you left standing on the counter come along on the next round. The money for the crew's fries is counted in Game.produce();
## the kid only decides when your leftovers are collected (Game.clear_counter).

enum {FILL, GO, SERVE, BACK}
const BIGGER := TrayKid.GROWN  # than the customers are built, and all he carries with him
const ROOM := 3                # cartons on the tray
const HURRY := 4.0             # seconds he waits for a full tray while somebody is in the queue
const BELT_SIZE := 0.67        # a carton on the belt
const TRAY_SIZE := 0.47        # and on his tray, as big as he was filmed
const PLACES := [Vector3(-0.080, 0.004, 0.095), Vector3(0.110, 0.004, -0.030), Vector3(-0.075, 0.004, -0.150)]      # as he looks at it, so that the first one is under his hand
const TURNS := [0.10, -0.16, 0.22]

var world: World
var crowd: Crowd
var fryer: Fryer
var film: TrayKid
var state := FILL
var _place := -1               # where he was filmed
var _t := 0.0
var _load: Array = []          # his cartons: {node, where: "belt" | "air" | "hand" | "tray", spot, from, u, secs, size}
var _bored := 0.0
var _seen := 0                 # how many of him there were
var _last := ""                # what he did last to pass the time

func _ready() -> void:
	film = TrayKid.new(world); add_child(film); film.moment.connect(_moment); visible = false
	Game.reset_done.connect(_reset); Game.prestiged.connect(func(_g): _reset())

func _reset() -> void:
	for c in _load: c.node.queue_free()
	_load.clear(); film.play("idle"); state = FILL; _t = 0.0

func _supply() -> bool: return Game.income_avg > 0.01 and not Game.hands.fry and not Game.at_cap()      # no fries on the belt before somebody fries for the crew
func _left() -> int: return mini(2, Game.rack.filter(func(r): return r[1] > Game.PATIENCE - 2.5).size())      # what will be waiting for him on the counter: he leaves room for it

func _process(dt: float) -> void:
	var on: bool = Game.owned.tray > 0
	if _place != world.place: _place = world.place; film.forget(); _reset()      # another place, another film
	if on != visible: visible = on; _reset()
	film.pace = 1.0 + 0.12 * float(world.slots.tray.tier if world.slots.has("tray") else 0); if Game.has("tray_1"): film.pace *= 1.25
	if on: film.wear(Game.has("tray_1"))
	film.tick(dt, on); _t += dt
	if not film.ready_ or not on: _seen = 0 if not on else _seen; return
	if film.over(): _next(dt)
	state = {"go": GO, "back": BACK, "wait": SERVE, "give": SERVE, "take": SERVE}.get(film.clip, FILL)
	for c in _load:
		c.u = minf(1.0, c.u + dt / c.secs); var n: Node3D = c.node; var u: float = c.u
		match c.where:
			"belt":           # it rides on, and his hand is there when it comes by
				c.from.origin.x += _ride() * dt; var to := film.hand_at("pick", film.mark("pick", 0)) * (TrayKid.HELD - Vector3(0, c.high * TRAY_SIZE * 0.5, 0)); var p: Vector3 = c.from.origin.lerp(Vector3(to.x, c.from.origin.y, to.z), smoothstep(0.55, 1.0, u)); p.y = lerpf(p.y, to.y, smoothstep(0.8, 1.0, u)); n.global_transform = Transform3D(c.from.basis, p)      # and the last bit up into it
			"air":            # over from the counter in an arc, and caught
				var to: Transform3D = film.hand_at("take", film.mark("take", 0)) * Transform3D(Basis.from_scale(Vector3.ONE * TRAY_SIZE), TrayKid.HELD - Vector3(0, c.high * TRAY_SIZE * 0.5, 0)); var q: Transform3D = (c.from as Transform3D).interpolate_with(to, u); q.origin.y += sin(u * PI) * 0.55; q.basis = Basis(Vector3.RIGHT, u * (1.0 - u) * 1.6) * q.basis; n.global_transform = q
			_: n.global_transform = _goal(c) if u >= 1.0 else (c.from as Transform3D).interpolate_with(_goal(c), smoothstep(0.0, 1.0, u))

func _on(where: String) -> Array: return _load.filter(func(c): return c.where == where)
func _spot() -> int:           # a free place on the tray
	for i in ROOM: if not _load.any(func(c): return c.spot == i): return i
	return -1
func _carton(at: Vector3, size: float, where: String, secs: float) -> Dictionary:
	var n := fryer.carton(); add_child(n); n.top_level = true; var b := AABB(); for m in n.get_children(): b = b.merge(m.get_aabb())
	var c := {"node": n, "where": where, "spot": _spot(), "from": Transform3D(Basis.from_scale(Vector3.ONE * size), at), "u": 0.0, "secs": secs, "high": b.size.y}; n.global_transform = c.from; _load.append(c); return c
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
				if crowd.front_ready(): crowd.hand_over(c.node.global_position, TRAY_SIZE * BIGGER); crowd.pay(6); c.node.queue_free(); _load.erase(c)
				else: _move_to(c, "tray", 0.25)      # somebody else was quicker

## What comes next: he is at the end of a clip, or standing about.
func _next(dt: float) -> void:
	var at_queue := film.clip in ["go", "wait", "give", "take"]; var full := _load.size(); var hired := _seen; _seen = Game.owned.tray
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
