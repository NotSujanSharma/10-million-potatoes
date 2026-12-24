extends Node
## Close-ups of everything on the counter.
## godot --path . --fixed-fps 60 res://tests/table.tscn -- --nosave --bot out=/dir [all] [game] [bowl] [crate] [fries] [salt] [towel] [board] [counter] [era=2]
const SPOTS := {   # what to look at, how wide
	"bowl": [Vector3(-2.62, 0.85, 3.75), 11.0], "crate": [Vector3(-3.9, 0.95, 3.0), 14.0], "fries": [Vector3(2.75, 0.95, 3.45), 12.0], "salt": [Vector3(1.98, 0.75, 2.8), 5.0],
	"towel": [Vector3(3.35, 0.55, 4.7), 13.0], "board": [Vector3(0.75, 0.6, 4.5), 14.0], "counter": [Vector3(1.9, 0.5, 4.4), 9.0], "slats": [Vector3(-4.2, 0.78, 3.4), 4.0], "pared": [Vector3(-2.65, 1.0, 3.8), 5.5], "left": [Vector3(-3.0, 0.8, 3.6), 24.0], "right": [Vector3(2.7, 0.8, 3.8), 24.0]}
var main: Node; var out := "user://"
func wait(n: int) -> void: for i in n: await get_tree().process_frame
func snap(n: String) -> void: await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, n]); print("SHOT ", n)
func _ready() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true); DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true); seed(7)
	main = load("res://main.tscn").instantiate(); add_child(main); await wait(10)
	var era := 0; var todo: Array = []; var quality := 2
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="): out = a.substr(4)
		elif a.begins_with("era="): era = int(a.substr(4))
		elif a.begins_with("q="): quality = int(a.substr(2))
		elif a == "all": todo = ["game"] + SPOTS.keys()
		elif a == "game" or SPOTS.has(a): todo.append(a)
	Game.reset_all(); Game.tutorial = 99; Game.settings.quality = quality; Game.settings.auto_quality = false; Game.era = era; Game.reset_done.emit(); main.world.apply_quality(); main.hud.visible = false
	if main.hud.title: main.hud.title.queue_free(); main.hud.title = null
	main.hud.process_mode = Node.PROCESS_MODE_DISABLED; seed(3); main.world.hero.next("russet", false); await wait(100)
	var eye := Camera3D.new(); main.world.add_child(eye); var home: Transform3D = main.world.cam.global_transform
	for k: String in todo:
		if k == "game": main.world.cam.current = true
		else: eye.global_transform = home; eye.look_at(SPOTS[k][0]); eye.fov = SPOTS[k][1]; eye.current = true
		await wait(6); await snap(k + ("" if era == 0 else "_%d" % era))
	if "mirror" in OS.get_cmdline_user_args():      # the counter's reflection: the photograph itself, and the game with and without it
		var top: ShaderMaterial = main.world.table._top; main.world.cam.current = true; await wait(4); await snap("mirror_on"); top.get_shader_parameter("mirror").get_image().save_png(out + "/mirror.png"); top.set_shader_parameter("mirrored", 0.0); await wait(4); await snap("mirror_off")
	get_tree().quit()
