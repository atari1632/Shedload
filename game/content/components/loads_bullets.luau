--!strict
local rules = require("../rules")

return rules.components({
	place = "load",
	list = {
		{ name = "Ball", text = "Round, heavy and cheap.", fits = { "gun" }, plain = true, price = 3 },
		{ name = "Armour-Piercing", word = "Armour-Piercing", text = "Made for things with plating on.", fits = { "gun" }, price = 8, pierce = 12, power = -8 },
		{ name = "Hollow Point", word = "Hollow-Point", text = "Dreadful for anything soft, and no use at all on plating.", fits = { "gun" }, price = 7, power = 18, pierce = -10 },
		{ name = "Tungsten", word = "Tungsten", text = "Goes in one side and out of the other, then carries on.", fits = { "gun" }, price = 11, through = 1, pierce = 5, heat = 2, weight = 8 },
		{ name = "Ricochet", word = "Ricochet", text = "Glances off the first thing and finds a second.", fits = { "gun" }, price = 10, chain = 1, power = -12 },
		{ name = "Flechette", word = "Flechette", text = "A bundle of darts. More of them, and each does less.", fits = { "gun" }, price = 9, rounds = 1, power = -38, pierce = 4, weight = 2 },
		{ name = "Buckshot", word = "Buckshot", text = "Spreads out. Turns a gun into a shotgun, near enough.", fits = { "straight" }, price = 7, shape = "cone", reach = -4, power = 22, push = 1, weight = 2 },
		{ name = "Slug", word = "Slug", text = "One solid lump, so a Scattergun hits like a cannon.", fits = { "scatter" }, price = 8, shape = "line", reach = 3, power = 10, weight = 3 },
		{ name = "Rubber", word = "Rubber", text = "Doesn't hurt much. They do go a long way, though.", fits = { "gun", "shells" }, price = 6, push = 2, power = -45 },
	},
})
