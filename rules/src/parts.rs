//! What a mech is made of, and what an enemy is. All plain numbers, read from the
//! scripts in `game/content`.

use crate::map::{Drive, Going};

/// The part of a mech that a hit strikes. An ordinary enemy only has a body.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Part {
    Body,
    Chassis,
    Left,
    Right,
    Roof,
}

/// How many parts there are.
pub const PARTS: usize = 5;

impl Part {
    pub const ALL: [Part; PARTS] = [Part::Body, Part::Chassis, Part::Left, Part::Right, Part::Roof];

    pub fn id(self) -> &'static str {
        ["body", "chassis", "left", "right", "roof"][self as usize]
    }

    pub fn find(id: &str) -> Option<Part> {
        Part::ALL.into_iter().find(|p| p.id() == id)
    }
}

/// Where on the body a weapon is.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Side {
    Left,
    Right,
    Roof,
}

/// How many weapons there can be.
pub const SIDES: usize = 3;

impl Side {
    pub const ALL: [Side; SIDES] = [Side::Left, Side::Right, Side::Roof];

    pub fn part(self) -> Part {
        match self {
            Side::Left => Part::Left,
            Side::Right => Part::Right,
            Side::Roof => Part::Roof,
        }
    }
}

/// The four kinds of damage. Armour can be better against one and worse against another.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum Damage {
    #[default]
    Ballistic,
    Explosive,
    Energy,
    /// Acid and fire.
    Chemical,
}

impl Damage {
    pub const ALL: [Damage; 4] = [Damage::Ballistic, Damage::Explosive, Damage::Energy, Damage::Chemical];

    pub fn id(self) -> &'static str {
        ["ballistic", "explosive", "energy", "chemical"][self as usize]
    }
}

/// The ways a weapon can be pointed, from the way its mech faces.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Arc {
    Ahead,
    /// Ahead, and to its own side.
    #[default]
    Side,
    /// Ahead, and to both sides.
    Wide,
    Every,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Shape {
    /// The next tile.
    Next,
    /// The three tiles across its front.
    Sweep,
    /// One tile, then three across, weaker further out.
    Cone,
    /// The first thing in a straight line.
    #[default]
    Line,
    /// Everything in a straight line.
    Beam,
    /// The first thing in all four straight lines at once.
    Cross,
    /// The first thing on the way to a chosen tile, ahead and then across.
    Corner,
    /// A chosen tile and the four beside it, from above.
    Lob,
    /// The four tiles around it. The attacker doesn't survive.
    Burst,
    /// Wherever the mech is when it lands, if it's in range and in sight. Enemies only.
    Track,
}

impl Shape {
    /// Whether it's something that flies straight, and can be dodged or sent back.
    pub fn straight(self) -> bool {
        matches!(self, Shape::Line | Shape::Beam | Shape::Cross | Shape::Corner)
    }
}

