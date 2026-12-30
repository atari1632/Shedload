--!strict
local rules = require("../rules")

return rules.rival({
	name = "Warden",
	text = "A mech like yours, still under orders. Its parts can be wrecked.",
	armour = 22,
	keeps = 3,
	scrap = 12,
	mech = { chassis = "Legs", body = "Hauler", left = "Autocannon", right = "Shotgun" },
})
