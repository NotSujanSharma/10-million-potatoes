class_name Data
## All static game content: buildings, upgrades, varieties, perks, achievements, eras and text.

const GOAL := 10_000_000.0
const GROWTH := 1.2
const KINDS := ["peel", "fry", "sell"]
const KIND_NAMES := {"peel": "Peeling", "fry": "Frying", "sell": "Selling"}

# id: [kind, name, base cost, units/s, description, four upgrade names]
const BUILDINGS := {
	"timmy": ["peel", "Cousin Timmy", 15, 0.2, "Works for snacks. The snacks are potatoes.", "Bigger Snacks|Two-Handed Timmy|Timmy's Growth Spurt|Timmy, PhD"],
	"grandma": ["peel", "Grandma Spudsworth", 170, 0.51, "Has peeled since 1951. Has opinions about your technique.", "Sharper Tongue|Rocket Rocking Chair|Bingo Night Crew|Grandma Prime"],
	"drill": ["peel", "Drill Peeler", 3400, 1.16, "The warranty was void before you even opened the box.", "Bigger Drill|Percussive Peeling|Diamond Bits|Drill Sergeant"],
	"omatic": ["peel", "Peel-O-Matic 3000", 65000, 2.58, "As seen on TV! Batteries, fuses and lawsuits not included.", "Model 4000|Nuclear AA Batteries|Extra Lawsuits|Peel-O-Matic Infinity"],
	"line": ["peel", "Peel Line", 1.2e6, 5.7, "Forty blades. One dream. Zero eyebrows.", "Faster Belt|Hungrier Blades|Three-Shift Rota|Perpetual Conveyor"],
	"robot": ["peel", "Robo-Peeler", 1.7e7, 12, "It has begun naming the potatoes.", "Firmware 2.0|Seven-Axis Wrists|Robot Feelings|The Singulari-tater"],
	"laser": ["peel", "Laser Array", 1.7e8, 28, "Removes the skin and, briefly, the concept of skin.", "Overclocked Lens|Prism Splitters|Gamma Setting|Death Star Discount"],
	"singularity": ["peel", "Tuber Singularity", 1.7e9, 64, "All peel eventually crosses the event horizon.", "Wider Horizon|Hawking Peel-diation|Twin Singularity|The Big Peel"],
	"pan": ["fry", "Frying Pan", 22, 0.5, "Slightly dented. Has seen things.", "Non-Stick Coating|Bigger Pan|Cast-Iron Will|Pan of Destiny"],
	"deepfryer": ["fry", "Deep Fryer", 350, 1.36, "Bubbles contentedly, like a hot tub for carbs.", "Fresh Oil|Double Dip|Thermostat Removal|Abyssal Fryer"],
	"station": ["fry", "Fry Station", 8300, 3.3, "Heat lamps, two baskets, one very sweaty employee.", "Third Basket|Shake Timers|Employee of the Aeon|Station to Station"],
	"vat": ["fry", "Copper Oil Vat", 170000, 8.0, "No lifeguard on duty.", "Hire a Lifeguard|Taller Ladder|Olympic Vat|Vat-ican City"],
	"tower": ["fry", "Fry Refinery", 3.5e6, 20, "Crude potato goes in. Premium unleaded fries come out.", "Second Smokestack|Catalytic Crisper|Fry Futures|Tower of Babble-ing Oil"],
	"volcano": ["fry", "Volcano Fryer", 4.7e7, 49, "Geothermal. Artisanal. Evacuated.", "Bigger Eruption|Lava Filtering|Ring of Fryer|Supervolcano"],
	"sun": ["fry", "Pocket Sun", 5.7e8, 121, "Cooks fries to 5,500 °C. Allow to cool.", "Solar Flare Salt|Pocket Dyson|Binary Suns|Supernova Crisp"],
	"tray": ["sell", "Tray Kid", 28, 0.8, "\"FRIES! GET YER FRIES!\" All day. Every day.", "Louder Kid|Roller Skates|Second Tray|Legendary Lungs"],
	"cart": ["sell", "Fry Cart", 470, 3.0, "One wobbly wheel, for authenticity.", "Fix the Wheel|Bigger Umbrella|Prime Corner|Cart Blanche"],
	"truck": ["sell", "Food Truck", 11000, 10, "Parked illegally in eleven cities at once.", "Louder Horn|Secret Menu|Truck Convoy|Monster Food Truck"],
	"drivethru": ["sell", "Drive-Thru", 250000, 36, "\"Whkssh kkrr fries kkssh?\" \"Yes.\"", "Clearer Speaker|Second Window|Drive-Thru Drive-Thru|Infinite Lanes"],
	"franchise": ["sell", "Frites Franchise", 4.9e6, 130, "Now open across the street from the other one.", "Loyalty Cards|Across-Across the Street|Hostile Takeovers|Manifest Tastiness"],
	"drone": ["sell", "Drone Fleet", 6.8e7, 460, "Fries through your window in 30 seconds. Open or not.", "Quieter Rotors|Window Insurance|Swarm Mind|Skynet Snacks"],
	"cannon": ["sell", "Orbital Fry Cannon", 8.5e8, 1600, "Delivers to anywhere on Earth. Duck.", "Better Aim|Rail Assist|Fry Constellation|Mutually Assured Deliciousness"],
}
const TIER_REQ := [10, 25, 50, 100]
const TIER_COST := [25.0, 420.0, 4.0e4, 2.0e8]

