class_name Hero extends Node3D
## The potato in front of the player. The pointer drives a blade over the real surface; every stroke is cut into a map on the
## graphics card (shaders/cut.gdshader) and the strip that comes off is a Peel. Shape: spud_shape.gd.

signal finished_potato(id: String, screen_pos: Vector2, info: Dictionary)

const N_SAMPLES := 340
const DONE_AT := 0.94
const PAR := 4.0
const HOT_TIME := 6.0
const MAP := 512            # cut map, pixels
const GW := 64              # coarse copy of it on this side, to know whether the blade is about to find skin
const GH := 32
const HALF := 0.40          # half a blade, in potato units
const DEPTH := 0.056
const TOOL := 0.9
## Skin by variety: russet netting, lenticels, shine. Anything missing is smooth and plain.
const SKIN := {"russet": [1.0, 0.35, 0.0], "yukon": [0.16, 0.65, 0.35], "red": [0.05, 0.50, 0.65], "fingerling": [0.34, 0.55, 0.2], "purple": [0.14, 0.45, 0.5], "sweet": [0.42, 0.30, 0.15],
	"hot": [0.7, 0.2, 0.0], "couch": [0.85, 0.4, 0.0], "blue": [0.16, 0.5, 0.5], "gold": [0.0, 0.1, 1.0]}

var cam: Camera3D
var spud := "russet"
var body: Node3D            # rotates
var mesh_i: MeshInstance3D
var mat: ShaderMaterial
var tool_node: Node3D
var bits: CPUParticles3D
var drops: CPUParticles3D
var chop: CPUParticles3D
var crown: Node3D
var shape: SpudShape
var gone: MeshInstance3D       # a potato that has just been finished, for the fryer to catch
var gone_size := Vector3.ONE   # its half axes
var enabled := true
var paused := false   # a dialog or the shutter is in front
var away := false     # the pointer is on the clipboard: the peeler waits beside the potato

var _boards: Array = []     # two of {mat, vp, cut}: the finished potato keeps its cuts while the next one is on the board
var _cur := 0
var _shade: MeshInstance3D
var _peel_mat: ShaderMaterial
var _tool_mats: Array[ShaderMaterial] = []
var _blade: Node3D
var _queue: Array = []
var _wipe := false
var _fine := -1            # quality the mesh was built for
var _new := false          # warming up
var _grid := PackedByteArray()
var _dirs := PackedVector3Array()
var _smp := PackedVector3Array()
var _smp_p := PackedVector3Array()
var _smp_done := PackedByteArray()
var _done := 0
var _scale := 0.74
var _down := false
var _spin := false
var _mouse := Vector2.ZERO
var _pmouse := Vector2.ZERO
var _pdrag := Vector2.ZERO
var _t := 0.0               # time since first touch
var _touched := false
var _age := 0.0
var _auto_part := 0.0
var _speed := 0.0
var _busy := 0.0
var _crown_off := false
var _aim := Vector3.ZERO   # local direction of the patch being turned to the camera
var _near := 0.5           # how wide a patch it aims at, as a cosine
const SULK := 2.4          # seconds of that
var _sulk := 0.0           # how long somebody has been stroking a couch potato in vain
var _dry := 0.0            # how long strokes have brought nothing off
var _om := Vector3.ZERO    # how fast the potato is rolling
# the stroke in progress, in potato space
var _biting := false
var _at := Vector3.ZERO
var _dir := Vector3.ZERO
var _norm := Vector3.UP
var _run := 0.0
var _bare_run := 0.0
var _bite := 0.0           # share of the blade that is in skin
var _peel: Peel
var _fallen: Array[Peel] = []
# how the tool and the potato give
var _swing := 0.0
var _swing_v := 0.0
var _wide := 0.0
var _juice := 0.0
var _give := Vector3.ZERO
var _give_v := Vector3.ZERO
var _drop: Tween

