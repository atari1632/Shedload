--!strict
local rules = require("../rules")

return rules.components({
	place = "body",
	list = {
		{ name = "Hauler", text = "A bit of everything. Room for a gadget on the nose and one on the back.", plain = true, price = 20, takes = { "plating", "layer", "cooling", "power", "system", "nose", "back" }, armour = 140, cooling = 12, heat_limit = 90, supply = 20, weight = 31 },
		{ name = "Scout", text = "Light and cool, with little between you and them. Gadgets on the back and the belly.", plain = true, price = 20, takes = { "plating", "layer", "cooling", "power", "system", "back", "belly" }, armour = 75, cooling = 15, heat_limit = 75, supply = 15, weight = 11 },
		{ name = "Bulwark", text = "Thick plate that holds its heat. One gadget, on the nose.", plain = true, price = 20, takes = { "plating", "layer", "cooling", "power", "system", "nose" }, armour = 200, cooling = 7, heat_limit = 80, supply = 15, weight = 27 },
		{ name = "Gunship", text = "Somebody cut a hole in the top and put a gun in it. Takes a light one.", price = 28, tags = { "roof" }, takes = { "plating", "layer", "cooling", "power", "system", "back" }, armour = 115, cooling = 14, heat_limit = 90, supply = 25, weight = 24 },
		{ name = "Van", text = "Sliding door, roof rack, no questions. Somewhere for three gadgets.", price = 28, takes = { "plating", "layer", "cooling", "power", "system", "nose", "back", "belly" }, armour = 115, cooling = 12, heat_limit = 90, supply = 25, weight = 33 },
		{ name = "Dome", text = "Half an observatory. Shells slide off, and there's a slot for a light gun.", price = 29, tags = { "roof" }, takes = { "plating", "layer", "cooling", "power", "system", "belly" }, armour = 125, cooling = 7, heat_limit = 80, supply = 20, weight = 34, plating = 3 },
		{ name = "Skeleton", text = "It's mostly holes. Cold, light, and every shot is a surprise.", price = 25, takes = { "plating", "layer", "cooling", "power", "system", "nose", "back", "belly" }, armour = 60, cooling = 20, heat_limit = 85, supply = 20, weight = 6 },
		{ name = "Bunker", text = "Poured, not built. A light gun on top, and no room for anything clever.", price = 29, tags = { "roof" }, takes = { "plating", "layer", "cooling", "power", "system" }, armour = 280, cooling = 6, heat_limit = 95, supply = 20, weight = 32, front = 10 },
		{ name = "Ice Cream Van", text = "The freezer still works, and so does the tune. Never let it get hot.", rare = true, price = 26, takes = { "plating", "layer", "cooling", "power", "system", "nose", "back" }, armour = 80, cooling = 26, heat_limit = 55, supply = 35, weight = 16 },
	},
})
