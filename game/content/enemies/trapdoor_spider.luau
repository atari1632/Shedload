--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Trapdoor Spider",
	text = "Waits under the sand, then throws a web over you and the ground around you. Getting out takes all your moves. Fire burns it off.",
	class = "gun",
	armour = 45,
	resist = { ballistic = -20, explosive = -30 },
	drive = "legs",
	speed = 3,
	keeps = 3,
	digs = true,
	scrap = 3,
	drops = { "nozzle", "load", "springs", "type" },
	shape = "lob",
	damage = 15,
	near = 1,
	reach = 5,
	splash = 5,
	web = 2,
	above = true,
})
