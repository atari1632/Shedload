--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Leech",
	text = "Once it has hold of you, you can't get further than two tiles away until it's dead.",
	class = "light",
	armour = 40,
	resist = { ballistic = 30, energy = -40 },
	drive = "hover",
	speed = 4,
	keeps = 1,
	scrap = 2,
	drops = { "nozzle", "nose", "belly", "load" },
	shape = "next",
	damage = 15,
	tether = 2,
})
