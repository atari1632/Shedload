--!strict
local rules = require("../rules")

return rules.area({
	name = "High Wires",
	text = "The power has been on the whole time. There was just nobody to send the bill to.",
	biome = "moor",
	danger = 4,
	at = { x = 312, y = 72 },
	from = { "Whiteout", "Rush Hour" },
	enemies = { "Cable Spider", "Insulator", "Storm Kite", "Wire Walker", "Substation", "Thunder Ram", "Lancer", "Sniper Stilt", "Leaper", "Jammer", "Repair Drone", "Mine Crab" },
	land = { ponds = 3, mud = 5, hills = 9, growth = 18, rivers = 1, trees = 1, scrub = 3, rocks = 2, road = 5 },
	sight = 7,
	twist = { kind = "wires", every = 4, lines = 3, damage = 10 },
	maps = { "Pylon Line", "Black Boxes", "Standing Stones", "Conductor" },
	cores = { 5, 6, 7, 10 },
})