func _ready() -> void:
	for y in GH:
		var th := (y + 0.5) / GH * PI
		for x in GW: var ph := ((x + 0.5) / GW - 0.5) * TAU; _dirs.append(Vector3(sin(th) * cos(ph), cos(th), sin(th) * sin(ph)))
	for i in N_SAMPLES:
		var y := 1.0 - (i + 0.5) * 2.0 / N_SAMPLES; var r := sqrt(1.0 - y * y); var a := i * 2.399963
		_smp.append(Vector3(cos(a) * r, y, sin(a) * r))
	for i in 2: _boards.append(_board())
	_peel_mat = _skinned("ribbon")
	body = Node3D.new(); add_child(body)
	mesh_i = MeshInstance3D.new(); mesh_i.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mesh_i.custom_aabb = AABB(Vector3.ONE * -1.8, Vector3.ONE * 3.6); body.add_child(mesh_i)
	_shade = MeshInstance3D.new(); _shade.mesh = _ball(12); _shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY; _shade.scale = Vector3.ONE * 0.95; _shade.custom_aabb = mesh_i.custom_aabb; body.add_child(_shade)   # a plain stand-in casts the shadow, so the real one never speckles itself
	crown = load("res://models/crown.glb").instantiate(); add_child(crown); crown.visible = false
	tool_node = load("res://models/peeler.glb").instantiate(); add_child(tool_node); tool_node.top_level = true
	for m: MeshInstance3D in tool_node.find_children("*", "MeshInstance3D", true, false):
		var s := ShaderMaterial.new(); s.shader = load("res://shaders/peeler.gdshader"); s.set_shader_parameter("noise_tex", load("res://shaders/noise.png")); s.set_shader_parameter("part", {"blade": 1, "handle": 2}.get(str(m.name), 0)); m.material_override = s; m.custom_aabb = AABB(Vector3.ONE * -1.6, Vector3.ONE * 3.2); _tool_mats.append(s)
		if m.name == "blade": _blade = m
	bits = _particles(22, 0.5, Vector3(0.034, 0.007, 0.02), 2.0); bits.emitting = false; add_child(bits); bits.top_level = true
	drops = _particles(16, 0.42, Vector3(0.016, 0.016, 0.016), 2.6); drops.emitting = false; drops.color = Color(1.0, 0.98, 0.9); add_child(drops); drops.top_level = true
	chop = _particles(34, 0.75, Vector3(0.055, 0.055, 0.4), 4.4); chop.one_shot = true; chop.explosiveness = 0.95; chop.emitting = false; chop.direction = Vector3(0, 1, -0.6); add_child(chop)
	next(Game.pick_spud(), false); _refine()

func _refine() -> void:   # at the start, and whenever the quality setting changes
	_fine = Game.settings.quality; mesh_i.mesh = _ball([36, 60, 84][_fine]); _warm()

func _warm() -> void:   # draw one of everything out of sight under the counter, so the next stroke does not wait for shaders to compile
	_new = true; await get_tree().process_frame
	var p := Peel.new(_peel_mat.duplicate(), 0.1); add_child(p); var at := global_position + Vector3.DOWN * 1.4; p.hold(at, Vector3.UP, Vector3.RIGHT); p.feed(0.2, -1.0, 1.0, Vector3.RIGHT, 0.1, Vector3.UP, 0.02); p.draw()
	for q: CPUParticles3D in [bits, drops, chop]: q.global_position = at; q.restart(); q.emitting = true
	for i in 4: await get_tree().process_frame
	_new = false; p.queue_free(); chop.position = Vector3.ZERO
	for q: CPUParticles3D in [bits, drops, chop]: q.emitting = false; q.amount = q.amount   # setting the amount clears what is in the air; restart() would fire it again

func _skinned(shader: String) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/%s.gdshader" % shader); m.set_shader_parameter("skin_n", load("res://shaders/skin_n.png")); m.set_shader_parameter("skin_c", load("res://shaders/skin_c.png")); return m

func _board() -> Dictionary:
	var vp := SubViewport.new(); vp.size = Vector2i(MAP, MAP); vp.disable_3d = true; vp.use_hdr_2d = true; vp.gui_disable_input = true
	vp.render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER; vp.render_target_update_mode = SubViewport.UPDATE_DISABLED; add_child(vp)
	var r := ColorRect.new(); r.size = Vector2(MAP, MAP); r.mouse_filter = Control.MOUSE_FILTER_IGNORE; var c := ShaderMaterial.new(); c.shader = load("res://shaders/cut.gdshader"); r.material = c; vp.add_child(r)
	var m := _skinned("spud"); m.set_shader_parameter("cuts", vp.get_texture()); return {"mat": m, "vp": vp, "cut": c}

func _ball(n: int) -> BoxMesh: var b := BoxMesh.new(); b.size = Vector3.ONE * 2.0; b.subdivide_width = n; b.subdivide_height = n; b.subdivide_depth = n; return b

func _particles(n: int, life: float, size: Vector3, vel: float) -> CPUParticles3D:
	var p := CPUParticles3D.new(); var m := BoxMesh.new(); m.size = size; var mt := StandardMaterial3D.new(); mt.vertex_color_use_as_albedo = true; mt.roughness = 0.6; m.material = mt
	p.mesh = m; p.amount = n; p.lifetime = life; p.spread = 55; p.initial_velocity_min = vel * 0.5; p.initial_velocity_max = vel; p.gravity = Vector3(0, -9, 0)
	p.angular_velocity_min = -500; p.angular_velocity_max = 500; p.angle_max = 360; p.particle_flag_rotate_y = true; p.direction = Vector3.UP; p.scale_amount_min = 0.5
	return p

