--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Bulldozer",
	text = "A blade the size of a house on the front. Get behind it, and don't stand near water.",
	class = "heavy",
	tier = 3,
	armour = 90,
	plating = 6,
	resist = { ballistic = 20, chemical = -40 },
	drive = "tracks",
	speed = 3,
	keeps = 1,
	shield = true,
	scrap = 5,
	drops = { "plating", "layer", "body", "cooling", "engine", "nose", "tread" },
	shape = "sweep",
	damage = 20,
	push = 4,
})
