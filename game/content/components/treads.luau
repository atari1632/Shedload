--!strict
local rules = require("../rules")

return rules.components({
	place = "tread",
	list = {
		{ name = "Solid Tyres", text = "Can't go flat. Never been round, either.", fits = { "wheels" }, plain = true, price = 3 },
		{ name = "Road Slicks", text = "Three more moves from a road. Hopeless on anything else.", fits = { "wheels" }, price = 9, road = 3, grip = -1 },
		{ name = "Mud Tyres", text = "Tractor treads. Mud and scrub hardly slow you.", fits = { "wheels" }, price = 9, grip = 2, road = -1, weight = 4 },
		{ name = "Paddle Tyres", text = "Scoops all the way round. As quick on water as off it, and not very quick off it.", fits = { "wheels" }, price = 13, floats = 2, speed = -1, weight = 3 },
		{ name = "Balloon Tyres", text = "They float. So does the mech, more or less, until something sharp turns up.", fits = { "wheels" }, price = 11, floats = 1, armour = -20 },
		{ name = "Spiked Tyres", text = "For ice, or for people you drive past.", fits = { "wheels" }, price = 11, spikes = 12, grip = 1, road = -2, weight = 5 },
		{ name = "Steel Links", text = "The ones it came with.", fits = { "tracks" }, plain = true, price = 3 },
		{ name = "Rubber Links", text = "Quiet, and kind to roads.", fits = { "tracks" }, price = 8, road = 1, unseen = 1, armour = -10 },
		{ name = "Wide Links", text = "Spreads the load, so there can be more of it.", fits = { "tracks" }, price = 9, carries = 18, weight = 8, armour = 5 },
		{ name = "Sawtooth Links", text = "Somebody took a grinder to them. Mind your feet.", fits = { "tracks" }, price = 11, spikes = 15, weight = 6 },
		{ name = "Swamp Links", text = "Hollow, and full of cork. They float.", fits = { "tracks" }, price = 11, floats = 1, carries = -18, armour = -10 },
		{ name = "Spiked Links", text = "Climbs a ledge like a cat up a curtain.", fits = { "tracks" }, price = 12, climbs = true, weight = 10 },
		{ name = "Pads", text = "Sofa cushions, mostly.", fits = { "legs" }, plain = true, price = 3 },
		{ name = "Claws", text = "Rakes whoever you step past.", fits = { "legs" }, price = 10, spikes = 12, weight = 5 },
		{ name = "Bog Shoes", text = "Tennis rackets, but bigger. They'll even cross water, if you don't stop to think.", fits = { "legs" }, price = 11, floats = 1, grip = 1, armour = -12, weight = 4 },
		{ name = "Spikes", text = "Tent pegs. Nothing shoves you far, and big guns kick less.", fits = { "legs" }, price = 8, braced = 2, weight = 5 },
		{ name = "Spring Heels", text = "One more move, and a sore spine.", fits = { "legs" }, price = 13, speed = 1, carries = -28 },
		{ name = "Magnet Feet", text = "Stuck to whatever you're standing on. Heavy, hard to shove and hard to hurt.", fits = { "legs" }, price = 11, braced = 1, armour = 35, weight = 12 },
	},
})
