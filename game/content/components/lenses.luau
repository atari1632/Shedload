--!strict
local rules = require("../rules")

return rules.components({
	place = "lens",
	list = {
		{ name = "Plain Lens", text = "Clean, mostly.", fits = { "energy" }, plain = true, price = 4, weight = 2 },
		{ name = "Long Focus", word = "Long-Focus", text = "Out of a lighthouse.", fits = { "energy" }, price = 8, reach = 3, power = -8, weight = 5 },
		{ name = "Wide Focus", word = "Wide", text = "Spreads it all over the front.", fits = { "beam", "bolt", "arc" }, price = 8, shape = "cone", reach = -2, power = 25, weight = 3 },
		{ name = "Splitter Prism", word = "Split", text = "Fires ahead and to both sides at once.", fits = { "beam", "bolt", "arc" }, price = 11, split = true, power = -15, weight = 4 },
		{ name = "Twin Emitter", word = "Twin", text = "Two lamps where there was one.", fits = { "energy" }, price = 12, barrels = 1, power = -20, draw = 10, weight = 8 },
		{ name = "Mirror Head", word = "Mirrored", text = "Whatever it hits, it glances off and hits something else.", fits = { "beam", "bolt" }, price = 11, chain = 1, power = -10, weight = 5 },
		{ name = "Ring Coil", word = "Ring", text = "Goes off in all four directions.", fits = { "beam", "bolt", "arc", "dish" }, price = 11, shape = "cross", reach = -1, power = -10, weight = 6 },
		{ name = "Fork", word = "Forked", text = "A garden fork. Lightning likes the points.", fits = { "arc" }, price = 9, chain = 2, reach = -1, weight = 3 },
		{ name = "Cooled Lens", word = "Cooled", text = "Has its own little fridge.", fits = { "energy" }, price = 9, heat = -7, draw = 5, weight = 6 },
		{ name = "Cracked Lens", word = "Cracked", text = "It shouldn't work better like this.", fits = { "energy" }, price = 6, power = 30, heat = 7, reach = -1, armour = -10, weight = 2 },
	},
})
