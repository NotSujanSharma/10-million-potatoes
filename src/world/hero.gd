class_name Hero extends Node3D
## The potato in front of the player: ray hits, painting the peel mask, the ribbon of peel, finishing.

signal finished_potato(id: String, screen_pos: Vector2, info: Dictionary)

const W := 128
const H := 64
const N_SAMPLES := 340
const DONE_AT := 0.94
const PAR := 4.0
const HOT_TIME := 6.0
const RG := Vector2i(48, 24)
const SHAPES := {"a": "potato_a", "b": "potato_b", "c": "potato_c"}

var cam: Camera3D
var spud := "russet"
var body: Node3D            # rotates
var mesh_i: MeshInstance3D
var mat: ShaderMaterial
var peel_mat: ShaderMaterial
var tool_node: Node3D
var bits: CPUParticles3D
var chop: CPUParticles3D
var ribbon: MeshInstance3D
var crown: Node3D
var enabled := true
var paused := false   # a dialog or the shutter is in front

var _mask := PackedByteArray()
var _img: Image
var _tex: ImageTexture
var _dirs := PackedVector3Array()
var _smp := PackedVector3Array()
var _smp_done := PackedByteArray()
var _done := 0
var _radii := {}            # shape -> PackedFloat32Array
var _meshes := {}
var _rad: PackedFloat32Array
var _scale := 0.74
var _down := false
var _spin := false
var _mouse := Vector2.ZERO
var _pmouse := Vector2.ZERO
var _last_dir := Vector3.ZERO
var _t := 0.0               # time since first touch
var _touched := false
var _age := 0.0
var _auto_part := 0.0
var _rib_len := 0.0
var _rib := {"p": Vector3.ZERO, "s": Vector3.RIGHT, "n": Vector3.UP, "x": Vector3.BACK}
var _fallen: Array = []
var _speed := 0.0
var _busy := 0.0
var _dirty := false
var _crown_off := false
var _aim := Vector3.ZERO   # local direction of the patch being turned to the camera
var _vel := Vector2.ZERO

