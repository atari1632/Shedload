--!strict
local rules = require("../rules")

return rules.components({
	place = "extra",
	list = {
		{ name = "Muzzle Brake", text = "Sends some of the bang sideways.", fits = { "gun", "tube" }, price = 7, recoil = -1, power = 6, weight = 3 },
		{ name = "Suppressor", text = "What it hits never knows who did it, so nobody else wakes up.", fits = { "gun" }, price = 9, quiet = true, power = -5, weight = 3 },
		{ name = "Heat Fins", text = "Off the back of a fridge.", price = 8, warmth = -22, weight = 3 },
		{ name = "Water Jacket", text = "Heavy, and hums. Takes nearly half the heat away.", price = 11, warmth = -40, weight = 11 },
		{ name = "Fire Computer", text = "Works out the angles, and lands shells closer to you than you'd dare.", fits = { "lob" }, price = 11, near = -1, power = 12, draw = 10, weight = 2 },
		{ name = "Rangefinder", text = "Two bits of glass and some sums.", fits = { "gun", "tube", "shells", "energy" }, price = 9, reach = 2, weight = 3 },
		{ name = "Bayonet", text = "For when they get past the pointy end of your plan.", fits = { "gun", "energy", "hook" }, price = 8, bayonet = 20, weight = 3 },
		{ name = "Sleeve Adapter", tags = { "sleeve" }, text = "Lets one piece be a size too small.", price = 8, weight = 1 },
		{ name = "Collar Adapter", tags = { "collar" }, text = "Lets one piece be a size too big.", price = 10, weight = 3 },
		{ name = "Booster Coil", text = "Winds everything up, the lights included.", fits = { "energy" }, price = 11, power = 22, draw = 15, heat = 2, weight = 5 },
		{ name = "Gyro", text = "Keeps it level, so even the big ones fire on the move.", price = 12, steady = true, draw = 5, weight = 6 },
		{ name = "Second Trigger", text = "Pull both. One more shot each turn, and longer to reload.", fits = { "fed", "spray" }, price = 13, pulls = 1, reload = 1, weight = 2 },
		{ name = "Flash Hider", text = "The first shot each turn adds no heat.", price = 10, cool_first = true, reach = -1, weight = 4 },
		{ name = "Shell Catcher", text = "A net on the side. It all adds up.", fits = { "fed" }, price = 8, scrap = 2, weight = 4 },
		{ name = "Ammo Locker", text = "Holds half as much again.", fits = { "fed", "spray" }, price = 9, ammo = 50, weight = 7 },
		{ name = "Spotlight", text = "Sees through smoke, and lights them up for the next shot.", price = 10, sees = true, mark = 25, draw = 5, weight = 3 },
		{ name = "Bagpipes", text = "Plays when it fires. Nobody it hits can march in time, or think of anything else.", rare = true, price = 18, slow = true, mark = 20, power = -10, armour = -10, weight = 6 },
	},
})
