extends Node
## The main menu through real input events: the first start, saving, coming back, the three slots, settings, and the save of the game's old name.
## XDG_DATA_HOME=$(mktemp -d) godot --path . res://tests/menu.tscn -- [part=1|2] [out=/dir for pictures] [size=2560x1080]
var main: Node; var fails := 0; var out := ""
func ok(c: bool, what: String) -> void:
	if not c: fails += 1
	print("  %s %s" % ["ok  " if c else "FAIL", what])
func wait(s: float) -> void: await get_tree().create_timer(s).timeout
func snap(n: String) -> void: if out != "": await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, n])
func move(p: Vector2) -> void:
	for i in 2: var e := InputEventMouseMotion.new(); e.position = get_viewport().get_screen_transform() * (p + Vector2(i * 3, 0)); e.global_position = e.position; Input.parse_input_event(e); await get_tree().process_frame
func click(p: Vector2) -> void:
	await move(p); await wait(0.05)
	for d in [true, false]: var e := InputEventMouseButton.new(); e.position = get_viewport().get_screen_transform() * p; e.global_position = e.position; e.button_index = MOUSE_BUTTON_LEFT; e.pressed = d; Input.parse_input_event(e); await wait(0.04)
func key(k: Key) -> void:
	for d in [true, false]: var e := InputEventKey.new(); e.keycode = k; e.physical_keycode = k; e.pressed = d; Input.parse_input_event(e); await wait(0.04)
func find(t: String) -> Button:
	for b: Button in main.find_children("*", "Button", true, false): if b.is_visible_in_tree() and str(b.get_meta("say", b.text)).begins_with(t): return b
	return null
func spot(b: Button) -> Vector2: return b.get_global_transform() * (Vector2(b.size.x * 0.5, b.size.y / 2) if b is MenuParts.Fry else b.size / 2)
func tap(t: String) -> void:
	var b := find(t)
	if b == null: ok(false, "'%s' is on screen" % t); return
	await click(spot(b))
func words() -> Array: return main.hud.title._fries.map(func(f): return f.get_meta("id"))
func chosen() -> String: return words()[main.hud.title._sel]
func playing(secs := 9.0) -> bool:
	while main.hud.title != null and secs > 0.0: await wait(0.1); secs -= 0.1
	return main.hud.title == null
func _ready() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true); DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true); seed(5)
	var part := "1"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="): out = a.substr(4)
		if a.begins_with("part="): part = a.substr(5)
		if a.begins_with("size="): var q := a.substr(5).split("x"); DisplayServer.window_set_size(Vector2i(int(q[0]), int(q[1])))
	if not OS.get_environment("XDG_DATA_HOME").begins_with("/tmp"): print("MENU: needs a temporary XDG_DATA_HOME, or it would play with your saves"); get_tree().quit(1); return
	if part == "2": await part2()
	else: await part1()
	print("MENU %s part %s (%d failed)" % ["PASSED" if fails == 0 else "FAILED", part, fails]); get_tree().quit(fails)
func begin() -> void: main = load("res://main.tscn").instantiate(); add_child(main)

