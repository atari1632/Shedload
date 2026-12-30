--!strict
local rules = require("../rules")

return rules.components({
	place = "barrel",
	list = {
		{ name = "Siege Barrel", text = "Takes two people to lift, and one to wish they hadn't.", sizes = { "heavy" }, fits = { "gun", "tube" }, plain = true, price = 8, weight = 13 },
		{ name = "Stub Barrel", word = "Stub", text = "All of the noise, with none of the length.", sizes = { "heavy" }, fits = { "gun", "tube" }, price = 7, reach = -2, power = 5, weight = 5 },
		{ name = "Extra-Long Barrel", word = "Extra-Long", text = "Held up by a cable and good intentions.", sizes = { "heavy" }, fits = { "gun", "tube" }, price = 13, reach = 4, armour = -10, weight = 24 },
		{ name = "Twin Heavy Barrel", word = "Twin", text = "There's no good reason for this.", sizes = { "heavy" }, fits = { "gun", "tube" }, price = 18, barrels = 1, power = -8, reload = 1, weight = 20, heat = -3 },
		{ name = "Fluted Barrel", word = "Fluted", text = "Grooved all the way down, so it sheds heat and weight.", sizes = { "heavy" }, fits = { "gun", "tube" }, price = 11, heat = -8, power = -15, weight = 14 },
	},
})
