--!strict
local rules = require("../rules")

return rules.mod({
	name = "Autoloader",
	text = "Fires twice in a turn, then takes a turn longer to reload.",
	fits = "weapon",
	double = true,
	reload = 1,
})
