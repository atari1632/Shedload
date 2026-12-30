--!strict
local rules = require("../rules")

return rules.mod({
	name = "Climbing Claws",
	text = "Mud, scrub and ledges cost no more than open ground.",
	fits = "chassis",
	drives = { "legs", "wheels" },
	grip = 2,
})
