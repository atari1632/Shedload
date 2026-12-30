//! One battle on one map: what the mech can do, what a hit does, and whose turn it is.
//! How attacks reach is in `shots.rs`, and what enemies decide is in `enemy.rs`.

use std::sync::Arc;

use crate::content::Content;
use crate::grid::{Cell, Dir};
use crate::map::{Drive, Feature, Ground, Map};
use crate::parts::{Attack, Foe, Goal, Mission, Nature, Part, RAM, ROAD_BONUS, Rig, Shape, Side, Weapon};
use crate::reach::Reach;
use crate::rng::Rng;
use crate::shots::Strike;

/// The mech is always this one.
pub const MECH: u32 = 0;
/// Turns between hunters, once the alarm has gone.
pub const HUNTER_EVERY: i32 = 3;
/// Damage to both when something is shoved into something else.
pub const COLLISION: i32 = 1;
/// What's in a cache, besides what it adds to the salvage.
pub const CACHE_SCRAP: i32 = 3;
/// How close the mech can come before a group notices it.
pub const SIGHT: i32 = 9;

/// Where an attack is pointed.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Aim {
    Way(Dir),
    /// A tile, for a lob.
    Spot(Cell),
}

/// Which of a machine's attacks it is.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Source {
    /// An ordinary enemy's only one.
    Own,
    Arm(Side),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Threat {
    pub source: Source,
    pub aim: Aim,
}

/// The mech or an enemy.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Unit {
    pub id: u32,
    /// Its place in [`Content::foes`], or `None` for the player's mech.
    pub foe: Option<u8>,
    pub cell: Cell,
    pub facing: Dir,
    /// In the order of [`Part::ALL`].
    pub armour: [i32; 4],
    /// Turns until each weapon can fire, left then right.
    pub waits: [i32; 2],
    pub heat: i32,
    pub awake: bool,
    /// Enemies in one group wake together.
    pub group: u8,
    pub threats: [Option<Threat>; 2],
}

