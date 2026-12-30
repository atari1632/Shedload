--!strict
local rules = require("../rules")

return rules.components({
	place = "head",
	list = {
		{ name = "Carbide Chain", text = "Cuts what you point it at.", fits = { "saw" }, plain = true, price = 4, weight = 4 },
		{ name = "Hollow Bit", text = "Takes a neat round piece out of anything.", fits = { "drill" }, plain = true, price = 5, weight = 5 },
		{ name = "Barbed Hook", text = "Goes in easily.", fits = { "hook", "claw" }, plain = true, price = 5, weight = 4 },
		{ name = "Tungsten Spike", text = "A very big nail.", fits = { "ram", "hook" }, plain = true, price = 5, pierce = 10, weight = 8 },
		{ name = "Spiked Ball", text = "It used to be a buoy.", fits = { "ball" }, plain = true, price = 5, weight = 8 },
		{ name = "Ripper Chain", word = "Ripping", text = "Half the teeth are missing, and the rest have opinions.", fits = { "saw" }, price = 9, power = 25, heat = 5, armour = -15, weight = 6 },
		{ name = "Diamond Bit", word = "Diamond", text = "Somebody's going to miss that ring.", fits = { "drill", "ram", "saw" }, price = 12, pierce = 20, power = 10, armour = -20, weight = 5 },
		{ name = "Magnet Claw", word = "Magnetic", text = "Pulls them in from further off, whether or not it has hold of them.", fits = { "claw", "ball", "hook" }, price = 11, reach = 1, pull = 1, draw = 15, power = -5, weight = 4 },
		{ name = "Hydraulic Jaw", word = "Jawed", text = "Bites, and holds on.", fits = { "claw", "ram", "hook", "drill" }, price = 11, shock = true, power = 15, heat = 4, weight = 12 },
		{ name = "Hot Blade", word = "Red-Hot", text = "Melts its way in, so ballistic armour doesn't help them.", fits = { "saw", "drill", "ram", "ball", "claw", "hook" }, price = 10, kind = "energy", power = 12, heat = 9, draw = 10, weight = 5 },
		{ name = "Boxing Glove", word = "Punching", text = "On a spring. Hardly hurts, but they'll feel it when they land.", fits = { "ram", "ball", "hook", "claw" }, rare = true, price = 18, push = 4, power = -35, weight = 6 },
	},
})
