--!strict
local rules = require("../rules")

return rules.mod({
	name = "Heat Sink",
	text = "The first shot of each turn adds no heat.",
	fits = "body",
	cool_first = true,
})