impl Unit {
    pub fn left_of(&self, part: Part) -> i32 {
        self.armour[part as usize]
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Outcome {
    Won,
    Lost,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action {
    Move { to: Cell, facing: Dir },
    Fire { side: Side, aim: Aim },
    EndTurn,
}

/// Why something can't be done.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refused {
    Over,
    CantReach,
    /// It can fire again in this many turns.
    Reloading(i32),
    /// That side of the mech, or too near or far.
    OutOfReach,
}

impl Refused {
    /// The same, for the player.
    pub fn words(self) -> String {
        match self {
            Refused::Over => "The battle is over.".into(),
            Refused::CantReach => "That's too far this turn.".into(),
            Refused::Reloading(1) => "It's ready next turn.".into(),
            Refused::Reloading(n) => format!("It's ready in {n} turns."),
            Refused::OutOfReach => "It can't reach there from this side.".into(),
        }
    }
}

/// What happened, in order, for the screen to show.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Event {
    TurnStarted { turn: i32 },
    Moved { unit: u32, path: Vec<Cell>, facing: Dir },
    Crushed { cell: Cell },
    /// `cells` are the tiles it passes through or lands on.
    Fired { unit: u32, source: Source, shape: Shape, from: Cell, aim: Aim, cells: Vec<Cell> },
    Hit { unit: u32, part: Part, amount: i32, left: i32, cell: Cell },
    /// A shield stopped it.
    Blocked { unit: u32, cell: Cell },
    Wrecked { unit: u32, part: Part },
    Overheated { side: Side, damage: i32 },
    Felled { cell: Cell },
    Shoved { unit: u32, from: Cell, to: Cell },
    Collided { unit: u32, cell: Cell },
    Drowned { unit: u32, cell: Cell },
    Destroyed { unit: u32, cell: Cell, scrap: i32 },
    Burst { cell: Cell, cells: Vec<Cell> },
    /// The mech opened a cache.
    Opened { cell: Cell, scrap: i32 },
    Woke { unit: u32 },
    Threatened { unit: u32 },
    Arrived { unit: u32, cell: Cell },
    Ended(Outcome),
}

#[derive(Clone, Debug)]
pub struct Battle {
    pub(crate) content: Arc<Content>,
    /// The mech's is first, then any enemy mechs', by [`Battle::rig_of`].
    pub(crate) rig: Arc<Rig>,
    pub map: Arc<Map>,
    /// The mech, while it stands, is first.
    pub units: Vec<Unit>,
    pub goal: Goal,
    pub turn: i32,
    /// Moves left this turn, and how many it started with.
    pub moves: i32,
    pub full_moves: i32,
    pub scrap: i32,
    pub alarm: i32,
    tough: i32,
    /// The ones that haven't been opened.
    pub caches: Vec<Cell>,
    /// Weapons that were still working on enemy mechs when they fell, by id.
    pub spoils: Vec<String>,
    /// Shots each side has taken this turn.
    fired: [i32; 2],
    /// Whether a shot has been let off its heat this turn.
    cooled: bool,
    /// What the body's plate still takes off the next hit.
    plate: i32,
    /// Who the mech's spikes have caught this turn.
    spiked: Vec<u32>,
    hunters: Arc<Vec<usize>>,
    next_hunter: usize,
    next_id: u32,
    rng: Rng,
    pub ended: Option<Outcome>,
    /// Off for automatic players, which don't need to be told.
    pub(crate) recording: bool,
    events: Vec<Event>,
}

/// Everything about where a battle stands, for comparing two.
impl PartialEq for Battle {
    fn eq(&self, other: &Self) -> bool {
        self.map == other.map
            && self.units == other.units
            && (&self.caches, &self.spoils, self.fired, self.plate) == (&other.caches, &other.spoils, other.fired, other.plate)
            && (self.turn, self.moves, self.scrap, self.ended, self.next_hunter, self.next_id)
                == (other.turn, other.moves, other.scrap, other.ended, other.next_hunter, other.next_id)
    }
}

impl Battle {
    /// Starts on a new map for this mission. The same seed always gives the same battle.
    pub fn new(content: &Arc<Content>, mission: &Mission, rig: Rig, seed: u64) -> Self {
        let whole = rig.armour();
        Self::damaged(content, mission, rig, whole, seed)
    }

    /// The same, with a mech that has only this much armour left.
    pub fn damaged(content: &Arc<Content>, mission: &Mission, rig: Rig, armour: [i32; 4], seed: u64) -> Self {
        let mut rng = Rng::new(seed);
        let made = crate::mapgen::generate(content, mission, &mut rng);
        let mut battle = Self::on(content, made.map, rig, made.start, made.placed, mission, rng);
        battle.units[0].armour = armour;
        battle.caches = made.caches;
        battle.set_moves();
        battle
    }

    pub(crate) fn on(content: &Arc<Content>, map: Map, rig: Rig, start: Cell, placed: Vec<(usize, u8, Cell)>, mission: &Mission, rng: Rng) -> Self {
        let mech = Unit {
            id: MECH,
            foe: None,
            cell: start,
            facing: Dir::East,
            armour: rig.armour(),
            waits: [0; 2],
            heat: 0,
            awake: true,
            group: u8::MAX,
            threats: [None; 2],
        };
        let mut battle = Battle {
            content: content.clone(),
            rig: Arc::new(rig),
            map: Arc::new(map),
            units: vec![mech],
            goal: mission.goal,
            turn: 0,
            moves: 0,
            full_moves: 0,
            scrap: 0,
            alarm: mission.alarm,
            tough: mission.tough,
            caches: Vec::new(),
            spoils: Vec::new(),
            fired: [0; 2],
            cooled: false,
            plate: 0,
            spiked: Vec::new(),
            hunters: Arc::new(mission.hunters.clone()),
            next_hunter: 0,
            next_id: 1,
            rng,
            ended: None,
            recording: true,
            events: Vec::new(),
        };
        for (foe, group, cell) in placed {
            battle.place(foe, group, cell);
        }
        battle.wake_and_plan();
        battle.start_turn();
        battle.events.clear();
        battle
    }

