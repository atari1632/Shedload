//! What a mech is made of, and what an enemy is. All plain numbers, read from the
//! scripts in `game/content`.

use crate::map::Drive;
use crate::tuning::DialSpec;

/// The part of a mech that a hit strikes. An ordinary enemy only has a body.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Part {
    Body,
    Chassis,
    Left,
    Right,
}

impl Part {
    pub const ALL: [Part; 4] = [Part::Body, Part::Chassis, Part::Left, Part::Right];

    pub fn id(self) -> &'static str {
        ["body", "chassis", "left", "right"][self as usize]
    }

    pub fn find(id: &str) -> Option<Part> {
        Part::ALL.into_iter().find(|p| p.id() == id)
    }
}

/// Which side of the body a weapon is on.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Side {
    Left,
    Right,
}

impl Side {
    pub const BOTH: [Side; 2] = [Side::Left, Side::Right];

    pub fn part(self) -> Part {
        match self {
            Side::Left => Part::Left,
            Side::Right => Part::Right,
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Shape {
    /// The next tile.
    Next,
    /// The three tiles across its front.
    Sweep,
    /// One tile, then three across, weaker further out.
    Cone,
    /// The first thing in a straight line.
    Line,
    /// Everything in a straight line.
    Beam,
    /// The first thing in all four straight lines at once.
    Cross,
    /// A chosen tile and the four beside it, from above.
    Lob,
    /// The four tiles around it. The attacker doesn't survive.
    Burst,
    /// Wherever the mech is when it lands, if it's in range and in sight. Enemies only.
    Track,
}

/// One attack, whoever makes it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Attack {
    pub shape: Shape,
    pub damage: i32,
    pub reach: i32,
    /// The closest a lob can land.
    pub near: i32,
    /// Damage lost for each tile further out in a cone.
    pub falloff: i32,
    /// Damage to the tiles beside a lob.
    pub splash: i32,
    /// How many tiles it shoves what it hits. In a cone, only what's closest.
    pub push: i32,
    /// How many tiles it drags what it hits.
    pub pull: i32,
    /// How many more things in a line it hits after the first.
    pub through: i32,
}

/// What every part has besides its numbers.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Make {
    /// The dials that can be turned, in the order of [`crate::Dial`].
    pub dials: Vec<DialSpec>,
    /// How many mods fit in it.
    pub slots: i32,
    /// What it costs in a workshop, in scrap.
    pub price: i32,
    /// What it costs to unlock in the garage, in cores. 0 is there from the start.
    pub unlock: i32,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Chassis {
    pub id: String,
    pub name: String,
    pub text: String,
    pub drive: Drive,
    pub speed: i32,
    /// Weight it carries before it slows down.
    pub capacity: i32,
    pub armour: i32,
    /// Makes mud, scrub and ledges cheaper to cross.
    pub grip: i32,
    /// Turns as freely as legs do.
    pub free_turns: bool,
    /// Damage to each enemy it moves past, once a turn.
    pub spikes: i32,
    pub make: Make,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Body {
    pub id: String,
    pub name: String,
    pub text: String,
    pub armour: i32,
    /// Heat lost at the end of each turn.
    pub cooling: i32,
    pub heat_limit: i32,
    pub weight: i32,
    /// The first shot of each turn adds no heat.
    pub cool_first: bool,
    /// Taken off the first hit on the body each turn.
    pub plate: i32,
    pub make: Make,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Weapon {
    pub id: String,
    pub name: String,
    pub text: String,
    pub attack: Attack,
    /// Turns it waits after being fired. 0 fires every turn.
    pub reload: i32,
    pub heat: i32,
    pub weight: i32,
    pub armour: i32,
    /// Can fire a second time in the same turn, before it reloads.
    pub double: bool,
    /// Can fire in every direction.
    pub swivel: bool,
    pub make: Make,
}

/// A whole mech, ready to fight.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Rig {
    pub chassis: Chassis,
    pub body: Body,
    pub left: Option<Weapon>,
    pub right: Option<Weapon>,
}

/// What a side with no working weapon can still do, so that a battle can always be won.
pub const RAM: Attack = Attack { shape: Shape::Next, damage: 1, reach: 1, near: 0, falloff: 0, splash: 0, push: 1, pull: 0, through: 0 };

/// Every this much weight past what the chassis carries costs a move.
pub const OVERWEIGHT_STEP: i32 = 2;
/// What a turn that starts on road is worth to wheels.
pub const ROAD_BONUS: i32 = 2;

impl Rig {
    pub fn weapon(&self, side: Side) -> Option<&Weapon> {
        match side {
            Side::Left => self.left.as_ref(),
            Side::Right => self.right.as_ref(),
        }
    }

    pub fn weight(&self) -> i32 {
        self.body.weight + Side::BOTH.iter().filter_map(|s| self.weapon(*s)).map(|w| w.weight).sum::<i32>()
    }

    /// Moves each turn, after weight.
    pub fn speed(&self) -> i32 {
        let over = (self.weight() - self.chassis.capacity).max(0);
        (self.chassis.speed - (over + OVERWEIGHT_STEP - 1) / OVERWEIGHT_STEP).max(1)
    }

    /// Full armour, in the order of [`Part::ALL`].
    pub fn armour(&self) -> [i32; 4] {
        let arm = |side| self.weapon(side).map_or(0, |w: &Weapon| w.armour);
        [self.body.armour, self.chassis.armour, arm(Side::Left), arm(Side::Right)]
    }
}

/// How an enemy behaves, beyond its numbers.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Nature {
    /// Never moves, and can't be moved.
    pub fixed: bool,
    /// Nothing gets through its front.
    pub shield: bool,
    /// Makes its attack when it's destroyed.
    pub bursts: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Foe {
    pub id: String,
    pub name: String,
    pub text: String,
    pub armour: i32,
    pub speed: i32,
    pub drive: Drive,
    /// How far from the mech it likes to be.
    pub keeps: i32,
    pub nature: Nature,
    pub scrap: i32,
    /// An ordinary enemy's one attack.
    pub attack: Option<Attack>,
    /// An enemy that's a mech has one of these.
    pub rig: Option<Rig>,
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
    pub name: String,
    pub text: String,
    pub goal: Goal,
    pub length: i32,
    /// Groups of enemies, by their places in [`crate::Content::foes`], in the order they're met.
    pub groups: Vec<Vec<usize>>,
    /// The turn from which hunters arrive, and who they are.
    pub alarm: i32,
    pub hunters: Vec<usize>,
    /// Armour that every enemy has on top of its own, so that later maps keep up with the mech.
    pub tough: i32,
    /// How many caches there are to find.
    pub caches: i32,
    /// Scrap for finishing it.
    pub pay: i32,
    /// How many things can be picked from the salvage afterwards.
    pub picks: i32,
}

impl Weapon {
    /// Shots a turn, if it's fired whenever it can be.
    pub fn rate(&self) -> f64 {
        f64::from(if self.double { 2 } else { 1 }) / f64::from(self.reload + 1)
    }
}

/// Something fitted into a part's slot. The numbers are added to the part's own.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Mod {
    pub id: String,
    pub name: String,
    pub text: String,
    pub fits: Kind,
    /// The shapes of weapon, or the kinds of chassis, that it fits. Empty for all of them.
    pub shapes: Vec<Shape>,
    pub drives: Vec<Drive>,
    pub damage: i32,
    pub reach: i32,
    pub push: i32,
    pub through: i32,
    pub reload: i32,
    pub heat: i32,
    pub weight: i32,
    pub grip: i32,
    pub spikes: i32,
    pub plate: i32,
    pub double: bool,
    pub swivel: bool,
    pub cool_first: bool,
    pub free_turns: bool,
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
            Part::Left | Part::Right => Kind::Weapon,
        }
    }
}

/// A stretch of country that a run takes place in.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Chapter {
    pub id: String,
    pub name: String,
    pub text: String,
    /// Missions, by their places in [`crate::Content::missions`].
    pub maps: Vec<usize>,
    /// Cores for finishing each map.
    pub cores: Vec<i32>,
}
