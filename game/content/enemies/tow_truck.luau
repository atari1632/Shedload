--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Tow Truck",
	text = "Hooks you from seven tiles off and keeps you on three tiles of chain. Break the truck, or jump, to get loose.",
	class = "gun",
	armour = 60,
	plating = 2,
	resist = { ballistic = 20, energy = -30 },
	drive = "wheels",
	speed = 4,
	keeps = 4,
	scrap = 3,
	drops = { "engine", "chassis", "nose", "tread", "type" },
	shape = "line",
	damage = 25,
	reach = 7,
	pull = 4,
	tether = 3,
})
