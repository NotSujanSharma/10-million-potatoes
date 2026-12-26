class_name Timmy extends Sitter
## Cousin Timmy at Grandma's: on a stool by the flower pots, with a slate that says how many of him there are. Pictures: tools/timmy.sh.

func _init(world: World, at := 0) -> void:
	super(world); id = "timmy"; dir = "res://shaders/yard/timmy/"
	window = Vector4(-0.690000, -0.089061, -0.198758, 0.170000); box = Rect2(314.0 / 1408.0, 179.0 / 864.0, 384.0 / 1408.0, 448.0 / 864.0)      # tools/timmy_render.py
	work = 273; look = 90; seat = Vector3(-4.2, 0.0, -2.2); turn = 0.061
	sign_at = Transform3D(Basis(Vector3.UP, 0.36) * Basis(Vector3.RIGHT, -0.30), Vector3(0.500, 0.150, 0.470)).translated_local(Vector3(0, 0, 0.012))
	if at == World.ROAD: _sit(at, 0.42, [-0.690, 0.170, 1408, 864, 336, 179, 364, 448])
	if at == World.MOON: _sit(at, 1.0, [-0.690, 0.170, 1808, 864, 336, 153, 364, 476])
	if at == World.HEAVEN: _sit(at, 0.75, [-1.150, 0.170, 2488, 864, 1414, 179, 364, 448])
	inks = [Color(0.80, 0.82, 0.78), Color(0.90, 0.50, 0.30), Color(0.74, 0.86, 0.90), Color(0.98, 0.76, 0.26), Color(0.76, 0.60, 1.0)]       # chalk
