--!strict
local rules = require("../rules")

return rules.components({
	place = "body",
	list = {
		{ name = "Hauler", text = "A bit of everything.", plain = true, price = 20, armour = 140, cooling = 30, heat_limit = 90, supply = 45, weight = 40 },
		{ name = "Scout", text = "Light and cool, with little between you and them.", plain = true, price = 20, armour = 90, cooling = 40, heat_limit = 80, supply = 40, weight = 20 },
		{ name = "Bulwark", text = "Thick plate that holds its heat.", plain = true, price = 20, armour = 200, cooling = 25, heat_limit = 80, supply = 40, weight = 42 },
	},
})
