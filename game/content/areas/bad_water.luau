--!strict
local rules = require("../rules")

return rules.area({
	name = "Bad Water",
	text = "It was a nature reserve. Nature has had some help since then.",
	biome = "bog",
	danger = 3,
	at = { x = 440, y = 316 },
	from = { "The Long Dry" },
	enemies = { "Frogspawn", "Slime", "Leech", "Bog Toad", "Gasbag", "Sludge Tanker", "Stinger", "Spitter", "Arc Pylon", "Repair Drone", "Minelayer" },
	land = { ponds = 7, mud = 10, hills = 1, growth = 24, rivers = 2, trees = 3, scrub = 2, rocks = 1, road = 4 },
	twist = { kind = "rain", every = 3, acid = 2 },
	maps = { "Causeway", "Sunken Barrels", "Pump House", "Toad Queen" },
	cores = { 4, 5, 6, 8 },
})
