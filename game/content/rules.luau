--!strict
-- What each script can hold. The game never runs this file: it's here so Luau's checker
-- knows what belongs where, and as a reference. Every number is whole, and
-- not negative except in a mod.

export type Drive = "wheels" | "tracks" | "legs"

-- next:  the next tile
-- sweep: the three tiles across its front
-- cone:  one tile, then three across, losing `falloff` damage for each tile further out
-- line:  the first thing in a straight line
-- beam:  everything in a straight line
-- cross: the first thing in all four straight lines at once
-- lob:   a chosen tile and the four beside it, from above, no closer than `near`
-- burst: the four tiles around it, which destroys the attacker
-- track: wherever the mech is by then, if it's in range and nothing is in the way
--
-- "burst" and "track" are only for enemies.
export type Shape = "next" | "sweep" | "cone" | "line" | "beam" | "cross" | "lob" | "burst" | "track"

type Attack = {
	shape: Shape,
	damage: number,
	reach: number?, -- In tiles. Not for "next", "sweep" or "burst".
	near: number?, -- For "lob".
	falloff: number?, -- For "cone".
	splash: number?, -- For "lob": damage to the tiles beside it.
	push: number?, -- Tiles it shoves what it hits. In a cone, only what's closest.
	pull: number?, -- For "line": tiles it drags what it hits.
	through: number?, -- For "line": how many more things it hits after the first.
}

-- One dial. Turning it a step up costs `price` points, and a step down gives them back.
-- Up is always better for the mech, so a step up in weight, heat or reload is a step less.
export type Dial = {
	step: number, -- What each step changes the stat by.
	price: number,
	up: number?, -- How far it turns each way. 3 if it's left out.
	down: number?,
}

-- What every part has besides its own numbers.
type Make = {
	slots: number, -- For mods.
	price: number, -- In a workshop, in scrap.
	unlock: number?, -- In the garage, in cores. Left out, it's there from the start.
}

export type Chassis = Make & {
	name: string,
	text: string,
	drive: Drive,
	speed: number, -- Moves each turn.
	capacity: number, -- Weight it carries before it slows down.
	armour: number,
	dials: { speed: Dial?, capacity: Dial?, grip: Dial?, armour: Dial? },
}

export type Body = Make & {
	name: string,
	text: string,
	armour: number, -- Losing it ends the run.
	cooling: number, -- Heat lost at the end of each turn.
	heat_limit: number,
	weight: number,
	dials: { armour: Dial?, cooling: Dial?, heat_limit: Dial?, weight: Dial? },
}

export type Weapon = Attack & Make & {
	name: string,
	text: string,
	reload: number, -- Turns it waits after firing. 0 fires every turn.
	heat: number,
	weight: number,
	armour: number,
	dials: { firepower: Dial?, reload: Dial?, range: Dial?, heat: Dial?, weight: Dial? },
}

-- The numbers are added to the part's own, and can be negative.
export type Mod = {
	name: string,
	text: string,
	fits: "chassis" | "body" | "weapon",
	-- For a chassis:
	drives: { Drive }?, -- Which it fits. Left out, all of them.
	grip: number?, -- Makes mud, scrub and ledges cost this much less.
	spikes: number?, -- Damage to each enemy it moves past, once a turn.
	free_turns: boolean?,
	-- For a body:
	plate: number?, -- Taken off the first hit on the body each turn.
	cool_first: boolean?, -- The first shot of each turn adds no heat.
	-- For a weapon:
	shapes: { Shape }?, -- Which it fits. Left out, all of them.
	damage: number?,
	reach: number?,
	push: number?,
	through: number?, -- Only does anything for a "line".
	reload: number?,
	heat: number?,
	weight: number?,
	double: boolean?, -- Can fire twice in a turn before it reloads.
	swivel: boolean?, -- Can fire in every direction.
}

export type Enemy = Attack & {
	name: string,
	text: string,
	armour: number,
	keeps: number, -- How far from the mech it likes to be.
	scrap: number,
	drive: Drive,
	speed: number?,
	fixed: boolean?, -- Never moves, and can't be moved.
	shield: boolean?, -- Nothing gets through its front.
	bursts: boolean?, -- Makes its attack when it's destroyed.
}

-- An enemy that's a mech, from the names of its parts. `armour` is its body's.
export type Rival = {
	name: string,
	text: string,
	armour: number,
	keeps: number,
	scrap: number,
	mech: { chassis: string, body: string, left: string?, right: string? },
}

export type Mission = {
	name: string,
	text: string,
	goal: "cross" | "find" | "clear",
	length: number, -- Tiles from the start to the far edge.
	groups: { { string } }, -- Names of enemies, in the order they're met.
	alarm: number, -- The turn from which hunters arrive.
	hunters: { string }, -- They arrive in this order, over and over.
	tough: number?, -- Armour every enemy has on top of its own.
	caches: number?, -- For "find".
	pay: number, -- Scrap for finishing it.
	picks: number?, -- How much of the salvage can be taken afterwards. 1 if it's left out.
}

export type Chapter = {
	name: string,
	text: string,
	maps: { string }, -- Names of missions, in order.
	cores: { number }, -- For finishing each map.
}

local rules = {}

function rules.chassis(t: Chassis): Chassis
	return t
end

function rules.body(t: Body): Body
	return t
end

function rules.weapon(t: Weapon): Weapon
	return t
end

function rules.mod(t: Mod): Mod
	return t
end

function rules.enemy(t: Enemy): Enemy
	return t
end

function rules.rival(t: Rival): Rival
	return t
end

function rules.mission(t: Mission): Mission
	return t
end

function rules.chapter(t: Chapter): Chapter
	return t
end

return rules
