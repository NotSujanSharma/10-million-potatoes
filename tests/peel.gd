extends Node
## Close-ups of the potato and the peeler, for judging looks and motion.
## godot --path . --fixed-fps 60 res://tests/peel.tscn -- --nosave --bot out=/dir film:russet:sweep still:red:40 ...
## film:<variety>:<stroke>[:first frame:every:zoom]  twelve frames of a stroke on one sheet   strokes: sweep, wiggle, circle, down
## cost:<quality>                                    frame times while peeling without a pause (leave out --fixed-fps)
## pace:<blades>:<potatoes>                          seconds a steady hand needs per potato (with --fixed-fps 60 --disable-vsync it runs ahead of the clock, and --headless makes that quick)
## lazy:<variety>:<potatoes>                         slow strokes over the middle only; every potato must still get finished (same flags as pace)
## ways                                              the other ways to peel: a tap, hovering, spinning with the right button, Muscle Memory, changing quality
## still:<variety>:<frames>[:zoom]                   one large frame after that many frames of wiggling
var main: Node; var out := "user://"; var eye: Camera3D; var h: Hero
func _ready() -> void:
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true); DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_MOUSE_PASSTHROUGH, true); seed(7)
	main = load("res://main.tscn").instantiate(); add_child(main); await wait(10)
	Game.reset_all(); Game.tutorial = 99; Game.settings.quality = 1; Game.reset_done.emit(); main.hud.visible = false; h = main.world.hero
	if main.hud.title: main.hud.title.queue_free(); main.hud.title = null
	eye = Camera3D.new(); main.world.add_child(eye); eye.global_transform = main.world.cam.global_transform; eye.look_at(h.global_position + Vector3(0.12, 0.02, 0)); eye.fov = 17; eye.current = true
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="): out = a.substr(4)
		elif a.begins_with("blades="): for i in int(a.substr(7)): Game.ups["blade%d" % (i + 1)] = true; Game.recalc()
	for a in OS.get_cmdline_user_args():
		var p := a.split(":")
		if p[0] == "film": await film(p)
		elif p[0] == "still": await still(p)
		elif p[0] == "cost": await cost(int(p[1]))
		elif p[0] == "pace": await pace(int(p[1]), int(p[2]))
		elif p[0] == "ways": await ways()
		elif p[0] == "gone": await gone()
		elif p[0] == "lazy": await lazy(p[1], int(p[2]))
	get_tree().quit()
func wait(n: int) -> void: for i in n: await get_tree().process_frame
func mouse(p: Vector2) -> void: var e := InputEventMouseMotion.new(); e.position = p; h._unhandled_input(e)
func hold(down: bool, p := Vector2.ZERO) -> void: var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_LEFT; e.pressed = down; e.position = p; h._unhandled_input(e)
func path(kind: String, f: float) -> Vector2:
	match kind:
		"sweep": return Vector2(lerpf(-118, 118, smoothstep(0.0, 26.0, f)), -14 + 10 * sin(f * 0.12))
		"circle": return Vector2(cos(f * 0.13), sin(f * 0.13)) * 72
		"down": return Vector2(20, lerpf(-92, 92, smoothstep(0.0, 24.0, f)))
	return Vector2(sin(f * 0.17) * 118, sin(f * 0.17 * 0.27) * 80)
func snap() -> Image: await RenderingServer.frame_post_draw; return get_viewport().get_texture().get_image()
func film(p: PackedStringArray) -> void:
	var kind := p[2] if p.size() > 2 else "sweep"; var first := int(p[3]) if p.size() > 3 else 2; var every := int(p[4]) if p.size() > 4 else 4; eye.fov = float(p[5]) if p.size() > 5 else 17.0
	h.next(p[1], false); await wait(20); var c := h.screen_pos(); mouse(c + path(kind, 0)); await wait(12); hold(true, c + path(kind, 0)); var sheet := Image.create_empty(1920, 1080, false, Image.FORMAT_RGB8); var got := 0; var f := 0
	while got < 12:
		await get_tree().process_frame; f += 1
		if (kind == "sweep" and f > 30) or (kind == "down" and f > 28): if h._down: hold(false)
		mouse(c + path(kind, f))
		if f >= first and (f - first) % every == 0:
			var im := await snap(); im = im.get_region(Rect2i(350, 0, 900, 900) if false else Rect2i(200, 0, 1200, 900)); im.resize(480, 360, Image.INTERPOLATE_LANCZOS); im.convert(Image.FORMAT_RGB8); sheet.blit_rect(im, Rect2i(0, 0, 480, 360), Vector2i(got % 4 * 480, got / 4 * 360)); got += 1
	hold(false); sheet.save_png("%s/film_%s_%s.png" % [out, p[1], kind]); print("FILM %s %s done=%d%%" % [p[1], kind, int(h.progress() * 100)])
