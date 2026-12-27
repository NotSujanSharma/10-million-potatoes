extends Node
## Autoload "Game": the whole economy, progression, save data. No rendering here, so tests can drive it headless.

signal cash_popup(amount: float)
signal hand_peeled(info: Dictionary)
signal bought(kind: String, id: String)
signal era_changed(era: int)      # a milestone, and only sometimes a move: Data.moves()
signal achievement(idx: int)
signal golden_spawn
signal buff_started(id: String)
signal frenzy_started
signal order_changed
signal order_done(success: bool, reward: float)
signal discovered(id: String)
signal final_ready
signal finished_game
signal prestiged(gain: int)
signal reset_done
signal toast(text: String, icon: String)
signal basket_in(i: int, potatoes: float, id: String, by_hand: bool)   # potatoes drop into basket i of the counter fryer
signal basket_out(i: int, portions: float)                             # and come up golden
signal served(portions: float, paid: float, tip: bool)                 # you sold fries over the counter
signal cleared(cartons: int, paid: float)                              # the crew took what you left standing there

const SLOTS := 3
const SETTINGS := "user://settings.json"   # belongs to the player, not to a save
const OLD_NAME := "Ten Million Potatoes"   # what the game was called, and so the folder its one save is in
const PRESTIGE_BASE := 2.5e5
const FRY_SECS := 3.6     # one basket in the counter fryer, from the board to golden
const BASKET := 4.0       # potatoes it holds when they come from the crew's pile
const BY_HAND := 2.0      # fresh off the counter, served by the boss: people pay double
const WORTH := 1.0        # and never less than what the crew earns in this many seconds, or it would stop mattering
const PATIENCE := 5.0     # seconds a carton waits for you before the crew may take it
const SHELF := 17         # cartons on the counter
const UNLIMITED := 1e300  # the purse while settings.cheat is on: purchases cost nothing and real_cash is left alone
var headless_sim := false
var slot := -1            # the save this game belongs to, 0 to 2; -1 before the first one
var playing := false      # false while the main menu is up: time stands still and nothing is written

# --- run state (cleared by franchising)
var real_cash := 0.0
var cash: float:          # what you can spend; add and subtract on real_cash
	get: return UNLIMITED if settings.cheat else real_cash
	set(v): real_cash = v
var backlog := 0.0        # peeled potatoes waiting for the fryers
var fries := 0.0          # portions waiting to be sold
var rack := []            # with a crew that sells: the cartons on the counter, yours for now, as [portions, seconds they have stood there]
var raw := 0.0            # potatoes you peeled while both baskets were nearly done
var run_earned := 0.0
var owned := {}           # building id -> count
var ups := {}             # upgrade id -> true
# --- permanent state
var stats := {}
var spuds := {}           # variety -> hand peeled count
var ach := {}
var spud_points := 0      # unspent Golden Spuds
var spud_total := 0       # every Golden Spud ever earned
var perks := {}
var era := 0
var finished := false
var final_seen := false
var autobuy := false
var settings := {"sfx": 0.8, "music": 0.55, "quality": 1, "auto_quality": true, "fullscreen": false, "hover": false, "shake": true, "sci": false, "cheat": false, "hung": false}
var tutorial := 0

# --- live state
var buffs := {}           # id -> seconds left
var cooldowns := {}
var combo := 0.0
var frenzy := 0.0
var order := {}
var _order_t := 70.0
var _golden_t := 90.0
var _save_t := 0.0
var _ach_t := 0.0
var _auto_t := 0.0
var offline_report := {}
var baskets := [[0.0, 0.0], [0.0, 0.0]]   # the counter fryer: [potatoes, seconds left]
var want := 1.0           # portions the customer at the counter is waiting for
var income_avg := 0.0

# --- derived (see recalc)
var rate := {"peel": 0.0, "fry": 0.0, "sell": 0.0}
var hands := {"peel": true, "fry": true, "sell": true}   # stages nobody is hired for yet: you do those yourself
var b_mult := {}
var price := 1.0
var portions := 1.0
var hand_amount := 1.0
var brush := 1.0
var lead_secs := 0.0
var cost_mult := 1.0

func _ready() -> void:
	reset_all()
	if DisplayServer.get_name() == "headless" or OS.get_cmdline_user_args().has("--nosave"):
		headless_sim = true
	else:
		_adopt(); _load_settings()
		if latest() >= 0: load_slot(latest())      # so that the menu has the right place behind it

