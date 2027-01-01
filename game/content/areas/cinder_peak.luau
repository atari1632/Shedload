--!strict
local rules = require("../rules")

return rules.area({
	name = "Cinder Peak",
	text = "The mountain was quiet until somebody built a forge in it.",
	biome = "ash",
	danger = 4,
	at = { x = 560, y = 178 },
	from = { "Bad Water" },
	enemies = { "Phoenix", "Obsidian Guard", "Ember Bat", "Slag Beetle", "Magma Mortar", "Furnace", "Flame Dog", "Lancer", "Rocket Truck", "Carrier", "Repair Drone", "Mine Crab" },
	land = { ponds = 5, mud = 4, hills = 7, growth = 16, rivers = 2, trees = 2, scrub = 1, rocks = 3, road = 5 },
	cooling = -6,
	sight = 11,
	twist = { kind = "eruption", every = 2, rocks = 8, damage = 25, fire = 2 },
	maps = { "Lava Field", "Buried Ovens", "Crater Rim", "Smelter" },
	cores = { 5, 6, 7, 10 },
})
