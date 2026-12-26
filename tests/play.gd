extends Node
## End-to-end test through real input events, from an empty save to the ending and back from disk.
## Two halves that can run side by side, each with its own save folder:
## XDG_DATA_HOME=$(mktemp -d) godot --path . res://tests/play.tscn -- part=1   (and part=2)
var main: Node; var fails := 0
func ok(c: bool, what: String) -> void:
	if not c:
		fails += 1; await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png("user://fail_%d.png" % fails)
	print("  %s %s" % ["ok  " if c else "FAIL", what])
func wait(s: float) -> void: await get_tree().create_timer(s).timeout
func move(p: Vector2) -> void: var e := InputEventMouseMotion.new(); e.position = p; e.global_position = p; e.button_mask = MOUSE_BUTTON_MASK_LEFT if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) else 0; Input.parse_input_event(e)
func press(p: Vector2, down: bool) -> void: var e := InputEventMouseButton.new(); e.position = p; e.global_position = p; e.button_index = MOUSE_BUTTON_LEFT; e.pressed = down; e.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0; Input.parse_input_event(e)
func click(p: Vector2, hold := 0.05) -> void: move(p); await wait(0.04); press(p, true); await wait(hold); press(p, false); await wait(0.08)
func find(t: String, from: Node = main) -> Button:
	for b: Button in from.find_children("*", "Button", true, false): if b.is_visible_in_tree() and str(b.get_meta("say", b.text)).begins_with(t): return b
	return null
func tap(t: String) -> bool:
	var b := find(t)
	if b == null: await ok(false, "button '%s' is on screen" % t); return false
	await click(b.get_global_rect().get_center()); return true
func peel(secs: float, until: Callable) -> void:
	var c: Vector2 = main.world.hero.screen_pos(); move(c); await wait(0.03); press(c, true); var a := 0.0; var t := 0.0
	while t < secs and not until.call(): await get_tree().process_frame; var d := get_process_delta_time(); t += d; a += d * 11.0; move(c + Vector2(sin(a) * 130, sin(a * 0.27) * 90))
	press(c, false); await wait(0.05)