/// One attack, whoever makes it.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Attack {
    pub shape: Shape,
    pub kind: Damage,
    /// Done by each round.
    pub damage: i32,
    /// Rounds that land one after another each time it's made.
    pub rounds: i32,
    pub reach: i32,
    /// The closest a lob can land.
    pub near: i32,
    /// Damage lost for each tile further out in a cone.
    pub falloff: i32,
    /// Damage to the tiles beside where it lands.
    pub splash: i32,
    /// How many tiles it shoves what it hits. In a cone, only what's closest.
    pub push: i32,
    /// How many tiles it drags what it hits.
    pub pull: i32,
    /// How many more things in a line it hits after the first.
    pub through: i32,
    /// How many times it jumps from what it hits to the next nearest.
    pub chain: i32,
    /// Plating it ignores.
    pub pierce: i32,
    /// Extra damage to anything on the next tile.
    pub bayonet: i32,
    /// Acid it leaves on what it hits.
    pub acid: i32,
    /// Turns of flames, acid and smoke that it leaves on the ground.
    pub fire: i32,
    pub pool: i32,
    pub smoke: i32,
    /// Turns of web that it leaves there.
    pub web: i32,
    /// Ties what it hits to whoever did it, with this many tiles of line.
    pub tether: i32,
    /// How much more the next hits on it do this turn, in percent.
    pub mark: i32,
    /// Lays a mine that does its damage, and hits nothing itself.
    pub mines: bool,
    /// Fires to both sides too.
    pub split: bool,
    /// Comes down on what it hits, over any shield.
    pub above: bool,
    /// Keeps what it hits from moving, or halves its moves.
    pub shock: bool,
    pub slow: bool,
    /// Smoke doesn't stop it.
    pub sees: bool,
    /// What it hits doesn't wake up.
    pub quiet: bool,
    /// Who comes out of it, by their place in [`crate::Content::foes`].
    pub calls: Option<u8>,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Chassis {
    pub id: String,
    pub name: String,
    pub look: String,
    pub drive: Drive,
    pub speed: i32,
    /// Weight it carries before it slows down.
    pub capacity: i32,
    pub armour: i32,
    /// Makes mud, scrub and ledges cheaper to cross.
    pub grip: i32,
    /// As in [`Going`].
    pub floats: i32,
    pub climbs: bool,
    pub scrub: bool,
    /// More moves on a turn that starts on road.
    pub road: i32,
    /// Tiles taken off every shove and kick.
    pub braced: i32,
    /// Of the engine and everything else. The frame's own doesn't count.
    pub weight: i32,
    /// Heat it makes each turn, whatever it does.
    pub heat: i32,
    pub supply: i32,
    pub draw: i32,
    /// Turns as freely as legs do.
    pub free_turns: bool,
    /// Damage to each enemy it moves past, once a turn.
    pub spikes: i32,
    /// The ids of what it's made of, main one first.
    pub pieces: Vec<String>,
}

impl Chassis {
    pub fn going(&self) -> Going {
        let own = Going::from(self.drive);
        Going {
            drive: self.drive,
            grip: self.grip,
            floats: self.floats.max(own.floats),
            climbs: self.climbs || own.climbs,
            scrub: self.scrub || own.scrub,
            sure: self.grip > 0 || self.spikes > 0 || self.drive == Drive::Hover,
            leap: 0,
        }
    }
}

/// What a gadget does. Each has a button of its own.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Trick {
    /// More moves, but no shooting.
    Turbo,
    /// Over anything, and down hard beside somebody.
    Jump,
    Smoke,
    Mine,
    /// Mends whichever part needs it most.
    Mend,
    /// Drags somebody in, or the mech to something that won't move.
    Winch,
    Oil,
    /// Something for them to shoot at.
    Decoy,
    /// Takes the next of the damage.
    Dome,
    /// Switches off whoever is on the next tile.
    Pulse,
    /// Everything is loaded again.
    Overdrive,
    /// No heat.
    Flush,
    /// Stays put, whatever happens.
    Anchor,
    /// A charge, straight ahead.
    Ram,
}

impl Trick {
    /// Whether it has to be pointed at something.
    pub fn pointed(self) -> bool {
        matches!(self, Trick::Jump | Trick::Smoke | Trick::Mine | Trick::Winch | Trick::Decoy | Trick::Ram)
    }

    pub const ALL: [Trick; 14] = [
        Trick::Turbo,
        Trick::Jump,
        Trick::Smoke,
        Trick::Mine,
        Trick::Mend,
        Trick::Winch,
        Trick::Oil,
        Trick::Decoy,
        Trick::Dome,
        Trick::Pulse,
        Trick::Overdrive,
        Trick::Flush,
        Trick::Anchor,
        Trick::Ram,
    ];

    pub fn id(self) -> &'static str {
        ["turbo", "jump", "smoke", "mine", "mend", "winch", "oil", "decoy", "dome", "pulse", "overdrive", "flush", "anchor", "ram"][self as usize]
    }
}

