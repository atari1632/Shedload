--!strict
local rules = require("../rules")

return rules.area({
	name = "Overgrown War",
	text = "The war ended and nobody told the machines. Grass has grown over the rest of it.",
	biome = "grass",
	danger = 1,
	at = { x = 118, y = 292 },
	enemies = { "Husk Walker", "Gun Hound", "Mortar Cart", "Mine Crab", "Sentry Gun", "Shield Hauler", "Flame Dog", "Spitter", "Magpie", "Leaper", "Burrower", "Skiff", "Harpooner", "Minelayer", "Rocket Truck", "Lancer", "Arc Pylon", "Repair Drone", "Jammer", "Carrier", "Bulldozer", "Sniper Stilt" },
	maps = { "Cross", "Find", "Clear", "Warden" },
	cores = { 2, 3, 4, 6 },
})
