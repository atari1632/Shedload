--!strict
local rules = require("../rules")

return rules.mod({
	name = "Shock Plate",
	text = "Takes 1 off the first hit on the body each turn.",
	fits = "body",
	plate = 1,
})
