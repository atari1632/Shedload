--!strict
local rules = require("../rules")

return rules.rival({
	name = "Warden",
	text = "A mech like yours, still under orders. Its parts can be wrecked.",
	armour = 190,
	keeps = 3,
	scrap = 12,
	mech = {
		chassis = { "Strider" },
		body = { "Hauler" },
		left = { "Autocannon", "Long Magazine" },
		right = { "Scattergun", "Clip" },
	},
})
