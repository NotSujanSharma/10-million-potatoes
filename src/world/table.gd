class_name Table extends Node3D
## Everything on the counter you work at: board, bowl, crate, fries, salt, towel, fryer, serving ledge and the counter itself.
## Shapes, resting places and bounced light come from tools/table.py, surfaces from tools/table_tex.py, materials from shaders/table/.
## The counter is polished, so it mirrors what stands on it. The camera hardly moves, so that reflection is photographed once
## per location with a camera held under the counter, and costs nothing after that.

const DIR := "res://shaders/table/"
const SEEN := 2            # render layer of the things the counter mirrors
const TONES := {"trim": [Color("c3c8c8"), 0.35, true], "brass": [Color("c9a050"), 0.45, true], "nails": [Color("5d4a40"), 1.0, false], "lid": [Color("dcdfe0"), 0.06, false], "steel": [Color("cfd2d0"), 0.30, true], "bell": [Color("d8a840"), 0.04, false]}

var hero: Hero
var cam: Camera3D
var parts := {}            # name -> MeshInstance3D
var _mats: Array[ShaderMaterial] = []
var _wood: ShaderMaterial
var _top: ShaderMaterial
var _vp: SubViewport
var _eye: Camera3D
var _due := -1             # frames until the next photograph
var _size := Vector2i.ZERO
var _fov := 0.0
var _job := -1
var _dim := 1.0
var _lift := 0.0
var _juice := 0.0
var _wet := 0.0
var _was_wet := false
var _twice: Label3D          # burnt into the wood beside the hole

func _ready() -> void:
	var root: Node3D = load("res://models/table.glb").instantiate(); add_child(root)
	for m: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false): _dress(m, str(m.name))
	_twice = Label3D.new(); _twice.text = "×2"; _twice.font = Look.display; _twice.font_size = 72; _twice.pixel_size = 0.0021; _twice.outline_size = 0; _twice.rotation.x = -PI / 2.0; _twice.position = Vector3(1.44, 0.133, 4.44); _twice.modulate = Color(0, 0, 0, 0); _twice.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; add_child(_twice)

## A material from shaders/table/ that follows the mood of the location.
func _mat(shader: String, tex := {}) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load(DIR + shader + ".gdshader"); m.set_shader_parameter("noise_tex", load("res://shaders/noise.png"))
	for k in tex: m.set_shader_parameter(k, load(DIR + tex[k] + ".png") if tex[k] is String else tex[k])
	_mats.append(m); return m

func _dress(m: MeshInstance3D, n: String) -> void:
	parts[n] = m; if n.begins_with("lamp"): return       # the fryer lights those
	var s: ShaderMaterial; m.layers = 1 if n in ["counter", "trim", "brass"] else 1 | SEEN
	match n:
		"counter": s = _mat("counter", {"stone": "terrazzo_c", "light_tex": "light_counter", "bare_tex": "light_bare"}); _top = s
		"board": s = _mat("wood", {"wood_c": "board_c", "wood_n": "board_n", "light_tex": "light_board", "slab": true}); _wood = s
		"crate": s = _mat("wood", {"wood_c": "crate_c", "wood_n": "crate_n"})
		"bowl": s = _mat("enamel")
		"plain": s = _mat("plain", {"badge": "badge_c"})
		"ledge": s = _mat("wood", {"wood_c": "board_c", "wood_n": "board_n", "varnish": 1.0})
		"hardboard": s = _mat("wood", {"wood_c": "hard_c", "wood_n": "hard_n", "varnish": 0.55})
		"clip": s = _mat("metal", {"tone": Color("8f9496"), "worn": 0.42})
		"sheets", "page", "labels": s = _mat("paper")
		"oil": s = _mat("oil"); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.layers = 1
		"raw", "peeled":
			var skin := Color.html(Data.SPUDS.russet[4]); s = _mat("spuds", {"pared": n == "peeled", "skin": skin, "flesh": Color.html(Data.SPUDS.yukon[5]), "net": 1.0, "spots": 0.35, "waxy": 0.0})
			s.set_shader_parameter("skin_n", load("res://shaders/skin_n.png")); s.set_shader_parameter("skin_c", load("res://shaders/skin_c.png"))
		"fries": s = _mat("fries", {"crust_c": "fry_c", "crust_n": "fry_n"})
		"carton": s = _mat("carton", {"print_c": "carton_c"})
		"towel": s = _mat("cloth", {"weave": "linen_n"})
		"salt", "grains": s = _mat("salt")
		"soil": s = _mat("salt", {"tone": Color("5b4030"), "glint": 0.0})
		"glass":
			var back := _mat("glass", {"far_wall": true}); var sh := Shader.new(); sh.code = back.shader.code.replace("cull_back", "cull_front"); back.shader = sh; back.render_priority = 0
			s = _mat("glass"); s.render_priority = 1; back.next_pass = s; m.material_override = back; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var caster := MeshInstance3D.new(); caster.mesh = m.mesh; caster.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY; m.add_child(caster); return
		_: var t: Array = TONES[n]; s = _mat("metal", {"tone": t[0], "worn": t[1], "drawn": t[2], "knurl": n == "lid", "sheet": float(n == "steel")})
	m.material_override = s

