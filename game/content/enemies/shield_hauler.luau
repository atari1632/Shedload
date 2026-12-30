--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Shield Hauler",
	text = "Nothing gets through its front. Shoves you two tiles.",
	class = "heavy",
	armour = 60,
	plating = 4,
	resist = { ballistic = 20, chemical = -30 },
	drive = "tracks",
	speed = 3,
	keeps = 1,
	shield = true,
	scrap = 3,
	drops = { "plating", "layer", "body", "cooling", "tread", "nose" },
	shape = "next",
	damage = 20,
	push = 2,
})
