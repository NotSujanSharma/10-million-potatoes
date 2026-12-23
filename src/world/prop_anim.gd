class_name PropAnim
## Drives moving parts of Blender models by the prefix of the part name (see tools/lib.py).
var parts: Array = []
func add(root: Node, phase := 0.0) -> void:
	for n in root.find_children("*", "Node3D", true, false):
		for p in ["spinx", "spiny", "spinz", "bob", "swing", "nod", "pulse", "sway"]:
			if String(n.name).begins_with(p + "_"): parts.append([n, p, n.transform, phase + parts.size() * 0.7])
func drop(root: Node) -> void: parts = parts.filter(func(a): return is_instance_valid(a[0]) and not root.is_ancestor_of(a[0]))
func update(t: float, speed: float) -> void:
	for a in parts:
		var n: Node3D = a[0]; var b: Transform3D = a[2]; var k: float = t * speed + a[3]
		match a[1]:
			"spinx": n.transform = Transform3D(b.basis * Basis(Vector3.RIGHT, k * 5.0), b.origin)
			"spiny": n.transform = Transform3D(b.basis * Basis(Vector3.UP, k * 1.1), b.origin)
			"spinz": n.transform = Transform3D(b.basis * Basis(Vector3.BACK, k * 2.4), b.origin)
			"bob": n.transform = Transform3D(b.basis, b.origin + Vector3(0, absf(sin(k * 2.2)) * 0.09, 0))
			"swing": n.transform = Transform3D(b.basis * Basis(Vector3.BACK, sin(k * 2.0) * 0.06), b.origin)
			"nod": n.transform = Transform3D(b.basis * Basis(Vector3.RIGHT, sin(k * 2.2) * 0.13), b.origin)
			"pulse": n.transform = Transform3D(b.basis.scaled(Vector3.ONE * (1.0 + sin(k * 3.0) * 0.07)), b.origin)
			"sway": n.transform = Transform3D(b.basis * Basis(Vector3.UP, sin(k * 1.3) * 0.7), b.origin)
