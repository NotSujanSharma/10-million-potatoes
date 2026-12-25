class_name Tent extends Node3D
## The tent the player works under in the backyard. From behind the counter only the edge of it shows: the valance along the top of the
## picture and a pole on the left. The roof and the wall towards the sun are there for wide windows and for the camera of the last
## potato. Its shade is worked out in shaders/yard/tent.gdshaderinc, and the light under it is measured by tools/yard_light.py; both
## repeat these numbers.

const LEFT := -6.3
const RIGHT := 11.0
const FRONT := 1.6
const BACK := 11.5
const EAVES := 5.95
const RIDGE := 7.7
const DROP := 0.37                         # how far the valance hangs down
const POLES := [Vector2(-5.0, 1.68), Vector2(10.9, 1.68)]

func _ready() -> void:
	var q := PlaneMesh.new(); q.size = Vector2(RIGHT - LEFT, DROP); q.orientation = PlaneMesh.FACE_Z; q.subdivide_width = 519; q.subdivide_depth = 9
	var a := q.get_mesh_arrays(); var far := PackedVector2Array(); for v: Vector3 in a[Mesh.ARRAY_VERTEX]: far.append(Vector2(v.x + (RIGHT - LEFT) / 2.0, DROP / 2.0 - v.y))
	a[Mesh.ARRAY_TEX_UV2] = far; a[Mesh.ARRAY_TANGENT] = null; var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	_put(m, 0, Vector3((LEFT + RIGHT) / 2.0, EAVES - DROP / 2.0, FRONT))
	var mid := (FRONT + BACK) / 2.0; var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_sheet(st, [Vector3(LEFT, EAVES, FRONT), Vector3(RIGHT, EAVES, FRONT), Vector3(RIGHT, RIDGE, mid), Vector3(LEFT, RIDGE, mid)]); _sheet(st, [Vector3(LEFT, RIDGE, mid), Vector3(RIGHT, RIDGE, mid), Vector3(RIGHT, EAVES, BACK), Vector3(LEFT, EAVES, BACK)])
	_sheet(st, [Vector3(LEFT, 0, FRONT), Vector3(LEFT, EAVES, FRONT), Vector3(LEFT, RIDGE, mid), Vector3(LEFT, EAVES, BACK), Vector3(LEFT, 0, BACK)]); _put(st.commit(), 1, Vector3.ZERO)
	for p: Vector2 in POLES: var c := CylinderMesh.new(); c.top_radius = 0.055; c.bottom_radius = 0.062; c.height = EAVES; c.radial_segments = 20; _put(c, 2, Vector3(p.x, EAVES / 2.0, p.y))

func _sheet(st: SurfaceTool, c: Array) -> void:
	var n: Vector3 = (c[2] - c[0]).cross(c[1] - c[0]).normalized()
	for i in c.size() - 2: for k in [0, i + 1, i + 2]: st.set_normal(n); st.add_vertex(c[k])

func _put(mesh: Mesh, part: int, at: Vector3) -> void:
	var s := ShaderMaterial.new(); s.shader = load("res://shaders/yard/tent.gdshader"); s.set_shader_parameter("part", part); s.set_shader_parameter("drop", DROP)
	s.set_shader_parameter("weave", load("res://shaders/table/linen_n.png")); s.set_shader_parameter("noise_tex", load("res://shaders/noise.png"))
	var g := MeshInstance3D.new(); g.mesh = mesh; g.material_override = s; g.position = at; g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; g.extra_cull_margin = 0.5; add_child(g)
