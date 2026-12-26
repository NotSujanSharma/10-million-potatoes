extends Node
## Headless balance bot: plays the real Game code and prints a pacing timeline.
## godot --headless --path . res://tests/balance.tscn -- skill=0.6 first=8 mult=1.0 hours=8
var T := 0.0
func arg(k: String, d: float) -> float:
	for a in OS.get_cmdline_user_args(): if a.begins_with(k + "="): return float(a.split("=")[1])
	return d
func soft(p: float, f: float, s: float) -> float: return pow(pow(maxf(p, .01), -4) + pow(f, -4) + pow(s, -4), -0.25)
func _ready() -> void:
	Game.headless_sim = true; seed(int(arg("seed", 1))); Game.reset_all()
	var skill := arg("skill", 0.6); var first := arg("first", 8); var mult := arg("mult", 1.0); var limit := arg("hours", 8) * 3600; var quiet := arg("quiet", 0) > 0
	var hand_t := 0.0; var next := ["russet"]; var log_t := 0.0; var run_start := 0.0; var first_auto := -1.0; var buys := 0; var gap := 0.0; var worst := 0.0; var last_buy := 0.0
	Game.era_changed.connect(func(e): print("%8s  LETTER %d  %-26s total %s  income %s/s" % [Game.clock(T), e, "move: " + Data.PLACES[Data.ERAS[e].place].name if Data.moves(e) else "-", Game.num(Game.total()), Game.num(Game.income())]))
	Game.golden_spawn.connect(func(): if randf() < 0.5: Game.catch_golden())
	while T < limit and not Game.finished:
		var dt := 0.5
		T += dt; Game.tick(dt)
		# hand peeling: 3.4s a potato at first, faster with better blades; attention fades over time
		var att := skill if T < 1500 else skill * 0.5
		if Game.at_cap(): Game.hand_peel("last", false); break
		hand_t -= dt * att
		if hand_t <= 0.0:
			var fz := 1.5 if Game.frenzy > 0 else 1.0
			Game.hand_peel(Game.pick_spud(), randf() < 0.45); hand_t = 0.5 + 2.9 / (Game.brush * fz)
		if Game.can_serve() and randf() < att * (1.0 if Game.hands.sell else arg("busy", 0.5)): Game.serve()      # about one customer a second while nobody sells for you, later only now and then
		elif Game.stale() and randf() < 0.15: Game.clear_counter(3)
		if not Game.order.is_empty() and not Game.order.active: Game.accept_order()
		for a in Data.ABILITIES: if Game.has("ab_" + a) and randf() < 0.02 * skill: Game.use_ability(a)
		if fmod(T, 1.0) < 0.4: continue
		for i in 12:
			var b := best()
			if b == "": break
			if b.begins_with("u:"): Game.buy_upgrade(b.substr(2))
			else: Game.buy(b)
			buys += 1; worst = maxf(worst, T - last_buy); last_buy = T
			if first_auto < 0 and Game.rate.peel > 0: first_auto = T; print("%8s  first helper" % Game.clock(T))
		if T - log_t > 900:
			log_t = T
			if not quiet: print("%8s  .. total %s  cash/s %s  p/f/s %s/%s/%s  neck %s  gain %d  machines %d ups %d  longest wait %ds" % [Game.clock(T), Game.num(Game.total()), Game.num(Game.income()), Game.num(Game.rate.peel), Game.num(Game.rate.fry), Game.num(Game.rate.sell), Game.bottleneck(), Game.prestige_gain(), Game.stat("machines"), Game.ups.size(), worst]); worst = 0.0
		var g := Game.prestige_gain()
		if g >= maxf(first, Game.spud_total * mult) and Game.total() < 6e6:
			print("%8s  FRANCHISE +%d (run %s, total %s, best machine tier %d)" % [Game.clock(T), g, Game.clock(T - run_start), Game.num(Game.total()), Game.stat("kinds")]); run_start = T
			Game.do_prestige(); last_buy = T
			for z in 40:
				for p in ["crew", "loyal", "genes", "fund", "starter", "bulk", "muscle", "night", "nose", "manager", "keep", "flat", "fever", "starch"]: Game.buy_perk(p)
	print("%8s  %s total=%s hand=%d ach=%d/%d stars=%d prestiges=%d buys=%d" % [Game.clock(T), "WON" if Game.finished else "TIMEOUT", Game.commas(Game.total()), Game.stats.hand, Game.ach.size(), Data.ACHIEVEMENTS.size(), Game.star_count(), Game.stats.prestiges, buys])
	get_tree().quit()
func best() -> String:
	var hand := 0.25 * Game.hand_amount
	var y := Game.portions; var p: float = (Game.rate.peel + hand) * y; var f: float = Game.rate.fry * y; var s: float = Game.rate.sell
	var base := soft(p, f, s); var inc := maxf(Game.income(), 0.5); var bs := 0.0; var bid := ""; var as_ := 0.0; var aid := ""
	var cand := {}
	for id in Data.BUILDINGS:
		if not Game.b_visible(id): continue
		var r := Game.unit_rate(id); var k: String = Data.BUILDINGS[id][0]
		cand[id] = [Game.cost(id), log(soft(p + (r * y if k == "peel" else 0.0), f + (r * y if k == "fry" else 0.0), s + (r if k == "sell" else 0.0)) / base)]
	for id in Data.upgrades():
		if not Game.up_available(id): continue
		var u: Dictionary = Data.upgrades()[id]; var g := 0.02
		match u.type:
			"building":
				var r: float = Game.unit_rate(u.value) * Game.owned[u.value]; var k: String = Data.BUILDINGS[u.value][0]
				g = log(soft(p + (r * y if k == "peel" else 0.0), f + (r * y if k == "fry" else 0.0), s + (r if k == "sell" else 0.0)) / base)
			"price": g = log(u.value)
			"yield": g = log(soft(p * (y + u.value) / y, f * (y + u.value) / y, s) / base) + 0.05
			"all": g = log(u.value)
			"hand": g = log(soft(p + hand * y * (u.value - 1), f, s) / base) + 0.02
			"lead": g = 0.08
		cand["u:" + id] = [u.cost, g]
	for id in cand:
		var v: float = cand[id][1] / cand[id][0]
		if v > bs: bs = v; bid = id
		if cand[id][0] <= Game.cash and v > as_: as_ = v; aid = id
	if bid == "": return ""
	if cand[bid][0] <= Game.cash: return bid
	return "" if (cand[bid][0] - Game.cash) / inc < 25.0 else aid
