class_name Television extends Node3D
## A flat television at the back of every location, showing the news (src/ui/broadcast.gd). It is part of the background: small, a
## little dim, on the wall where there is one, otherwise on a pole or on rods from the ceiling. The model comes from tools/tv.py.

const W := 4.0
const H := 2.25
const FPS := 10.0
## Per location: how it is held, where the middle of the picture is, how wide it is. Right of the machines, above the queue.
const PLACE := [
	["wall", Vector3(12.9, 3.9, -10.8), 4.7], ["pole", Vector3(8.8, 4.35, -4.9), 3.4], ["wall", Vector3(11.7, 3.9, -10.85), 4.7], ["rods", Vector3(8.8, 4.4, -4.7), 3.4],
	["wall", Vector3(12.4, 3.8, -12.1), 5.0], ["pole", Vector3(8.8, 3.55, -4.9), 3.4], ["wall", Vector3(8.5, 4.0, -4.0), 3.3]]
const TILT := -0.29      # leans back a little, so that the picture looks straight to a camera that looks down

var show_: Broadcast
var _view: SubViewport
var _case: Node3D
var _due := 0.0

func _ready() -> void:
	_view = SubViewport.new(); _view.size = Vector2i(Broadcast.SIZE); _view.disable_3d = true; _view.gui_disable_input = true; _view.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(_view); show_ = Broadcast.new(); _view.add_child(show_)
	_case = load("res://models/tv.glb").instantiate(); PropMat.apply(_case, true); add_child(_case)
	for g: MeshInstance3D in _case.find_children("*", "MeshInstance3D", true, false): g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/screen.gdshader"); m.set_shader_parameter("pic", _view.get_texture())
	var q := QuadMesh.new(); q.size = Vector2(W, H)
	var glass := MeshInstance3D.new(); glass.mesh = q; glass.material_override = m; glass.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(glass)

func set_era(e: int) -> void:
	var p: Array = PLACE[e]
	for k in ["wall", "pole", "rods"]: (_case.find_child(k, true, false) as Node3D).visible = k == p[0]
	position = p[1]; basis = Basis(Vector3.RIGHT, TILT).scaled(Vector3.ONE * p[2] / W)
	show_.next()

func _process(dt: float) -> void:
	_due -= dt
	if _due <= 0.0: _due = 1.0 / FPS; show_.queue_redraw(); _view.render_target_update_mode = SubViewport.UPDATE_ONCE
