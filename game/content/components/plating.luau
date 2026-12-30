--!strict
local rules = require("../rules")

return rules.components({
	place = "plating",
	list = {
		{ name = "Bare Frame", text = "Paint, and hope.", plain = true, price = 3 },
		{ name = "Tin Sheet", text = "Off a shed. Better than the shed deserved.", price = 7, armour = 25, weight = 6 },
		{ name = "Welded Plate", text = "Honest steel.", price = 11, armour = 50, weight = 15 },
		{ name = "Spaced Plate", text = "Two thin sheets with nothing between them. Shells go off on the nothing.", price = 12, armour = 28, explosive = 20, weight = 11 },
		{ name = "Sloped Plate", text = "At an angle, so whatever comes from the front goes somewhere else.", price = 13, armour = 32, front = 20, weight = 13 },
		{ name = "Composite", text = "Layers of things that don't get on. Light, and it keeps the heat in.", price = 17, armour = 55, cooling = -5, weight = 9 },
		{ name = "Ceramic", text = "Bathroom tiles, but serious. The first hit each turn hardly counts.", price = 16, armour = 20, plate = 9, weight = 8 },
		{ name = "Heavy Plate", text = "From a ship. The ship was cross.", price = 15, armour = 90, weight = 24 },
		{ name = "Slat Cage", text = "Bed frames. Rockets hate them.", price = 10, armour = 12, explosive = 30, weight = 12 },
		{ name = "Sandbags", text = "Heavy, cheap, and it stops bullets.", price = 9, armour = 45, ballistic = 12, weight = 19 },
		{ name = "Dozer Front", text = "A bulldozer's blade across the front. Keep it pointed at them.", price = 14, armour = 30, front = 35, weight = 20 },
		{ name = "Rear Guard", text = "For people who turn their backs on trouble.", price = 11, armour = 25, rear = 45, weight = 12 },
	},
})
