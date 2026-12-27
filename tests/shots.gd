extends Node
## Screenshot harness. godot --path . res://tests/shots.tscn -- --nosave out=/dir world:3 ui:upgrades ...
## Each word is a scenario handled in shot().
var main: Node
var out := "user://"
func _ready() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true); seed(7)
	var jobs := []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="): out = a.substr(4)
		elif not a.begins_with("--"): jobs.append(a)
	main = load("res://main.tscn").instantiate(); add_child(main)
	await wait(12)
	for j in jobs: await shot(j)
	get_tree().quit()
func wait(n: int) -> void: for i in n: await get_tree().process_frame
func snap(name_: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, name_.replace(":", "_")])
	print("SHOT %s fps=%d draws=%d" % [name_, Engine.get_frames_per_second(), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
## A believable save for each milestone, 0 to 6 (Data.ERAS): 0 to 2 are in the yard, 3 by the road, 4 and 5 on the Moon, 6 in heaven.
func state(e: int) -> void:
	Game.reset_all(); Game.tutorial = 99; Game.era = e; Game.stats.total = maxf(12.0, Data.ERAS[e].at * 1.6) if e < 6 else 1.6e7; Game.finished = e == 6; Game.final_seen = e == 6
	var tiers: Array = [1, 2, 4, 5, 6, 8, 8]; var cnt: Array = [4, 14, 22, 30, 38, 45, 60]
	for k in Data.KINDS:
		var l := Game.of_kind(k)
		for i in mini(l.size(), tiers[e]): Game.owned[l[i]] = maxi(1, int(cnt[e] * (1.0 - float(i) / (tiers[e] + 0.6))))
	for id in Data.upgrades():
		var u: Dictionary = Data.upgrades()[id]
		if (u.need.size() and Game.owned[u.need[0]] >= u.need[1] + 6) or (u.need.is_empty() and u.cost < pow(12.0, e + 1.3)): Game.ups[id] = true
	for id in Data.SPUDS: if Data.SPUDS[id][1] <= e: Game.spuds[id] = int(60 * Data.SPUDS[id][2] / 100.0) + 1
	if e >= 4: Game.spud_total = 24; Game.spud_points = 9; Game.perks = {"fund": 1, "genes": 1, "crew": 2, "loyal": 1}
	Game.recalc(); Game.run_earned = Game.income() * 900 + 20; Game.stats.earned = Game.run_earned; Game.cash = Game.income() * 70 + 9; Game.check_achievements(); Game.recalc()
	main.hud._toast_q.clear(); Game.stats.hand = 40 + e * 90; Game.stats.played = 600 + e * 1500; Game.reset_done.emit()
func shot(j: String) -> void:
	var p := j.split(":")
	match p[0]:
		"scene": state(int(p[1])); main.hud.visible = false; await wait(int(p[2]) if p.size() > 2 else 50); await snap(j); main.hud.visible = true
		"road":   # road:<0 pickup, 1 van>:<metres it has come>, a car in the second location
			if Game.place() != World.ROAD: state(3); await wait(30)
			main.hud.visible = false; var r: Roadside = main.world.env_node; for i in 2: r._road[i] = {at = float(p[2]) if i == int(p[1]) else -1.0, wait = 99.0}
			await wait(3); await snap(j); main.hud.visible = true
		"rover":   # rover:<metres it has come>[:<metres more>...], the one that drives by on the Moon
			if Game.place() != World.MOON: state(5); await wait(30)
			main.hud.visible = false; var mb: MoonBase = main.world.env_node; for at in p.slice(1): mb._drive = maxf(2.0, float(at) - 6.0); mb._speed = 3.1; mb._next = -1.0; await get_tree().create_timer(2.0).timeout; await snap("rover:" + at)
			main.hud.visible = true
		"world": state(int(p[1])); await wait(50); await snap(j)
		"count":   # count:<milestone>, the bulbs with the mouse on them, and count:<milestone>:<potatoes> with that many peeled
			state(int(p[1])); if p.size() > 2: Game.stats.total = float(p[2]); main.hud.counter.jump(float(p[2]))
			await wait(20); var e := InputEventMouseMotion.new(); e.position = Vector2(800, 60); e.global_position = e.position; if p.size() < 3: get_viewport().push_input(e, true)
			await wait(60); await snap(j); print("COUNT says %s / %s (%.1f)" % [main.hud.counter.here, main.hud.counter.there, main.hud.counter._tell]); e.position = Vector2(800, 500); get_viewport().push_input(e, true); await wait(40); print("COUNT away %.1f" % main.hud.counter._tell)
		"figures":   # the count between two potatoes: it may flip, but must never stay in between
			state(0); main.hud.set_process(false); var c: Parts.Lights = main.hud.counter; var still := 0; var longest := 0.0; var run := 0.0; var flips := 0; var t := 0.0; c.jump(12.0)
			while t < 8.0:
				await get_tree().process_frame; var d := get_process_delta_time(); t += d; c.value = 12.0 + t * 0.6; var busy := not c._flip.is_empty(); flips += int(busy and run == 0.0); run = run + d if busy else 0.0; longest = maxf(longest, run); still += int(c._now > int(c.value + 0.001))
			c.value = 17.5; await wait(60); await snap(j); print("FIGURES %s: %d flips, the longest %.2f s, shows %d for 17.5" % ["PASSED" if flips == 4 and longest < 0.3 and still == 0 and c._now == 17 and c._flip.is_empty() else "FAILED", flips, longest, c._now]); main.hud.set_process(true)
		"news":   # news:<milestone>, three achievements at once and how each peel unrolls, rolls up and drops; news:<milestone>:long with the longest texts
			state(int(p[1])); for c in main.hud._toasts.get_children(): c.queue_free()
			main.hud._toast_q.clear(); await wait(5)
			for q in ([["Callused", "Peel 100 potatoes by hand.", "pin:10"], ["Warmed Up", "Peel 100 potatoes.", "pin:1"], ["Order served", "Paid $1.2K.", "carton"]] if p.size() < 3 else [["You Know There Are Robots, Right?", "Peel 1,500 potatoes by hand.", "pin:12"], ["Frying Pan does the frying now", "The potatoes you peel still go in the counter fryer.", "pan"], ["Lunch is over", "", "clock"]]): main.hud.toast(q[0], q[1], q[2])
			var n := 0; for t in [0.15, 0.15, 0.9, 2.95, 0.30, 0.30]: await get_tree().create_timer(t).timeout; await snap(j + ":%d" % n); n += 1
		"fresh":   # a new game, everything still done by hand
			state(0); Game.stats.total = 6.0; Game.ups.clear()
			for id in Game.owned: Game.owned[id] = 0
			Game.recalc(); Game.cash = 12.0; Game.combo = 0.6; Game.reset_done.emit(); await wait(30); await snap(j)
		"money":   # money:<milestone>, the balance with the mouse on it
			state(int(p[1])); await wait(20); var e := InputEventMouseMotion.new(); e.position = Vector2(90, 40); e.global_position = e.position; Game.raw = 14.0; Game.fries = 1234.0; get_viewport().push_input(e, true); await wait(60); await snap(j)
			print("MONEY %.1f" % main.hud._purse._tell); e.position = Vector2(800, 500); get_viewport().push_input(e, true); await wait(40); print("MONEY away %.1f" % main.hud._purse._tell)
		"tent":   # tent:<rows of machines>, the backyard with that many ramps; add a name to hide the interface
			state(0); for r in 3: main.world.terraces[r].visible = r < int(p[1])
			main.hud.visible = p.size() < 3; await get_tree().create_timer(2.0).timeout; await snap(j); main.hud.visible = true
		"cart":   # cart:<milestone>[:<frame>...], the Fry Cart with everybody else there is; the frames are those after a push
			state(int(p[1])); for id in Data.BUILDINGS: Game.owned[id] = maxi(Game.owned[id], 7)
			Game.recalc(); main.world.refresh_all(); main.hud.visible = false; await get_tree().create_timer(1.5).timeout; await snap("cart:" + p[1])
			for f in p.slice(2): var c: FryCart = main.world.env_node.find_children("*", "FryCart", true, false)[0]; c.set_process(false); c._clip = 1; c._f = float(f); c._fade = 0.0; c._show(); await wait(2); await snap("cart:%s:%s" % [p[1], f])
			main.hud.visible = true
		"skates":   # skates:<milestone>:<frames>, the Tray Kid on roller skates
			state(int(p[1])); Game.ups["tray_1"] = true; Game.recalc(); Game.reset_done.emit(); main.hud.visible = false; await wait(int(p[2])); print("SKATES ", main.world.waiter.film.skates, " ", main.world.waiter.film._worn); await snap(j); main.hud.visible = true
		"rows":   # rows:<milestone>:<rows>, that many rows of machines on the stage
			state(int(p[1])); for id in Data.BUILDINGS: if main.world.row_of(id) >= int(p[2]): Game.owned[id] = 0
			for id in Data.BUILDINGS: if main.world.row_of(id) < int(p[2]): Game.owned[id] = maxi(Game.owned[id], 7)
			Game.recalc(); main.world.refresh_all(); main.hud.visible = false; await get_tree().create_timer(2.0).timeout; await snap(j); print("ROWS %s: the camera sees %.2f degrees" % [j, main.world.cam.fov]); main.hud.visible = true
		"ui":
			state(int(p[2]) if p.size() > 2 else 3); main.hud.show_shop(true); main.hud.shop.show_tab(p[1]); await wait(60); await snap(j); main.hud.show_shop(false); await wait(30)
		"profile": await profile(int(p[1]))
		"timing":   # timing:0 all blades, timing:1 one blade, timing:2 none; run them side by side
			# how long does a steady hand need per potato?
			for lv in [[["blade1", "blade2", "blade3"], ["blade1"], []][int(p[1])]]:
				state(0); for u in lv: Game.ups[u] = true
				Game.recalc(); var h: Hero = main.world.hero; h.next("russet", false); var times := []; h.finished_potato.connect(func(_i, _p, d): times.append(snappedf(d.t, 0.01)))
				var t0 := Time.get_ticks_msec(); var a := 0.0; var c := h.screen_pos(); mouse(c, true)
				while times.size() < 3 and Time.get_ticks_msec() - t0 < 26000: await get_tree().process_frame; a += get_process_delta_time() * 9.0; mouse(c + Vector2(sin(a) * 125, sin(a * 0.27) * 85))
				release(); print("TIMING blades=%d seconds per potato %s (par %.1f)" % [lv.size(), times, Hero.PAR]); for q in h.finished_potato.get_connections(): if q.callable.get_object() == self: h.finished_potato.disconnect(q.callable)
		"stuck":   # every variety must be finishable with lazy strokes over the middle. stuck:0 and stuck:1 split the list
			state(0); var h: Hero = main.world.hero; var ids: Array = Data.SPUDS.keys() + ["last"] if p.size() < 3 else [p[2], p[2]]; var c := h.screen_pos(); var slow := 0
			for i in ids.size():
				if i % 2 != int(p[1]): continue
				Game.finished = false; h.enabled = true; h.body.visible = true; h.next(ids[i], false); var t := 0.0; var a := 0.0; var r := 0.0; mouse(c, true)
				while h.enabled and h.spud == ids[i] and h.progress() < 1.0 and t < 12.0:
					await get_tree().process_frame; var d := get_process_delta_time(); t += d; a += d * 10.0; r += d
					if ids[i] == "hot": h._age = 0.0
					if ids[i] == "couch" and r > 0.9: r = 0.0; h.body.global_basis = (Basis(Vector3.RIGHT, 1.1) * Basis(Vector3.UP, 0.5) * h.body.global_basis.orthonormalized()).scaled(h.body.scale)
					mouse(c + Vector2(sin(a) * 105, sin(a * 0.27) * 60))
				release(); slow += int(t >= 12.0); print("STUCK? %-10s %.1fs %s" % [ids[i], t, "STUCK at %d%%" % int(h.progress() * 100) if t >= 12.0 else "ok"])
				if ids[i] == "last": Game.finished = true; break
		"clip":   # clip:<milestone>, the clipboard on the fryer, on its way up and hanging; clip:<milestone>:all adds the upgrades, the way back and a visitor
			state(int(p[1])); var c: Clipboard = main.world.clipboard; if p[-1] == "gone": c.hold(true); main.world.table.look_again(); await get_tree().create_timer(1.5).timeout; await snap(j); c.hold(false); return
			c._point(false); await wait(50); await snap(j + ":0"); c.hang(); await get_tree().create_timer(0.3).timeout; await snap(j + ":1"); await get_tree().create_timer(2.5).timeout; await snap(j + ":2")
			if p.size() > 2: c.slip.tab(3); Game._new_order(); await get_tree().create_timer(4.0).timeout; await snap(j + ":3"); c.hang(); await get_tree().create_timer(0.25).timeout; await snap(j + ":4"); await get_tree().create_timer(1.0).timeout; await snap(j + ":5"); c.slip.tab(0)
			else: c.hang(); await get_tree().create_timer(1.0).timeout
		"perf": await perf(int(p[1]))
		"start": Game.reset_all(); Game.reset_done.emit(); await wait(30); await snap(j)
		"guide":   # the notes about whom to hire, one after the other
			Game.reset_all(); Game.reset_done.emit(); await wait(30); Game.tutorial = 2; Game.cash = 16.0; await wait(80); await snap("guide_timmy")
			main.world.clipboard.hang(); await wait(90); await snap("guide_hung"); main.world.clipboard.hang(); Game.buy("timmy"); Game.cash = 30.0; await wait(90); await snap("guide_crew")
		"letter": state(int(p[1])); main.hud.modals.letter(int(p[1])); await wait(30); await snap(j); main.hud.modals.close()
		"title":   # the main menu; title:0:settings opens one of its screens. tests/menu.gd has all of them
			state(int(p[1])); var ti := Title.new(); ti.hud = main.hud; main.hud.title = ti; main.hud.root.add_child(ti); main.hud.root.move_child(ti, main.hud.modals.get_index()); ti.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); await wait(60); await snap(j)
			if p.size() > 2: ti.open(p[2]); await wait(60); await snap(j)
			main.hud.title = null; if is_instance_valid(ti): ti.queue_free()
		"move": state(int(p[1])); main.hud._on_era(int(p[1]) + 1); await get_tree().create_timer(1.3).timeout; await snap(j); await get_tree().create_timer(3.4).timeout; await snap(j + "_letter"); print("MOVE to %d: %s" % [int(p[1]) + 1, Data.PLACES[main.world.place].name]); main.hud.modals.close()
		"offline": state(3); main.hud.modals.offline({"secs": 27400.0, "peeled": 48210.0, "cash": 1.26e6, "pct": 0.5}); await wait(60); await snap(j); main.hud.modals.close()
		"prestige": state(4); main.hud.modals.prestige(); await wait(40); await snap(j); main.hud.modals.close()
		"size":   # size:<w>:<h>:<state>, a layout check at another window shape
			DisplayServer.window_set_size(Vector2i(int(p[1]), int(p[2]))); state(int(p[3])); await wait(60); await snap(j); DisplayServer.window_set_size(Vector2i(1600, 900)); await wait(10)
		"menu": state(2); main.hud.modals.settings(); await wait(30); await snap(j); main.hud.modals.close()
		"final":
			state(5); Game.stats.total = Data.GOAL - 50; Game.add_peeled(100); await wait(20); main.hud.modals.close(); await wait(150); await snap(j)
		"end": state(5); Game.stats.total = Data.GOAL - 1; Game.final_seen = true; Game.hand_peel("last", false); await wait(330); await snap(j); main.hud.modals.close()
		"peel":   # drag back and forth over the potato like a person would
			state(int(p[1])); var h: Hero = main.world.hero; h.next(p[2] if p.size() > 2 else "russet", false); await wait(4); await drag(h, int(p[3]) if p.size() > 3 else 60); await snap(j); release()
		"groove":   # groove:<milestone>:<per cent>, the board when so much of the potato is peeled
			state(int(p[1])); var h: Hero = main.world.hero; h.next("russet", false); await get_tree().create_timer(0.8).timeout; var c := h.screen_pos(); mouse(c + Vector2(-60, -60), true); var a := 0.0; var t := 0.0; var left := 0.0
			while h.progress() * 100.0 < float(p[2]) and t < 9.0: await get_tree().process_frame; var d := get_process_delta_time(); t += d; a += d * 11.0; left = h.time_left(); mouse(c + Vector2(sin(a) * 130, sin(a * 0.27) * 90))
			h.set_process(false); await wait(25); await snap(j); print("GROOVE %d%% after %.1f s, %.2f of the time left" % [h.progress() * 100, t, left]); h.set_process(true); release()
		"order":   # order:<milestone>[:<who>], a visitor on the way in, asking, waiting, served and gone
			state(int(p[1])); Game.stats.total = maxf(100.0, Game.stats.total); Game._new_order(); Game.order.who = p[2] if p.size() > 2 else "The Mayor"; main.world.visitor._clear(); Game.order_changed.emit(); await get_tree().create_timer(1.3).timeout; await snap(j + ":0")
			await get_tree().create_timer(2.6).timeout; await snap(j + ":1"); Game.accept_order(); Game.order.have = Game.order.need * 0.4; await get_tree().create_timer(1.2).timeout; await snap(j + ":2")
			Game.order.have = Game.order.need; await get_tree().create_timer(1.5).timeout; await snap(j + ":3")
func perf(e: int) -> void:   # average frame time per quality level with everything on screen
	state(e); main.hud._toast_q.clear(); DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); var q0: int = Game.settings.quality
	for q in [0, 1, 2]:
		Game.settings.quality = q; main.world.apply_quality(); await wait(40)
		var t0 := Time.get_ticks_usec(); await wait(150); var ms := (Time.get_ticks_usec() - t0) / 150000.0
		print("PERF milestone=%d quality=%d %.1f ms (%.0f fps) draws=%d script=%.1f ms" % [e, q, ms, 1000.0 / ms, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0])
	Game.settings.quality = q0
