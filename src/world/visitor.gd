class_name Visitor extends Node3D
## Whoever has a special order walks up to the counter from the left, says what they want (Parts.Speech) and waits for an answer.
## Taken: they stay until it is done or the time is up. Refused or left standing: they go back the way they came.

const SPOT := Vector3(-4.62, 0, 1.52)
const DOOR := Vector3(-9.5, 0, 1.40)
const PATIENCE := 25.0         # seconds they wait for an answer, counted from when they have arrived
const LOOKS := {"The Mayor": "mayor", "A Bus Full of Tourists": "hiker", "Little League Team": "kid", "Hungry Hiker": "hiker", "The Baron (in disguise)": "baron", "Wedding Party": "lady", "Night Shift Nurses": "lady",
	"A Very Large Dog": "dog", "Food Critic": "baron", "Marching Band": "farmer", "Astronaut on Leave": "astronaut", "Three Raccoons in a Coat": "raccoons", "Grandma's Bingo Club": "granny", "Film Crew": "farmer", "Lost Vikings": "viking", "Someone's Entire Family": "kid"}
var crowd: Crowd
var guest: Crowd.Guest
var _leaving: Array[Crowd.Guest] = []
var _here := false
var _active := false
var _bag: Node3D
var _fly := -1.0

func _ready() -> void:
	Game.order_changed.connect(_changed); Game.order_done.connect(_done)
	Game.era_changed.connect(func(e): if Data.moves(e): _clear(); _changed()); Game.reset_done.connect(func(): _clear(); _changed())
	_changed()
func here() -> bool: return guest != null and _here and not Game.order.is_empty()
func head() -> Vector3: return guest.position + Vector3(0, guest.tall + 0.06, 0) if guest else SPOT + Vector3(0, 2.4, 0)

func _clear() -> void:
	for g in _leaving: g.queue_free()
	_leaving.clear(); if guest: guest.queue_free()
	guest = null; _here = false; _active = false; _bag = null; _fly = -1.0
func _changed() -> void:
	var o := Game.order
	if o.is_empty():
		if guest: guest.shrug = 1.0; Sfx.play("flop", 1.1, -14); _go(0.7)
		return
	if guest == null:
		guest = Crowd.Guest.new(LOOKS.get(o.who, "hiker"), crowd._dome if Game.place() == World.MOON else null); add_child(guest); guest.position = DOOR; guest.face = 0.50; guest.rotation.y = PI / 2.0; guest.way = [SPOT]; _here = false; _active = false
	if o.active and not _active: _active = true; guest.hop = 0.8
## Served, or too late. The order is gone by now, and `_changed` comes right after this.
func _done(good: bool, _paid: float) -> void:
	if guest == null or not good: return
	guest.hop = 1.0; guest.want_hold = 1.0; _bag = crowd.fryer.carton(); add_child(_bag); _bag.scale = Vector3.ONE * Fryer.SIZE * 0.6; _bag.position = SPOT + Vector3(1.9, 0.7, 0.1); _fly = 0.0; _go(0.75)
func _go(wait: float) -> void: guest.beg = 0.0; guest.way = [DOOR]; guest.set_meta("wait", wait); _leaving.append(guest); guest = null; _here = false; _active = false

func _process(dt: float) -> void:
	if guest:
		if not _here and guest.there():
			_here = true
			if not Game.order.is_empty() and not Game.order.active: Game.order.t = PATIENCE; guest.hop = 0.5; Sfx.play("order", 1.0, -6)
		guest.tick(dt)
	for i in range(_leaving.size() - 1, -1, -1):
		var g := _leaving[i]; var w: float = g.get_meta("wait", 0.0)
		if w > 0.0: g.set_meta("wait", w - dt); var keep := g.way; g.way = []; g.tick(dt); g.way = keep
		else: g.tick(dt)
		if _fly >= 0.0 and _bag and i == _leaving.size() - 1:
			_fly = minf(1.0, _fly + dt / 0.32); var k: float = 0.78 if g.kind == "kid" else 0.9 if g.kind == "granny" else 1.0
			var to: Vector3 = g.p.body.global_transform * (Vector3(0, 0.44, 0.44) * k if g.p.body.position.y > 0.3 else Vector3(0, 0.98, 0.44) * k)
			_bag.global_position = (SPOT + Vector3(1.9, 0.7, 0.1)).lerp(to, _fly) + Vector3(0, sin(_fly * PI) * 0.45, 0); _bag.scale = Vector3.ONE * Fryer.SIZE * lerpf(0.6, 1.0, _fly); _bag.rotation.y = lerp_angle(0.0, g.rotation.y, _fly)
			if _fly >= 1.0: _bag.reparent(g.p.body, true); g.bag = _bag; _bag = null; _fly = -1.0; Sfx.play("pack", 1.2, -14)
		if g.there() and w <= 0.0: g.queue_free(); _leaving.remove_at(i)