func reset_all() -> void:
	stats = {"total": 0.0, "hand": 0.0, "speedy": 0.0, "frenzies": 0.0, "earned": 0.0, "sold": 0.0, "golden": 0.0, "orders": 0.0, "prestiges": 0.0, "hot_fail": 0.0, "played": 0.0, "finish_time": 0.0}
	spuds = {}; ach = {}; perks = {}; spud_points = 0; spud_total = 0; era = 0; finished = false; final_seen = false; autobuy = false; tutorial = 0
	buffs = {}; cooldowns = {}; combo = 0.0; frenzy = 0.0; order = {}; _order_t = 70.0; _golden_t = 90.0
	_reset_run()

func _reset_run() -> void:
	income_avg = 0.0; cash = 0.0; backlog = 0.0; fries = 0.0; run_earned = 0.0; owned = {}; baskets = [[0.0, 0.0], [0.0, 0.0]]; want = 1.0; rack = []; raw = 0.0
	var kept := {}
	if perk("keep"):
		for id in ups:
			if Data.upgrades()[id].type in ["price", "yield", "brush", "hand"]: kept[id] = true
	ups = kept
	for id in Data.BUILDINGS: owned[id] = 0
	if perk("fund"): cash = [1e3, 5e4, 2e6][perk("fund") - 1]
	for kind in Data.KINDS:
		var l := of_kind(kind)
		for i in perk("starter"): owned[l[i]] = 10
	recalc()

# ------------------------------------------------------------------ queries
func perk(id: String) -> int: return perks.get(id, 0)
func has(up: String) -> bool: return ups.has(up)
func total() -> float: return stats.total
func place() -> int: return Data.ERAS[era].place
func of_kind(kind: String) -> Array: return Data.BUILDINGS.keys().filter(func(k): return Data.BUILDINGS[k][0] == kind)
func at_cap() -> bool: return not finished and stats.total >= Data.GOAL - 1.0
func spud_bonus() -> float: return 1.0 + spud_total * (0.05 if perk("starch") else 0.03)
func stars(id: String) -> int:
	var n: float = spuds.get(id, 0); var s := 0
	for r in Data.STAR_REQ: if n >= r: s += 1
	return s
func star_count() -> int: return Data.SPUDS.keys().reduce(func(a, k): return a + stars(k), 0)
func stat(id: String) -> float:
	match id:
		"machines": return owned.values().reduce(func(a, b): return a + b, 0)
		"kinds": return owned.values().filter(func(n): return n > 0).size()
		"upgrades": return ups.size()
		"spuds": return spuds.size()
		"stars": return star_count()
	return stats.get(id, 0.0)

func cost(id: String, n := 1) -> float:
	var c: float = Data.BUILDINGS[id][2] * cost_mult * pow(Data.GROWTH, owned[id])
	return ceil(c * (pow(Data.GROWTH, n) - 1.0) / (Data.GROWTH - 1.0))
func max_afford(id: String) -> int:
	if settings.cheat: return 100
	var c: float = Data.BUILDINGS[id][2] * cost_mult * pow(Data.GROWTH, owned[id])
	return maxi(0, int(floor(log(cash * (Data.GROWTH - 1.0) / c + 1.0) / log(Data.GROWTH) + 1e-9)))
func unit_rate(id: String) -> float: return Data.BUILDINGS[id][3] * b_mult.get(id, 1.0)
func b_visible(id: String) -> bool:
	if owned[id] > 0: return true
	var l := of_kind(Data.BUILDINGS[id][0]); var i := l.find(id)
	return i == 0 or owned[l[i - 1]] > 0 or run_earned >= Data.BUILDINGS[id][2] * 0.5
func up_available(id: String) -> bool:
	var u: Dictionary = Data.upgrades()[id]
	if ups.has(id): return false
	if u.need.size(): return owned[u.need[0]] >= u.need[1]
	return run_earned >= u.cost * 0.25 or cash >= u.cost * 0.5