func fps() -> String: return "%d fps" % Engine.get_frames_per_second()
func _ready() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true)   # the real pointer must not disturb the simulated one
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true); seed(5); print("user dir ", OS.get_user_data_dir())
	if OS.get_cmdline_user_args().has("part=save"): await part_save(); return
	ok(not FileAccess.file_exists(Game.SAVE), "starts with no save"); main = load("res://main.tscn").instantiate(); add_child(main); await wait(0.8); var shop: Shop = main.hud.shop; var g := Game
	ok(main.hud.title != null and not main.hud.modals.is_open(), "the shop starts shut")
	await peel(0.8, func(): return false); ok(g.stats.hand == 0 and main.world.hero.progress() < 0.01 if main.world.hero.has_method("progress") else g.stats.hand == 0, "no peeling through the shutter")
	await tap("Settings"); ok(main.hud.modals.is_open(), "settings open from the title"); await tap("Done"); ok(not main.hud.modals.is_open(), "and close again")
	await tap("Open the shop"); await wait(2.4); ok(main.hud.title == null, "the shutter rolls up")
	ok(main.hud.modals.is_open(), "the Baron's letter opens a new game"); await tap("Start peeling"); ok(not main.hud.modals.is_open(), "letter closes")
	if OS.get_cmdline_user_args().has("part=2"): await part2(); return
	await peel(14.0, func(): return g.stats.hand >= 2); ok(g.stats.hand >= 2, "peeled %d potatoes by dragging" % g.stats.hand); ok(g.cash == 0.0, "nothing sells itself yet")
	var secs := 0.0
	while secs < 9.0 and g.fries < 1.0: await wait(0.1); secs += 0.1
	ok(g.fries >= 1.0, "the potato came out of the fryer as fries"); await wait(1.0); ok(g.cash == 0.0 and main.world.crowd.next_up(), "a customer waits for them")
	await click(main.world.crowd.wish_pos() + Vector2(0, 60)); ok(g.cash > 0.0, "clicking the customer sells them ($%s)" % g.num(g.cash)); await wait(1.4); ok(main.world.crowd.next_up(), "the next one steps up")
	ok(not main.hud.shop_open and find("Machines") == null, "the shop stays out of the way"); await tap("Shop"); await wait(0.7); ok(main.hud.shop_open, "the sign opens it")
	g.cash = 40; var row: Control = shop._rows.timmy; await click(row.get_global_rect().get_center()); ok(g.owned.timmy == 1, "clicking Cousin Timmy hires him"); g.cash = 1e5; await click(row.get_global_rect().get_center(), 1.0); ok(g.owned.timmy > 5, "holding the button keeps hiring (%d)" % g.owned.timmy)
	await tap("Upgrades"); ok(shop.tab == "upgrades", "upgrades tab"); var n := g.ups.size(); await tap("Buy everything"); ok(g.ups.size() > n, "bought %d upgrades" % g.ups.size())
	for t in [["Spud-dex", "dex"], ["Awards", "awards"], ["Fran", "franchise"], ["Machines", "machines"]]: await tap(t[0]); ok(shop.tab == t[1], t[1] + " tab")
	var cam: Camera3D = main.world.cam; var spot: Vector3 = main.world.hero.global_position; var edge: float = shop.get_global_rect().position.x; await wait(0.5); spot = main.world.hero.global_position
	ok(World.ray(cam, cam.unproject_position(spot)).dot((spot - cam.global_position).normalized()) > 0.99999, "with the shop open the pointer still meets what it points at"); ok(main.world.crowd.wish_pos().x < edge - 40.0 and main.world.fryer.screen_pos().x < edge - 200.0, "fryer and customers stand clear of the shop")
	var before: int = g.stats.hand; await peel(12.0, func(): return g.stats.hand > before); ok(g.stats.hand > before, "and you can peel beside it")
	await tap("Close"); await wait(0.7); ok(not main.hud.shop_open and cam.projection == Camera3D.PROJECTION_PERSPECTIVE, "and it closes again"); ok(not g.hands.peel and g.hands.fry, "Timmy peels, the frying is still up to you")
	g.cash = 1e6; g.buy("pan", 3); g.buy("tray", 1); g.fries = 0.0; g.rack = []; await wait(0.4); var kid: Waiter = main.world.waiter; ok(kid.visible and not g.hands.sell, "the Tray Kid starts work")
	g.hand_peel("russet", false); secs = 0.0
	while secs < 9.0 and not (g.rack.size() > 0 and main.world.crowd.next_up()): await wait(0.1); secs += 0.1
	ok(g.rack.size() > 0, "your own fries still land on the counter"); var tips := [0]; g.served.connect(func(_n, _p, _t): tips[0] += 1); var full: int = g.rack.size(); await click(main.world.crowd.wish_pos() + Vector2(0, 60)); ok(tips[0] == 1 and g.rack.size() == full - 1, "and clicking the customer still sells them")
	g.rack = []; g.hand_peel("russet", false); var took := [0]; g.cleared.connect(func(n, _p): took[0] += n); var went := {}; secs = 0.0
	while secs < 22.0 and took[0] == 0: await wait(0.1); secs += 0.1; went[kid.state] = true
	ok(took[0] > 0 and secs < 19.0 and went.size() >= 3, "left alone, the Tray Kid comes and takes them (after %.1f s)" % secs)
	main.world.spawn_golden(); await wait(1.5); var f: Dictionary = main.world.flyers[0]; await click(main.world.cam.unproject_position(f.n.global_position)); ok(g.stats.golden == 1, "caught a flying golden potato"); g.buffs.erase("peelstorm")      # a lucky storm would move the stand to the roadside in the middle of the test
	g._new_order(); var came := 0.0
	while came < 8.0 and find("Take it") == null: await wait(0.1); came += 0.1
	await wait(0.3); await tap("Take it"); ok(g.order.get("active", false), "a visitor came with an order after %.1f s, accepted" % came); g.order.have = g.order.need; await wait(0.3); ok(g.order.is_empty() and main.world.visitor.guest == null and main.world.visitor._leaving.size() == 1, "served, and off they go")
	g._new_order(); came = 0.0
	while came < 9.0 and find("No thanks") == null: await wait(0.1); came += 0.1
	await wait(0.3); await tap("No thanks"); ok(g.order.is_empty(), "sent the next one away"); await wait(5.5); ok(main.world.visitor._leaving.is_empty(), "and nobody is left standing")
	g._new_order(); await wait(4.0); ok(g.order.t > 20.0, "the time to answer starts when they are here"); g.order.t = 0.2; await wait(0.5); ok(g.order.is_empty() and main.world.visitor.guest == null, "no answer, and they walk away")
	g.ups["ab_turbo"] = true; await wait(0.3); await tap("Espresso"); ok(g.buff("turbo"), "ability fires"); await tap("Menu"); ok(main.hud.modals.is_open(), "menu opens"); await tap("Back to the potatoes"); ok(not main.hud.modals.is_open(), "menu closes")
	done()
