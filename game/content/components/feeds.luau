--!strict
local rules = require("../rules")

return rules.components({
	place = "feed",
	list = {
		{ name = "Box Magazine", text = "Three shots, then swap it.", sizes = { "light", "medium" }, fits = { "fed" }, plain = true, price = 4, holds = 3, reload = 1, weight = 5 },
		{ name = "Single Shot", word = "Single-Shot", text = "One at a time, packed as full as it'll go.", fits = { "fed" }, plain = true, price = 4, holds = 1, reload = 1, power = 20, weight = 1 },
		{ name = "Clip", word = "Clip-Fed", text = "Two shots, and there's nothing to it.", sizes = { "light", "medium" }, fits = { "fed" }, price = 4, holds = 2, reload = 1, power = 8, weight = 2 },
		{ name = "Long Magazine", word = "Long-Mag", text = "Sticks out underneath and catches on everything.", sizes = { "light", "medium" }, fits = { "fed" }, price = 7, holds = 5, reload = 2, weight = 8 },
		{ name = "Drum", word = "Drum-Fed", text = "Keeps going when they think you've stopped.", sizes = { "light", "medium" }, fits = { "fed" }, price = 9, holds = 8, reload = 3, weight = 13 },
		{ name = "Belt", word = "Belt-Fed", text = "Never stops, as long as somebody keeps the heat down.", sizes = { "light", "medium" }, fits = { "fed" }, price = 12, endless = true, power = -8, heat = 1, weight = 18 },
		{ name = "Twin Belt", word = "Twin-Belt", text = "Fires twice a turn, for ever. Bring a second radiator.", sizes = { "medium", "heavy" }, fits = { "fed" }, price = 18, endless = true, pulls = 1, power = -35, weight = 26 },
		{ name = "Revolver", word = "Revolving", text = "Fire twice in a turn, twice over. Then count to two.", sizes = { "light", "medium" }, fits = { "fed" }, price = 10, holds = 4, pulls = 1, reload = 2, power = -12, weight = 9 },
		{ name = "Autoloader", word = "Autoloading", text = "A robot arm that does nothing else, and takes it seriously.", sizes = { "medium", "heavy" }, fits = { "fed" }, price = 16, holds = 4, reload = 1, draw = 10, weight = 20 },
		{ name = "Hopper", word = "Hopper-Fed", text = "Tip them in the top. They come out slower than they went in.", fits = { "shells", "lob" }, price = 8, holds = 5, reload = 1, reach = -2, weight = 10 },
		{ name = "Battery", text = "Always there.", fits = { "energy" }, plain = true, price = 5, endless = true, draw = 10, weight = 7 },
		{ name = "Capacitor", word = "Capacitor", text = "Saves it all up for one good one.", fits = { "energy" }, price = 10, holds = 1, reload = 1, power = 75, heat = 10, draw = 5, weight = 8 },
		{ name = "Overcharger", word = "Overcharged", text = "Two shots a turn, and a smell of burning.", fits = { "energy" }, price = 14, holds = 4, pulls = 1, reload = 1, power = -15, draw = 20, weight = 11 },
		{ name = "Tank", text = "Sloshes about a bit.", fits = { "spray" }, plain = true, price = 4, holds = 3, reload = 1, weight = 8 },
		{ name = "Pressure Tank", word = "Pressurised", text = "Hisses. Don't drop it.", fits = { "spray" }, price = 8, holds = 2, reload = 1, reach = 1, power = 12, armour = -15, weight = 9 },
		{ name = "Motor", text = "Off a washing machine.", fits = { "contact" }, plain = true, price = 5, endless = true, draw = 10, weight = 6 },
		{ name = "Flywheel", word = "Flywheel", text = "Takes a turn to wind up, and it's worth it.", fits = { "contact" }, price = 10, holds = 1, reload = 1, power = 85, push = 1, weight = 14 },
	},
})
