extends Node
## The fryer, the ledge and the queue, filmed.
## godot --path . --fixed-fps 60 res://tests/counter.tscn -- --nosave --bot out=/dir [era=0] [q=2] [fryer] [ledge] [game] [film=0.1,0.3,...] [line] [sale=0.1,...] [own=timmy:3,pan:1] [ups=tray_0,tray_1] [soak=seconds] [fill=cartons] [order] [last] [note=2] [news=Some_headline] [crowded] [win=1280x960] [cash=n] [wait=seconds] [shop]
const SPOTS := {"fryer": [Vector3(4.45, 1.0, 3.3), 17.0], "ledge": [Vector3(6.25, 1.25, 3.1), 15.0], "front": [Vector3(4.6, 1.15, 3.9), 9.0], "right": [Vector3(5.2, 1.3, 2.8), 27.0], "line": [Vector3(7.0, 1.1, 0.7), 18.0], "kid": [Vector3(4.2, 1.5, 0.3), 24.0], "home": [Vector3(2.1, 1.7, -0.7), 11.0], "oil": [Vector3(4.6, 1.45, 3.2), 10.0], "leap": [Vector3(3.2, 1.9, 3.0), 30.0], "tank": [Vector3(4.03, 1.4, 3.3), 5.5]}
var main: Node; var out := "user://"; var tag := ""
func wait(n: int) -> void: for i in n: await get_tree().process_frame
func snap(n: String) -> void: await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png("%s/%s%s.png" % [out, n, tag]); print("SHOT ", n)
func _ready() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true); DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true); seed(7)
	main = load("res://main.tscn").instantiate(); add_child(main); await wait(10)
	var own := {}; var cash := 0.0; var era := 0; var q := 2; var todo := []; var view := "right"; var hud := false; var spud := "russet"; var ups := []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="): out = a.substr(4)
		elif a.begins_with("era="): era = int(a.substr(4)); tag = "_%d" % era
		elif a.begins_with("q="): q = int(a.substr(2))
		elif a.begins_with("view="): view = a.substr(5)
		elif a.begins_with("spud="): spud = a.substr(5)
		elif a.begins_with("own="): for x in a.substr(4).split(","): own[x.split(":")[0]] = int(x.split(":")[1])
		elif a.begins_with("cash="): cash = float(a.substr(5))
		elif a.begins_with("ups="): ups = Array(a.substr(4).split(","))
		elif a == "hud": hud = true
		elif not a.begins_with("--"): todo.append(a)
	Game.reset_all(); Game.tutorial = 99; Game.settings.quality = q; Game.settings.auto_quality = false; Game.era = era; Game.finished = era == 6; Game.final_seen = era == 6; Game.cash = cash; Game.stats.total = maxf(1.0, Data.ERAS[era].at)
	for k in own: Game.owned[k] = own[k]
	for k in ups: Game.ups[k] = true
	Game.recalc(); Game.reset_done.emit(); main.world.refresh_all(); main.world.apply_quality(); main.hud.visible = hud
	if main.hud.title: main.hud.title.queue_free(); main.hud.title = null
	Game.order = {}; Game._order_t = 1e9; seed(3); main.world.hero.next(spud, false); await wait(70)
	var eye := Camera3D.new(); main.world.add_child(eye); var home: Transform3D = main.world.cam.global_transform
	var look := func(k: String) -> void:
		if k == "game": main.world.cam.current = true
		else: eye.global_transform = home; eye.look_at(SPOTS[k][0]); eye.fov = SPOTS[k][1]; eye.current = true
	for k: String in todo:
		if k.begins_with("wait="): await wait(int(float(k.substr(5)) * 60))
		elif k.begins_with("fill="): Game.fries = float(k.substr(5)); await wait(80)      # cartons on the counter, before anybody sells for you
		elif k.begins_with("soak="):      # you peel and never sell: does anything pile up, does the queue move, does anybody walk into anybody?
			var secs := float(k.substr(5)); var t := 0.0; var most := 0; var old := 0.0; var near := 9.0; var n0 := [0, 0]; var seen := {}; var peel := 0.0; var g0: float = Game.stats.earned; Game.cleared.connect(func(c, _p): n0[0] += c); var last: Array = []
			while t < secs:
				await get_tree().process_frame; t += 1.0 / 60.0; peel -= 1.0 / 60.0; var w: World = main.world
				if DisplayServer.get_name() == "headless": Game.tick(1.0 / 60.0)      # nobody else moves the clock there
				if peel <= 0.0: peel = 4.0; Game.hand_peel("russet", false)
				most = maxi(most, Game.rack.size()); if not Game.rack.is_empty(): old = maxf(old, Game.rack[0][1])
				if w.waiter.visible: seen[w.waiter.state] = seen.get(w.waiter.state, 0) + 1; for g in w.crowd._q: near = minf(near, Vector2(g.position.x - w.waiter.kid.position.x, g.position.z - w.waiter.kid.position.z).length())
				for g in w.crowd._gone: if not g in last: last.append(g); n0[1] += 1
				last = last.filter(func(g): return is_instance_valid(g))
			print("SOAK own %s: at most %d on the counter, oldest %.1f s, %d taken by the crew, %d customers served in %d s, closest %.2f, states %s, earned %s" % [own, most, old, n0[0], n0[1], secs, near, seen, Game.num(Game.stats.earned - g0)])
		elif k == "sci": Game.settings.sci = true; Game.cash = 1.23e15; Game.income_avg = 4.56e12; main.hud._shown_cash = Game.cash; Game.rate.fry = 0.4; await wait(4)
		elif k.begins_with("note="): Game.tutorial = int(k.substr(5)); await wait(20)
		elif k.begins_with("news="): main.world.tv.show_.breaking("test", k.substr(5).replace("_", " "), "spud", 0.0); main.world.tv.show_.next(); await wait(60)
		elif k == "last": Game.stats.total = Data.GOAL - 1.0; await wait(200)      # the camera comes closer for the last potato
		elif k == "order": Game._new_order(); await wait(30)
		elif k.begins_with("win="): get_window().size = Vector2i(int(k.substr(4).split("x")[0]), int(k.split("x")[1])); await wait(30)
		elif k == "crowded": Game.backlog = 48213.0; Game.fries = 1.2e6; await wait(90)      # long lines and long numbers in the corner
		elif k == "shop": look.call("game"); main.hud.show_shop(true); await wait(50); await snap(k); main.hud.show_shop(false); await wait(40)
		elif k.begins_with("film=") or k.begins_with("sale="):
			look.call(view); await wait(3); var t := 0.0; var at := Array(k.substr(5).split(",")).map(func(x): return float(x)); var i := 0
			if k.begins_with("film="): main.world.hero.mat.set_shader_parameter("bare", 1.0); main.world.hero._finish(false)
			else: Game.fries = 5.0; await wait(40); main.world.crowd.sell()
			while i < at.size():
				if t >= at[i] - 0.004: await snap("%s_%s_%02d" % [k.left(4), view, i]); i += 1
				await get_tree().process_frame; t += 1.0 / 60.0
		else: look.call(k); await wait(6); await snap(k)
	get_tree().quit()
