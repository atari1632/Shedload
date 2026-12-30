--!strict
local rules = require("../rules")

return rules.components({
	place = "layer",
	list = {
		{ name = "Reactive Tiles", text = "They blow up before you do.", price = 13, explosive = 35, ballistic = -10, weight = 10 },
		{ name = "Mirror Foil", text = "Wrap it up like leftovers. Lasers go elsewhere.", price = 11, energy = 40, explosive = -15, weight = 2 },
		{ name = "Rubber Lining", text = "Nothing shocks it or slows it. Acid thinks it's delicious.", price = 12, insulated = true, energy = 10, chemical = -20, weight = 6 },
		{ name = "Ablative Paint", text = "Burns off so that you don't.", price = 11, energy = 20, plate = 3, ballistic = -8, weight = 3 },
		{ name = "Acid-Proof Enamel", text = "An awful lot of baths went into this.", price = 11, chemical = 45, energy = -15, weight = 4 },
		{ name = "Fibre Mat", text = "Stops bullets. Burns lovely.", price = 12, ballistic = 25, chemical = -20, weight = 6 },
		{ name = "Heat Shield", text = "Keeps fire out, and some of your own in.", price = 10, chemical = 25, energy = 20, cooling = -6, weight = 7 },
		{ name = "Lead Lining", text = "Church roof. Say sorry.", price = 11, energy = 25, chemical = 20, weight = 18 },
		{ name = "Water Bags", text = "Puts out fires, cools you down, and bursts.", price = 11, chemical = 25, cooling = 8, ballistic = -10, weight = 14 },
		{ name = "Chain Curtain", text = "Swings about and gets in the way of things. They can hear you coming.", price = 12, ballistic = 15, explosive = 18, unseen = -1, weight = 12 },
		{ name = "Glass Wool", text = "Itchy. Holds more heat before anything breaks.", price = 9, chemical = 15, heat_limit = 20, explosive = -8, weight = 4 },
		{ name = "Grounding Net", text = "Every spark goes to earth, and so does your speed on bad days.", price = 11, insulated = true, energy = 25, ballistic = -12, weight = 5 },
	},
})
