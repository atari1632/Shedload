//! Where a machine can get to this turn, and which way it can face when it's there.

use crate::battle::{Battle, Unit};
use crate::grid::{Cell, Dir};
use crate::hazards::Lying;
use crate::map::Drive;

const FAR: u8 = u8::MAX;

/// The cheapest way to every tile and facing.
#[derive(Clone, Debug)]
pub struct Reach {
    length: i32,
    /// By tile, then facing.
    costs: Vec<u8>,
    /// Where each was reached from, in the same places.
    from: Vec<u16>,
    /// The places reached, nearest first.
    found: Vec<u16>,
}

impl Reach {
    /// `fresh` is whether it hasn't moved yet. Then it can always manage one step, however
    /// hard, so that nothing gets stuck for good.
    pub(crate) fn of(battle: &Battle, unit: &Unit, moves: i32, fresh: bool) -> Reach {
        let map = &battle.map;
        let going = battle.going_of(unit);
        // An ordinary enemy turns as it likes, whatever it moves on.
        let turns = if battle.rig_of(unit).is_none() { Drive::Legs } else { going.drive };
        let turns = if battle.rig_of(unit).is_some_and(|r| r.chassis.free_turns) { Drive::Legs } else { turns };
        let place = |c: Cell, d: Dir| map.index(c) * 4 + d as usize;
        let mut reach = Reach { length: map.length, costs: vec![FAR; map.size() * 4], from: vec![0; map.size() * 4], found: Vec::new() };
        let mut taken = vec![false; map.size()];
        for u in battle.units.iter().filter(|u| u.id != unit.id) {
            taken[map.index(u.cell)] = true;
        }
        // Enemies know where their own mines are, and an ally smells them all.
        for h in battle.hazards.iter().filter(|h| unit.foe.is_some() && h.what == Lying::Mine && (!h.ours || battle.ours(unit))) {
            taken[map.index(h.cell)] = true;
        }
        // The mech goes round a mine, and never over one. It can still be sent onto one.
        let mut mined = vec![false; map.size()];
        for h in battle.hazards.iter().filter(|h| unit.foe.is_none() && !battle.heedless && h.what == Lying::Mine && h.cell != unit.cell) {
            mined[map.index(h.cell)] = true;
        }
        let start = place(unit.cell, unit.facing);
        reach.costs[start] = 0;
        reach.from[start] = start as u16;
        let mut edge: Vec<Vec<u16>> = vec![Vec::new(); moves.max(0) as usize + 1];
        edge[0].push(start as u16);
        for now in 0..edge.len() {
            let mut next = 0;
            // Free turns add to the list being read.
            while next < edge[now].len() {
                let here = edge[now][next];
                next += 1;
                if (reach.costs[here as usize] as usize) < now {
                    continue;
                }
                reach.found.push(here);
                let cell = map.cell(here as usize / 4);
                let facing = Dir::ALL[here as usize % 4];
                let mut go = |to: usize, cost: i32| {
                    let total = now + cost as usize;
                    if total < edge.len() && total < reach.costs[to] as usize {
                        reach.costs[to] = total as u8;
                        reach.from[to] = here;
                        edge[total].push(to as u16);
                    }
                };
                // Turning on the spot.
                match turns {
                    Drive::Legs | Drive::Air => [facing.left(), facing.right(), facing.back()].iter().for_each(|d| go(place(cell, *d), 0)),
                    Drive::Wheels | Drive::Hover => [facing.left(), facing.right(), facing.back()].iter().for_each(|d| go(place(cell, *d), 1)),
                    Drive::Tracks => [facing.left(), facing.right()].iter().for_each(|d| go(place(cell, *d), 1)),
                }
                if mined[map.index(cell)] {
                    continue;
                }
                for way in Dir::ALL {
                    let to = cell.step(way);
                    let Some(cost) = map.cost(going, cell, to) else { continue };
                    if taken[map.index(to)] {
                        continue;
                    }
                    let cost = if fresh && moves > 0 && now == 0 && cell == unit.cell { cost.min(moves) } else { cost };
                    let ends = match turns {
                        Drive::Legs | Drive::Air => way,
                        Drive::Wheels | Drive::Hover if way != facing.back() => way,
                        // Forwards or backwards, still looking the same way.
                        Drive::Tracks if way == facing || way == facing.back() => facing,
                        _ => continue,
                    };
                    go(place(to, ends), cost);
                }
            }
        }
        reach
    }

    fn place(&self, c: Cell, d: Dir) -> Option<usize> {
        let place = (0..self.length).contains(&c.x).then(|| c.y * self.length + c.x).filter(|i| *i >= 0)? as usize * 4 + d as usize;
        (place < self.costs.len()).then_some(place)
    }

    pub fn cost(&self, to: Cell, facing: Dir) -> Option<i32> {
        self.place(to, facing).map(|p| self.costs[p]).filter(|c| *c != FAR).map(i32::from)
    }

    /// The facing that costs least to have there, and the cost. A tie goes to however
    /// it would arrive.
    pub fn cheapest(&self, to: Cell) -> Option<(Dir, i32)> {
        let arrives = |d: &Dir| self.place(to, *d).is_some_and(|p| self.from[p] as usize / 4 != p / 4);
        Dir::ALL.iter().filter_map(|d| self.cost(to, *d).map(|c| (*d, c))).min_by_key(|(d, c)| (*c, !arrives(d)))
    }

    /// Every tile and facing within reach, nearest first.
    pub fn places(&self) -> impl Iterator<Item = (Cell, Dir)> + '_ {
        self.found.iter().map(|p| {
            let (tile, facing) = (*p as i32 / 4, *p as usize % 4);
            (Cell::new(tile % self.length, tile / self.length), Dir::ALL[facing])
        })
    }

    /// The tiles on the way, from where it stands to the end.
    pub fn path(&self, to: Cell, facing: Dir) -> Vec<Cell> {
        let mut path = Vec::new();
        let Some(mut here) = self.place(to, facing).filter(|p| self.costs[*p] != FAR) else { return path };
        loop {
            let tile = (here / 4) as i32;
            let cell = Cell::new(tile % self.length, tile / self.length);
            if path.last() != Some(&cell) {
                path.push(cell);
            }
            let before = self.from[here] as usize;
            if before == here {
                break;
            }
            here = before;
        }
        path.reverse();
        path
    }
}