func buff(id: String) -> bool: return buffs.get(id, 0.0) > 0.0
func eff(kind: String) -> float:
	var r: float = rate[kind]
	match kind:
		"peel":
			if buff("turbo"): r *= 3.0
			if buff("peelstorm"): r *= 5.0
		"fry":
			if buff("turbo"): r *= 1.5
			if buff("rush"): r *= 3.0
			if buff("feast"): r *= 5.0
		"sell":
			if buff("rush"): r *= 3.0
			if buff("feast"): r *= 5.0
	return r
func eff_price() -> float: return price * (2.0 if buff("rush") else 1.0)
## Sustainable income per second for the line as it stands.
func income() -> float: return minf(minf(eff("peel"), eff("fry")) * portions, eff("sell")) * eff_price()
func bottleneck() -> String:
	var p := eff("peel") * portions; var f := eff("fry") * portions; var s := eff("sell")
	if s <= p and s <= f: return "sell"
	return "fry" if f <= p else "peel"

## The stage to point at in red; none while you still work one of them yourself.
func neck() -> String: return "" if at_cap() or hands.peel or hands.fry or hands.sell else bottleneck()

func recalc() -> void:
	b_mult = {}; price = 1.0; portions = 1.0; hand_amount = 1.0; brush = 1.0; lead_secs = 0.0
	var all := 1.0
	for id in ups:
		var u: Dictionary = Data.upgrades()[id]
		match u.type:
			"building": b_mult[u.value] = b_mult.get(u.value, 1.0) * 2.0
			"price": price *= u.value
			"yield": portions += u.value
			"brush": brush *= u.value
			"hand": hand_amount *= u.value
			"lead": lead_secs += u.value
			"all": all *= u.value
	all *= spud_bonus() * (1.0 + 0.3 * perk("crew"))
	price *= Data.ERAS[era].bonus * (1.0 + 0.5 * perk("loyal")) * (1.0 + 0.02 * star_count()) * (1.0 + 0.01 * ach.size())
	hand_amount *= pow(3.0, perk("genes")) * spud_bonus()
	cost_mult = pow(0.9, perk("bulk"))
	for k in Data.KINDS: rate[k] = 0.0
	for id in owned:
		b_mult[id] = b_mult.get(id, 1.0) * all
		rate[Data.BUILDINGS[id][0]] += owned[id] * Data.BUILDINGS[id][3] * b_mult[id]
	var alone: bool = hands.sell
	for k in Data.KINDS: hands[k] = rate[k] <= 0.0
	if alone and not hands.sell and fries >= 1.0: _put_out(fries); fries = 0.0      # somebody is hired: what stands on the counter stays yours
	elif not alone and hands.sell: fries += on_counter(); rack = []
	rate.fry += 1.0; rate.sell += 1.5   # what the counter fryer and you add to the line

# ------------------------------------------------------------------ simulation
func _process(dt: float) -> void:
	if headless_sim and DisplayServer.get_name() == "headless": return
	if not playing and not headless_sim: return
	tick(minf(dt, 1.0))
	_save_t += dt
	if _save_t > 15.0: _save_t = 0.0; save_game()

func tick(dt: float) -> void:
	stats.played += dt
	for b in buffs.keys():
		buffs[b] -= dt
		if buffs[b] <= 0.0: buffs.erase(b)
	for c in cooldowns.keys(): cooldowns[c] = maxf(0.0, cooldowns[c] - dt)
	if frenzy > 0.0: frenzy = maxf(0.0, frenzy - dt)
	else: combo = maxf(0.0, combo - dt * 0.022)
	var before: float = stats.earned
	_fryer(dt)
	for r in rack: r[1] += dt
	if not rack.is_empty() and rack[0][1] > PATIENCE * 4.0: clear_counter()      # nobody came for them in all that time
	produce(dt, true)
	income_avg = lerpf(income_avg, (stats.earned - before) / maxf(dt, 1e-6), 1.0 - exp(-dt * 1.5))
	_events(dt)
	_ach_t += dt
	if _ach_t > 0.5: _ach_t = 0.0; check_achievements()
	if autobuy and perk("manager"):
		_auto_t += dt
		if _auto_t > 0.4: _auto_t = 0.0; auto_buy()

## The line for dt seconds. Live, a stage without a machine or helper waits for you: the counter fryer below and serve().
func produce(dt: float, live := false) -> float:
	add_peeled(eff("peel") * dt)
	var f := 0.0 if live and hands.fry else minf(backlog, eff("fry") * dt)
	backlog -= f; fries += f * portions
	var s := 0.0 if live and hands.sell else minf(fries, eff("sell") * dt)
	fries -= s; stats.sold += s
	var gain := s * eff_price()
	if s > 0.0: earn(gain)
	if order.get("active", false) and order.type == "sell": order.have += s
	return gain

