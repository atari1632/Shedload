--!strict
local rules = require("../rules")

return rules.mission({
	name = "Ring Road",
	text = "Reach the far edge.",
	goal = "cross",
	length = 36,
	groups = {
		{ "any light", "Courier" },
		{ "any fixed", "Tow Truck" },
		{ "any gun", "Courier" },
		{ "Minibus", "Tow Truck" },
	},
	tier = 2,
	alarm = 9,
	hunters = { "Courier", "Street Sweeper" },
	pay = 8,
	tough = 5,
})
