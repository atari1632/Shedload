--!strict
local rules = require("../rules")

return rules.components({
	place = "chassis",
	list = {
		{ name = "Strider", look = "legs", text = "Turns for nothing and climbs ledges. Slow in mud.", plain = true, price = 20, tags = { "legs" }, takes = { "tread", "engine", "springs" }, drive = "legs", speed = 2, carries = 125, armour = 80 },
		{ name = "Backjoint", text = "Knees on backwards. Quick, and thin in the shin.", price = 24, tags = { "legs" }, takes = { "tread", "engine", "springs" }, drive = "legs", speed = 3, carries = 100, armour = 60 },
		{ name = "Four-Legs", text = "Stands like a table, and carries like one.", price = 26, tags = { "legs" }, takes = { "tread", "engine", "springs" }, drive = "legs", speed = 1, carries = 155, armour = 90, braced = 1 },
		{ name = "Spider", text = "Walks over mud, scrub and ledges as if they weren't there. Hollow legs.", price = 26, tags = { "legs" }, takes = { "tread", "engine", "springs" }, drive = "legs", speed = 2, carries = 110, armour = 55, grip = 1 },
		{ name = "Four-Wheeler", look = "wheels", text = "Fast, and faster on road. Bogs down in mud, and can't climb.", plain = true, price = 20, tags = { "wheels" }, takes = { "tread", "engine", "springs" }, drive = "wheels", speed = 3, carries = 115, armour = 75, road = 2 },
		{ name = "Six-Wheeler", text = "Two more to go flat. Carries a lot, and isn't in a hurry about it.", price = 25, tags = { "wheels" }, takes = { "tread", "engine", "springs" }, drive = "wheels", speed = 2, carries = 146, armour = 95, road = 2 },
		{ name = "Big Wheels", text = "Off a quarry truck. Rolls over scrub, and most opinions.", price = 26, tags = { "wheels" }, takes = { "tread", "engine", "springs" }, drive = "wheels", speed = 2, carries = 130, armour = 90, road = 1, scrub = true, grip = 1 },
		{ name = "Trike", text = "Very fast. Very small. Don't corner.", price = 24, tags = { "wheels" }, takes = { "tread", "engine", "springs" }, drive = "wheels", speed = 4, carries = 85, armour = 45, road = 2 },
		{ name = "Crawler", look = "tracks", text = "Strong. Ignores mud and crushes scrub, but turning costs a move.", plain = true, price = 20, tags = { "tracks" }, takes = { "tread", "engine", "springs" }, drive = "tracks", speed = 2, carries = 160, armour = 110 },
		{ name = "Quad Tracks", text = "Four short tracks where there used to be two long ones.", price = 26, tags = { "tracks" }, takes = { "tread", "engine", "springs" }, drive = "tracks", speed = 3, carries = 140, armour = 80 },
		{ name = "Half-Track", text = "Wheels to steer and tracks to push. Turns for nothing, and likes a road.", price = 25, tags = { "tracks" }, takes = { "tread", "engine", "springs" }, drive = "tracks", speed = 2, carries = 114, armour = 75, road = 2, free_turns = true },
		{ name = "Hover Skirt", text = "Goes over water and mud alike. A ledge is another matter, and so is a pin.", price = 28, tags = { "hover" }, takes = { "engine" }, drive = "hover", speed = 3, carries = 105, armour = 45 },
		{ name = "The Lads", look = "lads", text = "Five of them, and none too happy about it. They'll carry it anywhere, mud and all, but not for long under fire. You can buy them boots.", rare = true, price = 26, tags = { "legs" }, takes = { "tread" }, drive = "legs", speed = 5, carries = 100, armour = 55, grip = 2 },
	},
})
