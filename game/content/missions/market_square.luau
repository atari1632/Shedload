--!strict
local rules = require("../rules")

return rules.mission({
	name = "Market Square",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "Courier", "Tow Truck" },
		{ "any gun", "Minibus", "any helper", "Courier", "any light" },
		{ "any fixed", "Rival", "any gun", "Tow Truck" },
	},
	tier = 3,
	alarm = 14,
	hunters = { "Courier", "Street Sweeper" },
	pay = 8,
	tough = 5,
})
