--!strict
local rules = require("../rules")

return rules.components({
	place = "belly",
	list = {
		{ name = "Jump Jets", text = "Up to three tiles, over anything, and down hard next to somebody.", price = 16, does = "jump", damage = 10, reach = 3, reload = 4, heat = 36, weight = 17 },
		{ name = "Anchor Spikes", text = "You can't move this turn, but nothing shifts you, everything hurts less, and the big guns fire even if you've moved.", price = 10, does = "anchor", reload = 0, weight = 9 },
		{ name = "Shield Dome", text = "Takes the next 40 damage this turn.", price = 17, does = "dome", damage = 40, reload = 3, draw = 18, weight = 8 },
		{ name = "Decoy", text = "A cardboard mech with a lamp in it. Whoever is nearer to it than to you shoots at it.", price = 13, does = "decoy", reach = 3, reload = 4, weight = 6 },
	},
})
