--!strict
local rules = require("../rules")

return rules.mod({
	name = "Gimbal Drive",
	text = "Turns as freely as legs do.",
	fits = "chassis",
	drives = { "wheels", "tracks" },
	free_turns = true,
})
