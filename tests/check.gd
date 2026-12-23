extends Node
## Fast syntax gate: loads every script and exits non-zero if one fails. godot --headless --path . res://tests/check.tscn
func _ready() -> void:
	var bad := 0
	for d in ["res://src/", "res://src/world/", "res://src/ui/", "res://tests/"]:
		for f in DirAccess.get_files_at(d):
			if f.ends_with(".gd"):
				var s: GDScript = load(d + f)
				if s == null or not s.can_instantiate(): bad += 1; print("BAD ", d + f)
	print("CHECK ", "OK" if bad == 0 else "FAILED %d" % bad); get_tree().quit(bad)
