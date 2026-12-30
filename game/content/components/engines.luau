--!strict
local rules = require("../rules")

return rules.components({
	place = "engine",
	list = {
		{ name = "Lawnmower", text = "Pull the cord. Pull it again.", plain = true, price = 5, speed = 2, weight = 6 },
		{ name = "Tractor", text = "Slow, but it would pull a church.", price = 10, speed = 2, carries = 26, weight = 13 },
		{ name = "Petrol V8", text = "Out of something with flames painted on it.", price = 13, speed = 3, weight = 15, idle = 6 },
		{ name = "Racing V12", text = "Two more moves, and it glows. So will you.", price = 17, speed = 4, weight = 17, idle = 14, armour = -10 },
		{ name = "Diesel", text = "Turns a dynamo while it's at it.", price = 11, speed = 2, carries = 15, supply = 25, weight = 14, idle = 2 },
		{ name = "Twin Diesel", text = "Two, bolted nose to tail. They don't agree on much.", price = 16, speed = 3, carries = 26, weight = 30, idle = 11 },
		{ name = "Turbine", text = "From a helicopter that wasn't using it. Hardly weighs a thing, and cooks everything near it.", price = 17, speed = 4, weight = 9, idle = 19 },
		{ name = "Electric", text = "Silent and cold, for as long as there's power.", price = 14, speed = 3, draw = 22, weight = 11, unseen = 1 },
		{ name = "Hybrid", text = "Can't decide, so it does both.", price = 15, speed = 3, draw = 9, weight = 18, idle = 2 },
		{ name = "Steam Boiler", text = "Carries anything. Doubles as armour, until it doesn't.", price = 12, speed = 2, carries = 42, weight = 26, idle = 8, armour = 20 },
	},
})
