//! What a mech is made of, and what an enemy is. All plain numbers, read from the
//! scripts in `game/content`.

use crate::map::Drive;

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
pub const RAM: Attack = Attack { shape: Shape::Next, damage: 1, reach: 1, near: 0, falloff: 0, splash: 0, push: 1, pull: 0 };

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
}
