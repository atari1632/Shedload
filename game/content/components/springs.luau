--!strict
local rules = require("../rules")

return rules.components({
	place = "springs",
	list = {
		{ name = "Leaf Springs", text = "Off a cart. There may still be some cart on them.", plain = true, price = 3, weight = 3 },
		{ name = "Coil Springs", text = "Holds more up.", price = 8, carries = 15, weight = 6 },
		{ name = "Hydraulic Springs", text = "Lean into it. Tracks and wheels turn for nothing.", fits = { "wheels", "tracks" }, price = 12, free_turns = true, draw = 15, weight = 10 },
		{ name = "Rocker", text = "Every corner goes up and down by itself, so rough ground is cheaper.", price = 10, grip = 1, carries = -8, weight = 5 },
		{ name = "Active Springs", text = "It feels the ground coming. One more move, and less of a shove.", price = 16, speed = 1, braced = 1, draw = 18, weight = 9 },
		{ name = "Locked Springs", text = "Welded solid. Nothing shifts you, you included.", price = 9, braced = 4, armour = 45, speed = -1, weight = 4, carries = 20 },
	},
})
