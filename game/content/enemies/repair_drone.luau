--!strict
local rules = require("../rules")

return rules.helper({
	name = "Repair Drone",
	text = "Puts its friends back together. Has no weapon of its own.",
	class = "helper",
	tier = 2,
	armour = 30,
	resist = { ballistic = -25 },
	drive = "air",
	speed = 4,
	keeps = 4,
	mends = 20,
	scrap = 4,
	drops = { "nose", "system", "cooling", "power" },
})
