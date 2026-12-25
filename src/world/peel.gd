class_name Peel extends MeshInstance3D
## One length of peel: a chain of nodes with a wish to curl. It is fed out through the slot of the blade, hangs from it,
## and when it is cut loose it drops, slaps down and settles. shaders/ribbon.gdshader wraps skin and flesh round the chain.

signal landed(speed: float)

const MAX := 64            # as in the shader
const STEP := 0.058
const REACH := (MAX - 2) * STEP
const LIFE := 5.0          # seconds from the first cut until it is gone
const FADE := 0.6          # the last of them it spends shrinking away
static var _strip: ArrayMesh

var mat: ShaderMaterial
var length := 0.0          # fed out so far
var free := false
var age := 0.0
var asleep := false
var core := 0.10          # radius of the innermost turn; each turn after it lies outside the last

var _p := PackedVector3Array()    # nodes, first cut first; the blade itself is an extra node on the end
var _q := PackedVector3Array()    # where they were
var _x := PackedVector3Array()    # direction across the strip
var _lo := PackedFloat32Array()
var _hi := PackedFloat32Array()
var _from := PackedVector4Array()
var _ax := PackedVector4Array()
var _slack := 0.0          # fed since the last node
var _head := Vector3.ZERO
var _out := Vector3.UP     # the way peel leaves the blade
var _across := Vector3.RIGHT
var _hl := -1.0
var _hh := 1.0
var _hf := Vector4.ZERO
var _ha := Vector4.ZERO
var _still := 0.0
var _dry := 0.0
var _size := 1.0
var _hitfloor := false
var _twist := 0.0
var _hold := 0.55          # how firmly the strip keeps its roll while it is on the blade

func _init(material: ShaderMaterial, half := 0.4) -> void:
	if _strip == null: _strip = _build()
	mesh = _strip; mat = material; material_override = mat; top_level = true; custom_aabb = AABB(Vector3(-5, -5, -5), Vector3(10, 10, 10)); visible = false
	core = randf_range(0.085, 0.125) * (0.6 + half); _twist = randf_range(0.02, 0.10) * (1.0 if randf() < 0.5 else -1.0)

static func _build() -> ArrayMesh:   # x across 0..1, y along 0..1, z 0 flesh / 1 skin; the shader puts it in place
	var v := PackedVector3Array(); var ix := PackedInt32Array(); var rows := 112; var cols := 8; var w := cols + 1
	for s in 2:
		for r in rows + 1: for c in w: v.append(Vector3(float(c) / cols, float(r) / rows, s))
		for r in rows:
			for c in cols:
				var a := s * (rows + 1) * w + r * w + c
				ix.append_array([a, a + 1, a + w, a + 1, a + w + 1, a + w] if s == 0 else [a, a + w, a + 1, a + 1, a + w, a + w + 1])
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_INDEX] = ix
	var n := PackedVector3Array(); n.resize(v.size()); n.fill(Vector3.UP); arr[Mesh.ARRAY_NORMAL] = n
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr); return m

## The blade is here now. out: the way peel leaves it, across: along the cutting edge.
func hold(at: Vector3, out: Vector3, across: Vector3) -> void:
	_head = at; _out = out; _across = across

## The blade has cut `len_` more. lo..hi is the part of the edge that found skin; from/axis say where on the potato that was.
func feed(len_: float, lo: float, hi: float, from: Vector3, half: float, axis: Vector3, thick: float) -> void:
	var k := 1.0 if _p.is_empty() else clampf(len_ / 0.12, 0.15, 1.0)
	var f0 := _hf; var a0 := _ha; var l0 := _hl; var h0 := _hh; var f1 := Vector4(from.x, from.y, from.z, half); var a1 := Vector4(axis.x, axis.y, axis.z, thick); var l1 := lerpf(_hl, lo, k); var h1 := lerpf(_hh, hi, k)
	if _p.is_empty(): f0 = f1; a0 = a1; _hf = f1; _ha = a1; _hl = lo; _hh = hi; _add(_head)
	length += len_; _slack += len_
	while _slack >= STEP and _p.size() < MAX - 1:
		_slack -= STEP; var q := clampf(1.0 - _slack / maxf(len_, 1e-4), 0.0, 1.0)   # each node remembers its own spot on the potato
		_hf = f0.lerp(f1, q); _ha = a0.lerp(a1, q); _hl = lerpf(l0, l1, q); _hh = lerpf(h0, h1, q); _add(_head + _out * _slack)
	_hf = f1; _ha = a1; _hl = l1; _hh = h1
	_still = 0.0

func _add(at: Vector3) -> void:
	_p.append(at); _q.append(at - _out * 0.012); _x.append(_across); _lo.append(_hl); _hi.append(_hh); _from.append(_hf); _ax.append(_ha)

## Lying about, it slowly dries: duller, and the edges cup.
func dry(dt: float) -> void:
	var was := _dry; _dry = minf(1.0, _dry + dt / 16.0)
	if int(was * 40.0) != int(_dry * 40.0): mat.set_shader_parameter("dry", _dry)

## Nothing lies about for long. True once there is nothing left of it.
func wither(dt: float) -> bool:
	if age == 0.0: _size = mat.get_shader_parameter("size")
	age += dt
	if age > LIFE - FADE: mat.set_shader_parameter("size", _size * clampf((LIFE - age) / FADE, 0.02, 1.0))
	return age >= LIFE

func on_floor() -> bool: return _hitfloor
func full() -> bool: return length > REACH

