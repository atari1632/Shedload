--!strict
-- What each script can hold. The game never runs this file: it's here so Luau's checker
-- knows what belongs where, and as a reference. Every number is whole, and
-- only a component's can be negative.

-- wheels: more moves from a road, slow in mud, and stopped by scrub and ledges
-- tracks: mud and scrub are nothing, but turning costs a move, and ledges stop them
-- legs:   turn for nothing, and climb
-- hover:  over water and mud, but not up a ledge
-- air:    over anything, but only for enemies
export type Drive = "wheels" | "tracks" | "legs" | "hover" | "air"

-- What a gadget does. `damage` is the moves it adds, the armour it mends or takes, the turns
-- it lasts or the damage it does. `reload` is the turns before it can be used again.
export type Trick =
	"turbo" | "jump" | "smoke" | "mine" | "mend" | "winch" | "oil"
	| "decoy" | "dome" | "pulse" | "overdrive" | "flush" | "anchor" | "ram"

-- next:   the next tile
-- sweep:  the three tiles across its front
-- cone:   one tile, then three across, losing damage for each tile further out
-- line:   the first thing in a straight line
-- beam:   everything in a straight line
-- cross:  the first thing in all four straight lines at once
-- corner: the first thing on the way to a chosen tile, ahead and then across
-- lob:    a chosen tile and the four beside it, from above, no closer than `near`
-- burst:  the four tiles around it, which destroys the attacker
-- track:  wherever the mech is by then, if it's in range and nothing is in the way
--
-- "burst" and "track" are only for enemies.
export type Shape = "next" | "sweep" | "cone" | "line" | "beam" | "cross" | "corner" | "lob" | "burst" | "track"

export type Damage = "ballistic" | "explosive" | "energy" | "chemical"

export type Size = "light" | "medium" | "heavy"

-- Where a weapon can be pointed: ahead, ahead and to its own side, ahead and to both
-- sides, or anywhere.
export type Arc = "ahead" | "side" | "wide" | "every"

-- Where a component goes. "type", "chassis" and "body" are the main ones, that everything
-- else on a part is fitted around.
export type Place =
	"type" | "load" | "barrel" | "lens" | "nozzle" | "head" | "calibre" | "feed" | "mount" | "extra"
	| "chassis" | "tread" | "engine" | "springs"
	| "body" | "plating" | "layer" | "cooling" | "power" | "system"
	| "nose" | "back" | "belly" -- One gadget each.

