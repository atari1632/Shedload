--!strict
local rules = require("../rules")

return rules.components({
	place = "load",
	list = {
		{ name = "High Explosive", word = "High-Explosive", text = "Bursts, and catches whatever is next to it.", fits = { "shells", "cannon" }, plain = true, price = 5, kind = "explosive", splash = 40, power = -25, heat = 1, weight = 3 },
		{ name = "Shaped Charge", word = "Shaped-Charge", text = "All of the bang in one direction.", fits = { "shells", "cannon" }, price = 11, kind = "explosive", pierce = 25, power = -5, heat = 3, weight = 4 },
		{ name = "Cluster", word = "Cluster", text = "Comes apart on the way down. Everybody gets some.", fits = { "shells", "cannon" }, price = 11, kind = "explosive", splash = 85, power = -40, heat = 1, weight = 5 },
		{ name = "Incendiary", word = "Incendiary", text = "Leaves the ground burning.", fits = { "shells", "gun" }, price = 9, kind = "chemical", fire = 1, power = -20, heat = 2, weight = 2 },
		{ name = "Smoke", word = "Smoke", text = "Nobody sees through it, and that includes you.", fits = { "shells", "cannon" }, price = 7, kind = "explosive", smoke = 3, power = -45, weight = 1 },
		{ name = "Concussion", word = "Concussion", text = "Rattles them so hard they forget how to walk.", fits = { "shells", "cannon" }, price = 11, kind = "explosive", shock = true, splash = 30, power = -35, weight = 3 },
		{ name = "Airburst", word = "Airburst", text = "Goes off overhead, so shields and cover don't come into it.", fits = { "shells", "cannon" }, price = 12, kind = "explosive", above = true, splash = 50, power = -35, reach = 1, weight = 4 },
	},
})
