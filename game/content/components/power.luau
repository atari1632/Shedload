--!strict
local rules = require("../rules")

return rules.components({
	place = "power",
	list = {
		{ name = "Car Battery", text = "Holds its charge, most mornings.", plain = true, price = 4, supply = 25, weight = 5 },
		{ name = "Alternator", text = "Runs off whatever's turning.", price = 9, supply = 40, weight = 8, idle = 3 },
		{ name = "Generator", text = "For a small hospital.", price = 12, supply = 60, weight = 16, idle = 4 },
		{ name = "Twin Generator", text = "For a big one.", price = 16, supply = 100, weight = 21, idle = 7 },
		{ name = "Solar Panel", text = "Free, silent, light, and made of glass.", price = 11, supply = 38, armour = -14, weight = 3 },
		{ name = "Fuel Cell", text = "Lots of power for its size. Don't let anything go bang near it.", price = 17, supply = 70, explosive = -15, weight = 10 },
		{ name = "Reactor", text = "Best not to ask. Warm to the touch.", price = 22, supply = 130, weight = 15, idle = 10 },
		{ name = "Capacitor Bank", text = "Hits everything you have a bit harder. Hums.", price = 14, supply = 30, power = 8, weight = 12, idle = 3 },
	},
})
