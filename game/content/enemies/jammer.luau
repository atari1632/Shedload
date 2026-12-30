--!strict
local rules = require("../rules")

return rules.helper({
	name = "Jammer",
	text = "None of your gadgets work within five tiles of it.",
	class = "helper",
	tier = 2,
	armour = 40,
	resist = { energy = -25 },
	drive = "wheels",
	speed = 3,
	keeps = 4,
	jams = 5,
	scrap = 4,
	drops = { "system", "power", "nose", "back", "belly" },
})
