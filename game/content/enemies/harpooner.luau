--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Harpooner",
	text = "Hooks you and reels you in to where its friends are.",
	class = "gun",
	tier = 2,
	armour = 60,
	resist = { energy = -25 },
	drive = "tracks",
	speed = 3,
	keeps = 4,
	scrap = 3,
	drops = { "head", "feed", "nose", "springs", "type" },
	shape = "line",
	damage = 20,
	reach = 6,
	pull = 3,
})
