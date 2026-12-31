--!strict
local rules = require("../rules")

return rules.area({
	name = "Cinder Peak",
	text = "The mountain was quiet until somebody built a forge in it.",
	biome = "ash",
	danger = 4,
	at = { x = 560, y = 178 },
	from = { "Bad Water" },
	enemies = { "Ember Bat", "Slag Beetle", "Magma Mortar", "Furnace", "Flame Dog", "Lancer", "Rocket Truck", "Leaper", "Carrier", "Repair Drone", "Mine Crab" },
	land = { ponds = 5, mud = 4, hills = 7, growth = 16, rivers = 2, trees = 2, scrub = 1, rocks = 3, road = 5 },
	cooling = -6,
	maps = { "Lava Field", "Buried Ovens", "Crater Rim", "Smelter" },
	cores = { 5, 6, 7, 10 },
})
