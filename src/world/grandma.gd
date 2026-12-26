class_name Grandma extends Sitter
## Grandma at home: in her rocking chair where the garden path meets the patio, with her knitting and a hoop on which it is embroidered
## how many of her there are. Pictures: tools/grandma.sh.

func _init(world: World, night := false) -> void:
	super(world); id = "grandma"; dir = "res://shaders/yard/grandma/"
	window = Vector4(-0.095000, 0.423993, -0.125470, 0.175000); box = Rect2(157.0 / 1216.0, 67.0 / 704.0, 432.0 / 1216.0, 576.0 / 704.0)      # tools/grandma_render.py
	split = (0.215 - window.x) / (window.y - window.x)
	work = 288; look = 144; seat = Vector3(2.75, 0.0, -2.25); turn = -0.42
	sign_at = Transform3D(Basis(Vector3.UP, 0.30) * Basis(Vector3.RIGHT, -0.24), Vector3(0.585, 0.158, 0.405)).translated_local(Vector3(0, 0, 0.012)); sign_size = 0.0023; fits = 2.0
	if night: dir = "res://shaders/road/grandma/"; lamp = 0.42
	inks = [Color(0.20, 0.075, 0.30), Color(0.42, 0.045, 0.05), Color(0.05, 0.14, 0.34), Color(0.45, 0.23, 0.02), Color(0.06, 0.22, 0.09)]      # thread