func done() -> void: print("PLAY %s (%d failed)" % ["PASSED" if fails == 0 else "FAILED", fails]); Game.headless_sim = true; get_tree().quit(fails)
func part2() -> void:
	var g := Game; var shop: Shop = main.hud.shop; g.tutorial = 9
	g.earn(3e7); await tap("Shop"); await wait(0.7); await tap("Fran"); await tap("New franchise"); ok(main.hud.modals.is_open(), "franchise asks first"); await tap("Open it"); ok(g.stats.prestiges == 1 and g.spud_points > 0, "franchise opened, %d Golden Spuds" % g.spud_points)
	await click(shop._fr.tree.cells.fund[0].get_global_rect().get_center()); ok(g.perk("fund") == 1, "bought a perk")
	g.add_peeled(300); await wait(4.4); ok(g.era == 1 and main.world.era == 1 and main.hud.modals.is_open(), "moved to %s, letter arrived, %s" % [Data.ERAS[g.era].name, fps()]); await tap("Back to work")
	g.save_game(); var before := g.to_dict(); g.reset_all(); g.load_game(); print("  saved %s / era %d / perks %s, loaded %s / %d / %s" % [before.stats.total, before.era, before.perks, g.stats.total, g.era, g.perks]); ok(g.stats.total == before.stats.total and g.era == 1 and g.perk("fund") == 1, "save file restores from disk")
	g.era = 5; g.recalc(); g.stats.total = Data.GOAL - 100; main.world.set_era(5); g.add_peeled(500); await wait(0.5); await tap("Pick up the peeler"); ok(main.world.hero.spud == "last", "the last potato is on the board"); await wait(0.6)
	await peel(14.0, func(): return g.finished); ok(g.finished and g.stats.total >= Data.GOAL, "peeled the last potato by hand"); await wait(4.6); ok(main.hud.modals.is_open() and find("Read the Baron") != null and main.world.era == 6, "ending screen, Golden Dimension, %s" % fps())
	await tap("Read the Baron"); await tap("Back to work"); await peel(8.0, func(): return g.stats.total > Data.GOAL + 1); ok(g.stats.total > Data.GOAL, "endless mode keeps counting (%s)" % g.commas(g.stats.total))
	done()

## Opens an existing save. Put a COPY of save.json in the temporary data folder first, never the real one.
func part_save() -> void:
	var raw: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Game.SAVE)); var g := Game; main = load("res://main.tscn").instantiate(); add_child(main); await wait(1.2); await shot("title")
	ok(g.stats.total >= raw.stats.total and g.era == int(raw.era) and g.stats.prestiges == raw.stats.prestiges, "save loads: %s potatoes, %s, %d franchises" % [g.commas(g.stats.total), Data.ERAS[g.era].name, g.stats.prestiges])
	ok(g.ups.size() == raw.ups.size() and g.spuds.size() == raw.spuds.size() and g.ach.size() >= raw.ach.size(), "%d upgrades, %d varieties, %d awards" % [g.ups.size(), g.spuds.size(), g.ach.size()])
	await tap("Open the shop"); await wait(2.6); await shot("open"); var b := find("Nice work"); if b: await tap("Nice work"); ok(not main.hud.modals.is_open(), "receipt closes")
	await wait(0.5); await shot("play"); main.hud.show_shop(true); await wait(0.6)
	for t in ["machines", "upgrades", "franchise", "dex", "awards"]: main.hud.shop.show_tab(t); await wait(0.25); await shot(t)
	done()
func shot(n: String) -> void: await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png("user://shot_%s.png" % n)
