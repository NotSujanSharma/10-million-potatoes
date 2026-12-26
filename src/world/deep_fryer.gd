class_name DeepFryer extends Sitter
## The deep fryer out at Grandma's: a double floor fryer in brushed steel with a bottle of propane, on the paving by the house, close to
## where the queue is. Nobody stands at it: its lifts do the work. It is filmed the way the others are (sitter.gd): the left basket
## fries and gets a shake now and then, the right one hangs and drips, and every so often, or when you buy another fryer, it goes down
## into the oil, boils up in a cloud of steam, comes out again and is shaken. An enamel plate on its door says how many there are.
## By the road it stands on the gravel and works by its own lamp. Pictures: tools/deepfryer.sh.
## Alive on top of the film: the burners behind the louvers (shaders/yard/deepfryer.gdshader).

var _t := 0.0

func _init(world: World, at := 0) -> void:
	super(world); id = "deepfryer"; dir = "res://shaders/yard/deepfryer/"; shader = "res://shaders/yard/deepfryer.gdshader"; layer = 2      # over the shadow of Grandma's chair
	window = Vector4(0.240, 0.240 + 1080.0 / 2343.0, 0.325 - 1116.0 / 2343.0, 0.325); box = Rect2(277.0 / 1080.0, 41.0 / 1116.0, 556.0 / 1080.0, 604.0 / 1116.0)      # tools/deepfryer_render.py
	work = 216; look = 168; seat = Vector3(7.70, 0.0, -3.62); turn = 0.02
	sign_at = Transform3D(Basis.IDENTITY, Vector3(-0.205, 0.515, 0.4505)); sign_size = 0.00195; fits = 2.0
	if at == World.ROAD: _sit(at, 0.42, [0.080, 0.325, 1240, 1256, 651, 41, 556, 604])
	if at == World.MOON: _sit(at, 1.0, [0.240, 0.325, 1480, 1116, 277, 41, 556, 604])
	if at == World.HEAVEN: _sit(at, 0.75, [-0.060, 0.325, 1784, 1116, 979, 41, 556, 604]); layer = 0      # its shadow reaches her rug there, which has to stay on top
	inks = [Color(0.012, 0.030, 0.100), Color(0.36, 0.020, 0.014), Color(0.010, 0.120, 0.060), Color(0.36, 0.170, 0.010), Color(0.170, 0.030, 0.300)]      # enamel

func _ready() -> void:
	super()
	for f in ["flame", "glow"]: if ResourceLoader.exists(dir + f + ".webp"): _mat.set_shader_parameter(f, load(dir + f + ".webp"))

func _process(dt: float) -> void:
	if _n == 0: _clip = 0                              # so that a new one always begins with a full round of frying
	var before := _clip; super(dt)
	if before == 0 and _clip == 1 and _fade <= 0.0 and _here >= 1.0: _was = work - 1; _fade = 1.0; _show()      # the steam is not where the dip begins: melt into it
	if not visible: return
	_t += dt; _mat.set_shader_parameter("fire", 1.0 + 0.16 * sin(_t * 23.0) * sin(_t * 6.1) + 0.10 * sin(_t * 37.0 + 1.0) + 0.08 * sin(_t * 9.3 + 2.0))
