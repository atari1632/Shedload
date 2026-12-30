--!strict
local rules = require("../rules")

return rules.mod({
	name = "Swivel Mount",
	text = "Fires in every direction, whichever way the mech faces.",
	fits = "weapon",
	swivel = true,
	weight = 1,
})
