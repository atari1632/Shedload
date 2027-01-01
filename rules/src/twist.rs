//! What each area does that no other does: the tide, a storm and so on. The numbers are in
//! the area's script, as a [`Twist`].
//!
//! Anything that comes round does it at the end of a turn, after the enemies' shots have
//! landed. It's known all through that turn, so it can be planned for.

use super::{Action, Ailment, Battle, Blow, Event, How, MECH, Refused, Unit};
use crate::grid::{Cell, Dir};
use crate::hazards::{Hazard, Lying};
use crate::map::{Drive, Feature, GAP};
use crate::parts::{Attack, Damage, Part, Trick, Twist};

/// How far from the mech the mountain aims.
const NEAR: i32 = 3;

impl Battle {
    pub fn twist(&self) -> Twist {
        self.content.areas.get(self.area).map_or(Twist::None, |a| a.twist)
    }

    /// The turn that whatever is being planned now would land on. Enemies plan a turn ahead.
    pub(super) fn lands(&self) -> i32 {
        self.turn + i32::from(self.planning)
    }

    /// Whether the twist comes round at the end of this turn.
    pub fn twist_due(&self) -> bool {
        self.twist().due(self.lands())
    }

    /// Turns until it next comes round. 0 is at the end of this one.
    pub fn twist_in(&self) -> i32 {
        let every = self.twist().every().max(1);
        (every - self.turn % every) % every
    }

    /// An attack as it is in this light. Something that sees through smoke sees through a
    /// storm, and in the dark.
    pub(crate) fn as_seen(&self, attack: Attack) -> Attack {
        let most = match self.twist() {
            Twist::Dark { reach } => reach,
            Twist::Storm { reach, .. } if self.twist_due() => reach,
            _ => return attack,
        };
        if attack.sees { attack } else { Attack { reach: attack.reach.min(most), near: attack.near.min(most), ..attack } }
    }

    /// Whether there's water over all the low ground.
    pub fn flooded(&self) -> bool {
        matches!(self.twist(), Twist::Tide { .. }) && self.twist_due()
    }

    /// Whether a wire over a tile would hold whoever touched it.
    pub fn live(&self, cell: Cell) -> bool {
        self.map.tile(cell).wire && self.twist_due()
    }

    /// Whether the twist leaves the mech alone on a tile, for the kinds that care where it is.
    pub fn safe(&self, cell: Cell) -> bool {
        let tile = self.map.tile(cell);
        match self.twist() {
            Twist::Tide { .. } => tile.high || self.rig.chassis.going().floats > 0,
            Twist::Rain { .. } => self.under_a_tree(cell),
            Twist::Storm { .. } => self.in_the_lee(cell),
            Twist::Wires { .. } => !tile.wire,
            Twist::Eruption { .. } => !self.rocks.contains(&cell),
            _ => true,
        }
    }

    fn under_a_tree(&self, cell: Cell) -> bool {
        Dir::ALL.iter().any(|d| self.map.tile(cell.step(*d)).feature == Feature::Tree)
    }

    /// The wind is from the east. Anything solid on that side keeps it off, and so does a ledge
    /// for whoever is below it.
    fn in_the_lee(&self, cell: Cell) -> bool {
        let beside = cell.step(Dir::East);
        let tile = self.map.tile(beside);
        self.map.has(beside) && (matches!(tile.feature, Feature::Tree | Feature::Rock) || tile.high && !self.map.tile(cell).high)
    }

    /// Settles what the next turn has in store, before the enemies decide where to go.
    pub(super) fn brew(&mut self) {
        self.rocks.clear();
        let (Twist::Eruption { rocks, .. }, Some(mech)) = (self.twist(), self.mech().map(|m| m.cell)) else { return };
        if !self.twist_due() {
            return;
        }
        // One always comes down where the mech is, so that it has to do something about it.
        let mut near: Vec<Cell> = self.map.cells().filter(|c| (1..=NEAR).contains(&c.apart(mech)) && self.map.tile(*c).open()).collect();
        self.rng.shuffle(&mut near);
        near.truncate((rocks - 1).max(0) as usize);
        self.rocks.push(mech);
        self.rocks.extend(near);
    }

