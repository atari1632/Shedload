--!strict
local rules = require("../rules")

return rules.area({
	name = "Bad Water",
	text = "It was a nature reserve. Nature has had some help since then.",
	biome = "bog",
	danger = 3,
	at = { x = 440, y = 316 },
	from = { "The Long Dry" },
	enemies = { "Bog Toad", "Gasbag", "Sludge Tanker", "Stinger", "Spitter", "Arc Pylon", "Sentry Gun", "Repair Drone", "Magpie", "Minelayer", "Skiff" },
	land = { ponds = 7, mud = 10, hills = 1, growth = 24, rivers = 2, trees = 3, scrub = 2, rocks = 1, road = 4 },
	maps = { "Causeway", "Sunken Barrels", "Pump House", "Toad Queen" },
	cores = { 4, 5, 6, 8 },
})
