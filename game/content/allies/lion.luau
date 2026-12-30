--!strict
local rules = require("../rules")

return rules.ally({
	name = "Lion",
	text = "On your side, as far as anyone can tell. It goes for whoever is nearest, and it doesn't take orders.",
	armour = 45,
	drive = "legs",
	speed = 5,
	shape = "next",
	damage = 20,
})
