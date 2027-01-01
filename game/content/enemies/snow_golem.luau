--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Snow Golem",
	text = "Packed snow. No one round takes off more than 10, however big it is, so bring a lot of small ones. Or a flame.",
	class = "heavy",
	armour = 60,
	resist = { ballistic = 30, chemical = -50 },
	drive = "legs",
	speed = 2,
	keeps = 1,
	padded = 10,
	scrap = 4,
	drops = { "layer", "plating", "cooling", "head" },
	shape = "sweep",
	damage = 35,
	push = 1,
})
