--!strict
local rules = require("../rules")

return rules.components({
	place = "barrel",
	list = {
		{ name = "Standard Barrel", text = "Straight, which is most of the job.", sizes = { "medium" }, fits = { "gun", "tube" }, plain = true, price = 5, weight = 6 },
		{ name = "Short Barrel", word = "Short", text = "Handy up close, and easy to carry.", sizes = { "medium" }, fits = { "gun", "tube" }, price = 5, reach = -1, power = 8, weight = 3 },
		{ name = "Long Barrel", word = "Long", text = "Reaches right down the valley.", sizes = { "medium" }, fits = { "gun", "tube" }, price = 9, reach = 3, weight = 12 },
		{ name = "Twin Barrel", word = "Twin", text = "Twice the shots, and twice as long to feed it again.", sizes = { "medium" }, fits = { "gun", "tube" }, price = 12, barrels = 1, power = -15, reload = 1, weight = 10 },
		{ name = "Triple Barrel", word = "Triple", text = "Somebody said two was enough. You disagreed.", sizes = { "medium" }, fits = { "gun", "tube" }, price = 15, barrels = 2, power = -18, reload = 2, weight = 12, heat = -1 },
		{ name = "Ported Barrel", word = "Ported", text = "Full of holes, on purpose. Runs cool and hardly kicks.", sizes = { "medium" }, fits = { "gun", "tube" }, price = 8, power = -10, heat = -3, recoil = -1, weight = 6 },
		{ name = "Choked Barrel", word = "Choked", text = "Squeezes a blast tighter, so it carries.", sizes = { "medium" }, fits = { "scatter" }, price = 8, reach = 1, falloff = -12, power = -8, weight = 8 },
		{ name = "Flared Bell", word = "Bell-Mouthed", text = "Off a tuba. Turns any gun into a wide blast.", sizes = { "light", "medium" }, fits = { "straight" }, price = 9, shape = "cone", reach = -3, power = 15, weight = 5 },
		{ name = "Bent Barrel", word = "Bent", text = "Fires round one corner. Please don't look down it.", sizes = { "light", "medium" }, fits = { "gun" }, price = 12, shape = "corner", reach = -1, power = -25, weight = 7 },
	},
})