    /// Whatever the area does at the end of a turn.
    pub(super) fn come_round(&mut self) {
        if !self.twist_due() || self.mech().is_none() {
            return;
        }
        let twist = self.twist();
        if !matches!(twist, Twist::None) {
            let cells = self.rocks.clone();
            self.tell(|| Event::CameRound { twist, cells });
        }
        match twist {
            Twist::Tide { damage, .. } => self.soak(damage),
            Twist::Storm { blows, .. } => self.blow(blows),
            Twist::Rain { acid, .. } => self.rain(acid),
            Twist::Eruption { damage, fire, .. } => self.erupt(damage, fire),
            Twist::Wires { damage, .. } => self.zap(damage),
            _ => {}
        }
    }

    /// Salt water gets into the chassis and the body of a mech that's standing in it.
    fn soak(&mut self, damage: i32) {
        let Some(mech) = self.mech().copied().filter(|m| !self.safe(m.cell)) else { return };
        for part in [Part::Chassis, Part::Body] {
            if mech.left_of(part) > 0 {
                self.land_on(MECH, part, Blow::plain(damage, How::Soaked));
            }
        }
    }

    fn rain(&mut self, acid: i32) {
        let Some(mech) = self.mech().copied().filter(|m| !self.safe(m.cell)) else { return };
        for part in Part::ALL.into_iter().filter(|p| mech.left_of(*p) > 0) {
            self.douse(MECH, part, acid);
        }
    }

    /// Everybody goes back the way the mech came, the furthest back first so that there's room.
    /// Whatever is bolted down, dug in or underground doesn't.
    fn blow(&mut self, tiles: i32) {
        let mut out: Vec<(Cell, u32)> = self.units.iter().map(|u| (u.cell, u.id)).collect();
        out.sort();
        for (_, id) in out {
            let braced = self.unit(id).and_then(|u| self.rig_of(u)).map_or(0, |r| r.chassis.braced);
            for _ in braced..tiles {
                let Some(unit) = self.unit(id).copied() else { break };
                if self.in_the_lee(unit.cell) || !self.shove(id, Dir::West, None) {
                    break;
                }
            }
        }
    }

    fn erupt(&mut self, damage: i32, fire: i32) {
        for cell in std::mem::take(&mut self.rocks) {
            if let Some(id) = self.hittable(cell).map(|u| u.id) {
                let attack = Attack { kind: Damage::Chemical, damage, ..Attack::default() };
                self.popped.clear();
                self.hurt(id, Blow::of(&attack, damage), None);
            }
            self.lay(Hazard { cell, what: Lying::Fire, turns: fire, ours: false, attack: Attack::default() });
        }
    }

    /// Whoever is under a wire.
    fn zap(&mut self, damage: i32) {
        let under: Vec<Unit> = self.units.iter().filter(|u| self.map.tile(u.cell).wire && u.awake && !self.hidden(u)).copied().collect();
        for unit in under {
            let attack = Attack { kind: Damage::Energy, damage, shock: true, ..Attack::default() };
            self.popped.clear();
            if let Some(part) = self.hurt(unit.id, Blow::of(&attack, damage), None) {
                self.afflict(unit.id, part, &attack);
            }
        }
    }

    /// They build the next ones against whatever finished the last.
    pub(super) fn learn(&mut self, kind: Damage) {
        if matches!(self.twist(), Twist::Learns { .. }) && self.learnt != Some(kind) {
            self.learnt = Some(kind);
            self.tell(|| Event::Learnt { kind });
        }
    }

    /// How much less of some kind of damage every enemy takes for having seen it before.
    pub(super) fn known(&self, unit: &Unit, kind: Damage) -> i32 {
        match self.twist() {
            Twist::Learns { less } if self.learnt == Some(kind) && unit.foe.is_some() && !self.nature(unit).tame => less,
            _ => 0,
        }
    }

    /// Moves the mech needs for the leap over a gap, if there is one here.
    pub(crate) fn run_up(&self) -> i32 {
        if let Twist::Gap { run } = self.twist() { run } else { 0 }
    }

    /// Whether the mech could get over a gap with the moves it starts a turn with, or has
    /// something to do it with.
    pub fn leaps(&self) -> bool {
        let jets = self.rig.body.gadgets.iter().flatten().any(|g| g.trick == Trick::Jump && g.reach > GAP);
        self.run_up() > 0 && (jets || self.rig.speed() >= self.run_up())
    }