func _ready() -> void:
	for y in H:
		var th := (y + 0.5) / H * PI
		for x in W:
			var ph := ((x + 0.5) / W - 0.5) * TAU
			_dirs.append(Vector3(sin(th) * cos(ph), cos(th), sin(th) * sin(ph)))
	for i in N_SAMPLES:
		var y := 1.0 - (i + 0.5) * 2.0 / N_SAMPLES; var r := sqrt(1.0 - y * y); var a := i * 2.399963
		_smp.append(Vector3(cos(a) * r, y, sin(a) * r))
	_img = Image.create_empty(W, H, false, Image.FORMAT_R8); _tex = ImageTexture.create_from_image(_img)
	mat = ShaderMaterial.new(); mat.shader = load("res://shaders/potato.gdshader"); mat.set_shader_parameter("mask", _tex)
	peel_mat = ShaderMaterial.new(); peel_mat.shader = load("res://shaders/peel.gdshader")
	for k in SHAPES:
		var s: Node = load("res://models/%s.glb" % SHAPES[k]).instantiate()
		var m: Mesh = (s.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
		_meshes[k] = m; _radii[k] = _radius_table(m); s.free()
	body = Node3D.new(); add_child(body)
	mesh_i = MeshInstance3D.new(); mesh_i.material_override = mat; mesh_i.lod_bias = 100.0; body.add_child(mesh_i)
	crown = load("res://models/crown.glb").instantiate(); add_child(crown); crown.visible = false
	tool_node = load("res://models/peeler.glb").instantiate(); tool_node.scale = Vector3.ONE * 0.95; add_child(tool_node); tool_node.top_level = true
	ribbon = MeshInstance3D.new(); ribbon.material_override = peel_mat; add_child(ribbon); ribbon.top_level = true
	bits = _particles(26, 0.5, Vector3(0.045, 0.012, 0.03), 2.2); bits.emitting = false; add_child(bits); bits.top_level = true
	chop = _particles(34, 0.75, Vector3(0.055, 0.055, 0.4), 4.4); chop.one_shot = true; chop.explosiveness = 0.95; chop.emitting = false; chop.direction = Vector3(0, 1, -0.6); add_child(chop)
	next(Game.pick_spud(), false)

func _particles(n: int, life: float, size: Vector3, vel: float) -> CPUParticles3D:
	var p := CPUParticles3D.new(); var m := BoxMesh.new(); m.size = size; var mt := StandardMaterial3D.new(); mt.vertex_color_use_as_albedo = true; mt.roughness = 0.6; m.material = mt
	p.mesh = m; p.amount = n; p.lifetime = life; p.spread = 55; p.initial_velocity_min = vel * 0.5; p.initial_velocity_max = vel; p.gravity = Vector3(0, -9, 0)
	p.angular_velocity_min = -500; p.angular_velocity_max = 500; p.angle_max = 360; p.particle_flag_rotate_y = true; p.direction = Vector3.UP
	return p

func _radius_table(m: Mesh) -> PackedFloat32Array:
	var t := PackedFloat32Array(); t.resize(RG.x * RG.y); var c := PackedInt32Array(); c.resize(t.size())
	for s in m.get_surface_count():
		for v: Vector3 in m.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
			var i := _bin(v.normalized()); t[i] += v.length(); c[i] += 1
	for i in t.size(): if c[i]: t[i] /= c[i]
	for pass_ in 6:
		for i in t.size():
			if t[i] > 0.0: continue
			var y := i / RG.x; var x := i % RG.x; var s := 0.0; var k := 0
			for o in [[-1, 0], [1, 0], [0, -1], [0, 1]]:
				var yy := clampi(y + o[1], 0, RG.y - 1); var q := yy * RG.x + posmod(x + o[0], RG.x)
				if t[q] > 0.0: s += t[q]; k += 1
			if k: t[i] = s / k
	return t
func _bin(d: Vector3) -> int:
	return mini(int(acos(clampf(d.y, -1, 1)) / PI * RG.y), RG.y - 1) * RG.x + posmod(int((atan2(d.z, d.x) / TAU + 0.5) * RG.x), RG.x)

# ------------------------------------------------------------------ potatoes
func next(id: String, drop := true) -> void:
	spud = id; _mask = PackedByteArray(); _mask.resize(W * H); _smp_done = PackedByteArray(); _smp_done.resize(N_SAMPLES); _done = 0
	_t = 0.0; _touched = false; _age = 0.0; _auto_part = 0.0; _dirty = true; _last_dir = Vector3.ZERO; _aim = Vector3.ZERO
	var last := id == "last"; var d: Array = Data.SPUDS["gold"] if last else Data.SPUDS[id]
	var shape: String = "a" if last else d[6]
	mesh_i.mesh = _meshes[shape]; _rad = _radii[shape]
	var sk := Color.html(d[4]); var fl := Color.html(d[5])
	mat.set_shader_parameter("skin", sk); mat.set_shader_parameter("flesh", fl); mat.set_shader_parameter("heat", 0.0)
	mat.set_shader_parameter("mode", 4 if last else {"disco": 1, "crystal": 2, "cosmic": 3, "gold": 4, "hot": 5}.get(id, 0))
	peel_mat = peel_mat.duplicate(); peel_mat.set_shader_parameter("skin", sk); peel_mat.set_shader_parameter("flesh", fl); ribbon.material_override = peel_mat
	bits.color = sk; chop.color = fl
	_scale = 1.02 if last else 0.74 * randf_range(0.94, 1.05); crown.visible = last; _crown_off = false; crown.position = Vector3(0.06, 1.0, -0.1); crown.rotation = Vector3(0.1, 0.3, -0.14); crown.scale = Vector3.ONE * 1.15
	body.scale = Vector3.ONE * _scale; body.rotation = Vector3(randf_range(-0.3, 0.3), randf_range(-0.35, 0.35), randf_range(-0.15, 0.15))
	if drop:
		body.position = Vector3(0, 2.6, 0); var t := create_tween()
		t.tween_property(body, "position", Vector3.ZERO, 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		t.tween_property(body, "scale", Vector3(1.1, 0.86, 1.1) * _scale, 0.05); t.tween_property(body, "scale", Vector3.ONE * _scale, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		Sfx.play("thud", randf_range(0.9, 1.15), -9)

func _need() -> float: return 0.85 if spud == "couch" else DONE_AT   # it will not help you, so it is forgiving
func progress() -> float: return float(_done) / N_SAMPLES / _need()
func time_left() -> float: return clampf(1.0 - _t / PAR, 0.0, 1.0)
func screen_pos() -> Vector2: return cam.unproject_position(global_position)

func _paint(dir: Vector3, r: float) -> int:
	var cin := cos(r * 0.82); var cout := cos(r * 1.12); var th := acos(clampf(dir.y, -1, 1)); var ph := atan2(dir.z, dir.x)
	var y0 := maxi(0, int((th - r * 1.15) / PI * H)); var y1 := mini(H - 1, int((th + r * 1.15) / PI * H) + 1)
	var cx := int((ph / TAU + 0.5) * W); var k := 255.0 / (cin - cout); var ct := cos(th); var st := maxf(1e-4, sin(th))
	for y in range(y0, y1 + 1):
		var ya := (y + 0.5) / H * PI; var cd := (cout - ct * cos(ya)) / (st * sin(ya))   # exact half-width of the brush circle on this row
		if cd >= 1.0: continue
		var hw := W / 2 if cd <= -1.0 else mini(W / 2, int(acos(cd) / TAU * W) + 2)
		for x in range(cx - hw, cx + hw + 1):
			var i := y * W + posmod(x, W); var dt := dir.dot(_dirs[i])
			if dt > cout:
				var v := mini(255, int((dt - cout) * k))
				if v > _mask[i]: _mask[i] = v
	var c := cos(r); var got := 0
	for i in N_SAMPLES:
		if _smp_done[i] == 0 and dir.dot(_smp[i]) > c: _smp_done[i] = 1; got += 1
	_done += got; _dirty = true
	return got

## Local-space hit on the potato surface under a screen position, or ZERO.
func _hit(m: Vector2) -> Vector3:
	var inv := body.global_transform.affine_inverse(); var o := inv * cam.project_ray_origin(m); var d := (inv.basis * cam.project_ray_normal(m)).normalized()
	var b := o.dot(d); var c := o.length_squared() - 3.6; var disc := b * b - c
	if disc < 0.0: return Vector3.ZERO
	var t := -b - sqrt(disc)
	for i in 80:
		var p := o + d * t; var l := p.length()
		if l < 0.001 or l <= _rad[_bin(p / l)]: return p
		t += maxf(0.02, (l - _rad[_bin(p / l)]) * 0.45)
		if t > -b + sqrt(disc): break
	return Vector3.ZERO

# ------------------------------------------------------------------ input
func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_LEFT:
			_down = e.pressed
			if e.pressed: _pmouse = e.position; _mouse = e.position; _last_dir = Vector3.ZERO
			else: _detach()
		elif e.button_index == MOUSE_BUTTON_RIGHT: _spin = e.pressed
	elif e is InputEventMouseMotion:
		_mouse = e.position
		if _spin:
			body.global_basis = (Basis(cam.global_basis.y, e.relative.x * 0.011) * Basis(cam.global_basis.x, e.relative.y * 0.011) * body.global_basis.orthonormalized()).scaled(Vector3.ONE * _scale)
			_last_dir = Vector3.ZERO

func _process(dt: float) -> void:
	_age += dt; _busy = maxf(0.0, _busy - dt)
	if not is_visible_in_tree(): return
	if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) == false and _down and not OS.get_cmdline_user_args().has("--bot"): _down = false; _detach()
	var active: bool = enabled and not paused and (_down or Game.settings.hover) and not _spin and _busy <= 0.0
	var moved := _mouse.distance_to(_pmouse); var got := 0; var hit_any := false
	_vel = _vel.lerp((_mouse - _pmouse) / maxf(dt, 0.001), 0.35)
	var radius := 0.36 * Game.brush * (1.45 if Game.frenzy > 0.0 else 1.0)
	if active:
		var steps := clampi(int(moved / 16.0) + 1, 1, 14)
		for i in range(1, steps + 1):
			var p := _hit(_pmouse.lerp(_mouse, float(i) / steps))
			if p == Vector3.ZERO: _last_dir = Vector3.ZERO; continue
			hit_any = true; var d := p.normalized()
			if _last_dir != Vector3.ZERO and _last_dir.angle_to(d) > radius * 0.6:
				got += _paint(_last_dir.slerp(d, 0.5), minf(radius, 1.0))
			got += _paint(d, minf(radius, 1.0)); _follow(p, d, dt); _last_dir = d
		if hit_any and moved > 1.0: _touched = true
		if _touched and spud == "last" and not _crown_off:   # the crown comes off politely before peeling
			_crown_off = true; var ct := create_tween(); ct.tween_property(crown, "position", Vector3(1.0, 1.9, 0.2), 0.3).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD); ct.tween_property(crown, "position", Vector3(1.75, -0.72, 0.55), 0.35).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD); ct.parallel().tween_property(crown, "rotation", Vector3(0, 6.6, 0), 0.35)
	_pmouse = _mouse
	if _touched: _t += dt
	# Muscle Memory perk
	var mm := Game.perk("muscle")
	if mm and enabled and _busy <= 0.0 and spud != "last" and _age > 0.25:
		_auto_part += dt * [0.0, 9.0, 20.0, 46.0][mm]
		while _auto_part >= 1.0:
			_auto_part -= 1.0
			for q in N_SAMPLES:
				if _smp_done[q] == 0: _paint(_smp[q], 0.2); break
	_speed = lerpf(_speed, clampf(moved / maxf(dt, 0.001) / 1500.0, 0.0, 1.0) if got > 0 else 0.0, 0.3)
	Sfx.loop_level(Sfx.peel, _speed * 1.1, 0.8 + _speed * 0.5)
	bits.emitting = got > 0
	if got > 0: _rib_len += minf(0.32, 0.03 + moved * 0.0045)
	elif not hit_any or moved < 0.5: if _rib_len > 0.5 and not hit_any: _detach()
	if _rib_len > 3.4: _detach()
	_draw_ribbon(); _tool(hit_any, dt); _turn(dt, got > 0); _settle(dt)
	if spud == "hot" and _busy <= 0.0:
		mat.set_shader_parameter("heat", clampf(_age / HOT_TIME, 0.0, 1.0))
		if _age > HOT_TIME: _finish(true)
	if _dirty: _dirty = false; _img.set_data(W, H, false, Image.FORMAT_R8, _mask); _tex.update(_img)
	if enabled and _done >= int(N_SAMPLES * _need()) and _busy <= 0.0: _finish(false)

