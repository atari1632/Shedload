--!strict
local rules = require("../rules")

return rules.enemy({
	name = "Landship",
	text = "A battleship, two hundred miles from any water. One turn it fires a broadside down every lane, the next it lobs shells.",
	armour = 210,
	plating = 3,
	resist = { explosive = 20, energy = -20 },
	drive = "tracks",
	speed = 2,
	keeps = 4,
	scrap = 12,
	shape = "cross",
	damage = 30,
	reach = 7,
	second = { shape = "lob", kind = "explosive", damage = 30, near = 2, reach = 8, splash = 20 },
})
