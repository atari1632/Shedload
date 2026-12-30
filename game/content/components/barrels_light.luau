--!strict
local rules = require("../rules")

return rules.components({
	place = "barrel",
	list = {
		{ name = "Carbine Barrel", text = "Neither here nor there, and never lets you down.", sizes = { "light" }, fits = { "gun", "tube" }, plain = true, price = 4, weight = 3 },
		{ name = "Drainpipe", word = "Drainpipe", text = "It was holding up a gutter this morning. Big bang, short range.", sizes = { "light" }, fits = { "gun", "tube" }, price = 5, reach = -2, power = 30, heat = 1, weight = 2 },
		{ name = "Snub Barrel", word = "Snub", text = "Sawn off to save weight.", sizes = { "light" }, fits = { "gun", "tube" }, price = 4, reach = -1, armour = 10, weight = 1 },
		{ name = "Long Light Barrel", word = "Long", text = "Thin, and further than you'd think.", sizes = { "light" }, fits = { "gun", "tube" }, price = 7, reach = 2, weight = 6 },
		{ name = "Twin Light Barrel", word = "Twin", text = "Two of everything, including trips to reload.", sizes = { "light" }, fits = { "gun", "tube" }, price = 9, barrels = 1, power = -20, reload = 1, weight = 8 },
		{ name = "Rotary Cluster", word = "Rotary", text = "Three tubes, one crank. Aim roughly.", sizes = { "light" }, fits = { "gun", "tube" }, price = 11, barrels = 2, power = -25, reach = -1, reload = 1, weight = 9 },
	},
})
