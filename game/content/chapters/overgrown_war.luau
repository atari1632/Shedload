--!strict
local rules = require("../rules")

return rules.chapter({
	name = "Overgrown War",
	text = "The war ended and nobody told the machines. Grass has grown over the rest of it.",
	maps = { "Cross", "Find", "Clear", "Warden" },
	cores = { 2, 3, 4, 6 },
})