# id, name, desc, cost, type, value, icon
const UPGRADES := [
	["salt", "Salt", "Revolutionary. Fries sell for 40% more.", 80, "price", 1.4, "salt"],
	["ketchup", "Ketchup", "It counts as a vegetable. Price +40%.", 1100, "price", 1.4, "ketchup"],
	["mayo", "Mayonnaise", "The Belgians were right. Price +40%.", 16000, "price", 1.4, "mayo"],
	["vinegar", "Malt Vinegar", "Smells like the seaside. Price +40%.", 210000, "price", 1.4, "vinegar"],
	["cajun", "Cajun Dust", "Nobody measures it. Price +40%.", 3.0e6, "price", 1.4, "cajun"],
	["cheese", "Cheese Avalanche", "Structurally unsound. Price +50%.", 4.2e7, "price", 1.5, "cheese"],
	["gravy", "Gravy & Curds", "Canada sends its regards. Price +50%.", 6.4e8, "price", 1.5, "gravy"],
	["truffle", "Truffle Shavings", "Tastes like invoices. Price +50%.", 1.0e10, "price", 1.5, "truffle"],
	["tallow", "Heirloom Tallow", "Aged longer than Timmy. Price +50%.", 1.7e11, "price", 1.5, "tallow"],
	["goldleaf", "Edible Gold Leaf", "Adds nothing. Doubles the price.", 3.0e12, "price", 2.0, "goldleaf"],
	["dragon", "Dragon Pepper", "Waiver required. Doubles the price.", 6.0e13, "price", 2.0, "dragon"],
	["stardust", "Stardust Seasoning", "Harvested responsibly. Doubles the price.", 1.1e15, "price", 2.0, "stardust"],
	["crinkle", "Crinkle Cut", "More surface, more joy. +1 portion per potato.", 2300, "yield", 1.0, "crinkle"],
	["shoestring", "Shoestring Cut", "Thinner fries, same potato. +1 portion per potato.", 270000, "yield", 1.0, "shoestring"],
	["waffle", "Waffle Cut", "The holes are free. +1 portion per potato.", 5.3e7, "yield", 1.0, "waffle"],
	["curly", "Curly Cut", "Physically longer if you believe. +2 portions per potato.", 1.6e10, "yield", 2.0, "curly"],
	["fractal", "Fractal Cut", "Infinite perimeter, finite potato. +4 portions per potato.", 9.8e12, "yield", 4.0, "fractal"],
	["blade1", "Sharpened Peeler", "Your peeler cuts a 25% wider strip.", 40, "brush", 1.25, "peeler"],
	["blade2", "Y-Peeler", "The professional's choice. 25% wider strip.", 4700, "brush", 1.25, "peeler"],
	["blade3", "Samurai Peeler", "Folded 1,000 times. 30% wider strip.", 780000, "brush", 1.3, "peeler"],
	["hand1", "Double Stack", "Hand-peeled potatoes count double.", 210, "hand", 2.0, "spud"],
	["hand2", "Quad Stack", "Hand-peeled potatoes count double again.", 8300, "hand", 2.0, "spud"],
	["hand3", "Potato Pillar", "Hand-peeled potatoes count double again.", 410000, "hand", 2.0, "spud"],
	["hand4", "Leaning Tower of Peel-za", "Hand-peeled potatoes count double again.", 3.1e7, "hand", 2.0, "spud"],
	["hand5", "Schrödinger's Sack", "Hand-peeled potatoes count double again.", 5.6e9, "hand", 2.0, "spud"],
	["lead1", "Lead by Example", "Each hand-peeled potato also adds 0.5s of crew peeling.", 31000, "lead", 0.5, "whistle"],
	["lead2", "Motivational Posters", "+0.5s of crew peeling per hand-peeled potato.", 3.2e6, "lead", 0.5, "whistle"],
	["lead3", "Potato Pep Rally", "+1s of crew peeling per hand-peeled potato.", 6.4e8, "lead", 1.0, "whistle"],
	["lead4", "Cult of Peel-sonality", "+1.5s of crew peeling per hand-peeled potato.", 2.5e11, "lead", 1.5, "whistle"],
	["ab_turbo", "Espresso Machine", "Unlocks ESPRESSO: crew peels 3x faster for 20s.", 6800, "ability", "turbo", "coffee"],
	["ab_rush", "Dinner Bell", "Unlocks RUSH HOUR: sell 3x faster at double price for 20s.", 73000, "ability", "rush", "bell"],
	["ab_batch", "Time Fryer", "Unlocks TIME FRYER: instantly gain 60s of the whole line.", 4.4e6, "ability", "batch", "clock"],
	["union1", "Spud Workers' Union", "Everything runs 25% faster. Tea breaks included.", 570000, "all", 1.25, "whistle"],
	["union2", "Vertical Integration", "You now own the word \"potato\". Everything 25% faster.", 1.1e8, "all", 1.25, "contract"],
	["union3", "Starch Lobbyists", "Fries are legally a salad. Everything 50% faster.", 5.3e10, "all", 1.5, "contract"],
	["union4", "Potato-Based Currency", "The dollar is now backed by fries. Everything 50% faster.", 1.3e13, "all", 1.5, "contract"],
]