## Roll the least-peeled side towards the camera so strokes always have skin to find.
func _turn(dt: float, peeling: bool) -> void:
	if _spin or _busy > 0.0: return
	if spud == "couch" and Game.perk("muscle") == 0: return
	if not _touched and _done == 0: body.rotate_object_local(Vector3.RIGHT, dt * 0.25); return
	# Aim at one patch, not at the average of everything left: a ring of skin averages out to nothing and would never turn.
	var b := body.global_basis.orthonormalized(); var to := (cam.global_position - global_position).normalized(); var to_l := (b.inverse() * to).normalized()
	var v := Vector3.ZERO
	if _aim != Vector3.ZERO:
		for i in N_SAMPLES: if _smp_done[i] == 0 and _smp[i].dot(_aim) > 0.5: v += _smp[i]
	if v.length() < 1.5:   # this patch is finished: take the closest skin to the camera and gather its neighbours
		var best := -2.0; var seed_ := Vector3.ZERO
		for i in N_SAMPLES:
			if _smp_done[i] == 0 and _smp[i].dot(to_l) > best: best = _smp[i].dot(to_l); seed_ = _smp[i]
		if seed_ == Vector3.ZERO: return
		v = Vector3.ZERO
		for i in N_SAMPLES: if _smp_done[i] == 0 and _smp[i].dot(seed_) > 0.5: v += _smp[i]
	_aim = v.normalized(); var from := (b * _aim).normalized()
	var ang := from.angle_to(to)
	if ang < 0.12: return
	var ax := from.cross(to)
	if ax.length() < 0.01: ax = cam.global_basis.x
	var sp := clampf(ang * (2.6 if peeling else 3.4), 0.5, 4.2)
	body.global_basis = (Basis(ax.normalized(), minf(ang, sp * dt)) * b).scaled(body.scale)

