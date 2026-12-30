--!strict
local rules = require("../rules")

return rules.mod({
	name = "Sawn-off",
	text = "Shorter, but hits much harder and shoves a tile further.",
	fits = "weapon",
	shapes = { "cone" },
	damage = 2,
	reach = -1,
	push = 1,
})
