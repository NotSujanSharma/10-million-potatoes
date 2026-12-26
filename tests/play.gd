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
## Clicks something on the small clipboard, and on the big one.
func small(t: String, hold := 0.05) -> void:
	var c: Clipboard = main.world.clipboard; var at := c.slip.place(t); if at.x < -900.0: await ok(false, "'%s' is on the clipboard" % t); return
	await click(c.seen(at), hold); await wait(0.15)
func big(t: String, hold := 0.05) -> void:
	var s: Shop = main.hud.shop; if s.place(t).x < -900.0: await ok(false, "'%s' is on the big clipboard" % t); return
	await click(s.seen(t), hold); await wait(0.05)
func key(k: Key) -> void:
	for d in [true, false]: var e := InputEventKey.new(); e.keycode = k; e.pressed = d; Input.parse_input_event(e); await wait(0.03)
func machines() -> int:
	var n := 0; for id in Game.owned: n += Game.owned[id]
	return n
## A peeling stroke that slides over the clipboard, all its lines and tabs, and ends there.
func across(what: String) -> void:
	var c: Clipboard = main.world.clipboard; var h: Vector2 = main.world.hero.screen_pos(); var n := machines() + Game.ups.size(); var k: int = c.slip.kind; var up := c.hung; move(h); await wait(0.03); press(h, true); await wait(0.05)
	for q in [Vector2(200, 100), Vector2(200, 600), Vector2(1000, 100), Vector2(1290, 110), Vector2(1290, 590), Vector2(1030, -50), Vector2(621, -60), Vector2(300, 200)]: move(c.seen(q)); await wait(0.05)
	press(c.seen(Vector2(300, 200)), false); await wait(0.1); ok(machines() + Game.ups.size() == n and c.slip.kind == k and c.hung == up and not main.hud.shop_open, what)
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
	var clip: Clipboard = main.world.clipboard; var cam: Camera3D = main.world.cam; var n := 0; ok(not main.hud.shop_open and not clip.hung and clip.slip.place("timmy").x > 0.0, "the clipboard leans on the fryer")
	g.cash = 40; await small("timmy"); ok(g.owned.timmy == 1, "clicking Cousin Timmy hires him"); g.cash = 1e5; await small("timmy", 1.0); n = g.owned.timmy; ok(n > 5, "holding the button keeps hiring (%d)" % n); await wait(0.3); ok(g.owned.timmy == n, "and letting go stops it")
	await small("tab3"); ok(clip.slip.kind == 3, "its tab shows the upgrades"); await small("timmy_0"); ok(g.has("timmy_0"), "bought one"); await small("tab1"); ok(clip.slip.kind == 1 and clip.slip.place("pan").x > 0.0 and not main.hud.shop_open, "frying tab"); await small("tab0")
	await across("a stroke that slides over it buys nothing"); await small("hang"); await wait(1.2); ok(clip.hung and g.settings.hung, "Hang takes it off the counter")
	var vs := get_viewport().get_visible_rect().size; var a := clip.seen(Vector2(-52, -94)); var b := clip.seen(Vector2(1356, 736)); var steel := cam.unproject_position(clip._now * Clipboard.HOLE); var bulbs: float = main.hud.play_center() + main.hud.counter.span / 2.0
	ok(a.x > bulbs and b.x < vs.x and a.y > 40.0 and b.y < vs.y * 0.5, "it hangs right of the bulbs, %d pixels from them, x %d to %d, y %d to %d" % [a.x - bulbs, a.x, b.x, a.y, b.y]); ok(steel.distance_to(clip.thread_end()) < 2.5 and absf(clip.seen(Vector2(0, 700)).x - clip.seen(Vector2.ZERO).x) < 30.0, "by its thread, and straight")
	n = g.owned.timmy; await small("timmy"); ok(g.owned.timmy == n + 1, "one can buy from it there"); await across("and a stroke still buys nothing"); var before: int = g.stats.hand; await peel(12.0, func(): return g.stats.hand > before); ok(g.stats.hand > before, "you can peel beside it")
	await click(clip.seen(Vector2(621, -60))); await wait(0.6); ok(main.hud.shop_open and not clip._parts[0].visible, "a click on the steel picks it up"); await big("n1"); n = g.owned.timmy; g.cash = 1e5; await big("timmy"); ok(g.owned.timmy == n + 10, "ten at once"); await big("n0"); n = g.owned.timmy; await big("timmy", 0.8); ok(g.owned.timmy > n + 3, "holding works here too"); n = g.ups.size(); g.cash = 1e6; await wait(0.1); await big("all"); ok(g.ups.size() > n, "bought everything, %d upgrades now" % g.ups.size())
	for t in ["franchise", "dex", "awards", "shop"]: await big("tab:" + t); ok(shop.tab == t, t + " tab")
	before = g.stats.hand; var part: float = main.world.hero.progress(); var h: Vector2 = main.world.hero.screen_pos(); move(h); press(h, true); for q in 12: move(h + Vector2(q * 9 - 50, -60)); await wait(0.02)
	press(h, false); ok(main.world.hero.progress() == part and g.stats.hand == before, "nobody peels through it"); await big("close"); await wait(0.5); ok(not main.hud.shop_open and clip._parts[0].visible and clip.hung, "the cross hangs it back"); await key(KEY_B); await wait(0.5); ok(main.hud.shop_open, "B picks it up"); await key(KEY_ESCAPE); await wait(0.5); ok(not main.hud.shop_open and not main.hud.modals.is_open(), "Esc puts it down")
	await small("hang"); await wait(1.0); ok(not clip.hung and clip.drop == 0.0 and cam.unproject_position(clip._now.origin).y > vs.y * 0.6, "and back on the counter it goes"); g.ups.clear(); g.owned.timmy = 1; g.recalc(); ok(not g.hands.peel and g.hands.fry, "Timmy peels, the frying is still up to you")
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
	var g := Game; g.tutorial = 9
	var w: World = main.world; var view: float = w.cam.fov; var same := true; ok(not w.terraces.any(func(r): return r.visible), "no ramps before there are machines")
	for id in ["cart", "drill", "line", "singularity"]: g.owned[id] = 1; g.bought.emit("building", id); await wait(0.5); same = same and w.cam.fov == view and w.terraces.filter(func(r): return r.visible).size() == w.row_of(id) + 1
	ok(same and w.slots.cart.root.visible and w.slots.cart.root.position == World.CART[World.YARD].at, "the cart stands on the ground, three ramps rise, and the view stays at %.1f degrees" % w.cam.fov)
	for id in ["cart", "drill", "line", "singularity"]: g.owned[id] = 0
	w.refresh_all()
	g.earn(3e7); g.settings.hung = true; await click(main.world.clipboard.seen(Vector2(621, -60))); await wait(0.6); await big("tab:franchise"); await wait(0.1); await big("go"); ok(main.hud.modals.is_open(), "franchise asks first"); await tap("Open it"); ok(g.stats.prestiges == 1 and g.spud_points > 0, "franchise opened, %d Golden Spuds" % g.spud_points)
	await wait(0.5); await big("perk:fund"); ok(g.perk("fund") == 1, "bought a perk"); await big("close"); await wait(0.5)
	g.check_achievements(); var price: float = g.price / (1.0 + 0.01 * g.ach.size()); g.add_peeled(300); await wait(1.7); print("  price x%.3f, place %d, shutter %.2f, letter %s" % [g.price / (1.0 + 0.01 * g.ach.size()) / price, main.world.place, main.hud.shutter.shut, main.hud.modals.is_open()]); ok(g.era == 1 and is_equal_approx(g.price / (1.0 + 0.01 * g.ach.size()), price * 1.25) and main.world.place == World.YARD and main.hud.shutter.shut == 0.0 and main.hud.modals.is_open(), "the first letter comes, fries sell for more, and nobody moves"); await tap("Back to work")
	g.stats.total = 74990.0; g.era = 2; g.recalc(); g.add_peeled(20); await wait(4.4); ok(g.era == 3 and main.world.place == World.ROAD and main.hud.modals.is_open(), "moved to %s, letter arrived, %s" % [Data.PLACES[g.place()].name, fps()]); await tap("Back to work")
	g.save_game(); var before := g.to_dict(); g.reset_all(); g.load_game(); print("  saved %s / era %d / perks %s, loaded %s / %d / %s" % [before.stats.total, before.era, before.perks, g.stats.total, g.era, g.perks]); ok(g.stats.total == before.stats.total and g.era == 3 and g.perk("fund") == 1, "save file restores from disk"); ok(g.settings.hung, "and remembers where the clipboard was"); g.settings.hung = false
	g.era = 5; g.recalc(); g.stats.total = Data.GOAL - 100; main.world.set_place(World.MOON); g.add_peeled(500); await wait(0.5); await tap("Pick up the peeler"); ok(main.world.hero.spud == "last", "the last potato is on the board"); await wait(0.6)
	await peel(14.0, func(): return g.finished); ok(g.finished and g.stats.total >= Data.GOAL, "peeled the last potato by hand"); await wait(4.6); ok(main.hud.modals.is_open() and find("Read the Baron") != null and main.world.place == World.HEAVEN, "ending screen, Golden Dimension, %s" % fps())
	await tap("Read the Baron"); await tap("Back to work"); await peel(8.0, func(): return g.stats.total > Data.GOAL + 1); ok(g.stats.total > Data.GOAL, "endless mode keeps counting (%s)" % g.commas(g.stats.total))
	done()