-- Each number is added to those of everything else on the same part, so most can be
-- negative. A percentage is written as a whole number.
export type Component = {
	name: string,
	text: string,
	price: number, -- In a workshop, in scrap.
	plain: boolean?, -- There's always another one of these.
	rare: boolean?, -- Never for sale. Only found on an enemy, now and then.
	sizes: { Size }?, -- The sizes it fits. Left out, all of them. A type has exactly one.
	fits: { string }?, -- It fits any main component with one of these tags. Left out, all of them.
	word: string?, -- What it adds to the name of a weapon.
	look: string?, -- The picture it uses on a mech, if it isn't its own name.
	shape: Shape?, -- Changes how the weapon reaches. A barrel beats a load, and a load beats a type.
	kind: Damage?,
	arc: Arc?,
	calls: string?, -- For "lob": the name of the ally it fires.

	-- For a main component:
	tags: { string }?, -- What it counts as. An extra uses it to be a "sleeve" or a "collar". A body with "roof" takes a light gun there.
	takes: { Place }?, -- The other places it has.
	drive: Drive?, -- For a chassis.
	does: Trick?, -- For a gadget.

	-- For a weapon:
	damage: number?, -- Done by each round.
	power: number?, -- Percent more damage.
	rounds: number?, -- Fired by one shot, one after another.
	barrels: number?, -- Extra ones. Each fires all the rounds again, and uses up another shot.
	pulls: number?, -- Extra shots in one turn.
	holds: number?, -- Shots before it reloads.
	ammo: number?, -- Percent more shots before it reloads.
	endless: boolean?, -- Never reloads.
	reload: number?, -- Turns it takes.
	heat: number?, -- From each round.
	warmth: number?, -- Percent more heat.
	cool_first: boolean?, -- The first shot of each turn adds no heat. Also for a body.
	reach: number?, -- In tiles. "next" and "sweep" don't use it, and a cone stops at 5.
	near: number?, -- For "lob".
	splash: number?, -- Percent of its damage that the tiles beside it take. For "lob", "line" and "corner".
	falloff: number?, -- Percent more damage a cone loses for each tile out, on top of 25.
	push: number?, -- Tiles it shoves what it hits. In a cone, only what's closest.
	pull: number?, -- For "line": tiles it drags what it hits.
	through: number?, -- For "line": how many more things it hits after the first.
	chain: number?, -- Times it jumps from what it hits to the next nearest.
	split: boolean?, -- For "line" and "beam": fires to both sides too.
	pierce: number?, -- Plating it ignores.
	above: boolean?, -- Comes down on what it hits, over any shield.
	acid: number?, -- Left on what it hits. It eats that much armour each turn, and halves.
	fire: number?, -- Turns of flames it leaves on the ground.
	pool: number?, -- Turns of acid it leaves on the ground.
	smoke: number?, -- Turns of smoke it leaves.
	mines: boolean?, -- Lays a mine that does its damage, and hits nothing itself.
	shock: boolean?, -- What it hits can't move next turn.
	slow: boolean?, -- What it hits only gets half its moves next turn.
	mark: number?, -- Percent more damage it takes from anything else this turn.
	bayonet: number?, -- Extra damage to whatever is on the next tile.
	sees: boolean?, -- Smoke doesn't stop it, and neither do the dark or a storm.
	quiet: boolean?, -- What it hits doesn't wake up.
	recoil: number?, -- Tiles it kicks the mech back.
	settles: boolean?, -- Can't be fired once the mech has moved.
	steady: boolean?, -- Lets one that settles fire after all.
	draw: number?, -- Power it uses.
	scrap: number?, -- For each enemy it destroys.

	-- For anything. `power`, `ammo`, `reach`, `sees`, `reload`, `mark`, `warmth`, `recoil`, `steady`
	-- and `quiet` do the same for every weapon if they're on a body.
	weight: number?,
	armour: number?,
	supply: number?, -- Power it gives. Drawing more than that comes out as heat.
	idle: number?, -- Heat it makes each turn, whatever it does.
	unseen: number?, -- Tiles closer it gets before anybody wakes.

	-- For a chassis:
	speed: number?, -- Moves each turn.
	carries: number?, -- Weight it takes before it slows down.
	grip: number?, -- Makes mud, scrub and ledges cost this much less.
	spikes: number?, -- Damage to each enemy it moves past, once a turn.
	free_turns: boolean?,
	floats: number?, -- 1 crosses water slowly, and 2 as fast as land.
	climbs: boolean?, -- Goes up ledges. Legs always do.
	scrub: boolean?, -- Wheels that go through scrub. Everything else always does.
	road: number?, -- More moves on a turn that starts on road.
	braced: number?, -- Tiles less that it's shoved, or kicked back by its own guns.

	-- For a body:
	cooling: number?, -- Heat lost at the end of each turn.
	heat_limit: number?,
	plate: number?, -- Taken off the first hit on the body each turn.
	plating: number?, -- Taken off every round that hits any part.
	ballistic: number?, -- Percent less of each kind of damage.
	explosive: number?,
	energy: number?,
	chemical: number?,
	front: number?, -- Percent less from whatever comes from ahead, or from behind.
	rear: number?,
	guards: number?, -- Percent less when a weapon is hit.
	mends: number?, -- Armour it puts back on itself each turn.
	zaps: number?, -- Damage to whoever hits it from the next tile.
	caged: boolean?, -- Being knocked into things and falling don't hurt.
	insulated: boolean?, -- Nothing stops it moving, or slows it.
	magnet: number?, -- Tiles further off that it picks things up.
	last_stand: boolean?, -- Once a battle, it survives what would have finished it.
	thrift: number?, -- Percent off the cost of repairs.
}

