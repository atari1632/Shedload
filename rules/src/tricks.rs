//! What gadgets do. Each is used once, on the mech's own turn, and then takes a while to be
//! ready again.

use super::{Aim, Ailment, Battle, Blow, Event, How, MECH, Refused};
use crate::grid::{Cell, Dir};
use crate::hazards::{Hazard, Lying};
use crate::map::Feature;
use crate::parts::{Attack, Damage, Gadget, Part, Shape, Side, Trick};
use crate::shots::Strike;

/// Armour that a decoy loses each turn, so that it doesn't stand there for ever.
const RUNS_DOWN: i32 = 15;
/// Damage for each tile of a charge.
const CHARGE: i32 = 10;
/// How far a charge shoves what it hits.
const RAMS: i32 = 2;

impl Battle {
    pub fn gadget(&self, slot: usize) -> Option<&Gadget> {
        self.rig.body.gadgets.get(slot)?.as_ref()
    }

    /// Whether a gadget could be used now, wherever it's pointed.
    pub fn gadget_ready(&self, slot: usize) -> Result<Gadget, Refused> {
        let mech = self.mech().filter(|_| self.ended.is_none()).ok_or(Refused::Over)?;
        let g = self.gadget(slot).ok_or(Refused::Nothing)?;
        if self.actions == 0 {
            return Err(Refused::Spent);
        }
        if self.waits[slot] > 0 {
            return Err(Refused::Reloading(self.waits[slot]));
        }
        if self.jammed() {
            return Err(Refused::Jammed);
        }
        match g.trick {
            Trick::Turbo if self.fired.iter().any(|f| *f > 0) => Err(Refused::Fired),
            Trick::Turbo if self.full_moves == 0 || self.anchored => Err(Refused::Stuck),
            Trick::Jump | Trick::Ram if self.anchored => Err(Refused::Stuck),
            Trick::Mend if self.worst().is_none() => Err(Refused::Pointless),
            Trick::Flush if mech.heat == 0 => Err(Refused::Pointless),
            Trick::Overdrive if self.sprinting => Err(Refused::Sprinting),
            Trick::Overdrive if self.fired.iter().chain(&mech.waits).all(|n| *n == 0) => Err(Refused::Pointless),
            _ => Ok(g.clone()),
        }
    }

    /// Every way a gadget can be pointed from here. One that isn't pointed has just one.
    pub fn gadget_aims(&self, slot: usize) -> Vec<Aim> {
        let (Some(mech), Ok(g)) = (self.mech(), self.gadget_ready(slot)) else { return Vec::new() };
        let near = |least: i32| self.map.cells().filter(move |c| (least..=g.reach.max(1)).contains(&c.apart(mech.cell)));
        let free = |c: &Cell| self.unit_at(*c).is_none();
        let spots = |all: Vec<Cell>| all.into_iter().map(Aim::Spot).collect::<Vec<_>>();
        match g.trick {
            Trick::Jump => {
                let going = self.rig.chassis.going();
                spots(near(1).filter(|c| free(c) && going.stands_on(self.map.tile(*c))).collect())
            }
            Trick::Smoke => spots(near(1).collect()),
            Trick::Mine | Trick::Decoy => spots(near(1).filter(|c| free(c) && self.map.tile(*c).open() && !self.lying(*c, Lying::Mine)).collect()),
            Trick::Winch => Dir::ALL.into_iter().filter(|d| self.hooks(*d, g.reach).is_some_and(|c| c.apart(mech.cell) > 1)).map(Aim::Way).collect(),
            Trick::Ram => {
                let (path, hit) = self.charge(mech.facing, g.reach);
                if path.len() > 1 || hit.is_some() { vec![Aim::Way(mech.facing)] } else { Vec::new() }
            }
            _ => vec![Aim::Way(mech.facing)],
        }
    }

    /// The tiles a gadget would do something to.
    pub fn covers(&self, slot: usize, aim: Aim) -> Vec<Cell> {
        let (Some(mech), Some(g)) = (self.mech(), self.gadget(slot)) else { return Vec::new() };
        let around = |c: Cell| [c].into_iter().chain(Dir::ALL.map(|d| c.step(d))).filter(|c| self.map.has(*c)).collect::<Vec<_>>();
        match (g.trick, aim) {
            (Trick::Smoke | Trick::Jump, Aim::Spot(spot)) => around(spot),
            (Trick::Oil, _) => around(mech.cell),
            (Trick::Pulse, _) => self.map.cells().filter(|c| (1..=g.reach.max(1)).contains(&c.apart(mech.cell))).collect(),
            (Trick::Winch, Aim::Way(way)) => {
                let far = self.hooks(way, g.reach).map_or(0, |c| c.apart(mech.cell));
                (1..=far).map(|n| mech.cell.steps(way, n)).collect()
            }
            (Trick::Ram, Aim::Way(way)) => {
                let (path, hit) = self.charge(way, g.reach);
                path.into_iter().skip(1).chain(hit).collect()
            }
            (_, Aim::Spot(spot)) => vec![spot],
            _ => vec![mech.cell],
        }
    }

