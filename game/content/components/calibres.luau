--!strict
local rules = require("../rules")

return rules.components({
	place = "calibre",
	list = {
		{ name = "20 mm", word = "20 mm", text = "Plenty of these about.", sizes = { "light" }, plain = true, price = 4, damage = 16, heat = 3, weight = 3 },
		{ name = "40 mm", word = "40 mm", text = "Knocks a door down.", sizes = { "medium" }, plain = true, price = 5, damage = 24, heat = 6, weight = 9 },
		{ name = "105 mm", word = "105 mm", text = "Knocks the house down.", sizes = { "heavy" }, plain = true, price = 9, damage = 58, heat = 17, recoil = 1, weight = 23 },
		{ name = "12 mm", word = "12 mm", text = "Weighs nothing and barely warms up.", sizes = { "light" }, price = 4, damage = 13, heat = 2, weight = 1 },
		{ name = "30 mm", word = "30 mm", text = "Big for a small gun, and small for a big one.", sizes = { "light", "medium" }, price = 7, damage = 21, heat = 5, weight = 7 },
		{ name = "57 mm", word = "57 mm", text = "You'll want something to lean on.", sizes = { "medium" }, price = 9, damage = 32, heat = 10, weight = 15 },
		{ name = "76 mm", word = "76 mm", text = "The most you can fit in a medium gun without crying.", sizes = { "medium", "heavy" }, price = 12, damage = 42, heat = 15, recoil = 1, weight = 22 },
		{ name = "155 mm", word = "155 mm", text = "Take a few steps back. It'll see to that for you.", sizes = { "heavy" }, price = 18, damage = 80, heat = 27, recoil = 2, weight = 36 },
	},
})