const ABILITIES := {
	"turbo": ["Espresso", "Crew peels 3x faster for 20s", 20.0, 120.0, "coffee"],
	"rush": ["Rush Hour", "Sell 3x faster at double price for 20s", 20.0, 150.0, "bell"],
	"batch": ["Time Fryer", "Instantly gain 60s of production", 0.0, 240.0, "clock"],
}

# id: [name, era, weight, value, skin, flesh, shape, description]
const SPUDS := {
	"russet": ["Russet", 0, 100, 1.0, "9a6a3a", "f4dd93", "a", "The people's potato."],
	"yukon": ["Yukon Gold", 0, 40, 1.5, "d9ab55", "ffe07a", "b", "Thinks it's better than you."],
	"red": ["Red Bliss", 0, 40, 1.5, "b23a3f", "fbf0cf", "b", "Blushes when peeled."],
	"fingerling": ["Fingerling", 0, 25, 2.0, "c99a5b", "f7e3a0", "c", "Please stop calling it that."],
	"purple": ["Purple Majesty", 1, 18, 3.0, "4b2a63", "a067d1", "a", "Insists on being addressed as Your Majesty."],
	"sweet": ["Sweet Potato", 1, 18, 3.0, "a5502e", "f58b3c", "c", "Not technically a potato. Don't tell it."],
	"hot": ["Hot Potato", 2, 10, 6.0, "8c2a12", "ffb03a", "b", "Peel it within 6 seconds or it goes off!"],
	"couch": ["Couch Potato", 2, 10, 4.0, "6b7a4f", "efe0b0", "b", "Refuses to turn over by itself."],
	"blue": ["Blue Moon", 3, 6, 8.0, "2d4f8f", "9cc8f5", "a", "Appears once in a… you know."],
	"disco": ["Disco Spud", 4, 4, 10.0, "c2408f", "ffe9f6", "b", "Stayin' a-chive."],
	"crystal": ["Crystal Tuber", 4, 3, 15.0, "58c4c4", "dffaff", "c", "Heals your chakras. Terrible mash."],
	"cosmic": ["Cosmic Yam", 5, 3, 25.0, "1d1440", "ff9de2", "a", "Contains at least one small universe."],
	"gold": ["Golden Spud", 0, 0.8, 50.0, "f0b429", "fff3b0", "b", "The one they sing about."],
}
const STAR_REQ := [1, 10, 50, 200]

