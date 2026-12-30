--!strict
local rules = require("../rules")

return rules.components({
	place = "nozzle",
	list = {
		{ name = "Fan Nozzle", text = "Spreads it nice and even.", fits = { "spray" }, plain = true, price = 4, weight = 2 },
		{ name = "Jet Nozzle", word = "Jet", text = "One thin stream that goes through a whole queue of them.", fits = { "spray" }, price = 8, shape = "beam", reach = 1, power = 10, weight = 3 },
		{ name = "Fogger", word = "Fogging", text = "Puffs a cloud over whatever they're hiding behind.", fits = { "spray" }, price = 9, shape = "lob", near = 1, splash = 80, power = -25, reach = 1, weight = 5 },
		{ name = "Dripper", word = "Dripping", text = "Leaves the ground in a dreadful state.", fits = { "spray" }, price = 8, power = -30, fire = 1, pool = 2, weight = 3 },
		{ name = "Twin Nozzle", word = "Twin", text = "Off a fire engine.", fits = { "spray" }, price = 10, barrels = 1, power = -30, weight = 6 },
		{ name = "Long Lance", word = "Lance", text = "Keeps them that bit further off.", fits = { "spray" }, price = 8, reach = 1, weight = 9 },
		{ name = "Sprinkler", word = "Sprinkling", text = "Waters the lawn in every direction.", fits = { "spray" }, price = 9, shape = "cross", power = 10, weight = 4 },
		{ name = "High-Pressure Nozzle", word = "High-Pressure", text = "Hard enough to knock them over.", fits = { "spray" }, price = 9, push = 1, power = 15, heat = 4, reload = 1, weight = 5 },
	},
})