func profile(e: int) -> void:   # GPU/CPU cost of each effect, toggled one at a time from Medium
	state(e); main.hud._toast_q.clear(); DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); Game.settings.quality = 1; main.world.apply_quality()
	var w: World = main.world; var vp := get_viewport(); var rid := vp.get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(rid, true)
	var off := {"baseline": [func(): pass, func(): pass], "no msaa": [func(): vp.msaa_3d = 0, func(): vp.msaa_3d = 1], "no glow": [func(): w.env.glow_enabled = false, func(): w.env.glow_enabled = true], "no shadow": [func(): w.sun.shadow_enabled = false, func(): w.sun.shadow_enabled = true],
		"no hud": [func(): main.hud.visible = false, func(): main.hud.visible = true], "no potato": [func(): w.hero.visible = false, func(): w.hero.visible = true], "no steam": [func(): for q in w.slots.values(): if q.steam: q.steam.visible = false, func(): for q in w.slots.values(): if q.steam: q.steam.visible = true],
		"no backdrop": [func(): w.env_node.visible = false, func(): w.env_node.visible = true], "no 3d": [func(): vp.disable_3d = true, func(): vp.disable_3d = false], "scale 0.77": [func(): vp.scaling_3d_scale = 0.77, func(): vp.scaling_3d_scale = 1.0], "no scripts": [func(): w.set_process(false); w.hero.set_process(false); main.hud.set_process(false); main.hud.shop.set_process(false), func(): w.set_process(true); w.hero.set_process(true); main.hud.set_process(true); main.hud.shop.set_process(true)]}
	for k in off:
		off[k][0].call(); await wait(12); var g := 0.0; var c := 0.0; var t0 := Time.get_ticks_usec()
		for i in 45: await get_tree().process_frame; g += RenderingServer.viewport_get_measured_render_time_gpu(rid); c += RenderingServer.viewport_get_measured_render_time_cpu(rid)
		print("PROF %-12s frame %.1f ms  gpu %.1f  render-cpu %.1f" % [k, (Time.get_ticks_usec() - t0) / 45000.0, g / 45, c / 45]); off[k][1].call()
func drag(h: Hero, frames: int) -> void:
	var c := h.screen_pos(); mouse(c + Vector2(-60, -60), true)
	for i in frames:
		var a := i * 0.24; mouse(c + Vector2(sin(a) * 125, sin(a * 0.27) * 85)); await get_tree().process_frame
func mouse(p: Vector2, press := false) -> void:
	var e: InputEventMouse
	if press: e = InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_LEFT; e.pressed = true
	else: e = InputEventMouseMotion.new()
	e.position = p; main.world.hero._unhandled_input(e)
func release() -> void: var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_LEFT; e.pressed = false; main.world.hero._unhandled_input(e)
