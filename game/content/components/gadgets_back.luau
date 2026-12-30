--!strict
local rules = require("../rules")

return rules.components({
	place = "back",
	list = {
		{ name = "Turbo", text = "Four more moves, but nothing fires this turn.", price = 13, does = "turbo", damage = 4, reload = 3, heat = 32, weight = 10 },
		{ name = "Overdrive", text = "Every weapon is loaded, and can fire all over again.", price = 19, does = "overdrive", reload = 5, heat = 25, draw = 10, weight = 9 },
		{ name = "Coolant Flush", text = "Pull the plug. All the heat goes at once.", price = 13, does = "flush", reload = 4, weight = 9 },
		{ name = "Mine Dropper", text = "Leaves a mine on the next tile. It hops at the first of them to move beside it.", price = 13, does = "mine", damage = 60, reach = 1, reload = 1, weight = 3 },
		{ name = "Oil Slick", text = "All round you, for whoever follows. They slide to a stop on it, and it burns.", price = 10, does = "oil", damage = 4, reach = 1, reload = 3, weight = 7 },
	},
})
