--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Gun Hound",
	text = "Its gun follows you. Get out of its sight, or turn something thick towards it.",
	armour = 4,
	drive = "legs",
	speed = 3,
	keeps = 4,
	scrap = 4,
	shape = "track",
	damage = 2,
	reach = 6,
})
