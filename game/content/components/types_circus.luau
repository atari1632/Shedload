--!strict
local rules = require("../rules")

return rules.components({
	place = "type",
	list = {
		{
			name = "Lion Cannon",
			text = "Fires a lion, which then does as it pleases. Three can be out at once, and don't let them run out of enemies.",
			sizes = { "heavy" },
			tags = { "lob", "fed", "circus" },
			takes = { "feed", "mount", "extra" },
			rare = true,
			price = 40,
			shape = "lob",
			kind = "ballistic",
			calls = "Lion",
			damage = 20,
			rounds = 1,
			reach = 5,
			near = 2,
			reload = 2,
			heat = 15,
			recoil = 1,
			weight = 36,
			armour = 55,
		},
	},
})