export type Components = { place: Place, list: { Component } }

type Attack = {
	shape: Shape,
	kind: Damage?, -- "ballistic" if it's left out.
	damage: number,
	rounds: number?, -- How many times it does it. 1 if it's left out.
	reach: number?, -- In tiles. Not for "next", "sweep" or "burst".
	near: number?, -- For "lob".
	falloff: number?, -- For "cone": damage lost for each tile further out.
	splash: number?, -- For "lob" and "line": damage to the tiles beside it.
	-- These all work as they do for a component.
	push: number?,
	pull: number?,
	through: number?,
	pierce: number?,
	acid: number?,
	fire: number?,
	pool: number?,
	smoke: number?,
	shock: boolean?,
	slow: boolean?,
	above: boolean?,
	web: number?, -- Turns of web it leaves. The mech stops in one, and getting out takes all its moves.
	tether: number?, -- For "next" and "line": ties the mech to it, with this many tiles of line.
	sees: boolean?, -- Smoke and the dark don't stop it.
}

-- What a mission asks for with, say, "any light": something quick that comes close, one
-- that shoots, one that's hard to hurt, one that's bolted down, or one that helps the rest.
export type Class = "light" | "gun" | "heavy" | "fixed" | "helper"

type Somebody = {
	name: string,
	text: string,
	class: Class?,
	tier: number?, -- Only turns up as "any" on missions of this tier or later. 1 if it's left out.
	armour: number,
	plating: number?, -- Taken off every round that hits it.
	-- Percent less of each kind of damage it takes. Below 0, it takes more.
	resist: { ballistic: number?, explosive: number?, energy: number?, chemical: number? }?,
	keeps: number, -- How far from the mech it likes to be.
	scrap: number, -- One that's worth nothing never carries anything either.
	drops: { Place }?, -- Where the components it may carry go. Anywhere, if it's left out.
	drive: Drive,
	speed: number?,
	fixed: boolean?, -- Never moves, and can't be moved.
	shield: boolean?, -- Nothing gets through its front.
	bursts: boolean?, -- Makes its attack when it's destroyed.
	digs: boolean?, -- Can't be hit, except when it's about to strike.
	hatches: string?, -- The name of an enemy it lets out every other turn, up to three.
	jams: number?, -- No gadget works within this many tiles of it.
	bubble: number?, -- A bubble takes the first shot that hits it. Turns until there's another one.
	dodges: boolean?, -- Hops aside from the first straight shot each turn, if there's room.
	mirror: boolean?, -- Sends a straight shot at its front back to whoever fired it.
	covers: number?, -- Nothing that's fired hurts its friends within this many tiles.
	padded: number?, -- The most that one round can take off it.
	splits: string?, -- The name of what it comes apart into when it's destroyed.
	into: number?, -- How many of them.
	grows: string?, -- The name of what it turns into.
	grown: number?, -- How many turns that takes, once it's awake.
}

export type Enemy = Attack & Somebody & {
	mines: boolean?, -- For "lob": leaves a mine.
	second: Attack?, -- Another attack. It uses the two by turns, or whichever can reach.
}

-- An enemy with no attack, which does something for the others.
export type Helper = Somebody & {
	steals: boolean?, -- Goes for whatever has been dropped.
	mends: number?, -- Armour it gives a friend beside it each turn.
}

-- Somebody on the mech's side, that a weapon lets out. It goes for whoever it can reach.
export type Ally = Attack & {
	name: string,
	text: string,
	armour: number,
	drive: Drive,
	speed: number,
}

-- Something on the mech's side that only stands there, to be shot at.
export type Bait = { name: string, text: string, armour: number, bait: boolean }

-- Something on the test range. It only stands there.
export type Target = {
	name: string,
	text: string,
	armour: number,
	plating: number?,
}

-- An enemy that's a mech, from the names of its components, main ones first. Something
-- plain goes wherever nothing is named. Without `mech`, it's put together from whatever
-- there is, and is never the same twice. `armour` is its body's.
export type Rival = {
	name: string,
	text: string,
	armour: number,
	keeps: number,
	scrap: number,
	mech: { chassis: { string }, body: { string }, left: { string }?, right: { string }?, roof: { string }? }?,
}