func _cell(d: Vector3) -> int:
	return mini(int(acos(clampf(d.y, -1, 1)) / PI * GH), GH - 1) * GW + posmod(int((atan2(d.z, d.x) / TAU + 0.5) * GW), GW)

# ------------------------------------------------------------------ potatoes
func next(id: String, drop := true) -> void:
	spud = id; _grid = PackedByteArray(); _grid.resize(GW * GH); _smp_done = PackedByteArray(); _smp_done.resize(N_SAMPLES); _done = 0
	_t = 0.0; _touched = false; _age = 0.0; _auto_part = 0.0; _aim = Vector3.ZERO; _near = 0.7 if id == "last" else 0.5; _biting = false; _queue.clear(); _wipe = true
	if _peel: _part(Vector3.ZERO)
	var last := id == "last"; var d: Array = Data.SPUDS["gold"] if last else Data.SPUDS[id]
	shape = SpudShape.new("a" if last else d[6], 0.7 if last or id == "gold" else 0.0)
	_smp_p.resize(N_SAMPLES)
	for i in N_SAMPLES: _smp_p[i] = _smp[i] * shape.radius(_smp[i])
	_cur = 1 - _cur; mat = _boards[_cur].mat; mesh_i.material_override = mat; _shade.material_override = mat; shape.dress(_boards[_cur].cut)
	_peel_mat = _peel_mat.duplicate(); var k: Array = SKIN.get("gold" if last else id, [0.0, 0.2, 0.4]); var sk := Color.html(d[4]); var fl := Color.html(d[5])
	for m: ShaderMaterial in [mat, _peel_mat]:
		shape.dress(m); m.set_shader_parameter("skin", sk); m.set_shader_parameter("flesh", fl); m.set_shader_parameter("net", k[0]); m.set_shader_parameter("spots", k[1]); m.set_shader_parameter("waxy", k[2])
		m.set_shader_parameter("mode", 4 if last else {"disco": 1, "crystal": 2, "cosmic": 3, "gold": 4, "hot": 5}.get(id, 0))
	mat.set_shader_parameter("heat", 0.0); mat.set_shader_parameter("bare", 0.0); mat.set_shader_parameter("gleam", -1.0); mat.set_shader_parameter("now", 0.0)
	bits.color = sk; chop.color = fl
	_scale = 1.02 if last else 0.74 * randf_range(0.94, 1.05); crown.visible = last; _crown_off = false; crown.position = Vector3(0.06, 1.0, -0.1); crown.rotation = Vector3(0.1, 0.3, -0.14); crown.scale = Vector3.ONE * 1.15
	_peel_mat.set_shader_parameter("size", _scale)
	body.scale = Vector3.ONE * _scale; body.rotation = Vector3(randf_range(-0.3, 0.3), randf_range(-0.35, 0.35), randf_range(-0.15, 0.15)); _om = Vector3.ZERO; _give = Vector3.ZERO; _give_v = Vector3.ZERO
	if _drop: _drop.kill()
	body.position = Vector3.ZERO
	if drop:
		body.position = Vector3(0, 2.6, 0); _drop = create_tween(); var t := _drop
		t.tween_property(body, "position", Vector3.ZERO, 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		t.tween_property(body, "scale", Vector3(1.1, 0.86, 1.1) * _scale, 0.05); t.tween_property(body, "scale", Vector3.ONE * _scale, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		Sfx.play("thud", randf_range(0.9, 1.15), -9)

func _need() -> float: return 0.85 if spud == "couch" else DONE_AT   # it will not help you, so it is forgiving
func progress() -> float: return float(_done) / N_SAMPLES / _need()
func time_left() -> float: return clampf(1.0 - _t / PAR, 0.0, 1.0)
func screen_pos() -> Vector2: return cam.unproject_position(global_position)

# ------------------------------------------------------------------ cutting
func _half() -> float:   # the last scraps get a slightly longer reach, so nobody has to hunt for them
	return minf(HALF * Game.brush * (1.45 if Game.frenzy > 0.0 else 1.0), 1.0) * (1.0 + 0.16 * smoothstep(0.55, 0.95, progress()))

## Sweeps the blade from a to b, facing fa at first and fb at the end. Returns how much new flesh it bared. The shape test matches shaders/cut.gdshader.
func _strip(a: Vector3, b: Vector3, n: Vector3, fa: Vector3, fb: Vector3, wa: float, wb: float, deep: float) -> int:
	var l := a.distance_to(b)
	_queue.append([Vector4(a.x, a.y, a.z, wa), Vector4(b.x, b.y, b.z, wb), Vector4(n.x, n.y, n.z, deep), Vector4(fa.x, fa.y, fa.z, _run), Vector4(fb.x, fb.y, fb.z, _run + l)])
	var x := (fa + fb).cross(n).normalized(); var m := (a + b) * 0.5; var skew := x.dot(b - a) / maxf(l, 1e-4); var w := maxf(wa, wb) * 0.98; var back := -0.26 * w; var got := 0
	for i in N_SAMPLES:
		if _smp_done[i]: continue
		var q := _smp_p[i] - a; var f := q.dot(fa)
		if f > back and (_smp_p[i] - b).dot(fb) < 0.07 and absf((_smp_p[i] - m).dot(x) - (clampf(f, 0.0, l) - l * 0.5) * skew) < w and q.dot(n) > -0.55: _smp_done[i] = 1; got += 1
	_done += got
	var r := a.length(); var d := (a + b).normalized(); var span := (w + l * 0.5 + 0.05) / r; var th := acos(clampf(d.y, -1, 1)); var st := sin(th); var cx := int((atan2(d.z, d.x) / TAU + 0.5) * GW)
	for y in range(maxi(0, int((th - span) / PI * GH)), mini(GH - 1, int((th + span) / PI * GH)) + 1):
		var hw := GW / 2 if st < span * 1.2 else mini(GW / 2, int(span / maxf(0.15, minf(st, sin((y + 0.5) / GH * PI))) / TAU * GW) + 1)
		for c in range(cx - hw, cx + hw + 1):
			var i := y * GW + posmod(c, GW)
			if _grid[i]: continue
			var o := _dirs[i] * r; var q := o - a; var f := q.dot(fa)
			if f > back and (o - b).dot(fb) < 0.04 and absf((o - m).dot(x) - (clampf(f, 0.0, l) - l * 0.5) * skew) < w and q.dot(n) > -0.55: _grid[i] = 1
	return got

## Moves the blade to a point on the surface, cutting on the way.
func _cut(p: Vector3) -> int:
	var d := p.normalized(); var n := shape.normal(d)
	if not _biting:
		_biting = true; _at = p; _norm = n; _run = 0.0; _bare_run = 0.0; _dir = Vector3.ZERO; _give_v -= body.global_basis.orthonormalized() * n * 0.55
		Sfx.play("nick", randf_range(0.92, 1.12), -13, 0.07); return 0
	var v := p - _at; var gap := v.length()
	if gap > 0.24:   # a fast flick: follow the curve of the potato, not the straight line through it
		var mid := (_at + p).normalized(); return _cut(mid * shape.radius(mid)) + _cut(p)
	n = (n + _norm).normalized(); v -= n * v.dot(n); var l := v.length()
	if l < 0.03: return 0
	var s := v / l
	if _dir != Vector3.ZERO and s.dot(_dir) < -0.2:   # turned back: this strip is done, start another
		_part(_world(_dir) * 1.2); _run = 0.0; _dir = s; Sfx.play("swivel", randf_range(0.9, 1.15), -21, 0.05)
	var half := _half(); var wa := half * lerpf(0.70, 1.0, smoothstep(0.0, 0.20, _run)); var wb := half * lerpf(0.70, 1.0, smoothstep(0.0, 0.20, _run + l)); var x := s.cross(n); var lo := 2.0; var hi := -2.0
	for j in 7:
		var u := j / 3.0 - 1.0
		if _grid[_cell((p + s * 0.05 + x * (u * wb * 0.88)).normalized())] == 0: lo = minf(lo, u); hi = maxf(hi, u)
	var deep := DEPTH * lerpf(0.72, 1.0, wb / half) * lerpf(1.0, 1.35, clampf((half - 0.40) / 0.4, 0.0, 1.0))
	# a hand turns the blade smoothly even when the pointer jitters, and the wider the blade the steadier
	var was := s if _dir == Vector3.ZERO else _dir; _dir = s if _dir == Vector3.ZERO else _dir.lerp(s, 1.0 - exp(-l / (0.06 + 0.10 * half))); _dir = (_dir - n * _dir.dot(n)).normalized(); var ax := _dir.cross(n)
	var got := _strip(_at, p, n, was, _dir, wa, wb, deep); _bite = 0.0
	if (hi - lo) * wb > 0.10:
		lo = maxf(-1.0, lo - 0.14); hi = minf(1.0, hi + 0.14); _bite = (hi - lo) * 0.5; _bare_run = 0.0
		if _peel == null: _peel = Peel.new(_peel_mat.duplicate(), half); add_child(_peel); _peel.landed.connect(_flop.bind(_peel))
		_pose_peel(p, n, _dir); _peel.feed(l * _scale, lo, hi, p, wb, ax, deep * 0.62)
		if _peel.full(): _part(_world(s) * 0.8)
	else:
		_bare_run += l
		if _bare_run > 0.12: _part(_world(s) * 1.0)
	_run += l; _at = p; _norm = shape.normal(d)
	return got

func _world(v: Vector3) -> Vector3: return body.global_basis.orthonormalized() * v
func _pose_peel(p: Vector3, n: Vector3, s: Vector3) -> void:
	var wn := _world(n); var ws := _world(s); _peel.hold(body.global_transform * p + wn * 0.022, (wn * 0.66 - ws * 0.75).normalized(), ws.cross(wn).normalized())

## The blade leaves the surface.
func _lift() -> void:
	if not _biting: return
	_biting = false
	if _run < 0.05:   # a tap still takes a nick out of the skin
		var s := (body.global_basis.inverse() * cam.global_basis.x); s = (s - _norm * s.dot(_norm)).normalized() * 0.16; var w := _half() * 0.86
		var f := s.normalized(); var got := _strip(_at - s, _at + s, _norm, f, f, w, w, DEPTH)
		if got > 0: _touched = true; bits.emitting = true
	else:
		_strip(_at, _at + _dir * 0.07, _norm, _dir, _dir, _half(), _half() * 0.7, DEPTH * 0.7); _part(_world(_dir) * 1.5 + _world(_norm) * 1.0)

## The strip on the blade comes away.
func _part(push: Vector3) -> void:
	if _peel == null: return
	var p := _peel; _peel = null
	if p.length < 0.10: p.queue_free(); return
	if p.length > 0.35: Sfx.play("snip", randf_range(0.9, 1.15), -15, 0.06)
	p.let_go(push + Vector3(randf_range(-0.5, 0.5), 0.5, 0.4), 1.0 / 60.0); _fallen.append(p)
	while _fallen.size() > 20: (_fallen.pop_front() as Peel).queue_free()
func _flop(speed: float, p: Peel) -> void: Sfx.play("flop", clampf(1.35 - p.length * 0.13, 0.8, 1.3) * randf_range(0.94, 1.06), clampf(-25.0 + p.length * 2.5 + speed, -24, -13), 0.05)

func _dab(d: Vector3, r: float) -> void:   # Muscle Memory peels by itself
	var n := shape.normal(d); var f := n.cross(Vector3(0.3, 1, 0.2)).normalized(); var s := f * r * 0.75; var p := d * shape.radius(d); _strip(p - s, p + s, n, f, f, r, r, DEPTH * 0.9)

func _flush() -> void:
	mat.set_shader_parameter("now", _age)
	if _queue.is_empty() and not _wipe: return
	var b: Dictionary = _boards[_cur]; var n := mini(_queue.size(), 24); var c: ShaderMaterial = b.cut; var k := [PackedVector4Array(), PackedVector4Array(), PackedVector4Array(), PackedVector4Array(), PackedVector4Array()]
	for i in n: for j in 5: k[j].append(_queue[i][j])
	c.set_shader_parameter("wipe", _wipe); c.set_shader_parameter("count", n); c.set_shader_parameter("now", _age)
	if n: c.set_shader_parameter("sa", k[0]); c.set_shader_parameter("sb", k[1]); c.set_shader_parameter("sn", k[2]); c.set_shader_parameter("fa", k[3]); c.set_shader_parameter("fb", k[4])
	_queue = _queue.slice(n); _wipe = false; (b.vp as SubViewport).render_target_update_mode = SubViewport.UPDATE_ONCE

# ------------------------------------------------------------------ input
func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_LEFT:
			_down = e.pressed
			if e.pressed: _pmouse = e.position; _mouse = e.position; _pdrag = Vector2.ZERO; _lift()
			else: _lift()
		elif e.button_index == MOUSE_BUTTON_RIGHT: _spin = e.pressed
	elif e is InputEventMouseMotion:
		_mouse = e.position
		if _spin:
			body.global_basis = (Basis(cam.global_basis.y, e.relative.x * 0.011) * Basis(cam.global_basis.x, e.relative.y * 0.011) * body.global_basis.orthonormalized()).scaled(Vector3.ONE * _scale)
			_lift()

## Potato-space point under the pointer, or ZERO.
func _hit(m: Vector2, reach: float) -> Vector3:
	var inv := body.global_transform.affine_inverse(); return shape.hit(inv * cam.project_ray_origin(m), (inv.basis * cam.project_ray_normal(m)).normalized(), reach)

func _process(dt: float) -> void:
	_age += dt; _busy = maxf(0.0, _busy - dt)
	if _fine != Game.settings.quality: _refine()
	if not is_visible_in_tree(): return
	if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) == false and _down and not OS.get_cmdline_user_args().has("--bot"): _down = false; _lift()
	var active: bool = enabled and not paused and (_down or Game.settings.hover) and not _spin and _busy <= 0.0
	var drag := _mouse - _pmouse; var moved := drag.length(); var got := 0; var hit_any := false
	if active:
		var steps := clampi(int(moved / 15.0) + 1, 1, 14); var m0 := _pdrag.limit_length(moved * 1.4)
		for i in range(1, steps + 1):   # round off the corners between frames
			var f := float(i) / steps; var g := f * f * f; var h := f * f
			var p := _hit(_pmouse * (2 * g - 3 * h + 1) + m0 * (g - 2 * h + f) + _mouse * (3 * h - 2 * g) + drag * (g - h), 0.20 if _biting else 0.02)
			if p == Vector3.ZERO: _lift(); continue
			hit_any = true; got += _cut(p)
		if hit_any and moved > 1.0: _touched = true
		if _touched and spud == "last" and not _crown_off:   # the crown comes off politely before peeling
			_crown_off = true; var ct := create_tween(); ct.tween_property(crown, "position", Vector3(1.0, 1.9, 0.2), 0.3).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD); ct.tween_property(crown, "position", Vector3(1.75, -0.72, 0.55), 0.35).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD); ct.parallel().tween_property(crown, "rotation", Vector3(0, 6.6, 0), 0.35)
	elif _biting: _lift()
	_pmouse = _mouse; _pdrag = drag
	if _touched: _t += dt
	# Muscle Memory perk
	var mm := Game.perk("muscle")
	if mm and enabled and _busy <= 0.0 and spud != "last" and _age > 0.25:
		_auto_part += dt * [0.0, 9.0, 20.0, 46.0][mm]
		while _auto_part >= 1.0:
			_auto_part -= 1.0
			for q in N_SAMPLES:
				if _smp_done[q] == 0: _dab(_smp[q], 0.2); break
	var pace := clampf(moved / maxf(dt, 0.001) / 1500.0, 0.0, 1.0)
	_speed = lerpf(_speed, pace if got > 0 else 0.0, 0.3)
	Sfx.loop_level(Sfx.peel, maxf(_speed * 1.1, pace * 0.12 if _biting else 0.0), 0.8 + _speed * 0.5); Sfx.loop_level(Sfx.crisp, _speed * _bite * 0.55, 0.85 + _speed * 0.4)
	bits.emitting = got > 0 or _new; drops.emitting = (got > 0 and _speed > 0.25) or _new; _juice = clampf(_juice + (dt * 0.6 if got > 0 else -dt * 0.08), 0.0, 1.0)
	_flush(); _turn(dt, got > 0); _body(dt, got > 0); _tool(dt); _fall(dt)
	if spud == "hot" and _busy <= 0.0:
		mat.set_shader_parameter("heat", clampf(_age / HOT_TIME, 0.0, 1.0))
		if _age > HOT_TIME: _finish(true)
	if enabled and _done >= int(N_SAMPLES * _need()) and _busy <= 0.0: _finish(false)

