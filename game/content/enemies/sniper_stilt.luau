--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Sniper Stilt",
	text = "Stands a long way off on long thin legs. One shot, straight through your plating.",
	class = "gun",
	tier = 3,
	armour = 30,
	resist = { explosive = -30 },
	drive = "legs",
	speed = 2,
	keeps = 8,
	scrap = 4,
	drops = { "barrel", "extra", "mount", "system", "type" },
	shape = "line",
	damage = 50,
	reach = 12,
	pierce = 20,
})
