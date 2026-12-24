class_name SpudShape
## The shape of one potato as a formula: an ellipsoid with a handful of random waves pressed into it.
## shaders/spud.gdshaderinc holds the same formula, so the blade touches exactly the surface that is drawn.

const LOBES := 6
const AXES := {"a": Vector3(1.32, 0.94, 0.92), "b": Vector3(1.12, 0.99, 0.97), "c": Vector3(1.55, 0.79, 0.78)}

var axes: Vector3
var lobe := PackedVector4Array()
var amp := PackedFloat32Array()
var roll: Vector3
var _k := PackedVector3Array()

## calm: 0 = lumpy as they come, 1 = a flawless show potato
func _init(kind: String, calm := 0.0) -> void:
	var j := 0.055 * (1.0 - calm)
	axes = AXES[kind] * Vector3(1.0 + randf_range(-j, j), 1.0 + randf_range(-j, j), 1.0 + randf_range(-j, j))
	for i in LOBES:
		var k: float = [1.5, 1.9, 2.9, 3.4, 5.2, 6.4][i] * randf_range(0.9, 1.1); var a: float = [0.100, 0.075, 0.040, 0.030, 0.0125, 0.0080][i] * randf_range(0.6, 1.1) * (1.0 - 0.6 * calm)
		var d := Vector3(randfn(0, 1), randfn(0, 1), randfn(0, 1)).normalized() * k; var w := randf() * TAU
		_k.append(d); lobe.append(Vector4(d.x, d.y, d.z, w)); amp.append(a)
	var r := randf() * TAU
	roll = Vector3(cos(r), sin(r), 1.0 if randf() < 0.5 else -1.0)

func dress(m: ShaderMaterial) -> void:
	m.set_shader_parameter("axes", axes); m.set_shader_parameter("lobe", lobe); m.set_shader_parameter("amp", amp); m.set_shader_parameter("roll", roll)

func radius(d: Vector3) -> float:
	var l := 1.0
	for i in LOBES: l += amp[i] * sin(_k[i].dot(d) + lobe[i].w)
	return l / (d / axes).length()

func normal(d: Vector3) -> Vector3:
	var l := 1.0; var g := Vector3.ZERO
	for i in LOBES: var a := _k[i].dot(d) + lobe[i].w; l += amp[i] * sin(a); g += _k[i] * (amp[i] * cos(a))
	var m := d / (axes * axes); g = g / l - m / d.dot(m)
	return (d - (g - d * d.dot(g))).normalized()

## Where a ray (unit direction) meets the surface, or ZERO. A ray that passes within `reach` of the outline is drawn onto it,
## so a stroke can run over the edge of the potato without falling off.
func hit(o: Vector3, d: Vector3, reach := 0.0) -> Vector3:
	var b := o.dot(d); var disc := b * b - o.length_squared() + 4.0
	if disc < 0.0: return Vector3.ZERO
	var t := -b - sqrt(disc); var end := -b + sqrt(disc); var near := 1e9; var best := Vector3.ZERO
	for i in 48:
		var p := o + d * t; var l := p.length(); var n := p / maxf(l, 1e-4); var gap := l - radius(n)
		if gap < 0.003: return p
		if gap < near: near = gap; best = n
		t += maxf(0.006, gap * 0.62)
		if t > end: break
	return best * radius(best) if near < reach else Vector3.ZERO
