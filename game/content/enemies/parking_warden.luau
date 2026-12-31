--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Parking Warden",
	text = "You have been stationary for more than one turn. It has a clamp, and it will use it.",
	class = "gun",
	armour = 50,
	resist = { energy = -30 },
	drive = "legs",
	speed = 3,
	keeps = 4,
	scrap = 3,
	drops = { "system", "head", "mount", "type" },
	shape = "line",
	damage = 15,
	reach = 5,
	shock = true,
})
