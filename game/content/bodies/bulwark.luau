--!strict
local rules = require("../rules")

return rules.body({
	name = "Bulwark",
	text = "Thick plate that holds its heat.",
	armour = 20,
	cooling = 2,
	heat_limit = 8,
	weight = 7,
})
