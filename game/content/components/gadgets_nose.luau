--!strict
local rules = require("../rules")

return rules.components({
	place = "nose",
	list = {
		{ name = "Ram Plate", text = "Charge up to four tiles straight ahead. Hits harder the further you've come.", price = 14, does = "ram", damage = 15, reach = 4, reload = 3, heat = 15, weight = 13, armour = 15 },
		{ name = "Winch", text = "Hooks the first thing within five tiles. Whichever of you is lighter moves.", price = 11, does = "winch", reach = 5, reload = 1, weight = 8 },
		{ name = "Smoke Launcher", text = "A cloud up to four tiles off. Nobody shoots through it.", price = 11, does = "smoke", damage = 3, reach = 4, reload = 3, weight = 4 },
		{ name = "Repair Arm", text = "Puts 20 armour back on whatever needs it most.", price = 15, does = "mend", damage = 20, reload = 3, draw = 8, weight = 8 },
		{ name = "Shock Pulse", text = "Whoever is within a tile loses their shot, and their next move.", price = 16, does = "pulse", damage = 20, reach = 1, reload = 3, heat = 15, draw = 10, weight = 7 },
	},
})
