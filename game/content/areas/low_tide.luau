--!strict
local rules = require("../rules")

return rules.area({
	name = "Low Tide",
	text = "The harbour drained years ago. What was at the bottom of it got up and walked.",
	biome = "coast",
	danger = 2,
	at = { x = 112, y = 190 },
	from = { "Overgrown War" },
	enemies = { "Gull", "Gunboat", "Anchor Crab", "Depth Charge", "Skiff", "Harpooner", "Sentry Gun", "Magpie", "Repair Drone", "Spitter" },
	land = { ponds = 7, mud = 5, hills = 2, growth = 16, rivers = 3, trees = 2, scrub = 2, rocks = 2, road = 6 },
	maps = { "Sea Wall", "Wrecks", "Slipway", "Kraken" },
	cores = { 3, 4, 5, 7 },
})