# ------------------------------------------------------------------ the counter
## Two baskets. They take what the crew has peeled as long as no machine does the frying.
func _fryer(dt: float) -> void:
	for i in 2:
		var b: Array = baskets[i]
		if b[1] > 0.0:
			b[1] -= dt
			if b[1] <= 0.0:
				var p: float = b[0] * portions; baskets[i] = [0.0, 0.0]
				if hands.sell: fries += p
				else: _put_out(p)
				basket_out.emit(i, p)
		elif raw > 0.0: var q := raw; raw = 0.0; baskets[i] = [q, FRY_SECS]; basket_in.emit(i, q, "", false)
		elif hands.fry and backlog >= 0.999:
			var q := minf(floorf(backlog + 0.001), BASKET * maxf(1.0, hand_amount)); backlog = maxf(0.0, backlog - q); baskets[i] = [q, FRY_SECS]; basket_in.emit(i, q, "", false)

## A potato peeled by hand always jumps into the counter fryer, whoever does the frying for the crew.
func _drop(n: float, id: String) -> void:
	var i := 0 if baskets[0][1] <= 0.0 else 1 if baskets[1][1] <= 0.0 else 0 if baskets[0][1] > baskets[1][1] else 1
	var late: bool = baskets[i][1] > 0.0 and baskets[i][1] < 2.0      # nearly done: this one waits for the next basket, so that quick hands never hold up the fries
	var q := minf(n, backlog); backlog -= q
	if late: raw += q; q = 0.0
	baskets[i] = [baskets[i][0] + q, baskets[i][1] if baskets[i][1] > 0.0 else FRY_SECS]; basket_in.emit(i, n, id, true)

## The counter once somebody sells for you: cartons you can still sell yourself, for more. Left standing, they go to the crew.
func on_counter() -> float: return rack.reduce(func(a, r): return a + r[0], 0.0)
func _put_out(p: float) -> void:
	var n := clampi(roundi(p / maxf(1.0, hand_amount * portions)), 1, 4)
	for i in n:
		if rack.size() < SHELF: rack.append([p / n, 0.0])
		else: rack[-1][0] += p / n
## The crew takes up to n cartons that have waited long enough, and sells them at the usual price. Returns how many.
func clear_counter(n := SHELF) -> int:
	var k := 0; var p := 0.0
	while k < n and not rack.is_empty() and rack[0][1] >= PATIENCE: p += rack.pop_front()[0]; k += 1
	if k > 0: _sold(p); var paid := p * eff_price(); earn(paid); cleared.emit(k, paid)
	return k
func stale() -> bool: return not rack.is_empty() and rack[0][1] >= PATIENCE
func _sold(p: float) -> void:
	stats.sold += p
	if order.get("active", false) and order.type == "sell": order.have += p

## What fries bring when you hand them over yourself.
func hand_price() -> float: return eff_price() * BY_HAND
func worth(p: float) -> float: return maxf(p * hand_price(), 0.0 if hands.sell or hands.fry else WORTH * income())
func can_serve() -> bool: return fries >= want - 0.001 if hands.sell else not rack.is_empty()
## Hand the customer at the counter their fries. One in five leaves a tip.
func serve() -> float:
	if not can_serve(): return 0.0
	var w: float = want if hands.sell else rack[0][0]; var tip := randf() < 0.2; var paid := worth(w) * (1.5 if tip else 1.0)
	if hands.sell: fries = maxf(0.0, fries - w)
	else: rack.pop_front()
	_sold(w); earn(paid); _next_want(); served.emit(w, paid, tip); return paid
func _next_want() -> void:   # about what one potato makes; more when fries pile up, so a full shelf never means endless clicking
	want = maxf(1.0, roundf(maxf(hand_amount * portions * [1, 1, 1, 2].pick_random(), fries / 8.0)))

func pay(v: float) -> void: if not settings.cheat: real_cash -= v
func earn(v: float) -> void: real_cash += v; run_earned += v; stats.earned += v