    fn place(&mut self, foe: usize, group: u8, cell: Cell) -> u32 {
        let id = self.next_id;
        self.next_id += 1;
        let f = &self.content.foes[foe];
        let armour = self.full(f);
        self.units.push(Unit {
            id,
            foe: Some(foe as u8),
            cell,
            facing: Dir::West,
            armour,
            waits: [0; 2],
            heat: 0,
            awake: false,
            group,
            threats: [None; 2],
        });
        id
    }

    /// An enemy's armour when it's whole.
    fn full(&self, foe: &Foe) -> [i32; 4] {
        let mut armour = foe.rig.as_ref().map_or([foe.armour, 0, 0, 0], Rig::armour);
        armour[0] += self.tough;
        armour
    }

    // ---- Looking ----

    /// How much armour a unit has when it's whole.
    pub fn full_armour(&self, unit: &Unit) -> [i32; 4] {
        self.foe_of(unit).map_or_else(|| self.rig.armour(), |f| self.full(f))
    }

    pub fn content(&self) -> &Arc<Content> {
        &self.content
    }

    /// The mech, or `None` once it's lost.
    pub fn mech(&self) -> Option<&Unit> {
        self.units.first().filter(|u| u.id == MECH)
    }

    pub fn unit(&self, id: u32) -> Option<&Unit> {
        self.units.iter().find(|u| u.id == id)
    }

    fn unit_mut(&mut self, id: u32) -> Option<&mut Unit> {
        self.units.iter_mut().find(|u| u.id == id)
    }

    pub fn unit_at(&self, cell: Cell) -> Option<&Unit> {
        self.units.iter().find(|u| u.cell == cell)
    }

    pub fn enemies(&self) -> impl Iterator<Item = &Unit> {
        self.units.iter().filter(|u| u.foe.is_some())
    }

    pub fn foe_of(&self, unit: &Unit) -> Option<&Foe> {
        unit.foe.map(|f| &self.content.foes[f as usize])
    }

    /// What it's built from, if it's a mech.
    pub fn rig_of(&self, unit: &Unit) -> Option<&Rig> {
        match self.foe_of(unit) {
            None => Some(&self.rig),
            Some(f) => f.rig.as_ref(),
        }
    }

    pub fn name_of(&self, unit: &Unit) -> &str {
        self.foe_of(unit).map_or("Your mech", |f| &f.name)
    }

    pub(crate) fn nature(&self, unit: &Unit) -> Nature {
        self.foe_of(unit).map_or(Nature::default(), |f| f.nature)
    }

    pub fn drive_of(&self, unit: &Unit) -> Drive {
        self.foe_of(unit).map_or(self.rig.chassis.drive, |f| f.drive)
    }

    /// The weapon on one side of a mech, if it still works.
    pub fn working(&self, unit: &Unit, side: Side) -> Option<&Weapon> {
        self.rig_of(unit)?.weapon(side).filter(|_| unit.left_of(side.part()) > 0)
    }

    /// The attack a unit would make. A mech with no working weapon on a side rams.
    pub fn attack_of(&self, unit: &Unit, source: Source) -> Option<Attack> {
        match source {
            Source::Own => self.foe_of(unit)?.attack,
            Source::Arm(side) => {
                self.rig_of(unit)?;
                Some(self.working(unit, side).map_or(RAM, |w| w.attack))
            }
        }
    }

    /// The part of a unit that a hit from this side strikes. From above, it's the body.
    pub fn struck(&self, unit: &Unit, from: Option<Dir>) -> Part {
        if self.rig_of(unit).is_none() {
            return Part::Body;
        }
        let part = match from {
            Some(d) if d == unit.facing.back() => Part::Chassis,
            Some(d) if d == unit.facing.left() => Part::Left,
            Some(d) if d == unit.facing.right() => Part::Right,
            _ => Part::Body,
        };
        if unit.left_of(part) > 0 { part } else { Part::Body }
    }

