class_name Timmy extends Sitter
## Cousin Timmy at Grandma's: on a stool by the flower pots, with a slate that says how many of him there are. Pictures: tools/timmy.sh.

func _init(world: World, night := false) -> void:
	super(world); id = "timmy"; dir = "res://shaders/yard/timmy/"
	window = Vector4(-0.690000, -0.089061, -0.198758, 0.170000); box = Rect2(314.0 / 1408.0, 179.0 / 864.0, 384.0 / 1408.0, 448.0 / 864.0)      # tools/timmy_render.py
	work = 273; look = 90; seat = Vector3(-4.2, 0.0, -2.2); turn = 0.061
	sign_at = Transform3D(Basis(Vector3.UP, 0.36) * Basis(Vector3.RIGHT, -0.30), Vector3(0.500, 0.150, 0.470)).translated_local(Vector3(0, 0, 0.012))
	if night: dir = "res://shaders/road/timmy/"; lamp = 0.42; box = Rect2(336.0 / 1408.0, 179.0 / 864.0, 364.0 / 1408.0, 448.0 / 864.0)
	inks = [Color(0.80, 0.82, 0.78), Color(0.90, 0.50, 0.30), Color(0.74, 0.86, 0.90), Color(0.98, 0.76, 0.26), Color(0.76, 0.60, 1.0)]       # chalk
