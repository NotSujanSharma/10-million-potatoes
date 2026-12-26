extends SceneTree
## godot --headless --path . -s tools/kid_pack.gd -- /tmp/kid shaders/yard/kid : numbers.json and shadow.bin of tools/kid_grade.py into take.res
func _init() -> void:
	var a := OS.get_cmdline_user_args(); var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(a[0] + "/numbers.json")); var r: Resource = load("res://src/world/kid_take.gd").new()
	for c in j.clips: r.clips[c[0]] = [int(c[1]), int(c[2])]
	for m in j.marks: r.marks[m] = [int(j.marks[m][0]), int(j.marks[m][1])]
	r.size = Vector2(j.wide, j.high); r.span = j.range
	for i in j.x.size(): r.corner.append(Vector2(j.x[i], j.y[i]))
	r.deep = PackedFloat32Array(j.deep); r.tray = PackedFloat32Array(j.tray); r.hand = PackedFloat32Array(j.hand); r.bib = PackedFloat32Array(j.bib)
	var n: int = j.points; var h: int = j.all; var raw := FileAccess.get_file_as_bytes(a[0] + "/shadow.bin")
	r.moves = ImageTexture.create_from_image(_wide(raw, n, h))
	var v := PackedVector3Array(); var uv := PackedVector2Array()
	for i in n: v.append(Vector3(raw.decode_half(i * 6), raw.decode_half(i * 6 + 2), raw.decode_half(i * 6 + 4))); uv.append(Vector2(i, 0))
	var s := []; s.resize(Mesh.ARRAY_MAX); s[Mesh.ARRAY_VERTEX] = v; s[Mesh.ARRAY_TEX_UV] = uv; s[Mesh.ARRAY_INDEX] = PackedInt32Array(j.tri); var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, s); r.figure = m
	print("take.res ", error_string(ResourceSaver.save(r, a[1] + "/take.res", ResourceSaver.FLAG_COMPRESS)), " ", n, " points, ", h, " pictures"); quit()
func _wide(raw: PackedByteArray, n: int, h: int) -> Image:      # half floats with a spare fourth: every card reads those
	var out := PackedByteArray(); out.resize(n * h * 8)
	for i in n * h: out.encode_u32(i * 8, raw.decode_u32(i * 6)); out.encode_u16(i * 8 + 4, raw.decode_u16(i * 6 + 4))
	return Image.create_from_data(n, h, false, Image.FORMAT_RGBAH, out)
