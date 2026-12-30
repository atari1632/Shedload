--!strict
local rules = require("../rules")

return rules.mod({
	name = "Autoloader",
	text = "Fires twice in a turn. Mind the heat.",
	fits = "weapon",
	double = true,
})