/// How many gadgets there can be: on the nose, the back and the belly.
pub const GADGETS: usize = 3;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Gadget {
    pub id: String,
    pub name: String,
    pub trick: Trick,
    /// Moves, armour or damage, depending on what it does.
    pub power: i32,
    pub reach: i32,
    pub heat: i32,
    /// Turns before it can be used again.
    pub wait: i32,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Body {
    pub id: String,
    pub name: String,
    pub look: String,
    pub armour: i32,
    /// Heat lost at the end of each turn.
    pub cooling: i32,
    pub heat_limit: i32,
    /// Power for whatever draws it. Anything over it comes out as heat.
    pub supply: i32,
    pub weight: i32,
    /// The first shot of each turn adds no heat.
    pub cool_first: bool,
    /// Taken off the first hit on the body each turn.
    pub plate: i32,
    /// Taken off every round that hits any part.
    pub plating: i32,
    /// How much less of each kind of damage it takes, in percent. Below 0, it takes more.
    pub resist: [i32; 4],
    /// The same for whatever comes from ahead or behind, or hits a weapon.
    pub front: i32,
    pub rear: i32,
    pub guards: i32,
    pub draw: i32,
    /// Heat it makes each turn, whatever it does.
    pub heat: i32,
    /// Armour it puts back on itself each turn.
    pub mends: i32,
    /// Damage to anyone who hits it from the next tile.
    pub zaps: i32,
    /// Being bumped, shoved and dropped doesn't hurt.
    pub caged: bool,
    /// Nothing stops it moving, or slows it.
    pub insulated: bool,
    /// How much closer it can get before anybody wakes.
    pub unseen: i32,
    /// How much further off it picks things up.
    pub magnet: i32,
    /// Once a battle, what would have finished it doesn't.
    pub last_stand: bool,
    /// Percent off the cost of repairs.
    pub thrift: i32,
    /// Whether a light gun can go on top.
    pub roof: bool,
    /// On the nose, the back and the belly.
    pub gadgets: [Option<Gadget>; GADGETS],
    pub pieces: Vec<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Weapon {
    /// The id of its type.
    pub id: String,
    pub name: String,
    pub attack: Attack,
    /// Ways it can be pointed.
    pub arc: Arc,
    /// Shots it can take before it reloads, or 0 for any number.
    pub holds: i32,
    /// How many of those each shot uses. One for each barrel.
    pub uses: i32,
    /// Turns it waits to reload, once it's empty.
    pub reload: i32,
    /// Shots it can take in one turn.
    pub pulls: i32,
    /// Added by each shot.
    pub heat: i32,
    /// The first shot of each turn adds no heat.
    pub cool_first: bool,
    /// Tiles the mech is kicked back by a shot.
    pub recoil: i32,
    /// Can't be fired once the mech has moved.
    pub settles: bool,
    /// Power it draws.
    pub draw: i32,
    pub weight: i32,
    pub armour: i32,
    /// Scrap for each enemy it destroys.
    pub scrap: i32,
    /// What it's made of, by id.
    pub pieces: Vec<String>,
}

impl Weapon {
    /// Shots a turn, if it's fired whenever it can be.
    pub fn rate(&self) -> f64 {
        let pulls = f64::from(self.pulls);
        if self.holds == 0 {
            return pulls;
        }
        let shots = f64::from((self.holds + self.uses - 1) / self.uses);
        shots / ((shots / pulls).ceil() + f64::from(self.reload))
    }
}

/// A whole mech, ready to fight.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Rig {
    pub chassis: Chassis,
    pub body: Body,
    /// In the order of [`Side::ALL`].
    pub weapons: [Option<Weapon>; SIDES],
}

/// What a side with no working weapon can still do, so that a battle can always be won.
pub const RAM: Attack = Attack {
    shape: Shape::Next,
    kind: Damage::Ballistic,
    damage: 10,
    rounds: 1,
    reach: 1,
    push: 1,
    near: 0,
    falloff: 0,
    splash: 0,
    pull: 0,
    through: 0,
    chain: 0,
    pierce: 0,
    bayonet: 0,
    acid: 0,
    fire: 0,
    pool: 0,
    smoke: 0,
    web: 0,
    tether: 0,
    mark: 0,
    mines: false,
    split: false,
    above: false,
    shock: false,
    slow: false,
    sees: false,
    quiet: false,
    calls: None,
};

/// Every this much weight past what the chassis carries costs a move.
pub const OVERWEIGHT_STEP: i32 = 20;

impl Rig {
    pub fn weapon(&self, side: Side) -> Option<&Weapon> {
        self.weapons[side as usize].as_ref()
    }

    pub fn weight(&self) -> i32 {
        self.chassis.weight + self.body.weight + self.weapons.iter().flatten().map(|w| w.weight).sum::<i32>()
    }

    /// Moves each turn, after weight.
    pub fn speed(&self) -> i32 {
        let over = (self.weight() - self.chassis.capacity).max(0);
        (self.chassis.speed - (over + OVERWEIGHT_STEP - 1) / OVERWEIGHT_STEP).max(1)
    }

    pub fn draw(&self) -> i32 {
        self.chassis.draw + self.body.draw + self.weapons.iter().flatten().map(|w| w.draw).sum::<i32>()
    }

    pub fn supply(&self) -> i32 {
        self.chassis.supply + self.body.supply
    }

    /// Heat lost at the end of each turn, after what the engine and generator make. Below 0,
    /// it only gets hotter.
    pub fn cooling(&self) -> i32 {
        self.body.cooling - self.chassis.heat - self.body.heat - self.strain()
    }

    /// Heat it can't help making each turn, from drawing more power than it has.
    pub fn strain(&self) -> i32 {
        (self.draw() - self.supply()).max(0)
    }

    /// Full armour, in the order of [`Part::ALL`].
    pub fn armour(&self) -> [i32; PARTS] {
        let arm = |side| self.weapon(side).map_or(0, |w: &Weapon| w.armour);
        [self.body.armour, self.chassis.armour, arm(Side::Left), arm(Side::Right), arm(Side::Roof)]
    }
}

/// How an enemy behaves, beyond its numbers.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Nature {
    /// Never moves, and can't be moved.
    pub fixed: bool,
    /// Only there to be shot at. It never wakes, and has no attack.
    pub target: bool,
    /// Nothing gets through its front.
    pub shield: bool,
    /// Makes its attack when it's destroyed.
    pub bursts: bool,
    /// On the mech's side. It goes where it likes, and bites whoever it finds there.
    pub tame: bool,
    /// A tame one that only stands there, and gets shot at instead of the mech.
    pub bait: bool,
    /// Underground, where nothing can hurt it, except when it's about to strike.
    pub digs: bool,
    /// Goes for whatever has been dropped, and makes off with it.
    pub steals: bool,
    /// No gadget works this close to it.
    pub jams: i32,
    /// Armour it gives back each turn to whichever friend beside it needs it most.
    pub mends: i32,
    /// A bubble takes the first shot that hits it, every round of it. This is how many turns
    /// it takes to blow another.
    pub bubble: i32,
    /// Hops aside from the first straight shot of each turn, if there's room.
    pub dodges: bool,
    /// Sends a straight shot at its front back to whoever fired it.
    pub mirror: bool,
    /// Nothing that's fired hurts its friends within this many tiles. Its own kind aren't
    /// counted, and nor is the thing itself.
    pub covers: i32,
    /// The most that one round can take off it, or 0 for no such luck.
    pub padded: i32,
}