const ERAS := [
	{"name": "Grandma's Kitchen", "at": 0.0, "bonus": 1.00, "model": "env_kitchen", "music": "kitchen",
		"letter": "Dear loser,\n\nYou bet me that you could peel TEN MILLION potatoes. I have it in writing, on a napkin, in gravy.\n\nUntil the last one is peeled, your family's fry recipe belongs to me.\n\nBegin whenever you like. Bring a peeler.\n\n— Baron von Frittenberg"},
	{"name": "Roadside Stand", "at": 250.0, "bonus": 1.25, "model": "env_stand", "music": "kitchen",
		"letter": "Dear peasant,\n\nTwo hundred and fifty. I'm told you have moved out of the kitchen and are now selling fries to passing tractors.\n\nAdorable. Only 9,999,750 to go.\n\n— Baron von Frittenberg"},
	{"name": "Fry Diner", "at": 5000.0, "bonus": 1.50, "model": "env_diner", "music": "kitchen",
		"letter": "Dear competitor,\n\nA diner. With NEON. I ate there in disguise and the fries were, regrettably, excellent.\n\nThis changes nothing. I have doubled the size of my moustache.\n\n— Baron von Frittenberg"},
	{"name": "Fry Factory", "at": 75000.0, "bonus": 2.00, "model": "env_factory", "music": "factory",
		"letter": "Dear industrialist,\n\nMy accountants say it is impossible to peel ten million potatoes. My accountants have stopped returning my calls. I believe they work for you now.\n\nStop this.\n\n— Baron von Frittenberg"},
	{"name": "Spudopolis", "at": 750000.0, "bonus": 2.50, "model": "env_city", "music": "factory",
		"letter": "Dear Mayor,\n\nYou built a CITY. There is a forty-metre potato outside my window and it ROTATES.\n\nI have not slept. Name your price.\n\n— B. v. Frittenberg"},
	{"name": "Mare Frittatis, the Moon", "at": 4000000.0, "bonus": 3.00, "model": "env_space", "music": "space",
		"letter": "to whom it may concern\n\nEarth has run out of potatoes. Naturally you went to the moon. Naturally the moon had potatoes.\n\nI can see your lights from my balcony. They're quite pretty, actually.\n\n— Fritz"},
	{"name": "The Golden Dimension", "at": 10000000.0, "bonus": 5.00, "model": "env_golden", "music": "space",
		"letter": "Dear friend,\n\nTen million. You actually did it.\n\nEnclosed is your family's recipe. I read it, I confess. It just says: \"potatoes, salt, patience.\"\n\nI'd like to apply for a job. I'm told Timmy needs an assistant.\n\n— Fritz"},
]

# id: [name, desc, costs per level, x, y, requires]
const PERKS := {
	"fund": ["Trust Fund Tuber", "Start each franchise with more cash: $1K / $50K / $2M", [1, 4, 15], 0, 0, ""],
	"genes": ["Peeler's Genes", "Hand peeling counts x3 per level", [1, 5, 20], 1, 0, ""],
	"crew": ["Seasoned Crew", "Everything runs 30% faster per level", [2, 5, 12, 30, 75], 2, 0, ""],
	"starter": ["Head-Start Crew", "Start with 10 of the first 1 / 2 / 3 machines in every line", [3, 9, 25], 0, 1, "fund"],
	"muscle": ["Muscle Memory", "The potato in front of you slowly peels itself, faster each level", [3, 10, 30], 1, 1, "genes"],
	"loyal": ["Loyal Customers", "Fries sell for 50% more per level", [3, 8, 20, 50, 120], 2, 1, "crew"],
	"night": ["Night Shift", "Offline earnings 50% → 75% → 100%, limit 8h → 16h → 24h", [2, 8], 3, 1, "crew"],
	"bulk": ["Bulk Discount", "Machines cost 10% less per level", [5, 15, 40], 0, 2, "starter"],
	"nose": ["Golden Nose", "Flying golden potatoes appear 40% more often per level", [4, 12], 1, 2, "muscle"],
	"keep": ["Institutional Memory", "Keep all sauces, cuts and peelers when you franchise", [25], 2, 2, "loyal"],
	"flat": ["Time Is a Flat Fry", "Abilities recharge 25% faster per level", [6, 18], 3, 2, "night"],
	"manager": ["Middle Management", "Unlocks auto-buy, which purchases machines for you", [10], 0, 3, "bulk"],
	"fever": ["Frenzied", "Peel Frenzy lasts 50% longer per level", [5, 15, 40], 1, 3, "nose"],
	"starch": ["Compound Starch", "Each Golden Spud earned gives +5% instead of +3%", [60], 2, 3, "keep"],
}

