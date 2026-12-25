class_name PropMat
## Swaps the plain glTF materials for shared ones that use the baked occlusion and material classes.
static var _cache := {}
static var _noise: Texture2D = load("res://shaders/noise.png")
static var _shader: Shader = load("res://shaders/prop.gdshader")       # in the backyard its twin, which takes the light from there

static func apply(root: Node, backdrop := false) -> void:
	for m: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		for s in m.mesh.get_surface_count():
			var src := m.mesh.surface_get_material(s)
			var r := pick(src, backdrop)
			if r: m.set_surface_override_material(s, r)

## name comes from tools/lib.py: "paint", or "<colour>_metal", "<colour>_glow", "<colour>_glass"
static func pick(src: Material, backdrop: bool) -> Material:
	if src == null or not src is BaseMaterial3D: return null
	var id := src.resource_name + ("|b" if backdrop else "")
	if _cache.has(id): return _cache[id]
	if src.resource_name.ends_with("_glass"): return null
	var m := ShaderMaterial.new()
	m.shader = _shader
	m.set_shader_parameter("noise_tex", _noise)
	if src.resource_name != "paint":
		m.set_shader_parameter("tint", (src as BaseMaterial3D).albedo_color)
	if src.resource_name.ends_with("_metal"): m.set_shader_parameter("metal", 0.7)
	if src.resource_name.ends_with("_glow"): m.set_shader_parameter("glow", 1.5)
	_cache[id] = m
	return m

static func outdoors(on: bool) -> void:
	_shader = load("res://shaders/prop_yard.gdshader" if on else "res://shaders/prop.gdshader")
	for m: ShaderMaterial in _cache.values(): m.shader = _shader

static func set_mood(shade: Color, rim: Color) -> void:
	for m in _cache.values():
		m.set_shader_parameter("shade", shade); m.set_shader_parameter("rim_color", rim)