## Roll the least-peeled side towards the camera so strokes always have skin to find.
func _turn(dt: float, peeling: bool) -> void:
	if _spin or _busy > 0.0: _om = Vector3.ZERO; return
	var couch := spud == "couch" and Game.perk("muscle") == 0      # rolls over only for a right-drag, or once somebody has kept stroking where nothing is left
	if couch and _sulk < SULK:
		_sulk = 0.0 if peeling else _sulk + dt if _biting else _sulk
		_om = Vector3.ZERO; return
	if not _touched and _done == 0: body.rotate_object_local(Vector3.RIGHT, dt * 0.25); return
	# Aim at one patch, not at the average of everything left: a ring of skin averages out to nothing and would never turn.
	var b := body.global_basis.orthonormalized(); var to := (cam.global_position - global_position).normalized(); var to_l := (b.inverse() * to).normalized()
	var v := Vector3.ZERO; var skin := false
	if _aim != Vector3.ZERO:
		for i in N_SAMPLES:
			if _smp_done[i]: continue
			var k := _smp[i].dot(_aim)
			if k > _near: v += _smp[i]; skin = skin or k > (0.95 if spud == "last" else 0.9)   # the last potato is bigger, so a stroke spans less of it
	# Facing the bare middle of a ring of skin, where strokes find nothing: from here on go round it in smaller patches.
	var facing := _aim != Vector3.ZERO and (b * _aim).dot(to) > 0.96; _dry = _dry + dt if facing and _biting and not peeling else 0.0
	var hollow := facing and (not skin or _dry > 0.35)
	if hollow: _near = 0.86 if _near < 0.8 else 0.97; _dry = 0.0
	if hollow or v.length() < (1.5 if _near < 0.8 else 0.5):   # this patch is finished: take the closest skin to the camera and gather its neighbours
		var best := -2.0; var seed_ := Vector3.ZERO
		for i in N_SAMPLES:
			if _smp_done[i] == 0 and _smp[i].dot(to_l) > best: best = _smp[i].dot(to_l); seed_ = _smp[i]
		if seed_ == Vector3.ZERO: return
		v = Vector3.ZERO
		for i in N_SAMPLES: if _smp_done[i] == 0 and _smp[i].dot(seed_) > _near: v += _smp[i]
	_aim = v.normalized(); var from := (b * _aim).normalized()
	var ang := from.angle_to(to); var ax := from.cross(to)
	if couch and ang < 0.15 and skin: _sulk = 0.0      # that was enough effort for now
	if ax.length() < 0.01: ax = cam.global_basis.x
	var want := ax.normalized() * (clampf(ang * (3.0 if peeling else 3.8), 0.6, 4.8) if ang >= 0.12 else 0.0)
	_om = _om.lerp(want, 1.0 - exp(-dt * 18.0))   # it has weight: rolls into a turn and out of it
	if _om.length() > 0.01: body.global_basis = (Basis(_om.normalized(), _om.length() * dt) * b).scaled(body.scale)