func part1() -> void:
	var g := Game; ok(g.latest() == -1 and not g.playing, "nothing saved yet"); begin()
	if out != "": for i in 5: await wait(0.22); await snap("in_%d" % i)
	await wait(1.6); await snap("first"); ok(words() == ["new", "settings", "quit"], "the first start has no Continue and nothing to load"); ok(chosen() == "new", "New game sticks out")
	await wait(1.0); ok(g.stats.played == 0.0 and g.latest() == -1, "time stands still and nothing is saved in the menu")
	await key(KEY_DOWN); ok(chosen() == "settings", "arrow down"); await key(KEY_DOWN); await key(KEY_DOWN); ok(chosen() == "new", "and round again"); await key(KEY_UP); ok(chosen() == "quit", "arrow up")
	await move(spot(find("Settings"))); await wait(0.5); ok(chosen() == "settings", "the mouse chooses too"); await snap("first_hover"); await tap("Settings"); await wait(0.8); ok(main.hud.title.page == "settings", "settings open"); await snap("settings")
	await key(KEY_RIGHT); await key(KEY_RIGHT); ok(is_equal_approx(g.settings.sfx, 0.9), "arrows move the sound (%s)" % g.settings.sfx); await tap("Low"); ok(g.settings.quality == 0 and not g.settings.auto_quality, "graphics low"); await tap("1.23e6"); ok(g.settings.sci, "big numbers")
	await key(KEY_ESCAPE); await wait(0.9); ok(main.hud.title.page == "" and not main.hud.modals.is_open() and chosen() == "settings", "Esc goes back to where you were"); var d: Dictionary = g._read(g.SETTINGS); ok(d.get("sci") == true and int(d.quality) == 0 and not d.has("cheat"), "settings are written, without the cheat"); ok(g.latest() == -1, "and still no save")
	await tap("Credits"); await wait(0.6); ok(main.hud.title.page == "credits", "credits"); await snap("credits"); await tap("Back"); await wait(0.7); await tap("Quit"); await wait(0.6); ok(main.hud.title.page == "quit" and find("Stay") != null, "quitting asks"); await snap("quit"); await tap("Stay"); await wait(0.8)
	var s: MenuParts.Sticker = main.hud.title._sticker; await click(s.get_global_transform() * (s.size / 2)); await wait(0.25); await snap("sticker"); await wait(0.5); ok(s._i == 1, "the sticker comes off and there is one more")
	await tap("New game"); await wait(0.42); await snap("bite"); await shoot_peel(); ok(await playing(), "the menu is peeled off"); await wait(0.3); ok(main.hud.modals.is_open() and g.playing and g.slot == 0 and FileAccess.file_exists(g.path(0)), "a new game with the Baron's letter, in slot 1"); await snap("letter")
	await tap("Start peeling"); g.era = 3; g.stats.total = 9e4; g.stats.played = 4830.0; g.cash = 777.0; g.settings.cheat = true
	await key(KEY_ESCAPE); await wait(0.4); ok(main.hud.modals.is_open(), "Esc opens the settings of the shop"); await snap("shop_settings"); await tap("Main menu"); await wait(2.2); ok(main.hud.title != null and not g.playing and not main.hud.modals.is_open(), "back in the main menu"); ok(words() == ["continue", "new", "load", "settings", "quit"] and chosen() == "continue", "now with Continue and Load game"); await snap("full"); await wait(1.0); var fps := 0.0; for i in 60: await get_tree().process_frame; fps += get_process_delta_time()
	print("  a frame of the menu takes %.1f ms" % (fps / 60.0 * 1000.0))
	var t: float = g.stats.played; await wait(0.5); ok(g.stats.played == t, "the shop stands still"); await tap("New game"); ok(await playing(), "a second game"); ok(g.slot == 1 and g.stats.total == 0.0 and not g.settings.cheat and g.era == 0 and g.cash == 0.0, "starts from nothing in slot 2, without the cheat"); ok(main.world.place == World.YARD, "in the backyard")
	main.hud.leave(); await wait(1.8); ok(g.latest() == 1, "slot 2 was played last"); await tap("Load game"); await wait(0.8); await snap("load"); await tap("Slot 1"); ok(await playing(), "loads slot 1"); await wait(0.3); ok(g.slot == 0 and g.stats.total >= 9e4 and g.real_cash >= 777.0 and g.settings.cheat and main.world.place == World.ROAD, "with its potatoes, its money, by the road")
	main.hud.leave(); await wait(1.8); await tap("Load game"); await wait(0.7); await tap("Slot 3"); ok(await playing() and g.slot == 2 and g.stats.total == 0.0, "an empty slot starts a new game there")
	main.hud.leave(); await wait(1.8); await tap("New game"); await wait(0.7); ok(main.hud.title.page == "new" and main.hud.title != null, "all full: it asks which one to replace"); await snap("replace"); await tap("Slot 2"); await wait(0.3); await snap("replace_sure"); ok(find("Replace it") != null, "and asks again"); await key(KEY_ESCAPE); ok(find("Replace it") == null and main.hud.title.page == "new", "Esc takes that back"); await key(KEY_ESCAPE); await wait(0.8)
	await tap("Load game"); await wait(0.6)
	for i in 3: await tap("Erase"); await wait(0.2); await tap("Erase it"); await wait(0.25)
	ok(g.latest() == -1, "all three erased"); await key(KEY_ESCAPE); await wait(1.0); ok(words() == ["new", "settings", "quit"], "and the menu is as it was at first")

func shoot_peel() -> void: if out != "": for i in 6: await wait(0.17); await snap("peel_%d" % i)

## The save from when the game had another name, and coming back the next day.
func part2() -> void:
	var g := Game; var old := OS.get_user_data_dir().get_base_dir().path_join(g.OLD_NAME)
	ok(g.latest() == -1, "clean"); g.reset_all(); g.era = 3; g.stats.total = 749900.0; g.stats.played = 11100.0; g.owned.timmy = 40; g.settings.music = 0.2; g.settings.sci = true; var d := g.to_dict(); d.time -= 7200.0
	DirAccess.make_dir_recursive_absolute(old); var f := FileAccess.open(old + "/save.json", FileAccess.WRITE); f.store_string(JSON.stringify(d)); f.close(); var was := FileAccess.get_file_as_string(old + "/save.json")
	DirAccess.remove_absolute(g.SETTINGS); g.settings.music = 0.55; g.settings.sci = false; g.reset_all(); g._adopt(); g._load_settings(); g.load_slot(g.latest())
	ok(g.latest() == 0 and g.stats.total >= 749900.0 and g.peek(0).place == World.ROAD, "the old save is in slot 1"); ok(is_equal_approx(g.settings.music, 0.2) and g.settings.sci, "with its settings"); ok(FileAccess.get_file_as_string(old + "/save.json") == was, "and the old file is untouched")
	begin(); await wait(2.2); ok(words()[0] == "continue", "Continue is there"); await snap("moon"); await tap("Load game"); await wait(0.8); await snap("load_moon"); await key(KEY_ESCAPE); await wait(0.8); ok(FileAccess.get_file_as_string(g.path(0)) == was, "looking around in the menu does not touch the save")
	await key(KEY_UP); await key(KEY_UP); ok(chosen() == "continue", "back up to Continue"); await key(KEY_ENTER); ok(await playing(), "Enter continues"); await wait(0.3); ok(main.hud.modals.is_open() and find("Nice work") != null and main.world.place == World.MOON, "on the Moon, with the money of two hours away"); await snap("away")
	await tap("Nice work"); await wait(0.3); ok(main.hud.modals.is_open() and find("Back to work") != null and main.hud.shutter.shut == 0.0, "and only then the letter about the move that happened meanwhile"); await snap("late"); await tap("Back to work"); ok(not main.hud.modals.is_open(), "nothing else in the way"); g.save_game(); ok(g._read(g.path(0)).stats.total >= 75e4, "saves go to slot 1")
	var h := FileAccess.open(g.path(0), FileAccess.WRITE); h.store_string("{broken"); h.close(); ok(g.latest() == 0 and g.load_slot(0) and g.stats.total >= 749900.0, "a broken file falls back to its copy")
