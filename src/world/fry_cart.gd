class_name FryCart extends Sitter
## The Fry Cart out among the crew: enamelled sheet metal with a signwritten front, two spoked wheels and two casters, one of which wobbles, a
## well of oil whose basket lifts itself, a glass warmer full of cartons that go round, and a striped umbrella with a string of bulbs. It is
## filmed the way the others are (sitter.gd), and stands in the gap behind the Tray Kid: on Grandma's lawn, on the edge of the gravel by the road,
## on the level between two craters, and before the balustrade in heaven. The wind is in its canvas and its pinwheel (not on the Moon).
## Every so often, or when you buy another one, it gets a push: it rolls off, comes back and bumps into its chock, everything rattles, the bell
## rings, the bulbs flicker, and the basket goes down for the next batch. It comes with the ground around it for every spot it rolls to, and the number
## on its enamel plate moves along (fry_cart_rock.gd). Pictures: tools/cart.sh.

## Where it stands, on the ground as it is there, and how big: tools/cart_render.py says so (STAND), tools/cart_grade.py puts it like this.
const STANDS := [
	Transform3D(Vector3(1.78706, 0.00000, -0.21548), Vector3(0.00000, 1.80000, 0.00000), Vector3(0.21548, 0.00000, 1.78706), Vector3(6.5500, -0.0160, -9.3000)),      # yard
	Transform3D(Vector3(1.78705, 0.00200, -0.21553), Vector3(-0.01222, 1.79797, -0.08467), Vector3(0.21519, 0.08552, 1.78504), Vector3(5.8500, -0.0436, -6.1500)),      # road
	Transform3D(Vector3(1.78702, -0.01137, -0.21546), Vector3(0.01072, 1.79996, -0.00604), Vector3(0.21550, 0.00471, 1.78705), Vector3(5.6000, -0.0218, -6.6000)),      # moon
	Transform3D(Vector3(1.78706, 0.00000, -0.21548), Vector3(0.00000, 1.80000, 0.00000), Vector3(0.21548, 0.00000, 1.78706), Vector3(6.2500, 0.0000, -7.9000)),      # heaven
]
const AXLE := Vector3(-0.385, 0.245, 0.0)      # it rocks about its big wheels (tools/cart_act.py)
const PLATE := Vector3(0.4585, 0.640, 0.3305)

var _stand: Transform3D
var _rock: Array

func _init(world: World, at := 0) -> void:
	super(world); id = "cart"; shader = "res://shaders/yard/cart.gdshader"; layer = -1      # behind everybody else out here
	work = 216; look = 216; fits = 2.4; sign_size = 0.0040; _stand = STANDS[at]; seat = _stand.origin; _rock = FryCartRock.STILL if at == World.MOON else FryCartRock.WIND
	_sit(at, [1.0, 0.62, 0.85, 0.75][at], [[0.110, 0.330, 1360, 640, 85, 98, 524, 528], [0.020, 0.330, 1240, 760, 253, 141, 616, 616], [0.090, 0.310, 1560, 700, 53, 83, 600, 608], [-0.560, 0.300, 2360, 900, 1641, 41, 560, 564]][at])
	inks = [Color(0.012, 0.030, 0.100), Color(0.36, 0.020, 0.014), Color(0.010, 0.120, 0.060), Color(0.36, 0.170, 0.010), Color(0.170, 0.030, 0.300)]      # enamel

func _ready() -> void:
	super()
	_count.font = Look.display; _count.font_size = 40      # upright and heavy, to be read from this far away, and no bigger than it is shown, or it would glitter

func _process(dt: float) -> void:
	if _n == 0: _clip = 0                              # so that a new one always begins with a full round
	var before := _clip; super(dt)
	if before == 0 and _clip == 1 and _fade <= 0.0 and _here >= 1.0: _was = work - 1; _fade = 1.0; _show()      # the steam is not where the push begins: melt into it

func _show() -> void:
	super()
	if not visible: return
	var k := (int(_f) % look) * 3 if _clip == 1 else -1; var roll: float = _rock[k] if k >= 0 else 0.0; var hop: float = _rock[k + 1] if k >= 0 else 0.0; var lean: float = _rock[k + 2] if k >= 0 else 0.0
	var b := Basis(Vector3.RIGHT, lean) * Basis(Vector3.BACK, hop)      # hop lifts the end with the casters
	_count.transform = _stand * Transform3D(b, AXLE + Vector3(roll, 0, 0) - b * AXLE) * Transform3D(Basis.from_scale(_count.scale), PLATE)
	var s := 0.0; var last := FryCartRock.SLIDES.size() - 1
	while s < last and FryCartRock.SLIDES[int(s) + 1] <= roll: s += 1.0
	if s < last: s += clampf(inverse_lerp(FryCartRock.SLIDES[int(s)], FryCartRock.SLIDES[int(s) + 1], roll), 0.0, 1.0)
	_mat.set_shader_parameter("slide", s)
