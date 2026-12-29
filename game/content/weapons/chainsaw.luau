--!strict
local rules = require("../rules")

return rules.weapon({
	name = "Chainsaw",
	text = "Tears into the next tile, every turn.",
	shape = "next",
	damage = 5,
	reload = 0,
	heat = 1,
	weight = 3,
	armour = 8,
})