# stat, threshold, name, description
const ACHIEVEMENTS := [
	["total", 1, "One Down", "Peel your first potato. 9,999,999 to go."],
	["total", 100, "Warmed Up", "Peel 100 potatoes."],
	["total", 1000, "Kilo-tater", "Peel 1,000 potatoes."],
	["total", 1e4, "Carpal Tunnel", "Peel 10,000 potatoes."],
	["total", 1e5, "Skin in the Game", "Peel 100,000 potatoes."],
	["total", 1e6, "Mega-tater", "Peel 1,000,000 potatoes."],
	["total", 5e6, "Halfway There", "Peel 5,000,000 potatoes. Livin' on a pear."],
	["total", 1e7, "A Man, A Plan, A Potato", "Peel all 10,000,000 potatoes."],
	["total", 1e8, "Couldn't Stop", "Peel 100,000,000 potatoes. Why?"],
	["hand", 10, "Hands-On", "Peel 10 potatoes by hand."],
	["hand", 100, "Callused", "Peel 100 potatoes by hand."],
	["hand", 400, "Artisan", "Peel 400 potatoes by hand."],
	["hand", 1500, "You Know There Are Robots, Right?", "Peel 1,500 potatoes by hand."],
	["speedy", 1, "Quick Wrist", "Finish a Speedy Peel."],
	["speedy", 50, "Speed Peeler", "Finish 50 Speedy Peels."],
	["speedy", 300, "The Flash-Fried", "Finish 300 Speedy Peels."],
	["frenzies", 1, "Frenzied", "Trigger a Peel Frenzy."],
	["frenzies", 30, "Professionally Frenzied", "Trigger 30 Peel Frenzies."],
	["earned", 1e3, "Small Fry", "Earn $1,000 in total."],
	["earned", 1e6, "Medium Fry", "Earn $1 million in total."],
	["earned", 1e9, "Large Fry", "Earn $1 billion in total."],
	["earned", 1e12, "Supersized", "Earn $1 trillion in total."],
	["sold", 1000, "Order Up", "Sell 1,000 portions of fries."],
	["sold", 1e6, "Heart of Oil", "Sell 1 million portions of fries."],
	["sold", 5e7, "Everyone Has Fries Now", "Sell 50 million portions of fries."],
	["machines", 10, "Hiring", "Own 10 machines and employees at once."],
	["machines", 100, "Payroll Problems", "Own 100 at once."],
	["machines", 400, "Logistics Nightmare", "Own 400 at once."],
	["machines", 800, "Fry-tening Scale", "Own 800 at once."],
	["kinds", 11, "Diversified", "Own 11 different kinds of machine at once."],
	["kinds", 22, "Full Menu", "Own every kind of machine at once."],
	["upgrades", 10, "Tinkerer", "Own 10 upgrades at once."],
	["upgrades", 50, "R&D Department", "Own 50 upgrades at once."],
	["upgrades", 100, "Nothing Left to Improve", "Own 100 upgrades at once."],
	["golden", 1, "Ooh, Shiny", "Catch a flying golden potato."],
	["golden", 20, "Gold Digger", "Catch 20 flying golden potatoes."],
	["golden", 77, "Midas Tuber", "Catch 77 flying golden potatoes."],
	["orders", 1, "Customer Service", "Complete an order."],
	["orders", 15, "The Customer Is Always Hungry", "Complete 15 orders."],
	["orders", 60, "Employee of the Epoch", "Complete 60 orders."],
	["spuds", 5, "Spud Spotter", "Discover 5 potato varieties."],
	["spuds", 10, "Tuber Scholar", "Discover 10 potato varieties."],
	["spuds", 13, "Gotta Peel 'Em All", "Discover all 13 varieties."],
	["stars", 26, "Master Peeler", "Earn 26 mastery stars in the Spud-dex."],
	["prestiges", 1, "Franchisee", "Open your first new franchise."],
	["prestiges", 3, "Serial Franchiser", "Open 3 new franchises."],
	["prestiges", 8, "It's Franchises All the Way Down", "Open 8 new franchises."],
	["hot_fail", 1, "Ow.", "Let a Hot Potato explode."],
	["played", 7200, "Dinner's Cold", "Play for 2 hours."],
]

