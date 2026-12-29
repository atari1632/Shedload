--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Harpoon",
	text = "Hits the first thing in a line and drags it towards you.",
	shape = "line",
	damage = 2,
	reach = 5,
	pull = 3,
	reload = 0,
	heat = 1,
	weight = 3,
	armour = 6,
})
