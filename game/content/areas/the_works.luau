--!strict
local rules = require("../rules")

return rules.area({
	name = "The Works",
	text = "This is where they come from. The line has never stopped.",
	biome = "works",
	danger = 5,
	at = { x = 500, y = 62 },
	from = { "High Wires", "Lights Out", "Cinder Peak" },
	needs = 7,
	enemies = { "Flat Pack", "Safety Officer", "Prototype", "Arc Welder", "Nailer", "Stamping Press", "Inspector", "Assembler", "Shield Hauler", "Bulldozer", "Lancer", "Sniper Stilt", "Sentry Gun", "Arc Pylon", "Mine Crab" },
	land = {
		ponds = 2,
		mud = 4,
		hills = 4,
		growth = 16,
		walls = 8,
		rivers = 1,
		trees = 2,
		scrub = 1,
		rocks = 3,
		road = 9,
	},
	twist = { kind = "learns", less = 30 },
	maps = { "Loading Bay", "Spare Parts", "Assembly Line", "Foreman" },
	cores = { 6, 8, 10, 20 },
})