const ORDER_WHO := ["The Mayor", "A Bus Full of Tourists", "Little League Team", "Hungry Hiker", "The Baron (in disguise)", "Wedding Party", "Night Shift Nurses", "A Very Large Dog", "Food Critic", "Marching Band", "Astronaut on Leave", "Three Raccoons in a Coat", "Grandma's Bingo Club", "Film Crew", "Lost Vikings", "Someone's Entire Family"]

const NEWS := [
	["Local kitchen smells faintly of ambition.", "Area potato unaware of what's coming.", "Napkin contract ruled legally binding.", "Timmy asks if he can go home. Timmy lives here.", "Neighbour reports \"peeling noises\"."],
	["Tractor traffic up 400% near roadside fry stand.", "Scarecrow resigns, cites \"potato pressure\".", "Weather: sunny, with a chance of salt.", "Farmer sells ten thousand potatoes to \"some guy with a peeler\".", "Seagulls seen forming a queue."],
	["Diner wins award for Best Use of Neon on a Potato.", "Critics: \"I have eaten the menu. Send more menu.\"", "Salad removed from menu after zero orders in nine years.", "Baron's moustache now requires its own chair.", "Doctor recommends fries. Doctor owns fry shares."],
	["Potato futures close higher on news of more potatoes.", "Factory whistle now plays in the key of fry.", "Peel mountain visible from neighbouring counties.", "Robot files for vacation. Request marked \"adorable\".", "Accountants flee Baron, seek refuge in break room."],
	["Spudopolis elects tuber to city council; turnout was mashive.", "Giant rotating potato delays third flight this week.", "All roads now smell like fries. Tourism triples.", "Economists: \"The economy is potatoes.\"", "River reclassified as gravy."],
	["Moon officially 3% potato by mass.", "Astronomers detect faint sizzling from lunar surface.", "Houston, we have a side dish.", "Tides slightly greasier than usual.", "Aliens make contact, ask for extra salt."],
	["Universe hums gently in the key of fry.", "Baron Fritz named Assistant to the Assistant Timmy.", "Scientists peel atom; find smaller potato.", "Time itself now golden and crispy.", "Nobody remembers what the bet was about. Everyone has fries."],
]
const TIPS := ["Tip: fries from potatoes you peeled wait on the counter for you. Hand them over yourself and people pay double.", "Tip: the slowest stage of Peel → Fry → Sell limits your income. Watch the red tag.", "Tip: finish a potato before the ring runs out for a Speedy Peel, worth double.", "Tip: fill the Frenzy meter by hand-peeling quickly.", "Tip: 10, 25, 50 and 100 of a machine each unlock a doubling upgrade.", "Tip: your count toward 10,000,000 is never lost when you franchise.", "Tip: right-drag spins the potato."]

static var _upgrades: Dictionary = {}
## id -> {name, desc, cost, type, value, icon, need: [building, count] or []}
static func upgrades() -> Dictionary:
	if _upgrades.is_empty():
		for u in UPGRADES:
			_upgrades[u[0]] = {"name": u[1], "desc": u[2], "cost": float(u[3]), "type": u[4], "value": u[5], "icon": u[6], "need": []}
		for id in BUILDINGS:
			var b: Array = BUILDINGS[id]
			var names: PackedStringArray = b[5].split("|")
			for t in 4:
				_upgrades["%s_%d" % [id, t]] = {"name": names[t], "desc": "%s works twice as fast." % b[1], "cost": b[2] * TIER_COST[t],
					"type": "building", "value": id, "icon": id, "need": [id, TIER_REQ[t]]}
	return _upgrades
