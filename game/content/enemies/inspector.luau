--!strict
local rules = require("../rules")

return rules.helper({
	name = "Inspector",
	text = "Mends whatever fails inspection. Everything fails inspection.",
	class = "helper",
	armour = 45,
	resist = { ballistic = -25 },
	drive = "air",
	speed = 4,
	keeps = 4,
	mends = 30,
	scrap = 4,
	drops = { "system", "nose", "cooling", "power" },
})
