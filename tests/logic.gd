extends Node
## Headless rules test. godot --headless --path . res://tests/logic.tscn
var fails := 0
func ok(c: bool, what: String) -> void:
	if not c: fails += 1
	print("  %s %s" % ["ok  " if c else "FAIL", what])
func near(a: float, b: float) -> bool: return absf(a - b) <= maxf(1e-6, absf(b) * 1e-6)
func _ready() -> void:
	seed(3); Game.headless_sim = true; Game.reset_all()
	print("content"); var ids := {}
	for id in Data.BUILDINGS: ok(ResourceLoader.exists("res://models/%s.glb" % id) and ResourceLoader.exists("res://icons/%s.png" % id), "model and icon: " + id) if not (ResourceLoader.exists("res://models/%s.glb" % id) and ResourceLoader.exists("res://icons/%s.png" % id)) else null
	var miss := []
	for id in Data.upgrades(): if not ResourceLoader.exists("res://icons/%s.png" % Data.upgrades()[id].icon): miss.append(id)
	for id in Data.SPUDS: if not ResourceLoader.exists("res://icons/spud_%s.png" % id): miss.append(id)
	for q in Data.PLACES: if not ResourceLoader.exists("res://audio/music_%s.ogg" % q.music): miss.append(q.name)
	for p in Data.PERKS: if not ResourceLoader.exists("res://icons/%s.png" % Shop.PERK_ICON[p]) or (Data.PERKS[p][5] != "" and not Data.PERKS.has(Data.PERKS[p][5])): miss.append(p)
	ok(miss.is_empty(), "every upgrade, variety, place and perk has its assets %s" % [miss])
	ok(Data.ERAS.map(func(e): return [e.at, e.bonus]) == [[0.0, 1.0], [250.0, 1.25], [5000.0, 1.5], [75000.0, 2.0], [750000.0, 2.5], [4e6, 3.0], [1e7, 5.0]], "every milestone comes when it did and pays what it did")
	ok(range(7).filter(Data.moves) == [3, 4, 6] and Data.ERAS.all(func(e): return e.letter.contains("\n\n— ")), "seven letters, three moves")
	for a in Data.ACHIEVEMENTS: ids["%s%d" % [a[0], int(a[1])]] = true
	ok(ids.size() == Data.ACHIEVEMENTS.size(), "achievement keys are unique")
	print("economy"); ok(Game.cash == 0.0 and not Game.buy("timmy"), "cannot buy with no money")
	Game.cash = 1e4; var c := Game.cost("timmy", 10); var s := 0.0
	for i in 10: s += Data.BUILDINGS.timmy[2] * pow(Data.GROWTH, i)
	ok(c == ceil(s), "bulk price equals the sum of single prices"); ok(Game.buy("timmy", 10) and near(Game.cash, 1e4 - c), "bulk buy charges the right amount")
	var m := Game.max_afford("timmy"); ok(Game.cost("timmy", m) <= Game.cash and Game.cost("timmy", m + 1) > Game.cash, "max button is exact (%d)" % m)
	var r: float = Game.rate.peel; Game.cash = 1e9; Game.buy_upgrade("timmy_0"); ok(near(Game.rate.peel, r * 2.0), "tier upgrade doubles output"); ok(not Game.buy_upgrade("timmy_0"), "upgrades cannot be bought twice")
	var t0: float = Game.stats.total; var b0 := Game.backlog; for i in 100: Game.produce(0.1)
	ok(near(Game.stats.total - t0, Game.rate.peel * 10), "peeling rate is honoured"); ok(Game.backlog >= 0 and Game.fries >= 0 and b0 == 0.0, "stocks never go negative")
	print("by hand"); var kept := Game.to_dict(); Game.reset_all(); ok(Game.hands.peel and Game.hands.fry and Game.hands.sell, "at first you do everything")
	Game.hand_peel("russet", false); var one := Game.hand_amount; for i in 20: Game.tick(0.1)
	ok(Game.fries == 0.0 and Game.cash == 0.0 and Game.baskets[0][0] + Game.baskets[1][0] == one, "a peeled potato is in the oil")
	for i in 30: Game.tick(0.1)
	ok(near(Game.fries, one * Game.portions) and Game.cash == 0.0, "then it is fries, still unsold"); ok(Game.can_serve() and Game.serve() > 0.0 and Game.cash > 0.0 and Game.stats.sold > 0.0, "serving a customer pays")
	Game.fries = 0.0; ok(not Game.can_serve() and Game.serve() == 0.0, "no fries, no sale"); for i in 7: Game.hand_peel("russet", false)
	var all := 7.0 * one; var had: float = Game.backlog + Game.baskets[0][0] + Game.baskets[1][0]; ok(near(had, all), "seven quick potatoes all count (%s)" % had); var mid: Dictionary = JSON.parse_string(JSON.stringify(Game.to_dict())); Game.reset_all(); Game.from_dict(mid)
	ok(near(Game.backlog + Game.baskets[0][0] + Game.baskets[1][0], all), "what was in the oil survives saving"); for i in 400: Game.tick(0.1)
	ok(near(Game.fries, all * Game.portions) and near(Game.backlog, 0.0), "and all of it gets fried"); Game.cash = 1e4; Game.buy("timmy", 5); ok(not Game.hands.peel and Game.hands.fry and Game.hands.sell, "Timmy takes over the peeling")
	Game.buy("pan", 5); Game.buy("tray", 5); var c0 := Game.cash; ok(not Game.hands.fry and not Game.hands.sell, "the pan and the Tray Kid the rest"); ok(Game.fries == 0.0 and near(Game.on_counter(), all * Game.portions), "what stood on the counter is still yours")
	for i in 100: Game.tick(0.1)
	ok(Game.cash > c0, "and from then on fries sell themselves"); Game.owned.timmy = 0; Game.recalc(); Game.rack = []; Game.backlog = 0.0; Game.fries = 0.0; ok(not Game.can_serve(), "an empty counter sells nothing")
	Game.hand_peel("russet", false); for i in 45: Game.tick(0.1)
	var c1 := Game.cash; var least: float = Game.rack[0][0] * Game.eff_price() * Game.BY_HAND if Game.rack.size() == 1 else 0.0; ok(least > 0.0 and Game.serve() >= least - 0.001 and Game.cash >= c1 + least - 0.001 and Game.rack.is_empty(), "your own potato still pays double over the counter")
	Game.hand_peel("russet", false); for i in 45: Game.tick(0.1)
	ok(Game.clear_counter() == 0 and Game.rack.size() == 1, "the crew leaves fresh cartons alone"); for i in 60: Game.tick(0.1)
	c1 = Game.cash; var p1: float = Game.rack[0][0] * Game.eff_price(); ok(Game.clear_counter() == 1 and near(Game.cash - c1, p1) and Game.rack.is_empty(), "and sells forgotten ones at the usual price")
	for i in 30: Game.hand_peel("russet", false)
	for i in 80: Game.tick(0.1)
	var on: float = Game.on_counter(); ok(Game.rack.size() <= Game.SHELF and on > 0.0, "the counter never overflows (%d cartons)" % Game.rack.size()); var d2: Dictionary = JSON.parse_string(JSON.stringify(Game.to_dict())); ok(near(d2.fries, on + Game.fries), "cartons on the counter are saved")
	for i in 300: Game.tick(0.1)
	ok(Game.rack.is_empty(), "and nothing stands there for ever"); Game.reset_all(); Game.from_dict(kept)
	print("final potato"); Game.stats.total = Data.GOAL - 5; Game.add_peeled(1e6); ok(Game.stats.total == Data.GOAL - 1 and Game.at_cap(), "machines stop at 9,999,999")
	for i in 50: Game.tick(1.0)
	ok(Game.stats.total == Data.GOAL - 1, "still one left after a minute"); ok(Game.pick_spud() == "last", "the last potato is served")
	var d := Game.to_dict(); Game.hand_peel("last", false); ok(Game.finished and Game.stats.total == Data.GOAL and Game.era == 6, "peeling it finishes the game"); Game.add_peeled(1000); ok(Game.stats.total > Data.GOAL, "endless mode continues the count")
	print("saving"); ok(Game.from_dict(JSON.parse_string(JSON.stringify(d))) and Game.at_cap() and Game.pick_spud() == "last" and Game.owned.timmy == 10 and Game.has("timmy_0"), "a save made at 9,999,999 restores correctly")
	var x := Game.export_string(); var cash := Game.cash; Game.reset_all(); Game.headless_sim = true; ok(Game.import_string(x) and near(Game.cash, cash), "export / import round trip"); ok(not Game.import_string("SPUD1:garbage") and not Game.import_string("hello") and Game.owned.timmy == 10, "bad save text is refused without damage")
	print("franchise"); Game.reset_all(); Game.stats.total = 9e5; Game.era = 4; Game.ups = {"salt": true, "blade1": true, "timmy_0": true}; Game.owned.timmy = 30; Game.earn(5e7); Game.recalc(); var g := Game.prestige_gain(); var pr: float = Game.price
	ok(g > 0 and Game.prestige_next() > Game.run_earned, "earns %d Golden Spuds" % g); ok(Game.do_prestige() and Game.spud_points == g and Game.cash == 0 and Game.owned.timmy == 0 and Game.ups.is_empty(), "run is reset"); ok(Game.stats.total == 9e5 and Game.era == 4, "count and location survive"); ok(Game.price < pr, "sauces are gone")
	Game.spud_points = 500; ok(not Game.buy_perk("keep"), "locked perks need their parent"); for p in ["crew", "loyal", "keep", "fund", "starter"]: Game.buy_perk(p)
	Game.ups = {"salt": true, "timmy_0": true}; Game.earn(5e7); Game.do_prestige(); ok(Game.has("salt") and not Game.has("timmy_0"), "Institutional Memory keeps sauces only"); ok(Game.cash == 1000 and Game.owned.timmy == 10 and Game.owned.pan == 10, "starting perks apply")
	print("offline"); var o := Game.offline(3600.0); ok(o.counted == 3600.0 and o.pct == 0.5 and o.cash > 0, "an hour away pays at 50%"); ok(Game.offline(1e7).counted == 8 * 3600.0, "capped at 8 hours"); ok(Game.offline(20.0).is_empty(), "short breaks are ignored"); ok(Game.offline(-500.0).is_empty(), "clock moved backwards is safe")
	print("orders and events"); var done := [0, 0]; Game.order_done.connect(func(good, _r): done[0 if good else 1] += 1)
	for i in 40:
		Game.order = {}; Game._new_order(); Game.accept_order(); ok(Game.order.need > 0 and Game.order.reward > 0, "order") if Game.order.need <= 0 else null
		if i % 2: Game.order.have = Game.order.need
		else: Game.order.t = 0.01
		Game.tick(0.1)
	ok(done == [20, 20], "orders complete and expire %s" % [done]); for i in 60: Game.catch_golden()
	ok(is_finite(Game.cash) and Game.stats.golden == 60, "golden potatoes pay out"); for id in Data.SPUDS: Game.hand_peel(id, true)
	ok(Game.spuds.size() == 13, "all varieties count"); ok(Game.num(999) == "999" and Game.num(1000) == "1.00K" and Game.num(1234567) == "1.23M" and Game.num(999999) == "999K" and Game.commas(9999999) == "9,999,999", "number formatting (%s)" % Game.num(999999))
	print("unlimited money"); Game.reset_all(); Game.cash = 50.0; Game.settings.cheat = true
	ok(Game.buy("singularity", 10) and Game.buy_upgrade("stardust") and Game.buy("timmy", Game.max_afford("timmy")) and Game.max_afford("timmy") == 100, "everything can be bought, again and again")
	Game.earn(5.0); ok(Game.to_dict().cash == 55.0 and Game.run_earned == 5.0, "the save keeps the real money"); ok(Game.offline(3600.0).cash > 0.0, "time away still pays")
	var real := Game.real_cash; Game.settings.cheat = false; ok(Game.cash == real and not Game.buy("cannon", 100), "switched off, the real money is back")
	print("LOGIC %s (%d failed)" % ["PASSED" if fails == 0 else "FAILED", fails]); get_tree().quit(fails)
