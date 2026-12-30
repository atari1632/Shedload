--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Skiff",
	text = "As quick over water as it is over grass. A burst down one lane, then it's somewhere else.",
	class = "light",
	tier = 2,
	armour = 40,
	resist = { energy = -30 },
	drive = "hover",
	speed = 5,
	keeps = 3,
	scrap = 3,
	drops = { "engine", "chassis", "tread", "barrel", "type" },
	shape = "line",
	damage = 10,
	rounds = 3,
	reach = 5,
})