## A new location: its shadows lean to another colour, and other light falls on what the counter mirrors.
func mood(shade: Color) -> void:
	for m in _mats: m.set_shader_parameter("shade", shade)
	_due = 3

## The clipboard is taken off the counter: 0 it leans there, 1 it is gone, and its shadow with it.
func lift(k: float) -> void: if k != _lift: _lift = k; for m in _mats: m.set_shader_parameter("lifted", k)
func look_again() -> void: _due = 2

func quality(q: int) -> void:
	if q == 0: _top.set_shader_parameter("mirrored", 0.0)
	else: _due = 3

func _process(_dt: float) -> void:
	if hero and hero.body: var p := hero.body.global_position; _wood.set_shader_parameter("spud", Vector4(p.x, p.y, p.z, hero.body.scale.y * 0.95 if hero.body.visible else 0.0))
	_groove(_dt)
	var d := 1.0 - 0.75 * (get_parent() as World).final_mode
	if d != _dim: _dim = d; for m in _mats: m.set_shader_parameter("dim", d)
	var s := Vector2i(get_viewport().get_visible_rect().size)
	if s != _size: _size = s; _due = 3
	if _due < 0 and cam and absf(cam.fov - _fov) > 1.5: _due = 40            # the view widens with every new terrace: wait until it has
	if _due < 0 or cam == null or Game.settings.quality == 0: return
	_due -= 1
	if _due == 0: _photograph()

## How far you are with the potato, told by the board itself: the groove fills, and the rim of the hole burns down while a Speedy Peel is still possible.
func _groove(dt: float) -> void:
	if hero == null: return
	var goal := clampf(hero.progress(), 0.0, 1.0); _juice = goal if goal < _juice else lerpf(_juice, goal, 1.0 - exp(-dt * 9.0))
	_wet = move_toward(_wet, 1.0 if hero.enabled and hero._touched else 0.0, dt * (4.0 if hero._touched else 2.0))
	if _wet <= 0.0 and not _was_wet: return
	_was_wet = _wet > 0.0; var left := hero.time_left() if hero.spud != "last" else 0.0; _wood.set_shader_parameter("juice", _juice); _wood.set_shader_parameter("wet", _wet); _wood.set_shader_parameter("ember", left); _twice.modulate = Color(0.16, 0.07, 0.02, 0.0).lerp(Color(0.16, 0.07, 0.02, 0.80), _wet * smoothstep(0.0, 0.06, left))

func _photograph() -> void:
	if _vp: _due = 3; return                       # the last one is still being developed
	_vp = SubViewport.new(); _vp.size = Vector2i(roundi(640.0 * _size.x / _size.y), 640); _vp.transparent_bg = true; _vp.msaa_3d = Viewport.MSAA_2X; _vp.render_target_update_mode = SubViewport.UPDATE_ONCE; _vp.positional_shadow_atlas_size = 0
	_eye = Camera3D.new(); _eye.fov = cam.fov + 2.5; _eye.far = 60; _eye.cull_mask = SEEN; _vp.add_child(_eye)
	if (get_parent() as World).era in World.OPEN: var raw: Environment = (get_parent() as World).env.duplicate(); raw.adjustment_enabled = false; raw.glow_enabled = false; _eye.environment = raw      # undeveloped: the film comes when the counter shows it
	add_child(_vp)
	# the camera, held upside down as far below the counter as it is above it
	var y := global_position.y; var t := cam.global_transform; var f := func(v: Vector3) -> Vector3: return Vector3(v.x, -v.y, v.z)
	_eye.global_transform = Transform3D(Basis(f.call(t.basis.x), -f.call(t.basis.y), f.call(t.basis.z)), Vector3(t.origin.x, 2.0 * y - t.origin.y, t.origin.z)); _eye.current = true; _fov = cam.fov
	var onto := _eye.get_camera_projection() * Projection(_eye.global_transform.affine_inverse()); var s := _vp.size
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	# fetched and blurred in the background, because waiting for the graphics card would cost a visible hitch
	var rd := RenderingServer.get_rendering_device(); var develop := func(px: PackedByteArray) -> void: _job = WorkerThreadPool.add_task(_develop.bind(px, s, onto))
	var tex := RenderingServer.texture_get_rd_texture(RenderingServer.viewport_get_texture(_vp.get_viewport_rid())) if rd else RID()
	if not tex.is_valid() or rd.texture_get_data_async(tex, 0, develop) != OK:
		var im := _vp.get_texture().get_image()
		if im and not im.is_empty(): im.convert(Image.FORMAT_RGBA8); develop.call(im.get_data())
		else: _vp.queue_free(); _vp = null

func _develop(px: PackedByteArray, s: Vector2i, onto: Projection) -> void:
	var im: Image = null
	if px.size() == s.x * s.y * 4: im = Image.create_from_data(s.x, s.y, false, Image.FORMAT_RGBA8, px); im.generate_mipmaps()
	_hang.call_deferred(im, onto)

func _hang(im: Image, onto: Projection) -> void:
	WorkerThreadPool.wait_for_task_completion(_job); _vp.queue_free(); _vp = null
	if im == null: return
	_top.set_shader_parameter("mirror", ImageTexture.create_from_image(im)); _top.set_shader_parameter("mirror_of", onto); _top.set_shader_parameter("mirrored", 1.0 if Game.settings.quality > 0 else 0.0)
