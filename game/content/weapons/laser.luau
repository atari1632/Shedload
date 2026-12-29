--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Laser",
	text = "Burns through everything in a line. Very hot.",
	shape = "beam",
	damage = 3,
	reach = 7,
	reload = 0,
	heat = 5,
	weight = 2,
	armour = 4,
})