## Opens an existing save. Put a COPY of save.json in the temporary data folder first, never the real one.
func part_save() -> void:
	var raw: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Game.SAVE)); var g := Game; main = load("res://main.tscn").instantiate(); add_child(main); await wait(1.2); await shot("title")
	ok(g.stats.total >= raw.stats.total and g.era == int(raw.era) and g.stats.prestiges == raw.stats.prestiges, "save loads: %s potatoes, %s, %d franchises" % [g.commas(g.stats.total), Data.PLACES[g.place()].name, g.stats.prestiges])
	ok(g.ups.size() == raw.ups.size() and g.spuds.size() == raw.spuds.size() and g.ach.size() >= raw.ach.size(), "%d upgrades, %d varieties, %d awards" % [g.ups.size(), g.spuds.size(), g.ach.size()])
	await tap("Open the shop"); await wait(2.6); await shot("open"); var b := find("Nice work"); if b: await tap("Nice work"); ok(not main.hud.modals.is_open(), "receipt closes")
	await wait(0.5); await shot("play"); main.hud.show_shop(true); await wait(0.6)
	for t in ["shop", "franchise", "dex", "awards"]: main.hud.shop.show_tab(t); await wait(0.25); await shot(t)
	done()
func shot(n: String) -> void: await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png("user://shot_%s.png" % n)