    /// The first thing a hook would catch on.
    fn hooks(&self, way: Dir, reach: i32) -> Option<Cell> {
        let from = self.mech()?.cell;
        let solid = |c: &Cell| self.map.has(*c) && (self.unit_at(*c).is_some() || matches!(self.map.tile(*c).feature, Feature::Tree | Feature::Rock));
        (1..=reach).map(|n| from.steps(way, n)).find(solid)
    }

    /// Where a charge ends, and who is in its way.
    fn charge(&self, way: Dir, reach: i32) -> (Vec<Cell>, Option<Cell>) {
        let Some(mech) = self.mech() else { return Default::default() };
        let going = self.rig.chassis.going();
        let mut path = vec![mech.cell];
        for _ in 0..reach {
            let here = *path.last().expect("it starts somewhere");
            let next = here.step(way);
            if self.unit_at(next).is_some() {
                return (path, Some(next));
            }
            if self.map.cost(going, here, next).is_none() {
                break;
            }
            path.push(next);
        }
        (path, None)
    }

    /// The part that has lost most, out of those that still work.
    fn worst(&self) -> Option<Part> {
        let mech = self.mech()?;
        let full = self.rig.armour();
        let lost = |p: &Part| full[*p as usize] - mech.left_of(*p);
        Part::ALL.into_iter().filter(|p| mech.left_of(*p) > 0 && lost(p) > 0).max_by_key(|p| (lost(p), std::cmp::Reverse(*p as usize)))
    }

    /// Puts armour back on one part of the mech, if it still works.
    pub(super) fn mend(&mut self, part: Part, amount: i32) {
        let full = self.rig.armour()[part as usize];
        let Some(mech) = self.mech().filter(|m| m.left_of(part) > 0).copied() else { return };
        let left = (mech.left_of(part) + amount).min(full);
        let amount = left - mech.left_of(part);
        if amount > 0 {
            self.units[0].armour[part as usize] = left;
            self.tell(|| Event::Mended { unit: MECH, part, amount, left, cell: mech.cell });
        }
    }

    /// Decoys don't last.
    pub(super) fn run_down(&mut self) {
        for at in (0..self.units.len()).rev() {
            if !self.nature(&self.units[at]).bait {
                continue;
            }
            self.units[at].armour[0] -= RUNS_DOWN;
            if self.units[at].armour[0] <= 0 {
                let gone = self.units.remove(at);
                self.tell(|| Event::Left { unit: gone.id, cell: gone.cell });
            }
        }
    }