func _follow(p: Vector3, d: Vector3, _dt: float) -> void:
	var g := body.global_transform * p; var n := (g - global_position).normalized()
	var c := cam.global_basis; var s := (c.x * _vel.x - c.y * _vel.y); s = (s - n * s.dot(n))
	s = s.normalized() if s.length() > 20.0 else _rib.s
	_rib.p = g + n * 0.015; _rib.n = n; _rib.s = (_rib.s as Vector3).lerp(s, 0.35).normalized(); _rib.x = (_rib.s as Vector3).cross(n).normalized()
	bits.global_position = g; bits.direction = n + Vector3.UP * 0.5

func _tool(on: bool, dt: float) -> void:
	tool_node.visible = enabled and not (Game.at_cap() and spud != "last")
	var target: Transform3D; var c := cam.global_basis
	if on and _rib.x.length() > 0.5:
		var y := ((_rib.n as Vector3) * 0.55 + c.x * 0.62 - c.y * 0.35 + c.z * 0.25).normalized(); var x: Vector3 = _rib.x
		if x.dot(c.x) < 0.0: x = -x
		x = (x - y * x.dot(y)).normalized(); target = Transform3D(Basis(x, y, x.cross(y)), _rib.p)
	else:
		var pl := Plane(c.z, global_position + c.z * 1.0); var h = pl.intersects_ray(cam.project_ray_origin(_mouse), cam.project_ray_normal(_mouse))
		if h == null: return
		var off: Vector3 = h - global_position
		if off.length() > 2.3: h = global_position + off.normalized() * 2.3
		var y := (c.x * 0.6 + c.y * 0.65 + c.z * 0.4).normalized(); var x := (c.x - y * c.x.dot(y)).normalized(); target = Transform3D(Basis(x, y, x.cross(y)), h)
	var k := 1.0 - exp(-dt * (45.0 if on else 16.0)); var cur := tool_node.global_transform
	tool_node.global_transform = Transform3D(Basis(cur.basis.get_rotation_quaternion().slerp(target.basis.get_rotation_quaternion(), k)).scaled(Vector3.ONE * 0.9), cur.origin.lerp(target.origin, k))

