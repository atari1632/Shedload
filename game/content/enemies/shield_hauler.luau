--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Shield Hauler",
	text = "Nothing gets through its front. Shoves you two tiles.",
	armour = 6,
	drive = "tracks",
	speed = 3,
	keeps = 1,
	shield = true,
	scrap = 5,
	shape = "next",
	damage = 2,
	push = 2,
})
