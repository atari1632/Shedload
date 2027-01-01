//! The storm that comes up the strip behind the mech, so that nobody can sit still. Each
//! biome has its own name and look for it, but it does the same everywhere.
//!
//! It shows up at the near end at the start of turn [`CLOUD_FROM`], and takes [`CLOUD_PACE`]
//! columns at the start of every turn after. It bites at the end of a turn, so there's always a
//! turn to get out of it in. It does to enemies what it does to the mech.

use super::{Battle, Event, How};
use crate::grid::Cell;
use crate::parts::{Goal, Part};

/// The turn the storm shows up.
pub const CLOUD_FROM: i32 = 3;
/// Columns it takes each turn after that.
pub const CLOUD_PACE: i32 = 3;
/// How much of a whole body's armour goes for ending a turn in it, in percent, by how many
/// turns running. The turn after the last of these finishes it.
pub(super) const BITES: [i32; 2] = [25, 50];

impl Battle {
    /// How many columns it covers on some turn, counted from the start of the strip.
    pub fn cloud_on(&self, turn: i32) -> i32 {
        if self.calm || turn <= CLOUD_FROM {
            return 0;
        }
        // Dividing, so that asking about a turn a very long way off doesn't run over.
        let turns = (turn - CLOUD_FROM).min(self.map.length / CLOUD_PACE + 1);
        (turns * CLOUD_PACE).min(self.cloud_stops())
    }

    /// The most it ever covers. Where everything has to be beaten, it leaves a square at the
    /// far end to fight in. Anywhere else it takes the lot.
    pub fn cloud_stops(&self) -> i32 {
        match self.goal {
            Goal::Clear => self.map.length - self.map.width,
            Goal::Cross | Goal::Find => self.map.length,
        }
    }

    /// Whether a tile is in it when the turn that's being planned ends.
    pub fn engulfed(&self, cell: Cell) -> bool {
        cell.x < self.cloud_on(self.lands())
    }

    /// Says so when it shows up, and each time it has come further.
    pub(super) fn sweep(&mut self) {
        let (front, next) = (self.cloud_on(self.turn), self.cloud_on(self.turn + 1));
        if self.turn == CLOUD_FROM && next > 0 || front > self.cloud_on(self.turn - 1) {
            self.tell(|| Event::Swept { front, next });
        }
    }

    /// Whatever has ended the turn in it pays for it.
    pub(super) fn engulf(&mut self) {
        let ids: Vec<u32> = self.units.iter().map(|u| u.id).collect();
        for id in ids {
            let Some(at) = self.units.iter().position(|u| u.id == id) else { continue };
            let unit = self.units[at];
            let caught = if self.engulfed(unit.cell) { unit.caught + 1 } else { 0 };
            self.units[at].caught = caught;
            if caught == 0 {
                continue;
            }
            let full = self.full_armour(&unit)[Part::Body as usize];
            let amount = BITES.get(caught as usize - 1).map_or(i32::MAX / 2, |percent| (full * percent + 99) / 100);
            self.damage(id, Part::Body, amount, How::Engulfed);
            if self.mech().is_none() {
                return;
            }
        }
    }
}
