--!strict
local rules = require("../rules")

return rules.area({
	name = "Lights Out",
	text = "They dug until they found something. Then they stopped, all at once.",
	biome = "mine",
	danger = 4,
	at = { x = 430, y = 168 },
	from = { "Rush Hour", "Bad Water" },
	enemies = { "Geode", "Cave Moth", "Drill Mole", "Mine Cart", "Crystal Gun", "Rock Crusher", "Burrower", "Sentry Gun", "Minelayer", "Carrier", "Repair Drone", "Mine Crab" },
	land = {
		ponds = 3,
		mud = 3,
		hills = 5,
		growth = 18,
		walls = 8,
		rivers = 1,
		trees = 2,
		scrub = 1,
		rocks = 3,
		road = 6,
	},
	sight = 6,
	twist = { kind = "dark", reach = 3 },
	maps = { "Main Shaft", "Safety Lamps", "Crystal Hall", "Excavator" },
	cores = { 5, 6, 7, 10 },
})