## The potato gives under the blade and settles back.
func _body(dt: float, peeling: bool) -> void:
	if _biting: _give_v += (_world(_dir) * pace_push(peeling) - _world(_norm) * 0.5) * dt * 3.0
	_give_v += (-_give * 420.0 - _give_v * 19.0) * minf(dt, 0.03); _give = (_give + _give_v * minf(dt, 0.03)).limit_length(0.05)
	if _busy <= 0.0 and not (_drop and _drop.is_running()): body.position = _give
func pace_push(peeling: bool) -> float: return (3.4 if peeling else 1.6) * minf(1.0, _pdrag.length() / 12.0)

# ------------------------------------------------------------------ the peeler
func _tool(dt: float) -> void:
	tool_node.visible = enabled and not (Game.at_cap() and spud != "last")
	var c := cam.global_basis; var cur := tool_node.global_transform; var cb := cur.basis.orthonormalized(); var pos: Vector3; var y: Vector3; var x: Vector3; var want := 0.0
	var lean := c.x * 0.80 - c.y * 0.34 + c.z * 0.18; var fast := 14.0
	if _biting:
		var n := _world(_norm); var s := _world(_dir) if _dir != Vector3.ZERO else c.x
		# a Y-peeler's handle lies in the plane of the stroke; which side it leans to is the hand's choice, and it does not like to change
		var side := 1.0 if s.dot(lean * 0.75 + cb.y) >= 0.0 else -1.0; y = (n * 0.62 + s * side * maxf(absf(s.dot(lean)), 0.62)).normalized(); x = n.cross(s).normalized()
		pos = body.global_transform * _at - n * 0.004 + n * randf_range(-0.004, 0.004) * _speed; fast = 34.0
		if x.dot(cb.x) < 0.0: x = -x
		var up := n * 0.975 + s * 0.22; want = atan2(x.dot(y.cross(up)), y.dot(up))   # the blade tips its leading edge into the cut
	else:
		var m := screen_pos() + Vector2(-170, -190) if away else _mouse; var p := _hit(m, 0.0)
		if p != Vector3.ZERO and _busy <= 0.0:   # hovering: held just off the skin, ready
			var n := _world(shape.normal(p.normalized())); pos = body.global_transform * p + n * 0.13; y = (n * 0.62 + lean * 0.80 + c.y * 0.25).normalized(); want = 0.35
		else:
			var pl := Plane(c.z, global_position + c.z * 1.0); var h = pl.intersects_ray(cam.project_ray_origin(m), cam.project_ray_normal(m))
			if h == null: return
			var off: Vector3 = h - global_position
			pos = h if off.length() <= 2.3 else global_position + off.normalized() * 2.3
			y = (c.x * 0.6 + c.y * 0.65 + c.z * 0.4).normalized()
		x = c.x if absf(y.dot(c.x)) < 0.9 else c.y
	x = (x - y * x.dot(y)).normalized(); var k := 1.0 - exp(-dt * fast)
	var q := Basis(cb.get_rotation_quaternion().slerp(Basis(x, y, x.cross(y)).get_rotation_quaternion(), k))
	tool_node.global_transform = Transform3D(q.scaled(Vector3.ONE * TOOL), cur.origin.lerp(pos, 1.0 - exp(-dt * (70.0 if _biting else 18.0))))
	# the blade hangs on two pins: stiff in the cut, loose and rattling in the air
	var stiff := 1600.0 if _biting else 260.0; var h_dt := minf(dt, 0.033) / 4.0
	for i in 4: _swing_v += ((want - _swing) * stiff - _swing_v * (62.0 if _biting else 7.0)) * h_dt; _swing += _swing_v * h_dt
	_blade.rotation.x = clampf(_swing, -1.7, 1.7)
	_wide = lerpf(_wide, _half() * _scale / TOOL - 0.30, 1.0 - exp(-dt * 10.0))
	for m in _tool_mats: m.set_shader_parameter("widen", _wide); m.set_shader_parameter("juice", _juice)
	if _biting: var g := body.global_transform * _at; var n := _world(_norm); bits.global_position = g; bits.direction = n + Vector3.UP * 0.5; drops.global_position = g; drops.direction = n + _world(_dir) * 0.8

