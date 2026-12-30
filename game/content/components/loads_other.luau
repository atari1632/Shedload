--!strict
local rules = require("../rules")

return rules.components({
	place = "load",
	list = {
		{ name = "Red Crystal", text = "The usual one.", fits = { "energy" }, plain = true, price = 5 },
		{ name = "Blue Crystal", word = "Blue", text = "Runs cold.", fits = { "energy" }, price = 9, heat = -6, power = -12 },
		{ name = "Violet Crystal", word = "Violet", text = "Locks up their joints for a turn.", fits = { "energy" }, price = 12, shock = true, power = -20, draw = 5 },
		{ name = "White Crystal", word = "White", text = "Everything at once. Mind your eyes.", fits = { "energy" }, price = 11, power = 28, heat = 7, draw = 10 },
		{ name = "Strong Acid", text = "Keeps eating after the battle's moved on.", fits = { "acid" }, plain = true, price = 5, acid = 13, weight = 2 },
		{ name = "Sticky Acid", word = "Sticky", text = "Stays where you put it, so it's no fun to stand in.", fits = { "acid", "foam" }, price = 9, acid = 9, pool = 2, weight = 3 },
		{ name = "Fuel Gel", text = "Burns, and goes on burning.", fits = { "fire" }, plain = true, price = 5, fire = 2, weight = 2 },
		{ name = "Thermite", word = "Thermite", text = "Goes through plating like butter, then goes out.", fits = { "fire", "shells" }, price = 12, kind = "chemical", pierce = 25, power = 10, heat = 7, weight = 5 },
		{ name = "Freezing Foam", text = "Sets hard in a second or two.", fits = { "foam", "acid" }, plain = true, price = 5, slow = true, weight = 2, power = 15 },
	},
})
