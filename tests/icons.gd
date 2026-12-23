extends Node
## Renders every shop icon from the Blender models. Shard for speed: godot --path . res://tests/icons.tscn -- --nosave 0/2 (and 1/2)
func _ready() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true); DisplayServer.window_set_size(Vector2i(160, 160))
	var vp := SubViewport.new(); vp.size = Vector2i(256, 256); vp.transparent_bg = true; vp.own_world_3d = true; vp.msaa_3d = Viewport.MSAA_4X; vp.mesh_lod_threshold = 0.0; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(vp)
	var c := Camera3D.new(); c.projection = Camera3D.PROJECTION_ORTHOGONAL; vp.add_child(c); c.position = Vector3(2.4, 2.2, 5); c.look_at(Vector3.ZERO)
	var l := DirectionalLight3D.new(); l.rotation_degrees = Vector3(-46, 32, 0); l.light_energy = 1.35; vp.add_child(l)
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_CLEAR_COLOR; e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color("fff2e0"); e.ambient_light_energy = 0.75; we.environment = e; vp.add_child(we)
	var jobs := []
	for id in Data.BUILDINGS: jobs.append([id, "res://models/%s.glb" % id])
	for x in ["peeler", "golden_spud", "carton", "crown"]: jobs.append([x, "res://models/%s.glb" % x])
	var dir := ProjectSettings.globalize_path("res://tools/icon_models/")
	for f in DirAccess.get_files_at(dir): if f.ends_with(".glb"): jobs.append([f.trim_prefix("i_").trim_suffix(".glb"), dir + f])
	for id in Data.SPUDS: jobs.append(["spud_" + id, "spud"])
	var shard := [0, 1]
	for a in OS.get_cmdline_user_args(): if "/" in a: shard = [int(a.split("/")[0]), int(a.split("/")[1])]
	jobs = jobs.filter(func(j): return jobs.find(j) % shard[1] == shard[0])
	for j in jobs:
		var n: Node3D
		if j[1] == "spud": n = _spud(j[0].trim_prefix("spud_"))
		elif j[1].begins_with("res://"): n = load(j[1]).instantiate()
		else: var g := GLTFDocument.new(); var st := GLTFState.new(); g.append_from_file(j[1], st); n = g.generate_scene(st)
		vp.add_child(n)
		for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):   # nothing to reflect in an icon, so tone metal down
			for q in m.mesh.get_surface_count():
				var mt = m.mesh.surface_get_material(q)
				if mt is StandardMaterial3D and mt.metallic > 0.1: mt = mt.duplicate(); mt.metallic = 0.12; mt.roughness = 0.35; m.set_surface_override_material(q, mt)
		var ext := 0.0; var mid := _bounds(n, c); c.size = 1.0
		var bb: Array = mid; var ctr: Vector2 = (bb[0] + bb[1]) / 2; ext = maxf(bb[1].x - bb[0].x, bb[1].y - bb[0].y); c.size = ext * 1.1
		var old := c.transform; c.position += c.basis.x * ctr.x + c.basis.y * ctr.y
		await RenderingServer.frame_post_draw; await RenderingServer.frame_post_draw
		var im := vp.get_texture().get_image(); im.resize(128, 128, Image.INTERPOLATE_LANCZOS); im.save_png("res://icons/%s.png" % j[0])
		c.transform = old; n.free()
	print("ICONS ", jobs.size()); get_tree().quit()
func _bounds(n: Node, c: Camera3D) -> Array:
	var lo := Vector2(1e9, 1e9); var hi := -lo; var inv := c.global_transform.affine_inverse()
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		for s in m.mesh.get_surface_count():
			for v: Vector3 in m.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]: var p := inv * (m.global_transform * v); lo = lo.min(Vector2(p.x, p.y)); hi = hi.max(Vector2(p.x, p.y))
	return [lo, hi]
func _spud(id: String) -> Node3D:
	var d: Array = Data.SPUDS[id]; var n: Node3D = load("res://models/potato_%s.glb" % d[6]).instantiate(); var m := ShaderMaterial.new(); m.shader = load("res://shaders/potato.gdshader")
	var im := Image.create_empty(128, 64, false, Image.FORMAT_R8)
	for y in 64: for x in 128:
		im.set_pixel(x, y, Color(1, 1, 1) if (x > 66 and x < 96 and y < 40) else Color(0, 0, 0))
	m.set_shader_parameter("mask", ImageTexture.create_from_image(im)); m.set_shader_parameter("skin", Color.html(d[4])); m.set_shader_parameter("flesh", Color.html(d[5])); m.set_shader_parameter("mode", {"disco": 1, "crystal": 2, "cosmic": 3, "gold": 4, "hot": 5}.get(id, 0)); m.set_shader_parameter("heat", 0.5)
	(n.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).material_override = m; n.rotation = Vector3(0.15, 0.0, 0.25)
	return n
