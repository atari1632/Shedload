--!strict
local rules = require("../rules")

return rules.area({
	name = "The Long Dry",
	text = "No rain since the war. Everything out here runs on sunlight and spite.",
	biome = "dunes",
	danger = 2,
	at = { x = 268, y = 318 },
	from = { "Overgrown War" },
	enemies = { "Tumbleweed", "Trapdoor Spider", "Dust Buggy", "Scorpion", "Sand Shark", "Sun Mirror", "Rocket Truck", "Burrower", "Magpie", "Repair Drone", "Mine Crab" },
	land = { ponds = 0, mud = 5, hills = 6, growth = 16, rivers = 0, trees = 2, scrub = 2, rocks = 2, road = 5 },
	cooling = -4,
	sight = 11,
	twist = { kind = "storm", every = 2, reach = 2, blows = 2 },
	maps = { "Salt Road", "Dry Wells", "Mirror Field", "Landship" },
	cores = { 3, 4, 5, 7 },
})
