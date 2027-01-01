--!strict
local rules = require("../rules")

return rules.mission({
	name = "Number Nine",
	text = "Stop the tram, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "Courier", "Tow Truck" },
		{ "Minibus", "any light" },
		{ "Number Nine", "Courier" },
	},
	tier = 3,
	alarm = 14,
	hunters = { "Courier", "Street Sweeper" },
	pay = 0,
	tough = 5,
})