func add_peeled(n: float) -> void:
	if at_cap(): return
	if not finished and stats.total + n >= Data.GOAL - 1.0: n = Data.GOAL - 1.0 - stats.total
	stats.total += n; backlog += n
	if order.get("active", false) and order.type == "peel": order.have += n
	while era + 1 < Data.ERAS.size() - 1 and stats.total >= Data.ERAS[era + 1].at:
		era += 1; recalc(); era_changed.emit(era)
	if at_cap() and not final_seen: final_seen = true; final_ready.emit()

func pick_spud() -> String:
	if at_cap(): return "last"
	if stats.hand < 1: return "russet"
	var pool := {}; var sum := 0.0
	for id in Data.SPUDS:
		var s: Array = Data.SPUDS[id]
		if s[1] <= era: pool[id] = s[2]; sum += s[2]
	var r := randf() * sum
	for id in pool:
		r -= pool[id]
		if r <= 0.0: return id
	return "russet"

## Called when the player finishes the potato in front of them.
func hand_peel(id: String, speedy: bool, failed := false, auto := false) -> float:
	if id == "last":
		if finished: return 0.0
		stats.total = Data.GOAL; stats.hand += 1; stats.finish_time = stats.played; finished = true; backlog += 1
		era = Data.ERAS.size() - 1; recalc(); check_achievements(); finished_game.emit(); save_game()
		return 1.0
	var v: float = 1.0 if failed else Data.SPUDS[id][3]
	if speedy: v *= 2.0; stats.speedy += 1
	if frenzy > 0.0: v *= 3.0
	if buff("goldhands"): v *= 10.0
	var n := v * hand_amount + lead_secs * eff("peel") * (0.5 + 0.5 * minf(v, 6.0))
	add_peeled(n); stats.hand += 1
	if failed: stats.hot_fail += 1
	var old := stars(id); spuds[id] = spuds.get(id, 0) + 1
	if stars(id) != old:
		recalc()
		if old == 0: discovered.emit(id)
		else: toast.emit("%s mastery: %s" % [Data.SPUDS[id][0], "★".repeat(stars(id))], "spud")
	if frenzy <= 0.0 and not auto:
		combo += 0.11 + (0.07 if speedy else 0.0)
		if combo >= 1.0: start_frenzy()
	if order.get("active", false):
		if order.type == "hand": order.have += 1
		if order.type == "speedy" and speedy: order.have += 1
	_drop(n, id)
	hand_peeled.emit({"id": id, "n": n, "speedy": speedy, "failed": failed, "auto": auto})
	return n

func start_frenzy() -> void:
	combo = 0.0; frenzy = 12.0 * (1.0 + 0.5 * perk("fever")); stats.frenzies += 1; frenzy_started.emit()

# ------------------------------------------------------------------ purchases
func buy(id: String, n := 1) -> bool:
	if n <= 0: return false
	var c := cost(id, n)
	if cash < c: return false
	pay(c); owned[id] += n; recalc(); bought.emit("building", id); return true

func buy_upgrade(id: String) -> bool:
	var u: Dictionary = Data.upgrades()[id]
	if ups.has(id) or cash < u.cost: return false
	pay(u.cost); ups[id] = true; recalc(); bought.emit("upgrade", id); return true

func buy_perk(id: String) -> bool:
	if not perk_open(id): return false
	var c := perk_cost(id)
	if c < 0 or spud_points < c: return false
	spud_points -= c; perks[id] = perk(id) + 1; recalc(); bought.emit("perk", id); save_game(); return true
func perk_cost(id: String) -> int:
	var l: Array = Data.PERKS[id][2]
	return l[perk(id)] if perk(id) < l.size() else -1
func perk_open(id: String) -> bool: return Data.PERKS[id][5] == "" or perk(Data.PERKS[id][5]) > 0

## Spend on whatever widens the current bottleneck most cheaply.
func auto_buy() -> void:
	var k := bottleneck(); var best := ""; var bv := INF
	for id in of_kind(k):
		if not b_visible(id): continue
		var v := cost(id) / unit_rate(id)
		if v < bv: bv = v; best = id
	if best != "" and cash >= cost(best) * 1.5: buy(best)

func use_ability(id: String) -> bool:
	if not has("ab_" + id) or cooldowns.get(id, 0.0) > 0.0: return false
	var a: Array = Data.ABILITIES[id]
	cooldowns[id] = a[3] * (1.0 - 0.25 * perk("flat"))
	if id == "batch":
		var g := 0.0
		for i in 12: g += produce(5.0)
		cash_popup.emit(g)
	else: buffs[id] = a[2]
	buff_started.emit(id)
	return true