# ------------------------------------------------------------------ the ribbon of peel
func _ribbon_mesh() -> ArrayMesh:
	var n := clampi(int(_rib_len / 0.07), 2, 48); var ds := _rib_len / n; var w := clampf(0.27 * Game.brush, 0.2, 0.62) * _scale * 0.9
	var v := PackedVector3Array(); var nr := PackedVector3Array(); var uv := PackedVector2Array(); var ix := PackedInt32Array()
	var p := Vector3.ZERO; var a := 0.5; var s: Vector3 = _rib.s; var up: Vector3 = _rib.n; var x: Vector3 = _rib.x
	for i in n + 1:
		var t := s * cos(a) + up * sin(a); var nn := (t.cross(x)).normalized(); var q := float(i) / n; var ww := w * (0.55 + 0.45 * minf(1.0, minf(q, 1.0 - q) * 7.0)) * 0.5
		var drift := x * (sin(i * 0.19) * 0.05 + i * ds * 0.16)
		v.append(p + drift - x * ww); v.append(p + drift + x * ww); nr.append(nn); nr.append(nn); uv.append(Vector2(0, i * ds)); uv.append(Vector2(1, i * ds))
		p += t * ds; a += ds * (2.7 + 3.6 / (1.0 + i * ds * 1.2))
		if i < n: var k := i * 2; ix.append_array([k, k + 1, k + 2, k + 1, k + 3, k + 2])
	var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_NORMAL] = nr; arr[Mesh.ARRAY_TEX_UV] = uv; arr[Mesh.ARRAY_INDEX] = ix
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr); return m
func _draw_ribbon() -> void:
	if _rib_len < 0.12: ribbon.visible = false; return
	ribbon.visible = true; ribbon.global_transform = Transform3D(Basis.IDENTITY, _rib.p); ribbon.mesh = _ribbon_mesh()