    /// Where the mech can go now, and what each place costs.
    pub fn reach(&self) -> Option<Reach> {
        let mech = self.mech().filter(|_| self.ended.is_none())?;
        Some(Reach::of(self, mech, self.moves, self.moves == self.full_moves))
    }

    /// What one side could do now, wherever it's pointed.
    pub fn ready(&self, side: Side) -> Result<Attack, Refused> {
        let Some(mech) = self.mech().filter(|_| self.ended.is_none()) else { return Err(Refused::Over) };
        let attack = self.working(mech, side).map_or(RAM, |w| w.attack);
        match mech.waits[side as usize] {
            0 => Ok(attack),
            n => Err(Refused::Reloading(n)),
        }
    }

    /// The directions one side of a mech can fire in, when it faces one way.
    pub(crate) fn ways(&self, unit: &Unit, facing: Dir, side: Side) -> Vec<Dir> {
        match self.working(unit, side) {
            Some(w) if w.swivel => Dir::ALL.to_vec(),
            _ => arc(facing, side).to_vec(),
        }
    }

    /// Every way a weapon can be pointed from here. Ahead, and to its own side.
    pub fn aims(&self, side: Side) -> Vec<Aim> {
        match (self.mech(), self.ready(side)) {
            (Some(mech), Ok(attack)) => crate::shots::aims(&self.map, &attack, mech.cell, &self.ways(mech, mech.facing, side)),
            _ => Vec::new(),
        }
    }

    /// What an attack from a unit would hit if it were made now.
    pub fn strikes(&self, unit: &Unit, attack: &Attack, aim: Aim) -> (Vec<Strike>, Vec<Cell>) {
        if attack.shape == Shape::Track {
            let other = |c| self.units.iter().any(|u| u.cell == c && u.id != unit.id);
            let seen = |m: &&Unit| m.cell.apart(unit.cell) <= attack.reach && crate::shots::sees(&self.map, unit.cell, m.cell, other);
            let mech = self.mech().filter(seen).map(|m| m.cell);
            let strike = |cell| Strike { cell, damage: attack.damage, way: Some(unit.cell.towards(cell)), push: attack.push };
            return (mech.map(strike).into_iter().collect(), mech.into_iter().collect());
        }
        crate::shots::trace(&self.map, attack, unit.cell, aim, |c| self.units.iter().any(|u| u.cell == c && u.id != unit.id))
    }

    /// The tiles an enemy's threats make dangerous to the mech, wherever it goes next.
    pub fn danger(&self, unit: &Unit) -> Vec<(Cell, i32)> {
        let taken = |c| self.units.iter().any(|u| u.cell == c && u.id != unit.id && u.id != MECH);
        let each = unit.threats.iter().flatten().filter_map(|t| Some((self.attack_of(unit, t.source)?, t.aim)));
        each.flat_map(|(attack, aim)| crate::shots::covers(&self.map, &attack, unit.cell, aim, taken)).collect()
    }

    /// Every tile the mech could be hit on by an enemy whose gun follows it, or nothing for
    /// any other enemy.
    pub fn watched(&self, unit: &Unit) -> Vec<(Cell, i32)> {
        if self.foe_of(unit).and_then(|f| f.attack).is_some_and(|a| a.shape == Shape::Track) { self.danger(unit) } else { Vec::new() }
    }

    /// What the enemies will do if the turn ended now, without them moving afterwards.
    pub fn forecast(&self) -> (Battle, Vec<Event>) {
        let mut after = self.clone();
        after.recording = true;
        after.events.clear();
        after.cool();
        after.land_threats();
        let events = std::mem::take(&mut after.events);
        (after, events)
    }

    /// The end of a turn, up to where the enemies would move.
    pub(crate) fn land(&mut self) {
        self.cool();
        self.land_threats();
        self.check_goal();
    }

    // ---- Doing ----

