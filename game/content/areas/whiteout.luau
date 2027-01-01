--!strict
local rules = require("../rules")

return rules.area({
	name = "Whiteout",
	text = "The snow machines were left running. That was forty winters ago.",
	biome = "snow",
	danger = 3,
	at = { x = 128, y = 72 },
	from = { "Low Tide" },
	enemies = { "Snow Golem", "Igloo", "Snow Globe", "Frost Hound", "Snow Cannon", "Snowplough", "Icicle Gun", "Leaper", "Sniper Stilt", "Jammer", "Mine Crab" },
	land = { ponds = 4, mud = 5, hills = 5, growth = 24, rivers = 2, trees = 4, scrub = 1, rocks = 1, road = 4 },
	cooling = 5,
	twist = { kind = "ice" },
	maps = { "Ski Lift", "Lost Convoy", "Black Run", "Mammoth" },
	cores = { 4, 5, 6, 8 },
})
