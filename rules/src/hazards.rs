//! Things left lying on the ground, that wait for somebody to stand on them.

use crate::grid::Cell;
use crate::parts::Attack;

/// Damage that flames do to whoever is standing in them when a turn ends.
pub const FIRE: i32 = 12;
/// Heat they add to a mech.
pub const FIRE_HEAT: i32 = 10;
/// Acid that a pool leaves on whoever is standing in it when a turn ends.
pub const POOL: i32 = 10;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Lying {
    Fire,
    Acid,
    /// Direct shots stop at it, except from right beside.
    Smoke,
    /// Goes off under the first thing to step on it, and stops it there.
    Mine,
    /// Whoever isn't expecting it slides to a stop. It burns, all of it at once.
    Oil,
    /// As far as a mech gets this turn, unless it hovers.
    Web,
}

impl Lying {
    pub const ALL: [Lying; 6] = [Lying::Fire, Lying::Acid, Lying::Smoke, Lying::Mine, Lying::Oil, Lying::Web];

    pub fn id(self) -> &'static str {
        ["fire", "acid", "smoke", "mine", "oil", "web"][self as usize]
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Hazard {
    pub cell: Cell,
    pub what: Lying,
    /// Ends of turns until it's gone. A mine stays until it goes off.
    pub turns: i32,
    /// Whether the mech left it. Enemies don't see those.
    pub ours: bool,
    /// What a mine does.
    pub attack: Attack,
}
