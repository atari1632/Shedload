--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Snowplough",
	text = "Nothing gets through the blade. It throws you out of its way, and whatever is behind you too.",
	class = "heavy",
	armour = 80,
	plating = 4,
	resist = { ballistic = 35, chemical = -40 },
	drive = "tracks",
	speed = 4,
	keeps = 1,
	shield = true,
	scrap = 4,
	drops = { "plating", "layer", "engine", "tread", "nose" },
	shape = "sweep",
	damage = 25,
	push = 3,
})