# ------------------------------------------------------------------ events
func _events(dt: float) -> void:
	if stats.total >= 60 and not at_cap():
		_golden_t -= dt
		if _golden_t <= 0.0: _golden_t = randf_range(80, 150) / (1.0 + 0.4 * perk("nose")); golden_spawn.emit()
	if order.is_empty():
		if stats.total >= 40 and not at_cap():
			_order_t -= dt
			if _order_t <= 0.0: _new_order()
		return
	order.t -= dt
	if order.active and order.have >= order.need:
		var r: float = order.reward
		stats.orders += 1; earn(r); order = {}; _order_t = randf_range(50, 95); order_done.emit(true, r); order_changed.emit()
	elif order.t <= 0.0:
		var was: bool = order.active
		order = {}; _order_t = randf_range(45, 80)
		if was: order_done.emit(false, 0.0)
		order_changed.emit()

func _new_order() -> void:
	var type: String = ["sell", "hand", "speedy", "peel"].pick_random()
	if rate.sell < 4.0 or rate.peel < 2.0: type = ["hand", "speedy"].pick_random()
	var need := 0.0; var secs := 45.0; var text := ""; var k := 75.0
	match type:
		"sell": need = ceil(minf(rate.sell, minf(rate.peel, rate.fry) * portions) * 40.0 * randf_range(0.95, 1.35)); text = "Sell %s portions of fries"; k = 90.0
		"peel": need = ceil(rate.peel * 40.0 * randf_range(1.0, 1.4)); text = "Peel %s potatoes any way you like"; k = 90.0
		"hand": need = randi_range(7, 12); text = "Peel %s potatoes by hand"; k = 110.0
		"speedy": need = randi_range(3, 6); text = "Finish %s Speedy Peels"; k = 120.0
	order = {"who": Data.ORDER_WHO.pick_random(), "type": type, "need": need, "have": 0.0, "t": 25.0, "secs": secs, "active": false, "text": text % num(need),
		"reward": ceil(maxf(40.0 * price, income() * k))}
	order_changed.emit()

func accept_order() -> void:
	if order.is_empty() or order.active: return
	order.active = true; order.t = order.secs; order_changed.emit()
func decline_order() -> void:
	order = {}; _order_t = randf_range(40, 70); order_changed.emit()

## Reward for catching a flying golden potato. Returns the headline text.
func catch_golden() -> String:
	stats.golden += 1
	match randi() % 4:
		0:
			var g := maxf(50.0 * price, maxf(income() * 90.0, real_cash * 0.12)); earn(g); cash_popup.emit(g); return "LUCKY SPUD!\n+$%s" % num(g)
		1: buffs["peelstorm"] = 20.0; buff_started.emit("peelstorm"); return "PEELSTORM!\nCrew peels 5x faster"
		2: buffs["feast"] = 20.0; buff_started.emit("feast"); return "FEEDING FRENZY!\nFry and sell 5x faster"
		_: buffs["goldhands"] = 15.0; buff_started.emit("goldhands"); return "GOLDEN HANDS!\nHand peeling counts 10x"

func check_achievements() -> void:
	var got := false
	for i in Data.ACHIEVEMENTS.size():
		var a: Array = Data.ACHIEVEMENTS[i]
		var key: String = "%s%d" % [a[0], int(a[1])]
		if not ach.has(key) and stat(a[0]) >= a[1]: ach[key] = true; got = true; achievement.emit(i)
	if got: recalc()
func ach_has(i: int) -> bool: return ach.has("%s%d" % [Data.ACHIEVEMENTS[i][0], int(Data.ACHIEVEMENTS[i][1])])

# ------------------------------------------------------------------ prestige
func prestige_gain() -> int: return int(floor(pow(run_earned / PRESTIGE_BASE, 0.33)))
func prestige_next() -> float: return PRESTIGE_BASE * pow(prestige_gain() + 1, 1.0 / 0.33)
func do_prestige() -> bool:
	var g := prestige_gain()
	if g < 1: return false
	spud_points += g; spud_total += g; stats.prestiges += 1
	buffs = {}; cooldowns = {}; order = {}; combo = 0.0; frenzy = 0.0
	_reset_run(); prestiged.emit(g); save_game(); return true