-- What a new garage has, by name.
export type Start = { pieces: { string } }

export type Mission = {
	name: string,
	text: string,
	goal: "cross" | "find" | "clear",
	length: number, -- Tiles from the start to the far edge.
	groups: { { string } }, -- Names of enemies, or "any light" and so on, in the order they're met.
	tier: number?, -- How far on it is. See `Enemy`. 1 if it's left out.
	alarm: number, -- The turn from which hunters arrive.
	hunters: { string }, -- They arrive in this order, over and over.
	tough: number?, -- Armour every enemy has on top of its own.
	caches: number?, -- For "find".
	pay: number, -- Scrap for finishing it.
	picks: number?, -- How much of the salvage can be taken afterwards. 1 if it's left out.
}

-- What an area's maps are made of. The counts are for every 36 tiles of a map's length.
-- Whatever is left out is as it is in the Overgrown War, which is the number given here.
export type Land = {
	ponds: number?, -- 3
	mud: number?, -- 4
	hills: number?, -- 4
	growth: number?, -- 23: trees, scrub and rocks together
	walls: number?, -- 0: straight runs of rock
	rivers: number?, -- 2: how many maps in three have one
	trees: number?, -- 3: these three are shares of the growth
	scrub: number?, -- 2
	rocks: number?, -- 1
	road: number?, -- 7: how much of the road is whole, out of ten
}

-- What makes an area unlike the others. Anything with an `every` comes round at the end of
-- each turn that divides by it. All of them leave the enemies alone, except a storm, wires and
-- an eruption.
export type Twist =
	{ kind: "tide", every: number, damage: number } -- Salt water, for a mech on low ground that can't float.
	| { kind: "storm", every: number, reach: number, blows: number } -- Nothing shoots further than `reach`, and everybody in the open is blown back.
	| { kind: "rain", every: number, acid: number } -- On every part of a mech that isn't beside a tree.
	| { kind: "gap", run: number } -- The road has fallen in twice. Leaping it takes `run` moves.
	| { kind: "ice" } -- Every move ends with a slide of one tile, any way at all, for a mech without grip or spikes that can't hover.
	| { kind: "eruption", every: number, rocks: number, damage: number, fire: number } -- One lands where the mech is.
	| { kind: "wires", every: number, lines: number, damage: number } -- They shock whoever is under one. `lines` is for every 36 tiles.
	| { kind: "dark", reach: number } -- Nothing shoots further than this.
	| { kind: "learns", less: number } -- Percent less from whatever kind of damage finished the last enemy.

export type Area = {
	name: string,
	text: string,
	biome: string, -- What it's painted with. The names are in `biome.gd`.
	danger: number, -- From 1 to 5. The least dangerous is where a new game starts.
	at: { x: number, y: number }, -- Where it is on the world map, in the picture's pixels.
	from: { string }?, -- Names of areas. Clearing any one of them opens this one.
	needs: number?, -- How many areas have to be cleared as well, whichever they are.
	enemies: { string }, -- Who lives there. "any light" in one of its missions is one of these.
	land: Land?,
	sight: number?, -- How close the mech can come before a group notices it. 9 if it's left out.
	cooling: number?, -- Added to the mech's cooling. Below 0, it's a hot place.
	twist: Twist?,
	maps: { string }, -- Names of missions, in order.
	cores: { number }, -- For finishing each map.
}

local rules = {}

function rules.components(t: Components): Components
	return t
end

function rules.start(t: Start): Start
	return t
end

function rules.enemy(t: Enemy): Enemy
	return t
end

function rules.helper(t: Helper): Helper
	return t
end

function rules.ally(t: Ally): Ally
	return t
end

function rules.bait(t: Bait): Bait
	return t
end

function rules.rival(t: Rival): Rival
	return t
end

function rules.target(t: Target): Target
	return t
end

function rules.mission(t: Mission): Mission
	return t
end

function rules.area(t: Area): Area
	return t
end

return rules