    /// Carries out a choice, and says everything that came of it.
    pub fn act(&mut self, action: Action) -> Result<Vec<Event>, Refused> {
        if self.ended.is_some() {
            return Err(Refused::Over);
        }
        match action {
            Action::Move { to, facing } => self.walk(to, facing)?,
            Action::Fire { side, aim } => self.fire(side, aim)?,
            Action::EndTurn => self.end_turn(),
        }
        self.check_goal();
        Ok(std::mem::take(&mut self.events))
    }

    fn tell(&mut self, event: impl FnOnce() -> Event) {
        if self.recording {
            let event = event();
            self.events.push(event);
        }
    }

    fn walk(&mut self, to: Cell, facing: Dir) -> Result<(), Refused> {
        let reach = self.reach().ok_or(Refused::Over)?;
        let cost = reach.cost(to, facing).ok_or(Refused::CantReach)?;
        let path = reach.path(to, facing);
        let drive = self.rig.chassis.drive;
        self.moves -= cost;
        self.units[0].cell = to;
        self.units[0].facing = facing;
        self.tell(|| Event::Moved { unit: MECH, path: path.clone(), facing });
        if drive == Drive::Tracks {
            for cell in &path {
                self.crush(*cell);
            }
        }
        for cell in &path {
            if let Some(at) = self.caches.iter().position(|c| c == cell) {
                self.caches.remove(at);
                self.scrap += CACHE_SCRAP;
                self.tell(|| Event::Opened { cell: *cell, scrap: CACHE_SCRAP });
            }
        }
        self.spike(&path);
        Ok(())
    }

    /// Spikes catch every enemy beside the way it went, once a turn each.
    fn spike(&mut self, path: &[Cell]) {
        let spikes = self.rig.chassis.spikes;
        if spikes == 0 || path.len() < 2 {
            return;
        }
        for cell in &path[1..] {
            for way in Dir::ALL {
                let Some(id) = self.unit_at(cell.step(way)).map(|u| u.id).filter(|id| *id != MECH && !self.spiked.contains(id)) else { continue };
                self.spiked.push(id);
                self.hurt(id, spikes, Some(way.back()));
            }
        }
    }

    fn crush(&mut self, cell: Cell) {
        if self.map.tile(cell).feature == Feature::Scrub {
            Arc::make_mut(&mut self.map).change(cell, |t| t.feature = Feature::Clear);
            self.tell(|| Event::Crushed { cell });
        }
    }

    fn fire(&mut self, side: Side, aim: Aim) -> Result<(), Refused> {
        let attack = self.ready(side)?;
        if !self.aims(side).contains(&aim) {
            return Err(Refused::OutOfReach);
        }
        let mech = self.mech().ok_or(Refused::Over)?;
        let (reload, mut heat, double) = self.working(mech, side).map_or((0, 0, false), |w| (w.reload, w.heat, w.double));
        self.fired[side as usize] += 1;
        if !double || self.fired[side as usize] > 1 {
            self.units[0].waits[side as usize] = reload + 1;
        }
        if heat > 0 && self.rig.body.cool_first && !self.cooled {
            self.cooled = true;
            heat = 0;
        }
        self.perform(MECH, Source::Arm(side), attack, aim);
        let limit = self.rig.body.heat_limit;
        if let Some(mech) = self.unit_mut(MECH) {
            mech.heat += heat;
            let over = mech.heat - limit;
            // Only a weapon that adds heat can suffer from it.
            if over > 0 && heat > 0 {
                mech.heat = limit;
                self.tell(|| Event::Overheated { side, damage: over });
                self.damage(MECH, side.part(), over);
            }
        }
        Ok(())
    }

    fn end_turn(&mut self) {
        self.land();
        if self.ended.is_some() {
            return;
        }
        self.call_hunters();
        self.wake_and_plan();
        self.start_turn();
    }

    fn cool(&mut self) {
        let cooling = self.rig.body.cooling;
        if let Some(mech) = self.unit_mut(MECH) {
            mech.heat = (mech.heat - cooling).max(0);
        }
    }