/// What a mission asks for when it doesn't mind who.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Class {
    /// Quick, and has to come close.
    Light,
    /// Shoots from a distance.
    Gun,
    /// Hard to hurt.
    Heavy,
    /// Bolted down.
    Fixed,
    /// Makes everybody else worse.
    Helper,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Foe {
    pub id: String,
    pub name: String,
    pub text: String,
    pub armour: i32,
    /// Taken off every round that hits it.
    pub plating: i32,
    /// How much less of each kind of damage it takes, in percent. Below 0, it takes more.
    pub resist: [i32; 4],
    pub speed: i32,
    pub drive: Drive,
    /// How far from the mech it likes to be.
    pub keeps: i32,
    pub nature: Nature,
    pub scrap: i32,
    /// An ordinary enemy's attack.
    pub attack: Option<Attack>,
    /// A few have another, and use the two by turns.
    pub second: Option<Attack>,
    /// An enemy that's a mech has one of these.
    pub rig: Option<Rig>,
    /// Or it's put together from whatever there is, differently every time.
    pub scavenged: bool,
    pub class: Option<Class>,
    /// How far into an area it starts to turn up, from 1.
    pub tier: i32,
    /// Where the components it carries go. Anywhere, if this is empty.
    pub drops: Vec<crate::Place>,
    /// The id of what it lets out every other turn, or nothing.
    pub hatches: String,
    /// The id of what it comes apart into when it's destroyed, and how many.
    pub splits: String,
    pub into: i32,
    /// The id of what it turns into, and how many turns that takes once it's awake.
    pub grows: String,
    pub grown: i32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Goal {
    /// Reach the far edge.
    Cross,
    /// Open every cache, then reach the far edge.
    Find,
    /// Beat every enemy.
    Clear,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Mission {
    pub id: String,
    /// The area it's in, by its place in [`crate::Content::areas`].
    pub area: usize,
    pub name: String,
    pub text: String,
    pub goal: Goal,
    pub length: i32,
    /// Groups of enemies, in the order they're met. Each enemy is any one of a few, by their
    /// places in [`crate::Content::foes`].
    pub groups: Vec<Vec<Vec<usize>>>,
    /// The turn from which hunters arrive, and who they are.
    pub alarm: i32,
    pub hunters: Vec<Vec<usize>>,
    /// Armour that every enemy has on top of its own, so that later maps keep up with the mech.
    pub tough: i32,
    /// How many caches there are to find.
    pub caches: i32,
    /// Scrap for finishing it.
    pub pay: i32,
    /// How many things can be picked from the salvage afterwards.
    pub picks: i32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Kind {
    Chassis,
    Body,
    Weapon,
}

impl Kind {
    pub const ALL: [Kind; 3] = [Kind::Chassis, Kind::Body, Kind::Weapon];

    pub fn id(self) -> &'static str {
        ["chassis", "body", "weapon"][self as usize]
    }

    pub fn find(id: &str) -> Option<Kind> {
        Kind::ALL.into_iter().find(|k| k.id() == id)
    }
}

impl Part {
    /// What goes there.
    pub fn kind(self) -> Kind {
        match self {
            Part::Chassis => Kind::Chassis,
            Part::Body => Kind::Body,
            _ => Kind::Weapon,
        }
    }
}

/// A stretch of country that a run takes place in.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Area {
    pub id: String,
    pub name: String,
    pub text: String,
    /// Missions, by their places in [`crate::Content::missions`].
    pub maps: Vec<usize>,
    /// Cores for finishing each map.
    pub cores: Vec<i32>,
    /// What the screens paint it with.
    pub biome: String,
    /// From 1 to 5, for the player to go by. Areas are listed in this order.
    pub danger: i32,
    /// Where it is on the world map, in the picture's own pixels.
    pub at: (i32, i32),
    /// The areas its roads come from, by their places in [`crate::Content::areas`]. Clearing
    /// any one of them opens it. With none, it's open from the start.
    pub from: Vec<usize>,
    /// How many areas have to be cleared before it opens, as well.
    pub needs: usize,
    /// Who lives there, by their places in [`crate::Content::foes`]. A mission that asks for
    /// "any light" gets one of these.
    pub roster: Vec<usize>,
    pub land: Land,
    /// How close the mech can come before a group notices it.
    pub sight: i32,
    /// What the weather adds to the mech's cooling, or takes off it.
    pub cooling: i32,
    pub twist: Twist,
}

/// What makes one area unlike any other, and asks for another sort of mech. Whatever comes
/// round every so many turns does so on each turn that divides by `every`.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Twist {
    #[default]
    None,
    /// The sea comes in over the low ground. Whoever lives there is used to it.
    Tide { every: i32, damage: i32 },
    /// No shot goes far, and whoever has nothing to hide behind is blown back.
    Storm { every: i32, reach: i32, blows: i32 },
    /// It rains acid on a mech that isn't under a tree.
    Rain { every: i32, acid: i32 },
    /// The road has fallen in. It takes a jump, or this many moves at the edge, or a long
    /// way round.
    Gap { run: i32 },
    /// It's all ice. A mech with no grip slides a tile whenever it stops, and can't pick which way.
    Ice,
    /// The mountain throws rocks, which burn where they land.
    Eruption { every: i32, rocks: i32, damage: i32, fire: i32 },
    /// Wires across the map, this many for each [`Land::ROWS`]. They hold whoever touches
    /// them while they're live.
    Wires { every: i32, lines: i32, damage: i32 },
    /// It's too dark to shoot any further than this.
    Dark { reach: i32 },
    /// Whatever kind of damage finished the last of them does this much less to the rest,
    /// in percent.
    Learns { less: i32 },
}

