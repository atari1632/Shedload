--!strict
local rules = require("../rules")

return rules.components({
	place = "mount",
	list = {
		{ name = "Fixed Mount", text = "Bolted on. Fires ahead and to its own side.", plain = true, price = 3, weight = 3 },
		{ name = "Swivel Mount", word = "Swivel", text = "Fires ahead and to both sides.", price = 9, arc = "wide", weight = 7 },
		{ name = "Gimbal", word = "Gimballed", text = "Points anywhere, even behind you.", price = 14, arc = "every", armour = -15, weight = 11 },
		{ name = "Recoil Sled", text = "Slides back so that you don't.", price = 8, recoil = -2, weight = 9 },
		{ name = "Shoulder Brace", text = "Braced against the body. Only fires ahead, and means it.", price = 9, arc = "ahead", power = 12, recoil = -1, weight = 5 },
		{ name = "Shielded Mount", text = "Hides behind an old bank door.", price = 9, armour = 35, weight = 12 },
		{ name = "Counterweight", text = "An engine block on the other end. Swings the weapon up to twice as far round as it ought to go.", price = 9, arc = "wide", recoil = -1, power = 5, weight = 13, armour = 15 },
		{ name = "Spring Mount", text = "Throws you backwards when it fires. Handy, if you're expecting it.", price = 8, recoil = 2, heat = -1, weight = 2 },
		{ name = "Quick-Release", text = "Two pins and a prayer. Weighs nothing.", price = 7, armour = -20, reload = -1, weight = 1 },
		{ name = "Outrigger", text = "Feet that fold out. Plant it, then fire.", price = 9, settles = true, power = 30, reach = 1, recoil = -2, weight = 4, armour = 10 },
	},
})