    fn start_turn(&mut self) {
        self.turn += 1;
        let Some(mech) = self.mech().copied() else { return };
        for side in Side::BOTH {
            // One that could have fired twice, and didn't, still has to reload.
            let once = self.fired[side as usize] == 1 && mech.waits[side as usize] == 0;
            let wait = if once { self.working(&mech, side).map_or(0, |w| w.reload) } else { (mech.waits[side as usize] - 1).max(0) };
            self.units[0].waits[side as usize] = wait;
        }
        self.fired = [0; 2];
        self.cooled = false;
        self.plate = self.rig.body.plate;
        self.spiked.clear();
        self.set_moves();
        let turn = self.turn;
        self.tell(|| Event::TurnStarted { turn });
    }

    fn set_moves(&mut self) {
        let Some(mech) = self.mech().copied() else { return };
        let road = self.map.tile(mech.cell).ground == Ground::Road && self.rig.chassis.drive == Drive::Wheels;
        self.full_moves = if mech.left_of(Part::Chassis) > 0 { self.rig.speed() + if road { ROAD_BONUS } else { 0 } } else { 1 };
        self.moves = self.full_moves;
    }

    /// Every threat lands, in the order the enemies stand in the list.
    fn land_threats(&mut self) {
        let ids: Vec<u32> = self.enemies().map(|u| u.id).collect();
        for id in ids {
            let Some(unit) = self.unit_mut(id) else { continue };
            for threat in std::mem::take(&mut unit.threats).into_iter().flatten() {
                let Some(attack) = self.unit(id).and_then(|u| self.attack_of(u, threat.source)) else { continue };
                self.perform(id, threat.source, attack, threat.aim);
                if self.mech().is_none() {
                    return;
                }
            }
        }
    }

    fn call_hunters(&mut self) {
        // `turn` is the one that's ending.
        let late = self.turn + 1 - self.alarm;
        let Some(mech) = self.mech().copied().filter(|_| late >= 0 && late % HUNTER_EVERY == 0) else { return };
        let foe = self.hunters[self.next_hunter % self.hunters.len()];
        self.next_hunter += 1;
        let far = self.map.distances(self.content.foes[foe].drive, [mech.cell]);
        let behind = (mech.cell.x - 6).max(0);
        // As far behind as they can come from, but always somewhere they can get out of.
        let spots: Vec<Cell> = (0..=behind)
            .rev()
            .flat_map(|x| (0..self.map.width).map(move |y| Cell::new(x, y)))
            .filter(|c| far[self.map.index(*c)] != u16::MAX && c.apart(mech.cell) > 2 && self.unit_at(*c).is_none())
            .take(self.map.width as usize)
            .collect();
        if spots.is_empty() {
            return;
        }
        let cell = spots[self.rng.below(spots.len())];
        let unit = self.place(foe, u8::MAX, cell);
        if let Some(u) = self.unit_mut(unit) {
            u.awake = true;
            u.facing = Dir::East;
        }
        self.tell(|| Event::Arrived { unit, cell });
    }

    /// Wakes any group the mech has come near, then lets every awake enemy move and aim.
    fn wake_and_plan(&mut self) {
        let Some(mech) = self.mech().copied() else { return };
        let near: Vec<u8> = self.enemies().filter(|u| !u.awake && u.cell.apart(mech.cell) <= SIGHT).map(|u| u.group).collect();
        for i in 1..self.units.len() {
            let unit = self.units[i];
            if !unit.awake && near.contains(&unit.group) {
                self.units[i].awake = true;
                self.tell(|| Event::Woke { unit: unit.id });
            }
        }
        let mut covered = crate::enemy::Covered::nothing(self);
        for i in 1..self.units.len() {
            if !self.units[i].awake {
                continue;
            }
            for wait in &mut self.units[i].waits {
                *wait = (*wait - 1).max(0);
            }
            let plan = crate::enemy::plan(self, i, &mut covered);
            let id = self.units[i].id;
            let drive = self.drive_of(&self.units[i]);
            let turned = self.units[i].facing != plan.facing;
            self.units[i].cell = plan.cell;
            self.units[i].facing = plan.facing;
            self.units[i].threats = plan.threats;
            for side in Side::BOTH {
                if plan.threats[side as usize].is_some_and(|t| t.source == Source::Arm(side)) {
                    let reload = self.rig_of(&self.units[i]).and_then(|r| r.weapon(side)).map_or(0, |w| w.reload);
                    self.units[i].waits[side as usize] = reload + 1;
                }
            }
            if plan.path.len() > 1 || turned {
                self.tell(|| Event::Moved { unit: id, path: plan.path.clone(), facing: plan.facing });
            }
            if drive == Drive::Tracks {
                for cell in plan.path {
                    self.crush(cell);
                }
            }
            if plan.threats[0].is_some() {
                self.tell(|| Event::Threatened { unit: id });
            }
        }
    }