func _detach() -> void:
	if _rib_len > 0.3:
		var m := MeshInstance3D.new(); m.mesh = _ribbon_mesh(); m.material_override = peel_mat; add_child(m); m.top_level = true; m.global_position = _rib.p
		_fallen.append({"n": m, "v": (_rib.s as Vector3) * 1.3 + (_rib.n as Vector3) * 1.0 + Vector3(randf_range(-0.8, 0.8), 1.2, 0.5), "w": Vector3(randf_range(-5, 5), randf_range(-5, 5), randf_range(-5, 5)), "rest": false, "floor": global_position.y - 0.74 + randf() * 0.06})
		while _fallen.size() > 16: _fallen[0].n.queue_free(); _fallen.pop_front()
	_rib_len = 0.0; ribbon.visible = false

func _settle(dt: float) -> void:
	for f in _fallen:
		if f.rest: continue
		var n: MeshInstance3D = f.n; f.v.y -= 11.0 * dt; n.global_position += f.v * dt; n.rotate_x(f.w.x * dt); n.rotate_z(f.w.z * dt)
		var on_table: bool = absf(n.global_position.x - global_position.x) < 6.0 and absf(n.global_position.z - global_position.z) < 1.3
		if on_table and f.v.y < 0 and n.global_position.y < f.floor + 0.1: f.rest = true; n.global_position.y = f.floor + 0.08; n.scale = Vector3(1, 0.7, 1)
		elif n.global_position.y < -4.0: f.rest = true; n.visible = false

# ------------------------------------------------------------------ finishing
func _finish(failed: bool) -> void:
	_detach(); _busy = 0.2; var speedy := _touched and _t <= PAR and not failed and spud != "last"; var id := spud
	var auto := not _touched
	_mask.fill(255); _dirty = true; chop.restart(); chop.emitting = true
	if id == "last": enabled = false; Sfx.play("boom")
	else: Sfx.play("boom" if failed else "chop", 1.5 if failed else randf_range(0.92, 1.1), -4.0 if not failed else -2.0); Sfx.play("perfect" if speedy else "pop", randf_range(0.97, 1.05), -7)
	var ghost := MeshInstance3D.new(); ghost.mesh = mesh_i.mesh; var gm := StandardMaterial3D.new(); gm.albedo_color = Color.html(Data.SPUDS["gold" if id == "last" else id][5]) if not failed else Color(0.12, 0.08, 0.06); gm.roughness = 0.4; ghost.material_override = gm
	add_child(ghost); ghost.global_transform = body.global_transform
	var t := create_tween(); t.tween_property(ghost, "scale", Vector3.ONE * _scale * 1.18, 0.05)
	t.tween_property(ghost, "position", Vector3(-0.4, 1.5, -2.6), 0.24).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD); t.parallel().tween_property(ghost, "scale", Vector3.ONE * 0.08, 0.24); t.parallel().tween_property(ghost, "rotation", ghost.rotation + Vector3(4, 2, 0), 0.24); t.tween_callback(ghost.queue_free)
	var n := Game.hand_peel(id, speedy, failed, auto)
	finished_potato.emit(id, screen_pos(), {"n": n, "speedy": speedy, "failed": failed, "auto": auto, "t": _t})
	if id != "last": next(Game.pick_spud())
	else: body.visible = false