## Cut loose. The flick of the blade goes with it.
func let_go(push: Vector3, dt: float) -> void:
	if free: return
	free = true
	if _slack > STEP * 0.3 or _p.size() < 2: _add(_head)
	for i in _p.size(): _q[i] = _p[i].lerp(_q[i], 0.6) - push * dt * lerpf(0.75, 1.15, float(i) / _p.size())
	mat.set_shader_parameter("tip", 1.0)

func tick(dt: float, ball: Transform3D, shape: SpudShape, floor_y: float, board: Rect2, low_y: float) -> void:
	if asleep: return
	var n := _p.size()
	if n == 0: return
	dt = clampf(dt, 0.004, 0.033); var drag := pow(0.965 if free else 0.90, dt * 60.0); var fall := Vector3.DOWN * 9.5 * dt * dt; var moved := 0.0
	for i in n: var c := _p[i]; _p[i] = c + (_p[i] - _q[i]) * drag + fall; _q[i] = c
	var inv := ball.affine_inverse(); var sc := ball.basis.x.length(); var bend := STEP * STEP * 0.5; var speed := 0.0
	if not free:
		# On the blade the strip is formed from the root: each piece leaves at the angle the last one ended on, turned a little to
		# the skin side, so it springs up off the potato and rolls like a wood shaving. Nodes only chase that shape, which keeps it springy.
		var at := _head; var dir := _out; var x := _across; var gap := maxf(_slack, 0.004)
		for i in range(n - 1, -1, -1):
			var s := (n - 1 - i) * STEP + _slack; var ang := smoothstep(0.0, 0.13, s) * gap / (core + 0.036 * i * STEP); var up := dir.cross(x)
			dir = (dir * cos(ang) + (up + x * _twist) * sin(ang)).normalized(); x = (x - dir * dir.dot(x)).normalized()
			var p := _p[i].lerp(at + dir * gap, _hold); p = at + (p - at).normalized() * gap if p.distance_squared_to(at) > 1e-8 else at + dir * gap
			_p[i] = p; dir = dir.lerp((p - at) / gap, 0.30).normalized() if gap > 0.02 else dir; _x[i] = (_x[i] * 0.3 + x * 0.7).normalized(); at = p; gap = STEP
	else:
		for pass_ in 3:
			for i in range(n - 1):
				var d := _p[i] - _p[i + 1]; var l := d.length()
				if l < 1e-5: _p[i] += Vector3.UP * STEP; continue
				d *= (l - STEP) / l * 0.5; _p[i] -= d; _p[i + 1] += d
			for i in range(1, n - 1):   # loose, it keeps the roll it has
				var t := (_p[i + 1] - _p[i - 1]).normalized(); var x := _x[i]
				var c := (_p[i - 1] + _p[i + 1]) * 0.5 - _p[i] + (x * _twist - x.cross(t)) * (bend / (core + 0.036 * i * STEP)); c *= 0.36
				_p[i] += c; _p[i - 1] -= c * 0.5; _p[i + 1] -= c * 0.5
	var perched := false
	for i in n:
		var p := _p[i]; var o := inv * p; var l := o.length()
		if l < 1.75 and l > 1e-3:   # rest on the potato, not inside it
			var r := shape.radius(o / l) + 0.018 / sc
			if l < r: p = ball * (o * (r / l)); _q[i] = _q[i].lerp(p, 0.35 if not free else 0.08); perched = true
		var y := floor_y if board.has_point(Vector2(p.x, p.z)) else low_y
		if p.y < y and p.y > y - 0.5:
			speed = maxf(speed, (_q[i].y - p.y) / dt); p.y = y; _q[i] = Vector3(lerpf(_q[i].x, p.x, 0.55), y, lerpf(_q[i].z, p.z, 0.55)); _x[i] = (_x[i] * Vector3(1, 0.86, 1)).normalized()
		moved = maxf(moved, p.distance_squared_to(_q[i])); _p[i] = p
	for i in n:   # keep the strip square to its own length, and even out twists
		var t := (_p[mini(i + 1, n - 1)] - _p[maxi(i - 1, 0)]).normalized(); var x := _x[i] * 0.8 + _x[maxi(i - 1, 0)] * 0.1 + (_x[i + 1] if i + 1 < n else (_x[i] if free else _across)) * 0.1
		x -= t * t.dot(x); _x[i] = x.normalized() if x.length_squared() > 1e-4 else _across
	if free:
		if speed > 0.8 and not _hitfloor: _hitfloor = true; landed.emit(speed)
		_still += dt * (1.0 if moved < 4e-6 else 0.25) if not perched else 0.0   # never fall asleep on the potato: it is about to roll away
		if _still > 0.5 or _p[0].y < -4.0: asleep = true; visible = _p[0].y > -4.0
	draw()

func draw() -> void:
	var n := _p.size(); var a := PackedVector4Array(); var b := PackedVector4Array(); var c := _from.duplicate(); var d := _ax.duplicate()
	for i in n: var p := _p[i]; var x := _x[i]; a.append(Vector4(p.x, p.y, p.z, _lo[i])); b.append(Vector4(x.x, x.y, x.z, _hi[i]))
	if not free: a.append(Vector4(_head.x, _head.y, _head.z, _hl)); b.append(Vector4(_across.x, _across.y, _across.z, _hh)); c.append(_hf); d.append(_ha); n += 1
	visible = n >= 2 and length > 0.05
	if n < 2: return
	mat.set_shader_parameter("count", n); mat.set_shader_parameter("np", a); mat.set_shader_parameter("nx", b); mat.set_shader_parameter("nd", c); mat.set_shader_parameter("na", d)