func still(p: PackedStringArray) -> void:
	eye.fov = float(p[3]) if p.size() > 3 else 14.0; h.next(p[1], false); await wait(20); var c := h.screen_pos(); var n := int(p[2]); mouse(c + path("", 0)); await wait(4)
	if n > 0: hold(true, c + path("", 0))
	for f in n: mouse(c + path("", f)); await get_tree().process_frame
	(await snap()).save_png("%s/still_%s_%d.png" % [out, p[1], n]); print("STILL ", p[1], " ", int(h.progress() * 100), "%"); hold(false); await wait(2)
func gone() -> void:      # peel fast, then hold one slow stroke, then stop: no strip may be seen for longer than Peel.LIFE
	h.next("russet", false); await wait(20); var c := h.screen_pos(); var seen := {}; var oldest := 0.0; var most := 0; var t := 0.0; mouse(c); hold(true, c)
	while t < 20.0:
		await get_tree().process_frame; var dt := get_process_delta_time(); t += dt
		if t < 7.0: mouse(c + path("", t * 60.0))
		elif t < 13.0: mouse(c + Vector2(cos(t * 0.6), sin(t * 0.6)) * 70)
		elif h._down: hold(false)
		var now := {}
		for p in h.get_children(): if p is Peel: now[p] = seen.get(p, 0.0) + dt; oldest = maxf(oldest, now[p])
		seen = now; most = maxi(most, now.size())
	print("GONE %s: oldest %.2f s, at most %d at once, %d left" % ["PASSED" if most > 0 and oldest <= Peel.LIFE + 0.1 and seen.is_empty() else "FAILED", oldest, most, seen.size()])
func cost(q: int) -> void:
	main.world.cam.current = true; main.hud.visible = true; Game.settings.quality = q; Game.settings.auto_quality = false; main.world.apply_quality(); DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	for i in 3: Game.ups["blade%d" % (i + 1)] = false
	h.next("russet", false); await wait(40); var c := h.screen_pos(); var ms := PackedFloat32Array(); var a := 0.0; mouse(c); hold(true, c); var last := Time.get_ticks_usec()
	while ms.size() < 420:
		await get_tree().process_frame; var now := Time.get_ticks_usec(); ms.append((now - last) / 1000.0); a += (now - last) / 1e6 * 9.0; last = now; mouse(c + Vector2(sin(a) * 125, sin(a * 0.27) * 85))
	hold(false); var sum := 0.0; var slow := []
	for i in ms.size(): sum += ms[i]; if ms[i] > 33.0: slow.append("%d: %.0f ms" % [i, ms[i]])
	if slow: print("COST slow frames ", slow)
	ms.sort(); print("COST quality=%d mean %.1f ms  median %.1f  p95 %.1f  p99 %.1f  worst %.1f  script %.1f" % [q, sum / ms.size(), ms[210], ms[399], ms[415], ms[419], Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0])
func pace(blades: int, n: int) -> void:
	for i in 3: Game.ups.erase("blade%d" % (i + 1))
	for i in blades: Game.ups["blade%d" % (i + 1)] = true
	Game.recalc(); var at80 := []; var times := []; h.finished_potato.connect(func(_i, _p, d): times.append(d.t)); var ids := ["russet", "red", "fingerling", "yukon"]; var c := h.screen_pos(); var a := 0.0
	main.hud.process_mode = Node.PROCESS_MODE_DISABLED; h.paused = false   # no letters, no new locations
	for k in n:
		Game.stats.total = 12.0; h.next(ids[k % 4], false); Game.combo = 0.0; Game.frenzy = 0.0; mouse(c); hold(true, c); var t := 0.0; var e := -1.0
		while times.size() <= k and t < 25.0: await get_tree().process_frame; t += 1.0 / 60.0; e = t if e < 0.0 and h.progress() > 0.85 else e; a += 9.0 / 60.0; mouse(c + Vector2(sin(a) * 125, sin(a * 0.27) * 85))
		if times.size() <= k: times.append(25.0)
		at80.append(times[-1] - e); hold(false); await wait(3)
	at80.sort(); print("PACE last 15%% of the skin takes: median %.2f s  one in ten over %.2f  slowest %.2f" % [at80[at80.size() / 2], at80[int(at80.size() * 0.9)], at80[-1]])
	var sum := 0.0
	for t: float in times: sum += t
	times.sort(); print("PACE blades=%d mean %.2f s  fastest %.2f  one in ten over %.2f  slowest %.2f  over 8 s: %d of %d" % [blades, sum / times.size(), times[0], times[int(times.size() * 0.9)], times[-1], times.filter(func(x): return x > 8.0).size(), times.size()])
