--!strict
local rules = require("../rules")

return rules.mission({
	name = "Number Nine",
	text = "Stop the tram, and everything with it.",
	goal = "clear",
	length = 28,
	groups = {
		{ "any light", "Courier", "Tow Truck" },
		{ "Minibus", "any light", "any gun", "any fixed" },
		{ "Number Nine", "any fixed", "Courier", "any helper" },
	},
	tier = 3,
	alarm = 14,
	hunters = { "Courier", "Street Sweeper" },
	pay = 0,
	tough = 5,
})
