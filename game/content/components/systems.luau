--!strict
local rules = require("../rules")

return rules.components({
	place = "system",
	list = {
		{ name = "Targeting Computer", text = "Every weapon reaches one tile further.", price = 16, reach = 1, draw = 26, weight = 8 },
		{ name = "Spall Liner", text = "Quilts on the inside. Your weapons last longer.", price = 12, guards = 30, weight = 8 },
		{ name = "Shock Plate", text = "Whoever hits you from the next tile wishes they hadn't.", price = 13, zaps = 18, draw = 10, weight = 6 },
		{ name = "Roll Cage", text = "Falling off things and being knocked into things no longer hurts.", price = 10, caged = true, armour = 12, weight = 9 },
		{ name = "Salvage Magnet", text = "Picks things up from two tiles further off.", price = 11, magnet = 2, draw = 6, weight = 7 },
		{ name = "Radar", text = "You know where they are long before they know where you are. Sees through smoke, too.", price = 14, unseen = 3, sees = true, draw = 14, weight = 4 },
		{ name = "Auto-Welder", text = "Crawls about on the outside, mending things.", price = 16, mends = 4, draw = 16, weight = 7 },
		{ name = "Toolbox", text = "The right spanner, for once. Repairs cost a third less.", price = 11, thrift = 33, weight = 5 },
		{ name = "Bigger Crate", text = "Every weapon holds a third more.", price = 12, ammo = 34, weight = 12 },
		{ name = "Kill Switch", text = "Once a battle, whatever ought to have finished you doesn't.", price = 18, last_stand = true, weight = 10, supply = -5 },
	},
})
