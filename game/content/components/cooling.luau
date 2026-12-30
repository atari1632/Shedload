--!strict
local rules = require("../rules")

return rules.components({
	place = "cooling",
	list = {
		{ name = "Radiator", text = "Leaks a bit.", plain = true, price = 4, cooling = 18, weight = 4 },
		{ name = "Big Radiator", text = "Leaks more, and there's a lot of it to hit.", price = 11, cooling = 36, armour = -12, weight = 13 },
		{ name = "Fan", text = "Takes power, and the odd finger.", price = 10, cooling = 32, draw = 12, weight = 5 },
		{ name = "Water Loop", text = "Pipes everywhere. Slow to boil.", price = 12, cooling = 29, heat_limit = 12, weight = 15 },
		{ name = "Fins", text = "Hardly weighs a thing, because it hardly is one.", price = 9, cooling = 23, armour = -10, weight = 1 },
		{ name = "Nitrogen Bottle", text = "The first shot each turn adds no heat.", price = 14, cooling = 12, cool_first = true, weight = 8 },
		{ name = "Exhaust Stack", text = "Blows it all out of the top, where everyone can see.", price = 9, cooling = 31, unseen = -2, weight = 6 },
		{ name = "Heat Sink", text = "Doesn't lose heat. Has somewhere to put it.", price = 11, cooling = 14, heat_limit = 50, weight = 11 },
	},
})