# ------------------------------------------------------------------ saving
func to_dict() -> Dictionary:
	return {"v": 1, "cash": real_cash, "backlog": backlog + raw + baskets[0][0] + baskets[1][0], "fries": fries + on_counter(), "run_earned": run_earned, "owned": owned, "ups": ups.keys(), "stats": stats, "spuds": spuds, "ach": ach.keys(),
		"spud_points": spud_points, "spud_total": spud_total, "perks": perks, "era": era, "finished": finished, "final_seen": final_seen, "autobuy": autobuy, "settings": settings,
		"tutorial": tutorial, "cooldowns": cooldowns, "time": Time.get_unix_time_from_system()}

func from_dict(d: Dictionary) -> bool:
	if not (d.has("v") and d.get("stats") is Dictionary and d.get("owned") is Dictionary): return false
	reset_all()
	for k in stats: stats[k] = float(d.stats.get(k, 0.0))
	for k in d.get("perks", {}): if Data.PERKS.has(k): perks[k] = int(d.perks[k])
	for k in owned: owned[k] = int(d.owned.get(k, 0))
	ups = {}
	for k in d.get("ups", []): if Data.upgrades().has(k): ups[k] = true
	for k in d.get("ach", []): ach[k] = true
	for k in d.get("spuds", {}): if Data.SPUDS.has(k): spuds[k] = int(d.spuds[k])
	for k in OF_SAVE: settings[k] = bool(d.get("settings", {}).get(k, false))
	for k in d.get("cooldowns", {}): cooldowns[k] = float(d.cooldowns[k])
	cash = float(d.get("cash", 0)); backlog = float(d.get("backlog", 0)); fries = float(d.get("fries", 0)); run_earned = float(d.get("run_earned", 0))
	spud_points = int(d.get("spud_points", 0)); spud_total = int(d.get("spud_total", 0)); era = clampi(int(d.get("era", 0)), 0, Data.ERAS.size() - 1)
	finished = d.get("finished", false); final_seen = d.get("final_seen", false); autobuy = d.get("autobuy", false); tutorial = int(d.get("tutorial", 0))
	recalc(); _next_want()
	offline_report = offline(Time.get_unix_time_from_system() - float(d.get("time", Time.get_unix_time_from_system())))
	return true

func offline(secs: float) -> Dictionary:
	if secs < 60.0 or rate.peel <= 0.0: return {}
	var lvl := perk("night"); var t := minf(secs, [8, 16, 24][lvl] * 3600.0); var k: float = [0.5, 0.75, 1.0][lvl]
	var c0 := real_cash; var p0: float = stats.total
	for i in 60: produce(t * k / 60.0)
	return {"secs": secs, "counted": t, "cash": real_cash - c0, "peeled": stats.total - p0, "pct": k}

const OF_SAVE := ["cheat", "hung"]   # the two settings that go with a save
func path(i: int) -> String: return "user://save_%d.json" % (i + 1)
func _read(p: String) -> Dictionary:
	var d = JSON.parse_string(FileAccess.get_file_as_string(p)) if FileAccess.file_exists(p) else null
	return d if d is Dictionary else {}
## Writes beside the old file first, so that a crash never leaves half a save.
func _write(p: String, d: Dictionary, backup: bool) -> void:
	var f := FileAccess.open(p + ".tmp", FileAccess.WRITE)
	if f == null: return
	f.store_string(JSON.stringify(d, "", true, true)); f.close()
	if backup and FileAccess.file_exists(p): DirAccess.copy_absolute(p, p + ".bak")
	DirAccess.rename_absolute(p + ".tmp", p)

func save_game() -> void:
	if headless_sim or not playing or slot < 0: return
	_write(path(slot), to_dict(), true); save_settings()
func save_settings() -> void:
	if headless_sim: return
	var s := settings.duplicate(); for k in OF_SAVE: s.erase(k)
	_write(SETTINGS, s, false)
func _load_settings() -> void:
	var d := _read(SETTINGS)
	for k in d: if settings.has(k): settings[k] = d[k]

func _slot_dict(i: int) -> Dictionary:
	for p in [path(i), path(i) + ".bak"]:
		var d := _read(p)
		if d.has("v") and d.get("stats") is Dictionary and d.get("owned") is Dictionary: return d
	return {}