    fn check_goal(&mut self) {
        if self.ended.is_some() {
            return;
        }
        let outcome = match (self.mech(), self.goal) {
            (None, _) => Outcome::Lost,
            (Some(mech), Goal::Cross) if mech.cell.x == self.map.length - 1 => Outcome::Won,
            (Some(mech), Goal::Find) if mech.cell.x == self.map.length - 1 && self.caches.is_empty() => Outcome::Won,
            (Some(_), Goal::Clear) if self.enemies().next().is_none() => Outcome::Won,
            _ => return,
        };
        self.ended = Some(outcome);
        self.tell(|| Event::Ended(outcome));
    }

    // ---- Attacks ----

    /// Makes one attack, and everything that follows from it.
    pub(crate) fn perform(&mut self, id: u32, source: Source, attack: Attack, aim: Aim) {
        let Some(unit) = self.unit(id).copied() else { return };
        if attack.shape == Shape::Burst {
            // Being destroyed is what sets it off.
            self.damage(id, Part::Body, i32::MAX / 2);
            return;
        }
        let (strikes, cells) = self.strikes(&unit, &attack, aim);
        self.tell(|| Event::Fired { unit: id, source, shape: attack.shape, from: unit.cell, aim, cells: cells.clone() });
        self.strike(&strikes, attack.pull, unit.cell);
    }

    /// Damage first, all at once, then anything that moves.
    fn strike(&mut self, strikes: &[Strike], pull: i32, puller: Cell) {
        let hit: Vec<Option<u32>> = strikes.iter().map(|s| self.unit_at(s.cell).map(|u| u.id)).collect();
        for (strike, unit) in strikes.iter().zip(&hit) {
            if self.map.tile(strike.cell).feature == Feature::Tree {
                Arc::make_mut(&mut self.map).change(strike.cell, |t| t.feature = Feature::Scrub);
                let cell = strike.cell;
                self.tell(|| Event::Felled { cell });
            }
            if let Some(id) = unit {
                self.hurt(*id, strike.damage, strike.way.map(Dir::back));
            }
        }
        for (strike, unit) in strikes.iter().zip(&hit) {
            let (Some(id), Some(way)) = (unit, strike.way) else { continue };
            for _ in 0..strike.push {
                if !self.shove(*id, way, None) {
                    break;
                }
            }
            for _ in 0..pull {
                if !self.shove(*id, way.back(), Some(puller)) {
                    break;
                }
            }
        }
    }

    /// A hit from one side of a unit, or from above.
    fn hurt(&mut self, id: u32, amount: i32, from: Option<Dir>) {
        let Some(unit) = self.unit(id).copied() else { return };
        if self.nature(&unit).shield && from == Some(unit.facing) {
            self.tell(|| Event::Blocked { unit: id, cell: unit.cell });
            return;
        }
        let part = self.struck(&unit, from);
        let mut amount = amount;
        if id == MECH && part == Part::Body && amount > 0 {
            amount -= std::mem::take(&mut self.plate);
            if amount <= 0 {
                self.tell(|| Event::Blocked { unit: id, cell: unit.cell });
            }
        }
        if amount > 0 {
            self.damage(id, part, amount);
        }
    }