    pub(super) fn trick(&mut self, slot: usize, aim: Aim) -> Result<(), Refused> {
        let g = self.gadget_ready(slot)?;
        if !self.gadget_aims(slot).contains(&aim) {
            return Err(Refused::OutOfReach);
        }
        let mech = *self.mech().ok_or(Refused::Over)?;
        let (spot, way) = match aim {
            Aim::Spot(spot) => (spot, mech.cell.towards(spot)),
            Aim::Way(way) => (mech.cell, way),
        };
        let cells = self.covers(slot, aim);
        self.waits[slot] = g.wait + 1;
        self.actions -= 1;
        self.tell(|| Event::Used { slot, trick: g.trick, cell: mech.cell, cells: cells.clone() });
        match g.trick {
            Trick::Turbo => {
                self.sprinting = true;
                self.moves += g.power;
                self.full_moves += g.power;
            }
            Trick::Jump => self.leap(spot, way, g.power),
            Trick::Smoke | Trick::Oil => {
                let what = if g.trick == Trick::Oil { Lying::Oil } else { Lying::Smoke };
                for cell in cells {
                    self.lay(Hazard { cell, what, turns: g.power, ours: true, attack: Attack::default() });
                }
            }
            Trick::Mine => {
                let attack = Attack { shape: Shape::Lob, kind: Damage::Explosive, damage: g.power, rounds: 1, splash: g.power / 2, ..Attack::default() };
                self.lay(Hazard { cell: spot, what: Lying::Mine, turns: 1, ours: true, attack });
            }
            Trick::Mend => {
                if let Some(part) = self.worst() {
                    self.mend(part, g.power);
                }
            }
            Trick::Winch => self.wind_in(way, g.reach),
            Trick::Decoy => {
                if let Some(kind) = self.content.foes.iter().position(|f| f.nature.bait) {
                    let unit = self.place(kind, u8::MAX, spot);
                    self.tell(|| Event::Called { unit, cell: spot });
                }
            }
            Trick::Dome => self.dome = g.power,
            Trick::Pulse => self.switch_off(&cells, g.power),
            Trick::Overdrive => {
                for side in Side::ALL {
                    let at = side as usize;
                    let holds = self.rig.weapon(side).map_or(0, |w| w.holds);
                    (self.units[0].waits[at], self.units[0].shots[at], self.fired[at]) = (0, holds, 0);
                }
            }
            Trick::Flush => self.units[0].heat = 0,
            Trick::Anchor => (self.anchored, self.moves) = (true, 0),
            Trick::Ram => {
                let (mut path, mut hit) = self.charge(way, g.reach);
                let mine = self.cut_short(&mut path);
                if mine {
                    hit = None;
                }
                let end = *path.last().expect("it starts somewhere");
                self.go(&path, mech.facing);
                if let Some(cell) = hit {
                    let damage = g.power + CHARGE * (path.len() as i32 - 1);
                    self.crash(&[Strike { cell, damage, way: Some(way), push: RAMS, jumped: None }], end);
                }
                if mine {
                    self.set_off(end);
                }
            }
        }
        self.warm(g.heat, Part::Body);
        Ok(())
    }

    /// Hits with the mech itself.
    fn crash(&mut self, strikes: &[Strike], from: Cell) {
        let attack = Attack { shape: Shape::Next, rounds: 1, reach: 1, ..Attack::default() };
        let hit = self.hit(strikes, &attack, from);
        self.displace(strikes, &hit, 0, from);
    }

    fn leap(&mut self, to: Cell, facing: Dir, power: i32) {
        let from = self.units[0].cell;
        self.moved = true;
        (self.units[0].cell, self.units[0].facing) = (to, facing);
        self.tell(|| Event::Flew { unit: MECH, from, to, facing });
        self.gather(&[to]);
        if self.lying(to, Lying::Mine) {
            self.set_off(to);
            return;
        }
        let beside = Dir::ALL.iter().filter(|d| self.map.has(to.step(**d)));
        let strikes: Vec<Strike> = beside.map(|d| Strike { cell: to.step(*d), damage: power, way: Some(*d), push: 1, jumped: None }).collect();
        self.crash(&strikes, to);
    }

    fn wind_in(&mut self, way: Dir, reach: i32) {
        let (Some(mech), Some(caught)) = (self.mech().copied(), self.hooks(way, reach)) else { return };
        let who = self.unit_at(caught).filter(|u| !self.nature(u).fixed).map(|u| u.id);
        for _ in 1..caught.apart(mech.cell) {
            let went = match who {
                Some(id) => self.shove(id, way.back(), Some(mech.cell)),
                None => self.shove(MECH, way, Some(caught)),
            };
            if !went {
                break;
            }
        }
        self.moved |= self.mech().is_some_and(|m| m.cell != mech.cell);
        if let Some(cell) = self.mech().map(|m| m.cell).filter(|c| *c != mech.cell) {
            self.gather(&[cell]);
        }
    }

    /// Whoever is there loses their next shot and their next move.
    fn switch_off(&mut self, cells: &[Cell], power: i32) {
        let caught: Vec<u32> = self.enemies().filter(|u| cells.contains(&u.cell)).map(|u| u.id).collect();
        for id in caught {
            let Some(unit) = self.unit(id).copied() else { continue };
            let moves = !self.nature(&unit).fixed;
            if let Some(u) = self.unit_mut(id) {
                u.threats = Default::default();
                u.stuck |= moves;
            }
            self.tell(|| Event::Suffers { unit: id, what: Ailment::Stuck, cell: unit.cell });
            let from = self.mech().map(|m| unit.cell.towards(m.cell));
            if self.mech().is_some_and(|m| m.held.is_some_and(|h| h.0 == id)) {
                self.let_go();
            }
            self.hurt(id, Blow::plain(power, How::Shot(Damage::Energy)), from);
        }
    }
}
