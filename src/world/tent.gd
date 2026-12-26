class_name Tent extends Node3D
## The tent the player works under in the backyard. At first only the valance shows, along the top of the picture; as the business grows and
## the camera pulls back, the corner on the left comes in: the pole, the canvas wall laced to it, and the underside of the roof.
## tools/tent_sim.py hangs the canvas, tools/tent.py builds and lights it (path-traced, with the yard's own sky and sun), and
## shaders/yard/tent.gdshader puts the leaves' moving shade and a breath of wind on it. Its measures are in tools/tent_size.py;
## shaders/yard/tent.gdshaderinc and tools/yard_light.py repeat them.

const DIR := "res://shaders/yard/tent/"
const SIZE := {"wall": Vector2(8.4, 5.5), "roof": Vector2(17.8, 5.25), "valance": Vector2(17.8, 0.27), "wood": Vector2.ZERO}      # in units, for the weave
const SWING := {"wall": 0.022, "roof": 0.006, "valance": 0.016, "wood": 0.0}                                                       # how far the wind moves it

func _ready() -> void:
	var tent: Node3D = load("res://models/tent.glb").instantiate(); add_child(tent)
	for part: String in SIZE:
		var g: MeshInstance3D = tent.find_child(part, true, false); var s := ShaderMaterial.new(); s.shader = load("res://shaders/yard/tent.gdshader"); g.material_override = s
		s.set_shader_parameter("soft", load(DIR + part + "_sky.webp")); s.set_shader_parameter("sunny", load(DIR + part + "_sun.webp")); s.set_shader_parameter("weave", load("res://shaders/table/linen_n.png"))
		s.set_shader_parameter("size", SIZE[part]); s.set_shader_parameter("swing", SWING[part]); s.set_shader_parameter("hangs", 0 if part == "wall" else 1 if part == "valance" else 2)
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; g.extra_cull_margin = 0.5
