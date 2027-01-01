--!strict
local rules = require("../rules")

return rules.area({
	name = "Rush Hour",
	text = "Nobody has lived here for years. The traffic is still terrible.",
	biome = "city",
	danger = 3,
	at = { x = 296, y = 182 },
	from = { "The Long Dry", "Low Tide" },
	enemies = { "Tow Truck", "Minibus", "Courier", "Parking Warden", "Riot Van", "Street Sweeper", "Traffic Light", "Rocket Truck", "Jammer", "Carrier", "Mine Crab" },
	land = {
		ponds = 1,
		mud = 3,
		hills = 2,
		growth = 14,
		walls = 9,
		rivers = 1,
		trees = 2,
		scrub = 2,
		rocks = 2,
		road = 10,
	},
	sight = 13,
	twist = { kind = "gap", run = 5 },
	maps = { "Ring Road", "Lost Property", "Market Square", "Number Nine" },
	cores = { 4, 5, 6, 8 },
})
