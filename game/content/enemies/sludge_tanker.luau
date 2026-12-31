--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Sludge Tanker",
	text = "Slow, thick, and full to the brim. Keep out of the way of its nozzle.",
	class = "heavy",
	armour = 100,
	plating = 3,
	resist = { chemical = 80, energy = -30 },
	drive = "tracks",
	speed = 2,
	keeps = 2,
	scrap = 4,
	drops = { "nozzle", "feed", "body", "layer", "type" },
	shape = "cone",
	kind = "chemical",
	damage = 15,
	reach = 3,
	acid = 15,
	pool = 2,
})
