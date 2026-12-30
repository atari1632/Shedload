--!strict
local rules = require("../rules")

return rules.bait({
	name = "Decoy",
	text = "Cardboard, with a lamp in it. Whoever is nearer to it than to you aims at it. It won't stand up for long.",
	armour = 60,
	bait = true,
})