    // ---- Being tied to somebody ----

    /// Whether the mech slides whenever it stops.
    pub fn slides(&self) -> bool {
        self.twist() == Twist::Ice && !self.rig.chassis.going().sure
    }

    /// Everywhere the mech might slide to if it stopped where it is, each as likely as the
    /// next. It never slides into anything, off a ledge, or out of a web.
    pub fn slides_to(&self) -> Vec<Cell> {
        let Some(mech) = self.mech().filter(|m| self.slides() && !self.finishes(m.cell)) else { return Vec::new() };
        if self.lying(mech.cell, Lying::Web) && !self.over_webs(mech) {
            return Vec::new();
        }
        let (going, here) = (self.going_of(mech), self.map.tile(mech.cell));
        let tied = |c: Cell| self.held_by().is_some_and(|(holder, line)| c.apart(holder.cell) > line);
        let can = |c: &Cell| {
            let there = self.map.tile(*c);
            let level = here.high == there.high || here.ramp || there.ramp;
            level && self.map.cost(going, mech.cell, *c).is_some() && self.unit_at(*c).is_none() && !tied(*c)
        };
        Dir::ALL.iter().map(|d| mech.cell.step(*d)).filter(can).collect()
    }

    /// The mech has stopped, and the ice hasn't.
    pub(super) fn drift(&mut self) {
        let ways = self.slides_to();
        if !ways.is_empty() {
            let to = ways[self.rng.below(ways.len())];
            self.slide(to);
        }
    }

    fn slide(&mut self, to: Cell) {
        let from = std::mem::replace(&mut self.units[0].cell, to);
        self.tell(|| Event::Slid { from, to });
        if self.rig.chassis.drive == Drive::Tracks {
            self.crush(to);
        }
        self.gather(&[to]);
        if self.lying(to, Lying::Mine) {
            self.set_off(to);
        }
    }

    /// The same battle if the mech slid to a tile.
    pub(crate) fn slid(&self, to: Cell) -> Battle {
        let mut then = self.clone();
        then.slide(to);
        then.check_goal();
        then
    }

    /// What a move would do, up to where the mech stops, and how things would stand after each
    /// slide it might end in. None, if it stays where it stops.
    pub fn look_at_move(&self, to: Cell, facing: Dir) -> Result<(Battle, Vec<Event>, Vec<Battle>), Refused> {
        let mut then = self.clone();
        then.steady = true;
        let happens = then.act(Action::Move { to, facing })?;
        let slid = if then.moved_from(self) { then.slides_to().into_iter().map(|c| then.slid(c)).collect() } else { Vec::new() };
        Ok((then, happens, slid))
    }

    /// Whether the mech is on another tile than it was before.
    fn moved_from(&self, before: &Battle) -> bool {
        self.mech().map(|m| m.cell) != before.mech().map(|m| m.cell)
    }

    /// Who has the mech on a line, and how long it is.
    pub fn held_by(&self) -> Option<(&Unit, i32)> {
        let (id, line) = self.mech()?.held?;
        self.unit(id).map(|u| (u, line))
    }

    /// Ties a unit to whoever hit it, unless it's tied up already. Only a mech can be.
    pub(super) fn tie(&mut self, id: u32, to: u32, line: i32) {
        let Some(unit) = self.unit(id).copied().filter(|u| u.id == MECH && u.held.is_none() && u.id != to) else { return };
        if self.unit(to).is_none() {
            return;
        }
        self.units[0].held = Some((to, line));
        self.tell(|| Event::Suffers { unit: id, what: Ailment::Held(line), cell: unit.cell });
    }

    /// A line snaps once there's nobody on the other end, or it's pulled too far.
    pub(super) fn snap(&mut self) {
        let Some((id, line)) = self.mech().and_then(|m| m.held) else { return };
        let mech = self.units[0].cell;
        if self.unit(id).is_none_or(|u| u.cell.apart(mech) > line) {
            self.let_go();
        }
    }

    pub(super) fn let_go(&mut self) {
        if self.mech().is_some_and(|m| m.held.is_some()) {
            self.units[0].held = None;
            let cell = self.units[0].cell;
            self.tell(|| Event::Freed { unit: MECH, cell });
        }
    }

    // ---- What keeps enemies from being hurt ----

