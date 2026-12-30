--!strict
-- What each script can hold. The game never runs this file: it's here so Luau's checker
-- knows what belongs where, and as a reference. Every number is whole and not negative.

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
}

export type Chassis = {
	name: string,
	text: string,
	drive: Drive,
	speed: number, -- Moves each turn.
	capacity: number, -- Weight it carries before it slows down.
	armour: number,
}

export type Body = {
	name: string,
	text: string,
	armour: number, -- Losing it ends the run.
	cooling: number, -- Heat lost at the end of each turn.
	heat_limit: number,
	weight: number,
}

export type Weapon = Attack & {
	name: string,
	text: string,
	reload: number, -- Turns it waits after firing. 0 fires every turn.
	heat: number,
	weight: number,
	armour: number,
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
	goal: "cross" | "clear",
	length: number, -- Tiles from the start to the far edge.
	groups: { { string } }, -- Names of enemies, in the order they're met.
	alarm: number, -- The turn from which hunters arrive.
	hunters: { string }, -- They arrive in this order, over and over.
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

function rules.enemy(t: Enemy): Enemy
	return t
end

function rules.rival(t: Rival): Rival
	return t
end

function rules.mission(t: Mission): Mission
	return t
end

return rules
