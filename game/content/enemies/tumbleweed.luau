--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Tumbleweed",
	text = "Rolls out of the way of the first straight shot each turn. Use something that lands on it, or sprays, or shoot twice.",
	class = "light",
	armour = 30,
	resist = { chemical = -40 },
	drive = "air",
	speed = 5,
	keeps = 1,
	dodges = true,
	scrap = 2,
	drops = { "tread", "springs", "engine", "chassis" },
	shape = "next",
	damage = 25,
})
