--!strict
local rules = require("../rules")

return rules.components({
	place = "chassis",
	list = {
		{ name = "Strider", look = "legs", text = "Turns for nothing and climbs ledges. Slow in mud.", plain = true, price = 20, drive = "legs", speed = 4, carries = 110, armour = 80 },
		{ name = "Four-Wheeler", look = "wheels", text = "Fast, and faster on road. Bogs down in mud, and can't climb.", plain = true, price = 20, drive = "wheels", speed = 5, carries = 100, armour = 75 },
		{ name = "Crawler", look = "tracks", text = "Strong. Ignores mud and crushes scrub, but turning costs a move.", plain = true, price = 20, drive = "tracks", speed = 4, carries = 145, armour = 110 },
	},
})
