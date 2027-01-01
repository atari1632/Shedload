--!strict
local rules = require("../rules")

return rules.mission({
	name = "Mirror Field",
	text = "Beat every enemy.",
	goal = "clear",
	length = 30,
	groups = {
		{ "any light", "any gun", "Tumbleweed", "Trapdoor Spider" },
		{ "any gun", "any heavy", "any helper", "Tumbleweed", "any light" },
		{ "any fixed", "Rival", "any gun", "Trapdoor Spider" },
	},
	tier = 3,
	alarm = 18,
	hunters = { "Sand Shark", "any light" },
	pay = 8,
	tough = 5,
})
