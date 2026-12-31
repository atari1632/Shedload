--!strict
local rules = require("../rules")

return rules.enemy({
	name = "The Foreman",
	text = "It has run the line since before the war. It fires down every lane, then over your head, and there are always more hands.",
	armour = 330,
	plating = 5,
	resist = { ballistic = 10, explosive = 10, energy = 10, chemical = 10 },
	drive = "legs",
	speed = 2,
	keeps = 4,
	hatches = "Half-Made",
	scrap = 20,
	shape = "cross",
	damage = 20,
	rounds = 2,
	reach = 9,
	second = { shape = "lob", kind = "explosive", damage = 40, near = 2, reach = 9, splash = 20 },
})