# ------------------------------------------------------------------ peel in the air and on the board
func _fall(dt: float) -> void:
	var floor_y := global_position.y - 0.715; var board := Rect2(-1.62, 3.27, 3.24, 1.86); var awake := 0
	if _peel: _peel.wither(dt); if _peel.age > Peel.LIFE - 1.0: _part(Vector3.ZERO)      # a slow stroke: cut loose in time to fall
	if _peel and _biting and _dir != Vector3.ZERO:
		_pose_peel(_at, _norm, _dir); _peel.tick(dt, body.global_transform, shape, floor_y, board, global_position.y - 0.84)
	for i in range(_fallen.size() - 1, -1, -1):
		var p := _fallen[i]; p.dry(dt)
		if p.wither(dt): _fallen.remove_at(i); p.queue_free(); continue
		if p.asleep: continue
		awake += 1
		if awake > 6 and p.on_floor(): p.asleep = true; continue
		p.tick(dt, body.global_transform, shape, floor_y + (i % 5) * 0.012, board, global_position.y - 0.84 + (i % 5) * 0.012)

# ------------------------------------------------------------------ finishing
func _finish(failed: bool) -> void:
	_biting = false; _part(Vector3(0.6, 1.4, 0.8)); _busy = 0.2; var speedy := _touched and _t <= PAR and not failed and spud != "last"; var id := spud
	var auto := not _touched
	_flush(); chop.restart(); chop.emitting = true
	if id == "last": enabled = false; Sfx.play("boom")
	else: Sfx.play("boom" if failed else "chop", 1.5 if failed else randf_range(0.92, 1.1), -4.0 if not failed else -2.0); Sfx.play("perfect" if speedy else "pop", randf_range(0.97, 1.05), -7)
	# the finished potato flies off with every facet the player cut; the last scraps of skin let go on the way
	var ghost := MeshInstance3D.new(); ghost.mesh = mesh_i.mesh; ghost.custom_aabb = mesh_i.custom_aabb; ghost.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; var gm: Material = mat
	if failed: var burnt := mat.duplicate(); burnt.set_shader_parameter("flesh", Color(0.12, 0.08, 0.06)); gm = burnt
	ghost.material_override = gm; add_child(ghost); ghost.global_transform = body.global_transform
	var show_ := create_tween(); show_.tween_method(func(v: float): gm.set_shader_parameter("bare", minf(1.0, v * 4.0)); gm.set_shader_parameter("gleam", v), 0.0, 1.0, 0.24)
	gone = ghost; gone_size = Vector3(shape.radius(Vector3.RIGHT), shape.radius(Vector3.UP), shape.radius(Vector3.BACK)); var n := Game.hand_peel(id, speedy, failed, auto)
	if gone:                    # nobody caught it: it flies off into the distance
		var t := create_tween(); t.tween_property(ghost, "scale", Vector3.ONE * _scale * 1.18, 0.05)
		t.tween_property(ghost, "position", Vector3(-0.4, 1.5, -2.6), 0.24).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD); t.parallel().tween_property(ghost, "scale", Vector3.ONE * 0.08, 0.24); t.parallel().tween_property(ghost, "rotation", ghost.rotation + Vector3(4, 2, 0), 0.24); t.tween_callback(ghost.queue_free); gone = null
	finished_potato.emit(id, screen_pos(), {"n": n, "speedy": speedy, "failed": failed, "auto": auto, "t": _t})
	if id != "last": next(Game.pick_spud())
	else: body.visible = false