impl Twist {
    /// What it's called in an area's script.
    pub fn id(self) -> &'static str {
        match self {
            Twist::None => "",
            Twist::Tide { .. } => "tide",
            Twist::Storm { .. } => "storm",
            Twist::Rain { .. } => "rain",
            Twist::Gap { .. } => "gap",
            Twist::Ice => "ice",
            Twist::Eruption { .. } => "eruption",
            Twist::Wires { .. } => "wires",
            Twist::Dark { .. } => "dark",
            Twist::Learns { .. } => "learns",
        }
    }

    /// How often it comes round, in turns, or 0 if it's always there.
    pub fn every(self) -> i32 {
        match self {
            Twist::Tide { every, .. } | Twist::Storm { every, .. } | Twist::Rain { every, .. } | Twist::Eruption { every, .. } | Twist::Wires { every, .. } => every,
            _ => 0,
        }
    }

    /// Whether it comes round on some turn.
    pub fn due(self, turn: i32) -> bool {
        self.every() > 0 && turn % self.every() == 0
    }

    /// Its numbers by name, for the screens.
    pub fn numbers(self) -> Vec<(&'static str, i32)> {
        match self {
            Twist::None | Twist::Ice => Vec::new(),
            Twist::Tide { every, damage } => vec![("every", every), ("damage", damage)],
            Twist::Storm { every, reach, blows } => vec![("every", every), ("reach", reach), ("blows", blows)],
            Twist::Rain { every, acid } => vec![("every", every), ("acid", acid)],
            Twist::Gap { run } => vec![("run", run)],
            Twist::Eruption { every, rocks, damage, fire } => vec![("every", every), ("rocks", rocks), ("damage", damage), ("fire", fire)],
            Twist::Wires { every, lines, damage } => vec![("every", every), ("lines", lines), ("damage", damage)],
            Twist::Dark { reach } => vec![("reach", reach)],
            Twist::Learns { less } => vec![("less", less)],
        }
    }
}

/// What an area's maps are made of. Counts are for each [`Land::ROWS`] of a map's length.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Land {
    pub ponds: i32,
    pub mud: i32,
    pub hills: i32,
    /// Trees, scrub and rocks together.
    pub growth: i32,
    /// Straight runs of rock, to go round or hide behind.
    pub walls: i32,
    /// Maps in three that have a river.
    pub rivers: i32,
    /// How much of what grows is each: these are shares, not counts.
    pub trees: i32,
    pub scrub: i32,
    pub rocks: i32,
    /// Stretches of road in ten that are still whole.
    pub road: i32,
}

impl Land {
    pub const ROWS: i32 = 36;
}

/// Ordinary country.
impl Default for Land {
    fn default() -> Self {
        Land { ponds: 3, mud: 4, hills: 4, growth: 23, walls: 0, rivers: 2, trees: 3, scrub: 2, rocks: 1, road: 7 }
    }
}
