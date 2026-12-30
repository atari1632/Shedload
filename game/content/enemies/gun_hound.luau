--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Gun Hound",
	text = "Its gun follows you. Get out of its sight, or turn something thick towards it.",
	class = "gun",
	armour = 40,
	resist = { energy = -30 },
	drive = "legs",
	speed = 3,
	keeps = 4,
	scrap = 3,
	drops = { "barrel", "calibre", "feed", "load", "extra", "mount" },
	shape = "track",
	damage = 20,
	reach = 6,
})