func lazy(id: String, n: int) -> void:
	main.hud.process_mode = Node.PROCESS_MODE_DISABLED; h.paused = false; h.set_process(true); var c := h.screen_pos(); var times := []; var stuck := 0
	for k in n:
		seed(100 + k); Game.stats.total = 12.0; Game.combo = 0.0; Game.frenzy = 0.0; Game.finished = false; h.enabled = true; h.body.visible = true; h.next(id, false); var sh := h.shape; var t := 0.0; var a := 0.0; mouse(c); hold(true, c); var log_ := ""; var last := -1
		while h.shape == sh and h.enabled and t < 20.0:
			await get_tree().process_frame; t += 1.0 / 60.0; a += 10.0 / 60.0; mouse(c + Vector2(sin(a) * 105, sin(a * 0.27) * 60))
			if t > 7.0 and int(t * 2) != last:
				last = int(t * 2); var b := h.body.global_basis.orthonormalized(); var to := (h.cam.global_position - h.global_position).normalized(); var near := 0
				for i in h.N_SAMPLES: if h._smp_done[i] == 0 and h._smp[i].dot(h._aim) > 0.5: near += 1
				log_ += "\n   t %.1f done %d/%d aim %s ang %.2f om %s near %d biting %s dir %s norm %s at %s" % [t, h._done, h.N_SAMPLES, h._aim, (b * h._aim).angle_to(to), h._om, near, h._biting, h._dir, h._norm, h._at]
		hold(false); times.append(t); stuck += int(t >= 20.0)
		if t >= 20.0 and stuck <= 2: print("STALL %s #%d axes %s%s" % [id, k, sh.axes, log_.substr(0, 1000)])
		await wait(14)
	Game.finished = false; h.enabled = true; h.body.visible = true; times.sort(); print("LAZY %s mean %.2f s  median %.2f  slowest %.2f  stuck %d of %d" % [id, times.reduce(func(x, y): return x + y) / n, times[n / 2], times[-1], stuck, n])
func ways() -> void:
	main.hud.process_mode = Node.PROCESS_MODE_DISABLED; h.paused = false; var c := h.screen_pos(); var bad := 0
	var say := func(what: String, ok: bool) -> int: print("WAYS %s %s" % ["ok  " if ok else "FAIL", what]); return int(not ok)
	h.next("red", false); await wait(4); mouse(c); hold(true, c); await wait(3); hold(false, c); await wait(2); bad += say.call("a tap takes a nick (%d)" % h._done, h._done > 0 and h._done < 40)
	h.next("red", false); await wait(2); var n := h._done
	for f in 40: mouse(c + path("", f)); await get_tree().process_frame
	bad += say.call("moving without the button cuts nothing", h._done == n and not h._biting)
	Game.settings.hover = true
	for f in 40: mouse(c + path("", f)); await get_tree().process_frame
	bad += say.call("hover mode peels (%d)" % h._done, h._done > 40); Game.settings.hover = false; await wait(2)
	h.next("red", false); await wait(2); var b := h.body.global_basis.orthonormalized(); var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_RIGHT; e.pressed = true; e.position = c; h._unhandled_input(e)
	for f in 20: var m := InputEventMouseMotion.new(); m.position = c + Vector2(f * 6, 0); m.relative = Vector2(6, 0); h._unhandled_input(m); await get_tree().process_frame
	var turned := b.get_rotation_quaternion().angle_to(h.body.global_basis.orthonormalized().get_rotation_quaternion()); e = e.duplicate(); e.pressed = false; h._unhandled_input(e)
	bad += say.call("right drag spins it (%.2f rad) and cuts nothing" % turned, turned > 0.8 and h._done == 0)
	Game.settings.quality = 0; h.next("red", false); await wait(2); var coarse: int = h.mesh_i.mesh.subdivide_width; Game.settings.quality = 2; h.next("red", false); await wait(2); bad += say.call("quality changes the mesh", h.mesh_i.mesh.subdivide_width > coarse); Game.settings.quality = 1
	Game.perks["muscle"] = 3; h.next("red", false); var sh := h.shape; var t := 0
	while h.shape == sh and t < 1200: await get_tree().process_frame; t += 1
	bad += say.call("Muscle Memory finishes one by itself (%.1f s)" % (t / 60.0), t < 1200); Game.perks.erase("muscle"); print("WAYS %s" % ("PASSED" if bad == 0 else "FAILED %d" % bad))