    fn damage(&mut self, id: u32, part: Part, amount: i32) {
        let Some(at) = self.units.iter().position(|u| u.id == id) else { return };
        let had = self.units[at].armour[part as usize];
        if had <= 0 {
            return;
        }
        let left = (had - amount).max(0);
        let cell = self.units[at].cell;
        self.units[at].armour[part as usize] = left;
        // Anything that's hurt notices.
        self.units[at].awake = true;
        let bursting = self.nature(&self.units[at]).bursts && left == 0;
        if !bursting {
            self.tell(|| Event::Hit { unit: id, part, amount: had - left, left, cell });
        }
        if left > 0 {
            return;
        }
        if part != Part::Body {
            self.tell(|| Event::Wrecked { unit: id, part });
            return;
        }
        self.destroy(at, false);
    }

    fn destroy(&mut self, at: usize, drowned: bool) {
        let unit = self.units.remove(at);
        let (id, cell) = (unit.id, unit.cell);
        let foe = self.foe_of(&unit);
        let scrap = foe.map_or(0, |f| f.scrap);
        let burst = foe.filter(|f| f.nature.bursts && !drowned).and_then(|f| f.attack);
        let working = foe.and_then(|f| f.rig.as_ref()).into_iter().flat_map(|r| Side::BOTH.map(|s| (s, r.weapon(s))));
        let whole: Vec<String> = working.filter_map(|(s, w)| w.filter(|_| unit.left_of(s.part()) > 0)).map(|w| w.id.clone()).collect();
        self.scrap += scrap;
        self.spoils.extend(whole);
        if drowned {
            self.tell(|| Event::Drowned { unit: id, cell });
        }
        self.tell(|| Event::Destroyed { unit: id, cell, scrap });
        if let Some(attack) = burst {
            let strikes: Vec<Strike> =
                Dir::ALL.iter().map(|d| Strike { cell: cell.step(*d), damage: attack.damage, way: Some(*d), push: attack.push }).collect();
            let strikes: Vec<Strike> = strikes.into_iter().filter(|s| self.map.has(s.cell)).collect();
            self.tell(|| Event::Burst { cell, cells: strikes.iter().map(|s| s.cell).collect() });
            self.strike(&strikes, 0, cell);
        }
    }

    /// Moves a unit one tile by force. Gives false once it can't go any further.
    /// `towards` is who is dragging it, and it stops beside them.
    fn shove(&mut self, id: u32, way: Dir, towards: Option<Cell>) -> bool {
        let Some(unit) = self.unit(id).copied() else { return false };
        let to = unit.cell.step(way);
        if self.nature(&unit).fixed || !self.map.has(to) || towards == Some(to) {
            return false;
        }
        let (here, there) = (self.map.tile(unit.cell), self.map.tile(to));
        let water = there.ground == Ground::Water;
        let heavy = self.rig_of(&unit).is_some();
        let up = there.high && !here.high && !here.ramp;
        let blocked = up || matches!(there.feature, Feature::Tree | Feature::Rock) || (water && heavy);
        let other = self.unit_at(to).map(|u| u.id);
        if blocked || other.is_some() {
            self.tell(|| Event::Collided { unit: id, cell: unit.cell });
            self.hurt(id, COLLISION, Some(way));
            if let Some(other) = other {
                self.hurt(other, COLLISION, Some(way.back()));
            }
            return false;
        }
        let at = self.units.iter().position(|u| u.id == id).expect("it was just found");
        self.units[at].cell = to;
        self.tell(|| Event::Shoved { unit: id, from: unit.cell, to });
        if water {
            self.destroy(at, true);
            return false;
        }
        if here.high && !there.high && !there.ramp {
            self.hurt(id, COLLISION, None);
        }
        true
    }
}

/// The two ways a weapon on this side can be pointed.
pub(crate) fn arc(facing: Dir, side: Side) -> [Dir; 2] {
    [facing, match side {
        Side::Left => facing.left(),
        Side::Right => facing.right(),
    }]
}

#[cfg(test)]
#[path = "battle_tests.rs"]
mod tests;
