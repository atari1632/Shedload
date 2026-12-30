--!strict
local rules = require("../rules")

return rules.mod({
	name = "Climbing Claws",
	text = "Mud, scrub and ledges cost 1 move less.",
	fits = "chassis",
	drives = { "legs", "wheels" },
	grip = 1,
})
