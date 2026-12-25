class_name Waiter extends Node3D
## The Tray Kid at work: fills the tray from the belt, runs along the terrace and down to the queue, serves, and runs back for more.
## In the first location the stage is far away (World.YARD_STAGE), so there he stands on the paving behind the end of the belt.
## Cartons you left standing on the counter come along on the next round. The money for the crew's fries is counted in Game.produce();
## the kid only decides when your leftovers are collected (Game.clear_counter).

enum {FILL, GO, SERVE, BACK}
const LANE := [Vector3(2.8, 0, 0.0), Vector3(4.5, 0, 0.02), Vector3(5.3, 0, 0.18)]     # along the edge of the terrace, hop, floor
const POST := Vector3(5.62, 0, 0.86)
const YARD := Vector3(4.35, 0, -0.04)      # his place behind the belt in the yard
const ROOM := 3                # cartons on the tray
const ON_BELT := 0.67          # and on the belt
const HURRY := 4.0             # seconds he waits for a full tray while somebody is in the queue
const SIZE := 0.47             # and how big they are there
const SPOT := [Vector3(0.0, 0.006, 0.088), Vector3(-0.084, 0.006, -0.055), Vector3(0.084, 0.006, -0.055)]

var world: World
var crowd: Crowd
var fryer: Fryer
var kid: Crowd.Guest
var state := FILL
var home := Vector3.ZERO
var _stage := Vector3.ZERO     # where the stage stood when he took his place
var _tray: Array = []          # cartons standing on it
var _air: Array = []           # [carton, from, size at the start, 0..1]: on their way to the tray
var _t := 0.0
var _rest := 0.0               # a breath between two moves

func _ready() -> void:
	kid = Crowd.Guest.new("server", null); add_child(kid); kid.cheat = 1.05; kid.p.sample.visible = false; visible = false; _reset()
	Game.reset_done.connect(_reset); Game.prestiged.connect(func(_g): _reset())

func _reset() -> void:
	_stage = world.stage_at(); home = YARD if _yard() else world.slot_pos("tray") + Vector3(0, 0, 0.12); home.y = 0.0
	for c in _tray: c.queue_free()
	for a in _air: a[0].queue_free()
	_tray.clear(); _air.clear(); state = FILL; _t = 0.0; _rest = 0.0; kid.way = []; kid.position = home; kid.face = 0.12; kid.rotation.y = 0.12

static func ground(x: float) -> float:      # the terrace, the hop off its end, the floor
	var u := clampf((x - LANE[1].x) / (LANE[2].x - LANE[1].x), 0.0, 1.0); return World.TIER_H * (1.0 - u * u) + sin(u * PI) * 0.16

func _yard() -> bool: return world.stage_at() != Vector3.ZERO
func _lane() -> Array: return LANE.slice(2) if _yard() else LANE.duplicate()
func _pick() -> bool:      # a carton off the belt. In the yard he stands right at it and takes the ones that come by
	var at: Variant = world.take_fries(home.x - 0.30, 0.24) if _yard() else Vector3(home.x + 0.35, 0.52, World.BELT_Z)
	if at == null: return false
	if _yard(): kid.give = 1.0
	_load(at, ON_BELT if _yard() else 0.25); return true

func _supply() -> bool: return Game.income_avg > 0.01 and not Game.hands.fry and not Game.at_cap()      # no fries on the belt before somebody fries for the crew
func _load(from: Vector3, size: float) -> void:
	var c := fryer.carton(); add_child(c); c.global_position = from; c.scale = Vector3.ONE * size; _air.append([c, from, size, 0.0])
func _free() -> int: return ROOM - _tray.size() - _air.size()
func _left() -> int: return mini(2, Game.rack.filter(func(r): return r[1] > Game.PATIENCE - 2.5).size())      # what will be waiting for him on the counter: he leaves room for it

func _process(dt: float) -> void:
	var on: bool = Game.owned.tray > 0
	if on != visible or _stage != world.stage_at(): visible = on; _reset()
	if not on: return
	var skates := Game.has("tray_1"); kid.speed = 3.0 * (1.0 + 0.12 * float(world.slots.tray.tier if world.slots.has("tray") else 0)) * (1.25 if skates else 1.0); kid.stride = 1.5 if skates else 4.4
	kid.p.skate_l.visible = skates; kid.p.skate_r.visible = skates
	_t += dt; _rest -= dt
	match state:
		FILL:
			kid.face = 0.12
			if _rest <= 0.0 and _free() > _left() and _supply() and _pick(): _rest = 0.20
			elif _rest <= 0.0 and _air.is_empty() and not Game.at_cap() and (_left() > 0 or _tray.size() == ROOM or _yard() and _tray.size() > 0 and _t > HURRY and crowd.front_ready()): state = GO; _t = 0.0; kid.way = _lane() + [POST]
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
					var c: Node3D = _tray.pop_back(); crowd.hand_over(c.global_position, SIZE); c.queue_free(); crowd.pay(6); kid.give = 1.0; _rest = 0.42
		BACK:
			if kid.there(): state = FILL; _t = 0.0; _rest = 0.15
	kid.tick(dt); kid.position.y = (0.0 if _yard() else ground(kid.position.x)) + (0.075 if skates else 0.0)
	for a in _air.duplicate():
		a[3] += dt / 0.26; var u := minf(1.0, a[3]); var i := mini(ROOM - 1, _tray.size() + _air.find(a)); var to: Vector3 = kid.p.tray.global_transform * SPOT[i]; var c: Node3D = a[0]
		c.global_position = (a[1] as Vector3).lerp(to, u) + Vector3(0, sin(u * PI) * 0.35, 0); c.scale = Vector3.ONE * lerpf(a[2], SIZE, u); c.rotation.y = (1.0 - u) * 4.0
		if u >= 1.0 and _tray.size() >= ROOM: _air.erase(a); c.queue_free()
		elif u >= 1.0:
			_air.erase(a); remove_child(c); kid.p.tray.add_child(c); c.transform = Transform3D(Basis(Vector3.UP, [0.1, -0.2, 0.25][i]).scaled(Vector3.ONE * SIZE / Crowd.BIG), SPOT[i]); _tray.append(c)
			if state == SERVE: Sfx.play("pack", 1.25, -16)
