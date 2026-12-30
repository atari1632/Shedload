--!strict
-- What's in the bins of a new garage, besides the plain things that never run out. Enough
-- for a few very different machines, and to make you want the rest.

local rules = require("../rules")

return rules.start({
	pieces = {
		-- Guns
		"Rotary Gun", "Grenade Thrower", "Acid Sprayer", "Flamethrower", "Drill",
		"Drainpipe", "Twin Light Barrel", "Long Barrel", "Short Barrel", "Flared Bell", "Bent Barrel",
		"12 mm", "30 mm",
		"Clip", "Drum", "Belt", "Pressure Tank",
		"Armour-Piercing", "Buckshot", "Incendiary", "Blue Crystal", "Ripper Chain", "Wide Focus", "Jet Nozzle",
		"Swivel Mount", "Shoulder Brace", "Sleeve Adapter", "Bayonet",
		-- Whatever it stands on
		"Trike", "Balloon Tyres", "Mud Tyres", "Claws", "Rubber Links", "Tractor", "Coil Springs",
		-- And whatever is on top
		"Gunship", "Welded Plate", "Tin Sheet", "Heat Shield", "Fan", "Alternator", "Toolbox",
		"Ram Plate", "Turbo", "Decoy", "Smoke Launcher",
	},
})