    /// Whether a friend is standing close by with something over both of them.
    pub fn covered(&self, unit: &Unit) -> bool {
        unit.foe.is_some()
            && self.nature(unit).covers == 0
            && !self.nature(unit).tame
            && self.enemies().any(|u| u.awake && u.id != unit.id && u.cell.apart(unit.cell) <= self.nature(u).covers)
    }

    /// Whether it has a bubble round it.
    pub fn bubbled(&self, unit: &Unit) -> bool {
        self.nature(unit).bubble > 0 && unit.bubble == 0
    }

    /// Whether a bubble takes a hit. The rest of the same shot is lost on it too.
    pub(super) fn pops(&mut self, id: u32) -> bool {
        let Some(unit) = self.unit(id).copied() else { return false };
        if self.popped.contains(&id) {
            return true;
        }
        if !self.bubbled(&unit) {
            return false;
        }
        let wait = self.nature(&unit).bubble;
        if let Some(u) = self.unit_mut(id) {
            (u.bubble, u.awake) = (wait, true);
        }
        self.popped.push(id);
        self.tell(|| Event::Popped { unit: id, cell: unit.cell });
        true
    }

    /// Blows the bubbles that are ready again.
    pub(super) fn blow_bubbles(&mut self) {
        for at in 0..self.units.len() {
            if self.units[at].bubble > 0 {
                self.units[at].bubble -= 1;
                if self.units[at].bubble == 0 {
                    let (unit, cell) = (self.units[at].id, self.units[at].cell);
                    self.tell(|| Event::Bubbled { unit, cell });
                }
            }
        }
    }

    /// Lets whoever is quick enough hop out of the way of a straight shot. Gives whether
    /// anybody did.
    pub(super) fn dodge(&mut self, cell: Cell, way: Dir) -> bool {
        let Some(unit) = self.hittable(cell).copied() else { return false };
        if !self.nature(&unit).dodges || unit.dodged || unit.stuck || !unit.awake {
            return false;
        }
        let going = self.going_of(&unit);
        let free = |to: &Cell| self.map.cost(going, unit.cell, *to).is_some() && self.unit_at(*to).is_none() && !self.lying(*to, Lying::Mine);
        let Some(to) = [way.right(), way.left()].map(|d| unit.cell.step(d)).into_iter().find(free) else { return false };
        if let Some(u) = self.unit_mut(unit.id) {
            (u.cell, u.dodged) = (to, true);
        }
        self.tell(|| Event::Dodged { unit: unit.id, from: unit.cell, to });
        true
    }

    /// Turns it into whatever it grows up to be, once it's had long enough. Gives whether it has.
    pub(super) fn grow(&mut self, id: u32) -> bool {
        let Some(at) = self.units.iter().position(|u| u.id == id) else { return false };
        self.units[at].age += 1;
        let me = self.units[at];
        let Some((into, turns)) = self.foe_of(&me).and_then(|f| Some((self.content.foe(&f.grows)?, f.grown))) else { return false };
        if me.age < turns {
            return false;
        }
        // Something that's over water when it's due has to wait.
        if !crate::map::Going::from(self.content.foes[into].drive).stands_on(self.map.tile(me.cell)) {
            return false;
        }
        self.units.remove(at);
        let unit = self.place(into, me.group, me.cell);
        if let Some(u) = self.unit_mut(unit) {
            (u.awake, u.facing) = (true, me.facing);
        }
        self.tell(|| Event::Grew { unit: id, into: unit, cell: me.cell });
        true
    }

    /// Leaves whatever it comes apart into where it was.
    pub(super) fn split(&mut self, was: &Unit) {
        let Some((into, count)) = self.foe_of(was).and_then(|f| Some((self.content.foe(&f.splits)?, f.into))) else { return };
        for _ in 0..count {
            let Some(cell) = self.room_near(was.cell) else { return };
            let unit = self.place(into, was.group, cell);
            if let Some(u) = self.unit_mut(unit) {
                (u.awake, u.facing) = (true, was.facing);
            }
            self.tell(|| Event::Hatched { unit, cell });
        }
    }

    /// Whether anything that flies is beyond the reach of what lies on the ground.
    pub(crate) fn over_webs(&self, unit: &Unit) -> bool {
        matches!(self.going_of(unit).drive, Drive::Hover | Drive::Air)
    }
}