func load_slot(i: int) -> bool: slot = i; return from_dict(_slot_dict(i))
## What the menu says about a slot; empty if nothing is in it.
func peek(i: int) -> Dictionary:
	var d := _slot_dict(i)
	if d.is_empty(): return {}
	return {"place": int(Data.ERAS[clampi(int(d.get("era", 0)), 0, Data.ERAS.size() - 1)].place), "played": float(d.stats.get("played", 0.0)), "time": float(d.get("time", 0.0))}
## The slot played last, or -1 if there is no save at all.
func latest() -> int:
	var best := -1; var at := -1.0
	for i in SLOTS:
		var p := peek(i)
		if p and p.time > at: best = i; at = p.time
	return best
func free_slot() -> int:
	for i in SLOTS: if peek(i).is_empty(): return i
	return -1
func play_slot(i: int) -> bool:
	if not load_slot(i): return false
	playing = true; reset_done.emit(); return true
func new_game(i: int) -> void:
	for k in OF_SAVE: settings[k] = false
	reset_all(); offline_report = {}; slot = i; playing = true; save_game(); reset_done.emit()
func erase_slot(i: int) -> void:
	for p in [path(i), path(i) + ".bak"]: if FileAccess.file_exists(p): DirAccess.remove_absolute(p)
	if slot == i: slot = -1
## The first start under the new name: takes over the save and the settings of the game when it had another name and only one save. The old files stay where they are.
func _adopt() -> void:
	if FileAccess.file_exists(SETTINGS): return
	for dir in ["user://", OS.get_user_data_dir().get_base_dir().path_join(OLD_NAME) + "/"]:
		var found := false
		for x in ["", ".bak"]:
			if FileAccess.file_exists(dir + "save.json" + x) and not FileAccess.file_exists(path(0) + x): DirAccess.copy_absolute(dir + "save.json" + x, path(0) + x); found = true
		if found:
			var d := _slot_dict(0).get("settings", {}) as Dictionary
			for k in d: if settings.has(k): settings[k] = d[k]
			break
	save_settings()

func export_string() -> String: return "SPUD1:" + Marshalls.utf8_to_base64(JSON.stringify(to_dict(), "", true, true))
func import_string(s: String) -> bool:
	s = s.strip_edges()
	if not s.begins_with("SPUD1:"): return false
	if s.length() % 4 != 2 or RegEx.create_from_string("^SPUD1:[A-Za-z0-9+/]+=*$").search(s) == null: return false
	var d = JSON.parse_string(Marshalls.base64_to_utf8(s.substr(6)))
	if not (d is Dictionary and from_dict(d)): return false
	save_game(); reset_done.emit(); return true
func wipe() -> void:
	reset_all(); save_game(); reset_done.emit()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST: save_game()

# ------------------------------------------------------------------ formatting
const SUFFIX := ["", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc"]
func num(v: float) -> String:
	if v < 0: return "-" + num(-v)
	if v < 10.0 and absf(v - roundf(v)) > 0.04: return "%.1f" % v
	if v < 1000.0: return str(int(v))
	if settings.sci or v >= 1e39: var e := int(floor(log(v) / log(10.0) + 1e-9)); return "%.2fe%d" % [v / pow(10, e), e]
	var i := mini(int(floor(log(v) / log(1000.0) + 1e-9)), SUFFIX.size() - 1)
	var x := v / pow(1000.0, i)
	var k := 100.0 if x < 10.0 else 10.0 if x < 100.0 else 1.0   # round down, so 999,999 never shows as 1000K
	return ("%.2f" if x < 10 else "%.1f" if x < 100 else "%.0f") % (floor(x * k + 1e-6) / k) + SUFFIX[i]
func mult(v: float) -> String: return String.num(v, 2).trim_suffix(".0") if v < 1000.0 else num(v)
func commas(v: float) -> String:
	var s := str(int(floor(v))); var out := ""
	for i in s.length():
		if i > 0 and (s.length() - i) % 3 == 0: out += ","
		out += s[i]
	return out
func clock(s: float) -> String:
	var t := int(s)
	if t >= 3600: return "%dh %02dm" % [t / 3600, (t / 60) % 60]
	return "%d:%02d" % [t / 60, t % 60]
