--!strict
local rules = require("../rules")

return rules.mission({
	name = "Market Square",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "Courier", "Tow Truck" },
		{ "any gun", "Minibus", "Courier" },
		{ "Rival", "Tow Truck" },
	},
	tier = 3,
	alarm = 14,
	hunters = { "Courier", "Street Sweeper" },
	pay = 8,
	tough = 5,
})
