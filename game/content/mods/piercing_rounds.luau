--!strict
local rules = require("../rules")

return rules.mod({
	name = "Piercing Rounds",
	text = "Goes through the first thing it hits, into the next.",
	fits = "weapon",
	shapes = { "line" },
	through = 1,
})
