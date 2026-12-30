--!strict
local rules = require("../rules")

return rules.mod({
	name = "Spiked Hubs",
	text = "Does 1 damage to every enemy you drive past, once a turn each.",
	fits = "chassis",
	drives = { "wheels", "tracks" },
	spikes = 1,
})
