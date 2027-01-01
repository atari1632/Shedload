//! One battle on one map: what the mech can do, what a hit does, and whose turn it is.
//! How attacks reach is in `shots.rs`, and what enemies decide is in `enemy.rs`.

use std::sync::Arc;

use crate::content::Content;
use crate::grid::{Cell, Dir};
use crate::map::{Drive, Feature, Going, Ground, Map};
use crate::hazards::{Hazard, Lying};
use crate::parts::{Arc as Reaches, Attack, Damage, Foe, GADGETS, Goal, Mission, Nature, PARTS, Part, RAM, Rig, SIDES, Shape, Side, Trick, Twist, Weapon};
use crate::reach::Reach;
use crate::rng::Rng;
use crate::shots::Strike;

/// The mech is always this one.
pub const MECH: u32 = 0;
/// Turns between hunters, once the alarm has gone.
pub const HUNTER_EVERY: i32 = 3;
/// Damage to both when something is shoved into something else.
pub const COLLISION: i32 = 10;
/// What's in a cache, besides what it adds to the salvage.
pub const CACHE_SCRAP: i32 = 3;
/// How close the mech can come before a group notices it, in most places.
pub const SIGHT: i32 = 9;
/// How far lightning and ricochets jump, and what's left of the damage each time, in percent.
pub const JUMP: i32 = 3;
pub const JUMPED: i32 = 70;
/// How many allies the mech can have out at once. One more, and the first goes home.
pub const MOST_ALLIES: usize = 3;
/// How far off an ally notices somebody to bite. Any further, and it stays with the mech.
const ALLY_SIGHT: i32 = 8;
/// Percent less damage to a mech that's anchored.
const DUG_IN: i32 = 30;
/// One enemy in this many has something rare on it: about one in a whole run.
pub const RARE: usize = 55;
/// One in this many of the others has an ordinary component on it.
pub const CARRIES: usize = 2;
/// How close the mech has to pass to pick up what's been dropped.
pub const GRAB: i32 = 1;
/// How many of what an enemy lets out there can be at once.
pub const BROOD: usize = 3;
/// How far off a thief keeps, once it has something.
const FLEES: i32 = 8;

/// Things the mech can be told to do in a turn: a move or a turn on the spot, a shot, or a
/// gadget.
pub const ACTIONS: i32 = 3;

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
    /// An ordinary enemy's first, which is mostly its only one.
    Own,
    /// Its other one, if it has two.
    Second,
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
    pub armour: [i32; PARTS],
    /// Acid on each part. It eats that much armour at the end of the turn, then halves.
    pub acid: [i32; PARTS],
    /// Turns until each weapon has reloaded, in the order of [`Side::ALL`].
    pub waits: [i32; SIDES],
    /// Shots left in each before then.
    pub shots: [i32; SIDES],
    pub heat: i32,
    /// Can't move next turn, or only half as far.
    pub stuck: bool,
    pub slow: bool,
    /// How much more the next hits do this turn, in percent.
    pub mark: i32,
    pub awake: bool,
    /// Enemies in one group wake together.
    pub group: u8,
    pub threats: [Option<Threat>; SIDES],
    /// Something it drops when it's beaten, by its place in [`Content::components`].
    pub carries: Option<u16>,
    /// A mech that was put together for this battle, by its place in the list of those.
    pub rig: Option<u8>,
    /// Turns until it has blown another bubble, or 0 if there's one round it. Only some do.
    pub bubble: i32,
    /// Whether it has already hopped out of the way this turn.
    pub dodged: bool,
    /// Turns it's been awake, for something that grows up.
    pub age: i32,
    /// Who has it on a line, and how many tiles long that is.
    pub held: Option<(u32, i32)>,
    /// Turns running that it has ended in the storm.
    pub caught: i32,
}

/// A component that fell off an enemy, and hasn't been picked up yet.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Drop {
    pub cell: Cell,
    /// Its place in [`Content::components`].
    pub piece: u16,
    /// The enemy that has made off with it.
    pub held: Option<u32>,
}

impl Unit {
    pub fn left_of(&self, part: Part) -> i32 {
        self.armour[part as usize]
    }
}

/// How something was hurt.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum How {
    Shot(Damage),
    Acid,
    Burnt,
    /// Shoved into something, or off a ledge.
    Bumped,
    Overheated,
    /// Left standing in the sea.
    Soaked,
    /// Left behind in the storm.
    Engulfed,
}

/// Something a hit leaves on whatever it hits, besides the damage.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Ailment {
    Acid(i32),
    Stuck,
    Slow,
    Marked(i32),
    /// Tied to whoever did it, by a line this long.
    Held(i32),
}

/// One round, on its way to somebody.
#[derive(Clone, Copy, Debug)]
struct Blow {
    amount: i32,
    how: How,
    pierce: i32,
    quiet: bool,
    /// Whether a mirror would send it back.
    straight: bool,
}

impl Blow {
    fn bump() -> Blow {
        Blow::plain(COLLISION, How::Bumped)
    }

    fn of(attack: &Attack, amount: i32) -> Blow {
        Blow { amount, how: How::Shot(attack.kind), pierce: attack.pierce, quiet: attack.quiet, straight: attack.shape.straight() }
    }

    fn plain(amount: i32, how: How) -> Blow {
        Blow { amount, how, pierce: 0, quiet: false, straight: false }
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
    /// Uses the gadget in one of [`crate::Place::GADGETS`].
    Gadget { slot: usize, aim: Aim },
    EndTurn,
}

/// Why something can't be done.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refused {
    Over,
    CantReach,
    /// It can fire again in this many turns.
    Reloading(i32),
    /// It's too big to fire once the mech has moved.
    Unsettled,
    /// That side of the mech, or too near or far.
    OutOfReach,
    /// The turbo is running.
    Sprinting,
    /// The turbo can't run, because something has been fired.
    Fired,
    /// It can't move this turn, whatever pushes it.
    Stuck,
    /// Every action of the turn has been taken.
    Spent,
    /// It would do nothing.
    Pointless,
    /// There's nothing fitted there.
    Nothing,
    /// An enemy nearby won't let any gadget work.
    Jammed,
}

impl Refused {
    /// The same, for the player.
    pub fn words(self) -> String {
        match self {
            Refused::Over => "The battle is over.".into(),
            Refused::CantReach => "That's too far this turn.".into(),
            Refused::Reloading(1) => "It's ready next turn.".into(),
            Refused::Reloading(n) => format!("It's ready in {n} turns."),
            Refused::Unsettled => "It has to stand still for that. Fire before you move.".into(),
            Refused::OutOfReach => "It can't reach there from this side.".into(),
            Refused::Sprinting => "Not with the turbo on.".into(),
            Refused::Fired => "Not once you've fired something this turn.".into(),
            Refused::Stuck => "The mech can't move this turn.".into(),
            Refused::Spent => "No actions left this turn.".into(),
            Refused::Pointless => "There's nothing for it to do yet.".into(),
            Refused::Nothing => "There's nothing fitted there.".into(),
            Refused::Jammed => "Something close by is jamming it.".into(),
        }
    }
}

/// What happened, in order, for the screen to show.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Event {
    TurnStarted { turn: i32 },
    /// The storm has shown up or come further. It covers `front` columns now, and will cover
    /// `next` of them in a turn's time.
    Swept { front: i32, next: i32 },
    Moved { unit: u32, path: Vec<Cell>, facing: Dir },
    Crushed { cell: Cell },
    /// One round. `cells` are the tiles it passes through or lands on.
    Fired { unit: u32, source: Source, shape: Shape, kind: Damage, round: i32, from: Cell, aim: Aim, cells: Vec<Cell> },
    /// It jumped from one tile to another.
    Jumped { from: Cell, to: Cell },
    Hit { unit: u32, part: Part, how: How, amount: i32, left: i32, cell: Cell },
    /// It'll feel this later.
    Suffers { unit: u32, what: Ailment, cell: Cell },
    /// Something was left on the ground, or is gone from it.
    Laid { cell: Cell, what: Lying, turns: i32 },
    Cleared { cell: Cell, what: Lying },
    /// A shield stopped it.
    Blocked { unit: u32, cell: Cell },
    Wrecked { unit: u32, part: Part },
    Overheated { part: Part, damage: i32 },
    Felled { cell: Cell },
    Shoved { unit: u32, from: Cell, to: Cell },
    /// The mech didn't stop where it meant to.
    Slid { from: Cell, to: Cell },
    Collided { unit: u32, cell: Cell },
    Drowned { unit: u32, cell: Cell },
    /// It went down a gap.
    Fell { unit: u32, cell: Cell },
    Destroyed { unit: u32, cell: Cell, scrap: i32 },
    Burst { cell: Cell, cells: Vec<Cell> },
    /// The mech used a gadget. `cells` are the tiles it does it to.
    Used { slot: usize, trick: Trick, cell: Cell, cells: Vec<Cell> },
    /// It went over whatever was in the way.
    Flew { unit: u32, from: Cell, to: Cell, facing: Dir },
    Mended { unit: u32, part: Part, amount: i32, left: i32, cell: Cell },
    /// Something in the body wouldn't let it die, this once.
    Survived { unit: u32, cell: Cell },
    /// The mech opened a cache.
    Opened { cell: Cell, scrap: i32 },
    Woke { unit: u32 },
    Threatened { unit: u32 },
    Arrived { unit: u32, cell: Cell },
    /// An ally came out of a weapon, or went home to make room for another.
    Called { unit: u32, cell: Cell },
    Left { unit: u32, cell: Cell },
    /// There's nobody else left to bite, so an ally has its eye on the mech.
    Turned { unit: u32, cell: Cell },
    /// Something fell off an enemy, and lies there until somebody passes.
    Dropped { cell: Cell, piece: String },
    /// The mech picked it up. It's safe from here on, whatever happens to the mech.
    Took { cell: Cell, piece: String },
    /// An enemy did.
    Stole { unit: u32, cell: Cell, piece: String },
    /// An enemy let another out, or came apart into it.
    Hatched { unit: u32, cell: Cell },
    /// One turned into another.
    Grew { unit: u32, into: u32, cell: Cell },
    /// A bubble took a shot, and there's another one.
    Popped { unit: u32, cell: Cell },
    Bubbled { unit: u32, cell: Cell },
    /// It hopped out of the way.
    Dodged { unit: u32, from: Cell, to: Cell },
    /// A shot went back to whoever fired it.
    Returned { unit: u32, from: Cell, to: Cell },
    /// The line that somebody was on has snapped.
    Freed { unit: u32, cell: Cell },
    /// What the area does, it did. `cells` are where the rocks came down, if that's what it was.
    CameRound { twist: Twist, cells: Vec<Cell> },
    /// The enemies are built against another kind of damage now.
    Learnt { kind: Damage },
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
    /// Where it is, by its place in [`Content::areas`].
    pub area: usize,
    pub goal: Goal,
    pub turn: i32,
    /// Actions left this turn, out of [`ACTIONS`].
    pub actions: i32,
    /// Moves left this turn, and how many it started with.
    pub moves: i32,
    pub full_moves: i32,
    pub scrap: i32,
    pub alarm: i32,
    /// No storm comes. Only on the test range, and in tests that are about something else.
    pub(crate) calm: bool,
    tough: i32,
    /// The ones that haven't been opened.
    pub caches: Vec<Cell>,
    /// What's lying on the ground, waiting for somebody.
    pub hazards: Vec<Hazard>,
    /// Components lying about, and those a thief has.
    pub drops: Vec<Drop>,
    /// What's been picked up, by id.
    pub spoils: Vec<String>,
    /// Enemy mechs that were put together for this battle.
    rigs: Vec<Arc<Rig>>,
    /// Shots each weapon has taken this turn, and turns it's been left alone.
    fired: [i32; SIDES],
    idle: [i32; SIDES],
    /// Whether the mech has left its tile this turn.
    moved: bool,
    /// Whether a shot has been let off its heat this turn.
    cooled: bool,
    /// What the body's plate still takes off the next hit.
    plate: i32,
    /// Turns until each gadget can be used again.
    pub waits: [i32; GADGETS],
    /// Whether the turbo is running, and whether the mech is spiked to the ground.
    pub sprinting: bool,
    pub anchored: bool,
    /// Damage that a dome will still take this turn.
    pub dome: i32,
    /// Whether it has used up the one time it doesn't die.
    survived: bool,
    /// Who the mech's spikes have caught this turn.
    spiked: Vec<u32>,
    /// Whose bubbles the shot that's under way has burst.
    popped: Vec<u32>,
    /// What a mirror has sent back of it.
    returned: i32,
    /// Where rocks come down at the end of this turn.
    pub rocks: Vec<Cell>,
    /// What the enemies are built against, where they learn.
    pub learnt: Option<Damage>,
    /// Whether the enemies are deciding what to do next turn.
    planning: bool,
    hunters: Arc<Vec<usize>>,
    next_hunter: usize,
    next_id: u32,
    /// Whether the allies have nobody left to bite but the mech.
    hungry: bool,
    rng: Rng,
    pub ended: Option<Outcome>,
    /// Off for automatic players, which don't need to be told.
    pub(crate) recording: bool,
    /// For looking ahead: the mech stops where it means to, because nobody knows where it'll slide.
    pub(crate) steady: bool,
    events: Vec<Event>,
}

/// Everything about where a battle stands, for comparing two.
impl PartialEq for Battle {
    fn eq(&self, other: &Self) -> bool {
        self.map == other.map
            && self.units == other.units
            && (&self.caches, &self.hazards, &self.spoils, &self.drops) == (&other.caches, &other.hazards, &other.spoils, &other.drops)
            && (self.fired, self.idle, self.moved, self.plate) == (other.fired, other.idle, other.moved, other.plate)
            && (&self.rocks, self.learnt) == (&other.rocks, other.learnt)
            && (self.waits, self.sprinting, self.anchored, self.dome, self.survived)
                == (other.waits, other.sprinting, other.anchored, other.dome, other.survived)
            && (self.actions, self.calm) == (other.actions, other.calm)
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
    pub fn damaged(content: &Arc<Content>, mission: &Mission, rig: Rig, armour: [i32; PARTS], seed: u64) -> Self {
        let mut rng = Rng::new(seed);
        let made = crate::mapgen::generate(content, mission, &mut rng);
        let mut battle = Self::on(content, made.map, rig, made.start, made.placed, mission, rng);
        battle.units[0].armour = armour;
        battle.caches = made.caches;
        battle.set_moves();
        battle
    }

    pub(crate) fn on(content: &Arc<Content>, map: Map, mut rig: Rig, start: Cell, placed: Vec<(usize, u8, Cell)>, mission: &Mission, mut rng: Rng) -> Self {
        // A few of them, for when there's a choice of who comes.
        let hunters: Vec<usize> = (0..2).flat_map(|_| &mission.hunters).map(|h| if h.len() > 1 { h[rng.below(h.len())] } else { h[0] }).collect();
        // A hot day, or a cold one.
        rig.body.cooling += content.areas.get(mission.area).map_or(0, |a| a.cooling);
        let mech = Unit {
            id: MECH,
            foe: None,
            cell: start,
            facing: Dir::East,
            armour: rig.armour(),
            acid: [0; PARTS],
            waits: [0; SIDES],
            shots: full_shots(&rig),
            heat: 0,
            stuck: false,
            slow: false,
            mark: 0,
            awake: true,
            group: u8::MAX,
            threats: [None; SIDES],
            carries: None,
            rig: None,
            bubble: 0,
            dodged: false,
            age: 0,
            held: None,
            caught: 0,
        };
        let mut battle = Battle {
            content: content.clone(),
            rig: Arc::new(rig),
            map: Arc::new(map),
            units: vec![mech],
            area: mission.area,
            goal: mission.goal,
            turn: 0,
            actions: 0,
            calm: false,
            moves: 0,
            full_moves: 0,
            scrap: 0,
            alarm: mission.alarm,
            tough: mission.tough,
            caches: Vec::new(),
            hazards: Vec::new(),
            drops: Vec::new(),
            spoils: Vec::new(),
            rigs: Vec::new(),
            fired: [0; SIDES],
            idle: [0; SIDES],
            moved: false,
            cooled: false,
            plate: 0,
            waits: [0; GADGETS],
            sprinting: false,
            anchored: false,
            dome: 0,
            survived: false,
            spiked: Vec::new(),
            popped: Vec::new(),
            returned: 0,
            rocks: Vec::new(),
            learnt: None,
            planning: false,
            hunters: Arc::new(hunters),
            next_hunter: 0,
            next_id: 1,
            hungry: false,
            rng,
            ended: None,
            recording: true,
            steady: false,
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
        let content = self.content.clone();
        let f = &content.foes[foe];
        let carries = self.found_on(id, f);
        let rig = f.scavenged.then(|| {
            let mut rig = crate::build::rival_mech(&content, &mut self.luck_of(id)).rig(&content);
            rig.body.armour = f.armour;
            self.rigs.push(Arc::new(rig));
            (self.rigs.len() - 1) as u8
        });
        let rigged = rig.map(|r| &*self.rigs[r as usize]).or(f.rig.as_ref());
        let armour = self.full(f, rigged);
        let shots = rigged.map_or([0; SIDES], full_shots);
        self.units.push(Unit {
            id,
            foe: Some(foe as u8),
            cell,
            facing: Dir::West,
            armour,
            acid: [0; PARTS],
            waits: [0; SIDES],
            shots,
            heat: 0,
            stuck: false,
            slow: false,
            mark: 0,
            awake: f.nature.tame,
            group,
            threats: [None; SIDES],
            carries,
            rig,
            bubble: 0,
            dodged: false,
            age: 0,
            held: None,
            caught: 0,
        });
        id
    }

    /// Luck for one enemy by itself, so that it doesn't change who turns up where.
    fn luck_of(&self, id: u32) -> Rng {
        Rng::new(self.rng.clone().next_u64() ^ u64::from(id))
    }

    /// What a new enemy has on it, if anything. It's settled as it's placed, so that you can
    /// see who has something before you fight them.
    fn found_on(&self, id: u32, foe: &Foe) -> Option<u16> {
        // Anything that isn't worth any scrap isn't worth looking through.
        if foe.nature.target || foe.nature.tame || foe.scrap == 0 {
            return None;
        }
        let mut luck = self.luck_of(id);
        let all = |fits: &dyn Fn(&crate::Component) -> bool| (0..self.content.components.len()).filter(|c| fits(&self.content.components[*c])).collect::<Vec<_>>();
        let rare = all(&|c| c.rare);
        if !rare.is_empty() && luck.below(RARE) == 0 {
            return Some(rare[luck.below(rare.len())] as u16);
        }
        // A mech drops parts of itself.
        if foe.scavenged || foe.rig.is_some() || !foe.nature.steals && luck.below(CARRIES) > 0 {
            return None;
        }
        let some = all(&|c| !c.plain && !c.rare && (foe.drops.is_empty() || foe.drops.contains(&c.place)));
        (!some.is_empty()).then(|| some[luck.below(some.len())] as u16)
    }

    /// An enemy's armour when it's whole.
    fn full(&self, foe: &Foe, rig: Option<&Rig>) -> [i32; PARTS] {
        let mut armour = rig.map_or([foe.armour, 0, 0, 0, 0], Rig::armour);
        armour[0] += if foe.nature.tame { 0 } else { self.tough };
        armour
    }

    // ---- Looking ----

    /// How much armour a unit has when it's whole.
    pub fn full_armour(&self, unit: &Unit) -> [i32; PARTS] {
        self.foe_of(unit).map_or_else(|| self.rig.armour(), |f| self.full(f, self.rig_of(unit)))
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
        self.units.iter().filter(|u| u.foe.is_some() && !self.nature(u).tame)
    }

    /// Whoever the mech has let out, oldest first. They may not be on its side any more.
    pub fn allies(&self) -> impl Iterator<Item = &Unit> {
        self.units.iter().filter(|u| self.nature(u).tame)
    }

    /// Whether it's the mech, or on its side. An ally is, for as long as there's an enemy
    /// to bite.
    pub fn ours(&self, unit: &Unit) -> bool {
        unit.foe.is_none() || self.nature(unit).bait || self.nature(unit).tame && self.enemies().next().is_some()
    }

    /// Lets everybody know when the allies change their minds about the mech.
    fn change_minds(&mut self) {
        let hungry = self.enemies().next().is_none();
        if hungry && !self.hungry && self.ended.is_none() {
            for (unit, cell) in self.allies().filter(|u| !self.nature(u).bait).map(|u| (u.id, u.cell)).collect::<Vec<_>>() {
                self.tell(|| Event::Turned { unit, cell });
            }
        }
        self.hungry = hungry;
    }

    /// What an enemy would drop if it were beaten now: what it has on it, whatever it has
    /// stolen, and the best piece of each part of a mech that still works.
    pub fn carried(&self, unit: &Unit) -> Vec<&crate::Component> {
        let stolen = self.drops.iter().filter(|d| d.held == Some(unit.id)).map(|d| d.piece);
        let mut all: Vec<&crate::Component> = unit.carries.into_iter().chain(stolen).filter_map(|c| self.content.components.get(usize::from(c))).collect();
        let Some(rig) = self.rig_of(unit).filter(|_| unit.foe.is_some()) else { return all };
        let made = [Some(&rig.body.pieces), Some(&rig.chassis.pieces)].into_iter().chain(rig.weapons.iter().map(|w| w.as_ref().map(|w| &w.pieces)));
        for (part, pieces) in Part::ALL.into_iter().zip(made) {
            if unit.left_of(part) == 0 {
                continue;
            }
            let worth = pieces.into_iter().flatten().filter_map(|id| self.content.component(id)).filter(|c| !c.plain);
            all.extend(worth.max_by_key(|c| c.price));
        }
        all
    }

    /// Whether it's somewhere that nothing can hurt it.
    pub fn hidden(&self, unit: &Unit) -> bool {
        self.nature(unit).digs && unit.threats.iter().all(Option::is_none)
    }

    /// Whoever could be hit on a tile.
    pub fn hittable(&self, cell: Cell) -> Option<&Unit> {
        self.unit_at(cell).filter(|u| !self.hidden(u))
    }

    /// Whether an enemy is keeping the mech's gadgets from working.
    pub fn jammed(&self) -> bool {
        self.mech().is_some_and(|m| self.enemies().any(|u| u.awake && u.cell.apart(m.cell) <= self.nature(u).jams))
    }

    pub fn foe_of(&self, unit: &Unit) -> Option<&Foe> {
        unit.foe.map(|f| &self.content.foes[f as usize])
    }

    /// What it's built from, if it's a mech.
    pub fn rig_of(&self, unit: &Unit) -> Option<&Rig> {
        match self.foe_of(unit) {
            None => Some(&self.rig),
            Some(f) => unit.rig.map(|r| &*self.rigs[r as usize]).or(f.rig.as_ref()),
        }
    }

    pub fn name_of(&self, unit: &Unit) -> &str {
        self.foe_of(unit).map_or("Your mech", |f| &f.name)
    }

    pub fn nature(&self, unit: &Unit) -> Nature {
        self.foe_of(unit).map_or(Nature::default(), |f| f.nature)
    }

    pub fn going_of(&self, unit: &Unit) -> Going {
        let going = self.rig_of(unit).map_or_else(|| self.foe_of(unit).map_or(Drive::Legs, |f| f.drive).into(), |r| r.chassis.going());
        // Whoever is quick enough can take the same leap as the mech.
        let quick = unit.id == MECH || self.foe_of(unit).is_some_and(|f| f.speed >= self.run_up());
        Going { leap: if quick { self.run_up() } else { 0 }, ..going }
    }

    /// How much less of one kind of damage it takes, in percent.
    pub fn resists(&self, unit: &Unit, kind: Damage) -> i32 {
        let all = self.rig_of(unit).map_or_else(|| self.foe_of(unit).map_or([0; 4], |f| f.resist), |r| r.body.resist);
        all[kind as usize] + self.known(unit, kind)
    }

    /// What it takes off every round that hits it.
    pub fn plating(&self, unit: &Unit) -> i32 {
        self.rig_of(unit).map_or_else(|| self.foe_of(unit).map_or(0, |f| f.plating), |r| r.body.plating)
    }

    /// How close the mech can come before anybody notices.
    pub fn sight(&self) -> i32 {
        (self.content.areas.get(self.area).map_or(SIGHT, |a| a.sight) - self.rig.body.unseen).max(2)
    }

    /// The weapon on one side of a mech, if it still works.
    pub fn working(&self, unit: &Unit, side: Side) -> Option<&Weapon> {
        self.rig_of(unit)?.weapon(side).filter(|_| unit.left_of(side.part()) > 0)
    }

    /// The attack a unit would make. A mech with no working weapon on a side rams.
    pub fn attack_of(&self, unit: &Unit, source: Source) -> Option<Attack> {
        let attack = match source {
            Source::Own => self.foe_of(unit)?.attack,
            Source::Second => self.foe_of(unit)?.second,
            Source::Arm(side) => {
                self.rig_of(unit)?;
                Some(self.working(unit, side).map_or(RAM, |w| w.attack))
            }
        };
        attack.map(|a| self.as_seen(a))
    }

    /// The part of a unit that a hit from this side strikes. From above, it's a roof gun, or
    /// the body.
    pub fn struck(&self, unit: &Unit, from: Option<Dir>) -> Part {
        if self.rig_of(unit).is_none() {
            return Part::Body;
        }
        let part = match from {
            Some(d) if d == unit.facing.back() => Part::Chassis,
            Some(d) if d == unit.facing.left() => Part::Left,
            Some(d) if d == unit.facing.right() => Part::Right,
            None => Part::Roof,
            _ => Part::Body,
        };
        if unit.left_of(part) > 0 { part } else { Part::Body }
    }

    /// What a round does to a unit once its armour has had a say. Something always gets
    /// through.
    pub fn softened(&self, unit: &Unit, kind: Damage, pierce: i32, amount: i32) -> i32 {
        if amount <= 0 {
            return 0;
        }
        let plating = self.plating(unit);
        let resist = self.resists(unit, kind);
        let taken = amount * (100 + unit.mark) / 100 * (100 - resist).max(0) / 100;
        let taken = (taken - if plating > 0 { (plating - pierce).max(0) } else { 0 }).max(1);
        match self.nature(unit).padded {
            0 => taken,
            most => taken.min(most),
        }
    }

    /// Where the mech can go now, and what each place costs.
    pub fn reach(&self) -> Option<Reach> {
        let mech = self.mech().filter(|_| self.ended.is_none() && self.actions > 0)?;
        Some(Reach::of(self, mech, self.moves, self.moves == self.full_moves))
    }

    /// What one side could do now, wherever it's pointed.
    pub fn ready(&self, side: Side) -> Result<Attack, Refused> {
        let Some(mech) = self.mech().filter(|_| self.ended.is_none()) else { return Err(Refused::Over) };
        let at = side as usize;
        if self.actions == 0 {
            return Err(Refused::Spent);
        }
        if self.sprinting {
            return Err(Refused::Sprinting);
        }
        let Some(weapon) = self.working(mech, side) else {
            // There's nothing to ram with on the roof.
            return if side == Side::Roof || self.fired[at] > 0 { Err(Refused::Reloading(1)) } else { Ok(RAM) };
        };
        match mech.waits[at] {
            0 if self.fired[at] >= weapon.pulls => Err(Refused::Reloading(1)),
            0 if weapon.settles && self.moved && !self.anchored => Err(Refused::Unsettled),
            0 => Ok(self.as_seen(weapon.attack)),
            n => Err(Refused::Reloading(n)),
        }
    }

    /// Shots a weapon on the mech can still take this turn.
    pub fn pulls_left(&self, side: Side) -> i32 {
        let Some(weapon) = self.mech().and_then(|m| self.working(m, side)) else { return 0 };
        weapon.pulls - self.fired[side as usize]
    }

    /// The directions one side of a mech can fire in, when it faces one way.
    pub(crate) fn ways(&self, unit: &Unit, facing: Dir, side: Side) -> Vec<Dir> {
        let own = if side == Side::Left { facing.left() } else { facing.right() };
        match self.working(unit, side).map_or(Reaches::Side, |w| w.arc) {
            Reaches::Ahead => vec![facing],
            Reaches::Side => vec![facing, own],
            Reaches::Wide => vec![facing, own, own.back()],
            Reaches::Every => Dir::ALL.to_vec(),
        }
    }

    /// Every way a weapon can be pointed from here. Ahead, and to its own side.
    pub fn aims(&self, side: Side) -> Vec<Aim> {
        match (self.mech(), self.ready(side)) {
            (Some(mech), Ok(attack)) => {
                let mut aims = crate::shots::aims(&self.map, &attack, mech.cell, &self.ways(mech, mech.facing, side));
                aims.retain(|aim| match aim {
                    // A shot round a corner only goes where it can get to.
                    Aim::Spot(spot) if attack.shape == Shape::Corner => self.strikes(mech, &attack, *aim).1.last() == Some(spot),
                    Aim::Spot(spot) if attack.mines => self.map.tile(*spot).open() && self.unit_at(*spot).is_none_or(|u| !self.ours(u) && self.going_of(u).drive != Drive::Air),
                    _ => true,
                });
                aims
            }
            _ => Vec::new(),
        }
    }

    /// What an attack from a unit would hit if it were made now.
    pub fn strikes(&self, unit: &Unit, attack: &Attack, aim: Aim) -> (Vec<Strike>, Vec<Cell>) {
        if attack.shape == Shape::Track {
            let other = |c| self.units.iter().any(|u| u.cell == c && u.id != unit.id && !self.hidden(u));
            // It follows whatever it's after, which might be made of cardboard.
            let lured = |m: &&Unit| self.nature(m).bait && aim == Aim::Spot(m.cell);
            let after = self.units.iter().find(lured).or(self.mech());
            let seen = |m: &&Unit| m.cell.apart(unit.cell) <= attack.reach && crate::shots::sees(&self.map, attack, unit.cell, m.cell, other);
            let mech = after.filter(seen).map(|m| m.cell);
            let strike = |cell| Strike { cell, damage: attack.damage, way: Some(unit.cell.towards(cell)), push: attack.push, jumped: None };
            return (mech.map(strike).into_iter().collect(), mech.into_iter().collect());
        }
        let (mut strikes, cells) = crate::shots::trace(&self.map, attack, unit.cell, aim, |c| self.units.iter().any(|u| u.cell == c && u.id != unit.id && !self.hidden(u)));
        self.jump(unit, attack, &mut strikes);
        (strikes, cells)
    }

    /// Lightning and ricochets go on from the last thing they hit to the nearest that
    /// hasn't been, whoever it belongs to.
    fn jump(&self, unit: &Unit, attack: &Attack, strikes: &mut Vec<Strike>) {
        let Some(mut from) = strikes.iter().rev().map(|s| s.cell).find(|c| self.hittable(*c).is_some()).filter(|_| attack.chain > 0) else { return };
        let mut been: Vec<Cell> = strikes.iter().map(|s| s.cell).chain([unit.cell]).collect();
        let mut damage = attack.damage;
        for _ in 0..attack.chain {
            damage = damage * JUMPED / 100;
            let near = self.units.iter().filter(|u| !self.hidden(u)).map(|u| u.cell).filter(|c| c.apart(from) <= JUMP && !been.contains(c));
            let Some(to) = near.min_by_key(|c| (c.apart(from), *c)) else { return };
            strikes.push(Strike { cell: to, damage, way: Some(from.towards(to)), push: 0, jumped: Some(from) });
            been.push(to);
            from = to;
        }
    }

    /// The tiles an enemy's threats make dangerous to the mech, wherever it goes next.
    pub fn danger(&self, unit: &Unit) -> Vec<(Cell, i32)> {
        let taken = |c| self.units.iter().any(|u| u.cell == c && u.id != unit.id && u.id != MECH && !self.hidden(u));
        let each = unit.threats.iter().flatten().filter_map(|t| Some((self.attack_of(unit, t.source)?, t.aim)));
        // What the mech would lose, however many rounds it takes.
        let felt = |a: &Attack, n: i32| a.rounds * self.mech().map_or(n, |m| self.softened(m, a.kind, a.pierce, n));
        // One that's after a decoy isn't after the mech.
        let each = each.filter(|(a, aim)| a.shape != Shape::Track || matches!(aim, Aim::Way(_)));
        each.flat_map(|(a, aim)| crate::shots::covers(&self.map, &a, unit.cell, aim, taken).into_iter().map(move |(c, n)| (c, felt(&a, n)))).collect()
    }

    /// What an enemy is after: the mech, or a decoy that's nearer.
    pub(crate) fn after(&self, unit: &Unit) -> Option<Cell> {
        let mech = self.mech()?.cell;
        let decoys = self.units.iter().filter(|u| self.nature(u).bait).map(|u| u.cell);
        let near = decoys.min_by_key(|c| (c.apart(unit.cell), *c)).filter(|c| c.apart(unit.cell) < mech.apart(unit.cell));
        Some(near.unwrap_or(mech))
    }

    /// Where an enemy is off to, and how far from it it stops. Some have better things to do
    /// than go after the mech.
    pub(crate) fn errand(&self, unit: &Unit) -> Option<(Cell, i32)> {
        let (after, foe) = (self.after(unit)?, self.foe_of(unit)?);
        if foe.nature.covers > 0 && foe.attack.is_none() {
            // Whoever is nearest the trouble needs it most.
            let friends = self.enemies().filter(|u| u.id != unit.id && u.awake && self.nature(u).covers == 0);
            let first = friends.min_by_key(|u| (u.cell.apart(after), u.id));
            return Some(first.map_or((after, foe.keeps), |u| (u.cell, 1)));
        }
        if foe.nature.mends > 0 {
            let hurt = |u: &&Unit| (0..PARTS).map(|i| self.full_armour(u)[i] - u.armour[i]).sum::<i32>();
            let friends = self.enemies().filter(|u| u.id != unit.id && u.awake && self.nature(u).mends == 0);
            let worst = friends.max_by_key(|u| (hurt(u), -u.cell.apart(unit.cell), std::cmp::Reverse(u.id)));
            return Some(worst.map_or((after, foe.keeps), |u| (u.cell, 1)));
        }
        if foe.nature.steals {
            if self.drops.iter().any(|d| d.held == Some(unit.id)) {
                return Some((after, FLEES));
            }
            let loose = self.drops.iter().filter(|d| d.held.is_none()).map(|d| d.cell);
            return Some(loose.min_by_key(|c| (c.apart(unit.cell), *c)).map_or((after, foe.keeps), |c| (c, 0)));
        }
        Some((after, foe.keeps))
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
        after.come_due();
        let events = std::mem::take(&mut after.events);
        (after, events)
    }

    /// The end of a turn, up to where the enemies would move.
    pub(crate) fn land(&mut self) {
        self.come_due();
        self.check_goal();
    }

    /// Everything that was waiting for the end of the turn.
    fn come_due(&mut self) {
        self.smoulder();
        self.fade();
        self.cool();
        self.land_threats();
        self.patch_up();
        self.let_loose();
        self.come_round();
        self.engulf();
        self.snap();
    }

    // ---- Doing ----

    /// Carries out a choice, and says everything that came of it.
    pub fn act(&mut self, action: Action) -> Result<Vec<Event>, Refused> {
        if self.ended.is_some() {
            return Err(Refused::Over);
        }
        self.popped.clear();
        match action {
            Action::Move { to, facing } => self.walk(to, facing)?,
            Action::Fire { side, aim } => self.fire(side, aim)?,
            Action::Gadget { slot, aim } => self.trick(slot, aim)?,
            Action::EndTurn => self.end_turn(),
        }
        if let Some(mech) = self.mech().copied() {
            self.pick_up(&[mech.cell]);
        }
        self.snap();
        self.check_goal();
        self.change_minds();
        Ok(std::mem::take(&mut self.events))
    }

    fn tell(&mut self, event: impl FnOnce() -> Event) {
        if self.recording {
            let event = event();
            self.events.push(event);
        }
    }

    fn walk(&mut self, to: Cell, facing: Dir) -> Result<(), Refused> {
        if self.actions == 0 {
            return Err(Refused::Spent);
        }
        let reach = self.reach().ok_or(Refused::Over)?;
        let cost = reach.cost(to, facing).ok_or(Refused::CantReach)?;
        let mut path = reach.path(to, facing);
        self.moves -= cost;
        // Being told to stay as it is takes nothing.
        if self.mech().is_some_and(|m| (m.cell, m.facing) != (to, facing)) {
            self.actions -= 1;
        }
        // A mine is as far as it gets.
        let mine = self.cut_short(&mut path);
        let to = path.last().copied().unwrap_or(to);
        self.go(&path, facing);
        if mine {
            self.set_off(to);
        }
        if path.len() > 1 && !self.steady {
            self.drift();
        }
        Ok(())
    }

    /// Takes the mech along a path, over whatever is on it.
    fn go(&mut self, path: &[Cell], facing: Dir) {
        self.moved |= path.len() > 1;
        self.units[0].cell = *path.last().unwrap_or(&self.units[0].cell);
        self.units[0].facing = facing;
        self.tell(|| Event::Moved { unit: MECH, path: path.to_vec(), facing });
        if self.rig.chassis.drive == Drive::Tracks {
            for cell in path {
                self.crush(*cell);
            }
        }
        self.gather(path);
        self.spike(path);
    }

    /// Picks up whatever is on a path.
    fn gather(&mut self, path: &[Cell]) {
        for cell in path {
            if let Some(at) = self.caches.iter().position(|c| c == cell) {
                self.caches.remove(at);
                self.scrap += CACHE_SCRAP;
                self.tell(|| Event::Opened { cell: *cell, scrap: CACHE_SCRAP });
            }
        }
        self.pick_up(path);
    }

    /// Takes every loose component near a path.
    fn pick_up(&mut self, path: &[Cell]) {
        let far = GRAB + self.rig.body.magnet;
        for drop in std::mem::take(&mut self.drops) {
            if drop.held.is_none() && path.iter().any(|c| c.apart(drop.cell) <= far) { self.take(drop) } else { self.drops.push(drop) }
        }
    }

    fn take(&mut self, drop: Drop) {
        let piece = self.content.components[usize::from(drop.piece)].id.clone();
        self.spoils.push(piece.clone());
        self.tell(|| Event::Took { cell: drop.cell, piece });
    }

    /// Spikes catch every enemy beside the way it went, once a turn each.
    fn spike(&mut self, path: &[Cell]) {
        let spikes = self.rig.chassis.spikes;
        if spikes == 0 || path.len() < 2 {
            return;
        }
        for cell in &path[1..] {
            for way in Dir::ALL {
                let Some(id) = self.unit_at(cell.step(way)).filter(|u| !self.ours(u)).map(|u| u.id).filter(|id| !self.spiked.contains(id)) else { continue };
                self.spiked.push(id);
                self.popped.clear();
                self.hurt(id, Blow { amount: spikes, ..Blow::of(&RAM, 0) }, Some(way.back()));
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
        let at = side as usize;
        let mech = *self.mech().ok_or(Refused::Over)?;
        let first = self.fired[at] == 0;
        self.fired[at] += 1;
        self.actions -= 1;
        let Some(weapon) = self.working(&mech, side).cloned() else {
            self.perform(MECH, Source::Arm(side), attack, aim);
            return Ok(());
        };
        // The last shot can be short of a barrel or two.
        let mut barrels = weapon.uses;
        if weapon.holds > 0 {
            barrels = barrels.min(mech.shots[at]);
            self.units[0].shots[at] -= barrels;
            if self.units[0].shots[at] == 0 {
                self.units[0].waits[at] = weapon.reload + 1;
            }
        }
        let attack = Attack { rounds: (attack.rounds * barrels / weapon.uses).max(1), ..attack };
        let mut heat = weapon.heat * barrels / weapon.uses;
        if heat > 0 && first && weapon.cool_first {
            heat = 0;
        }
        if heat > 0 && self.rig.body.cool_first && !self.cooled {
            self.cooled = true;
            heat = 0;
        }
        let enemies = self.enemies().count();
        self.perform(MECH, Source::Arm(side), attack, aim);
        self.scrap += weapon.scrap * (enemies - self.enemies().count().min(enemies)) as i32;
        let way = match aim {
            Aim::Way(way) => way,
            Aim::Spot(spot) => mech.cell.towards(spot),
        };
        for _ in 0..weapon.recoil {
            if !self.shove(MECH, way.back(), None) {
                break;
            }
        }
        self.warm(heat, side.part());
        Ok(())
    }

    /// Adds heat. Whatever is over the limit hurts the part that made it.
    fn warm(&mut self, heat: i32, part: Part) {
        let limit = self.rig.body.heat_limit;
        let Some(mech) = self.unit_mut(MECH).filter(|_| heat > 0) else { return };
        mech.heat += heat;
        let over = mech.heat - limit;
        if over > 0 {
            mech.heat = limit;
            self.tell(|| Event::Overheated { part, damage: over });
            self.damage(MECH, part, over, How::Overheated);
        }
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
        let (cooling, limit) = (self.rig.cooling(), self.rig.body.heat_limit);
        if let Some(mech) = self.unit_mut(MECH) {
            mech.heat = (mech.heat - cooling).clamp(0, limit);
        }
    }

    // ---- What's lying about ----

    /// Leaves something on a tile. More of the same lasts as long as the longer of the two.
    fn lay(&mut self, new: Hazard) {
        let tile = self.map.tile(new.cell);
        if tile.ground == Ground::Water || tile.gap || tile.feature == Feature::Rock || new.turns <= 0 {
            return;
        }
        if new.what == Lying::Fire {
            self.light(new.cell, new.turns);
            // Webs go up like paper.
            if let Some(at) = self.hazards.iter().position(|h| h.cell == new.cell && h.what == Lying::Web) {
                self.hazards.remove(at);
                self.tell(|| Event::Cleared { cell: new.cell, what: Lying::Web });
            }
        }
        if let Some(old) = self.hazards.iter_mut().find(|h| h.cell == new.cell && h.what == new.what) {
            old.turns = old.turns.max(new.turns);
            return;
        }
        self.hazards.push(new);
        if new.what == Lying::Smoke {
            Arc::make_mut(&mut self.map).change(new.cell, |t| t.smoke = true);
        }
        self.tell(|| Event::Laid { cell: new.cell, what: new.what, turns: new.turns });
    }

    /// Oil burns, and so does whatever oil is beside it.
    fn light(&mut self, cell: Cell, turns: i32) {
        let mut waiting = vec![cell];
        while let Some(cell) = waiting.pop() {
            let Some(at) = self.hazards.iter().position(|h| h.cell == cell && h.what == Lying::Oil) else { continue };
            let oil = self.hazards.remove(at);
            self.tell(|| Event::Cleared { cell, what: Lying::Oil });
            waiting.extend(Dir::ALL.map(|d| cell.step(d)));
            self.lay(Hazard { cell, what: Lying::Fire, turns: turns.max(oil.turns), ours: oil.ours, attack: Attack::default() });
        }
    }

    /// Whether one of these is on a tile.
    pub fn lying(&self, cell: Cell, what: Lying) -> bool {
        self.hazards.iter().any(|h| h.cell == cell && h.what == what)
    }

    /// Acid eats, and flames burn whoever is standing in them.
    fn smoulder(&mut self) {
        let ids: Vec<u32> = self.units.iter().map(|u| u.id).collect();
        for id in ids {
            let Some(cell) = self.unit(id).map(|u| u.cell) else { continue };
            // On a mech, whatever is on the ground gets at the chassis.
            let low = |b: &Battle| b.unit(id).filter(|u| b.rig_of(u).is_some() && u.left_of(Part::Chassis) > 0).map_or(Part::Body, |_| Part::Chassis);
            if self.lying(cell, Lying::Acid) {
                let part = low(self);
                self.douse(id, part, crate::hazards::POOL);
            }
            if self.lying(cell, Lying::Fire) {
                if let Some(u) = self.unit_mut(id) {
                    u.heat += crate::hazards::FIRE_HEAT;
                }
                let part = low(self);
                self.popped.clear();
                if !self.pops(id) {
                    self.land_on(id, part, Blow::plain(crate::hazards::FIRE, How::Burnt));
                }
            }
            for part in Part::ALL {
                let Some(acid) = self.unit_mut(id).map(|u| std::mem::take(&mut u.acid[part as usize])).filter(|a| *a > 0) else { continue };
                self.damage(id, part, acid, How::Acid);
                if let Some(u) = self.unit_mut(id) {
                    u.acid[part as usize] = acid / 2;
                }
            }
            if self.mech().is_none() {
                return;
            }
        }
    }

    /// Whoever can put a friend back together does.
    fn patch_up(&mut self) {
        if self.mech().is_none() {
            return;
        }
        for me in self.enemies().filter(|u| u.awake && self.nature(u).mends > 0).copied().collect::<Vec<_>>() {
            let lost = |b: &Battle, u: &Unit| b.full_armour(u)[0] - u.armour[0];
            let beside = self.enemies().filter(|u| u.cell.apart(me.cell) == 1 && lost(self, u) > 0);
            let Some(friend) = beside.max_by_key(|u| (lost(self, u), std::cmp::Reverse(u.id))).copied() else { continue };
            let amount = lost(self, &friend).min(self.nature(&me).mends);
            let left = friend.armour[0] + amount;
            if let Some(u) = self.unit_mut(friend.id) {
                u.armour[0] = left;
            }
            self.tell(|| Event::Mended { unit: friend.id, part: Part::Body, amount, left, cell: friend.cell });
        }
    }

    /// Everything on the ground has a turn less to go, but for mines.
    fn fade(&mut self) {
        for h in self.hazards.iter_mut().filter(|h| h.what != Lying::Mine) {
            h.turns -= 1;
        }
        for h in std::mem::take(&mut self.hazards) {
            if h.turns > 0 {
                self.hazards.push(h);
                continue;
            }
            if h.what == Lying::Smoke {
                Arc::make_mut(&mut self.map).change(h.cell, |t| t.smoke = false);
            }
            self.tell(|| Event::Cleared { cell: h.cell, what: h.what });
        }
    }

    /// Ends a path at the first mine on it. Gives whether there was one.
    fn cut_short(&self, path: &mut Vec<Cell>) -> bool {
        let Some(at) = path.iter().skip(1).position(|c| self.lying(*c, Lying::Mine)) else { return false };
        path.truncate(at + 2);
        true
    }

    /// One of your mines hops at the first enemy to move within a tile of it, and one of
    /// theirs goes off if they tread on it. Either way, that's as far as they get. Gives
    /// where it was.
    fn hopped_at(&self, path: &mut Vec<Cell>) -> Option<Cell> {
        if path.len() < 2 {
            return None;
        }
        let mines: Vec<&Hazard> = self.hazards.iter().filter(|h| h.what == Lying::Mine).collect();
        let (at, mine) = path.iter().enumerate().find_map(|(at, c)| mines.iter().find(|m| m.cell.apart(*c) <= i32::from(m.ours)).map(|m| (at, m.cell)))?;
        path.truncate(at + 1);
        Some(mine)
    }

    /// Ends somebody else's path at the first oil on it.
    fn slip(&self, path: &mut Vec<Cell>) -> bool {
        let Some(at) = path.iter().skip(1).position(|c| self.lying(*c, Lying::Oil)) else { return false };
        path.truncate(at + 2);
        true
    }

    fn set_off(&mut self, cell: Cell) {
        self.hop(cell, cell);
    }

    /// Sets a mine off on another tile than it was on.
    fn hop(&mut self, from: Cell, cell: Cell) {
        let Some(at) = self.hazards.iter().position(|h| h.cell == from && h.what == Lying::Mine) else { return };
        let attack = self.hazards.remove(at).attack;
        let around: Vec<Cell> = Dir::ALL.iter().map(|d| cell.step(*d)).filter(|c| attack.splash > 0 && self.map.has(*c)).collect();
        self.tell(|| Event::Burst { cell, cells: around.clone() });
        self.tell(|| Event::Cleared { cell: from, what: Lying::Mine });
        self.popped.clear();
        if let Some(on) = self.unit_at(cell).copied().filter(|u| !self.pops(u.id)) {
            // It comes from underneath.
            let part = if self.rig_of(&on).is_some() && on.left_of(Part::Chassis) > 0 { Part::Chassis } else { Part::Body };
            self.land_on(on.id, part, Blow::of(&attack, attack.damage));
            self.afflict(on.id, part, &attack);
        }
        let strikes: Vec<Strike> = around.iter().map(|c| Strike { cell: *c, damage: attack.splash, way: Some(cell.towards(*c)), push: attack.push, jumped: None }).collect();
        let hit = self.hit(&strikes, &attack, cell);
        self.displace(&strikes, &hit, 0, cell);
        self.leave(&attack, [cell].into_iter().chain(around), false);
    }

    /// Whatever an attack leaves on the ground.
    fn leave(&mut self, attack: &Attack, cells: impl IntoIterator<Item = Cell>, ours: bool) {
        let left = [(Lying::Fire, attack.fire), (Lying::Acid, attack.pool), (Lying::Smoke, attack.smoke), (Lying::Web, attack.web)];
        if left.iter().all(|l| l.1 == 0) {
            return;
        }
        for cell in cells {
            for (what, turns) in left {
                self.lay(Hazard { cell, what, turns, ours, attack: Attack::default() });
            }
        }
    }

    fn start_turn(&mut self) {
        self.turn += 1;
        let Some(mech) = self.mech().copied() else { return };
        for side in Side::ALL {
            let at = side as usize;
            let (holds, reload) = self.rig.weapon(side).map_or((0, 0), |w| (w.holds, w.reload));
            let me = &mut self.units[0];
            if me.waits[at] > 0 {
                me.waits[at] -= 1;
                if me.waits[at] == 0 {
                    me.shots[at] = holds;
                }
            } else if self.fired[at] > 0 {
                self.idle[at] = 0;
            } else if mech.shots[at] < holds {
                // Left alone for as long as it takes, it tops itself up.
                self.idle[at] += 1;
                if self.idle[at] >= reload.max(1) {
                    me.shots[at] = holds;
                }
            }
        }
        self.fired = [0; SIDES];
        self.moved = false;
        self.cooled = false;
        self.plate = self.rig.body.plate;
        self.spiked.clear();
        self.waits.iter_mut().for_each(|w| *w = (*w - 1).max(0));
        (self.sprinting, self.anchored, self.dome) = (false, false, 0);
        self.mend(Part::Body, self.rig.body.mends);
        self.run_down();
        self.set_moves();
        let turn = self.turn;
        self.tell(|| Event::TurnStarted { turn });
        self.sweep();
    }

    fn set_moves(&mut self) {
        let Some(mech) = self.mech().copied() else { return };
        self.actions = ACTIONS;
        let road = if self.map.tile(mech.cell).ground == Ground::Road { self.rig.chassis.road } else { 0 };
        self.full_moves = if mech.left_of(Part::Chassis) > 0 { self.rig.speed() + road } else { 1 };
        if mech.stuck {
            self.full_moves = 0;
        } else if mech.slow {
            self.full_moves = (self.full_moves / 2).max(1);
        }
        (self.units[0].stuck, self.units[0].slow) = (false, false);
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
        let clear = self.cloud_on(self.turn + 1);
        let behind = (mech.cell.x - 6).max(clear + 1).min(mech.cell.x).max(0);
        // As far behind as they can come from, but always somewhere they can get out of.
        let spots: Vec<Cell> = (clear..=behind)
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
        self.planning = true;
        self.brew();
        self.blow_bubbles();
        let sight = self.sight();
        let near: Vec<u8> = self.enemies().filter(|u| !u.awake && u.cell.apart(mech.cell) <= sight && !self.nature(u).target).map(|u| u.group).collect();
        for i in 1..self.units.len() {
            let unit = self.units[i];
            if !unit.awake && near.contains(&unit.group) {
                self.units[i].awake = true;
                self.tell(|| Event::Woke { unit: unit.id });
            }
        }
        self.units.iter_mut().for_each(|u| (u.mark, u.dodged) = (0, false));
        let mut covered = crate::enemy::Covered::nothing(self);
        // By id, because a mine can take one off the list.
        for id in self.enemies().filter(|u| u.awake).map(|u| u.id).collect::<Vec<_>>() {
            if self.grow(id) {
                continue;
            }
            let Some(i) = self.units.iter().position(|u| u.id == id) else { continue };
            let holds = self.rig_of(&self.units[i]).map_or([0; SIDES], full_shots);
            for (at, holds) in holds.into_iter().enumerate() {
                let me = &mut self.units[i];
                if me.waits[at] > 0 {
                    me.waits[at] -= 1;
                    if me.waits[at] == 0 {
                        me.shots[at] = holds;
                    }
                }
            }
            let mut plan = crate::enemy::plan(self, i, &mut covered);
            let flies = self.going_of(&self.units[i]).drive == Drive::Air;
            let slipped = !flies && self.slip(&mut plan.path);
            let mine = if flies { None } else { self.hopped_at(&mut plan.path) };
            if mine.is_some() || slipped {
                plan.cell = *plan.path.last().expect("something is on it");
                plan.threats = [None; SIDES];
            }
            let drive = self.going_of(&self.units[i]).drive;
            let turned = self.units[i].facing != plan.facing;
            let me = &mut self.units[i];
            (me.stuck, me.slow) = (false, false);
            me.cell = plan.cell;
            me.facing = plan.facing;
            me.threats = plan.threats;
            for side in Side::ALL {
                let at = side as usize;
                if !plan.threats[at].is_some_and(|t| t.source == Source::Arm(side)) {
                    continue;
                }
                let Some((uses, holds, reload)) = self.rig_of(&self.units[i]).and_then(|r| r.weapon(side)).map(|w| (w.uses, w.holds, w.reload)) else { continue };
                let me = &mut self.units[i];
                me.shots[at] = (me.shots[at] - uses).max(0);
                if holds > 0 && me.shots[at] == 0 {
                    me.waits[at] = reload + 1;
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
            if plan.threats.iter().any(Option::is_some) {
                self.tell(|| Event::Threatened { unit: id });
            }
            if let Some(mine) = mine {
                self.hop(mine, plan.cell);
            }
            self.meddle(id);
        }
        self.planning = false;
    }

    /// Whatever an enemy does once it has moved, besides aiming.
    fn meddle(&mut self, id: u32) {
        let Some(me) = self.unit(id).copied() else { return };
        if self.nature(&me).steals {
            for at in 0..self.drops.len() {
                let drop = self.drops[at];
                if drop.held.is_none() && drop.cell.apart(me.cell) <= GRAB {
                    self.drops[at].held = Some(id);
                    let piece = self.content.components[usize::from(drop.piece)].id.clone();
                    self.tell(|| Event::Stole { unit: id, cell: drop.cell, piece });
                }
            }
        }
        let hatches = self.foe_of(&me).and_then(|f| self.content.foe(&f.hatches));
        let Some(who) = hatches.filter(|_| self.turn % 2 == 0) else { return };
        if self.units.iter().filter(|u| u.foe == Some(who as u8)).count() >= BROOD {
            return;
        }
        let Some(cell) = self.room_near(me.cell) else { return };
        let unit = self.place(who, me.group, cell);
        if let Some(u) = self.unit_mut(unit) {
            (u.awake, u.facing) = (true, me.facing);
        }
        self.tell(|| Event::Hatched { unit, cell });
    }

    /// Whether the mech would be done here if it stopped on a tile.
    pub(crate) fn finishes(&self, cell: Cell) -> bool {
        let gone = match self.goal {
            Goal::Cross => true,
            Goal::Find => self.caches.is_empty(),
            Goal::Clear => false,
        };
        gone && cell.x == self.map.length - 1
    }

    fn check_goal(&mut self) {
        if self.ended.is_some() {
            return;
        }
        let outcome = match (self.mech(), self.goal) {
            (None, _) => Outcome::Lost,
            (Some(mech), _) if self.finishes(mech.cell) => Outcome::Won,
            (Some(_), Goal::Clear) if self.enemies().next().is_none() => Outcome::Won,
            _ => return,
        };
        if outcome == Outcome::Won && self.enemies().next().is_none() {
            // There's all the time in the world to go round and pick things up.
            std::mem::take(&mut self.drops).into_iter().for_each(|d| self.take(d));
        }
        self.ended = Some(outcome);
        self.tell(|| Event::Ended(outcome));
    }

    // ---- Attacks ----

    /// Makes one attack, and everything that follows from it.
    pub(crate) fn perform(&mut self, id: u32, source: Source, attack: Attack, aim: Aim) {
        if attack.shape == Shape::Burst {
            // Being destroyed is what sets it off.
            self.damage(id, Part::Body, i32::MAX / 2, How::Bumped);
            return;
        }
        self.popped.clear();
        for round in 0..attack.rounds.max(1) {
            // Its own blast can be the end of it.
            let Some(unit) = self.unit(id).copied() else { return };
            if round == 0 && attack.shape.straight() {
                for s in self.strikes(&unit, &attack, aim).0.into_iter().filter(|s| s.jumped.is_none()) {
                    s.way.map(|way| self.dodge(s.cell, way));
                }
            }
            // One stab, however many rounds.
            let attack = Attack { bayonet: if round == 0 { attack.bayonet } else { 0 }, ..attack };
            let (strikes, cells) = self.strikes(&unit, &attack, aim);
            self.tell(|| Event::Fired { unit: id, source, shape: attack.shape, kind: attack.kind, round, from: unit.cell, aim, cells: cells.clone() });
            if attack.mines {
                if let Aim::Spot(cell) = aim {
                    self.lay(Hazard { cell, what: Lying::Mine, turns: 1, ours: id == MECH, attack: Attack { mines: false, ..attack } });
                    // Right under somebody.
                    if self.unit_at(cell).is_some_and(|u| self.going_of(u).drive != Drive::Air) {
                        self.set_off(cell);
                    }
                }
                continue;
            }
            let hit = self.hit(&strikes, &attack, unit.cell);
            self.send_back(id, &attack, aim, &strikes);
            if round == 0 {
                self.answer(id, &hit, unit.cell);
            }
            if round + 1 < attack.rounds {
                continue;
            }
            // Once the last has landed, anything that moves, moves.
            self.displace(&strikes, &hit, attack.pull, unit.cell);
            if attack.tether > 0 {
                hit.iter().flatten().for_each(|who| self.tie(*who, id, attack.tether));
            }
            let landed: Vec<Cell> = match attack.shape {
                Shape::Beam => cells,
                // With nothing to hit, it comes down at the end.
                _ if strikes.is_empty() => cells.last().copied().into_iter().collect(),
                _ => strikes.iter().map(|s| s.cell).collect(),
            };
            self.leave(&attack, landed, id == MECH);
            if let (Some(who), Aim::Spot(spot)) = (attack.calls, aim) {
                self.call(who as usize, spot);
            }
        }
    }

    /// What a mirror has turned round comes back to whoever fired it, from ahead.
    fn send_back(&mut self, id: u32, attack: &Attack, aim: Aim, strikes: &[Strike]) {
        let (amount, Some(unit)) = (std::mem::take(&mut self.returned), self.unit(id).copied()) else { return };
        if amount == 0 {
            return;
        }
        let way = match aim {
            Aim::Way(way) => way,
            Aim::Spot(spot) => unit.cell.towards(spot),
        };
        let from = strikes.iter().map(|s| s.cell).find(|c| self.unit_at(*c).is_some_and(|u| self.nature(u).mirror)).unwrap_or(unit.cell.step(way));
        self.tell(|| Event::Returned { unit: id, from, to: unit.cell });
        self.hurt(id, Blow { straight: false, ..Blow::of(attack, amount) }, Some(unit.cell.towards(from)));
    }

    /// A body that's wired up shocks whoever hits it from the next tile.
    fn answer(&mut self, id: u32, hit: &[Option<u32>], from: Cell) {
        for who in hit.iter().flatten().filter(|who| **who != id) {
            let Some(unit) = self.unit(*who).filter(|u| u.cell.apart(from) == 1).copied() else { continue };
            let zaps = self.rig_of(&unit).map_or(0, |r| r.body.zaps);
            if zaps > 0 {
                self.hurt(id, Blow { pierce: i32::MAX / 2, ..Blow::plain(zaps, How::Shot(Damage::Energy)) }, Some(from.towards(unit.cell)));
            }
        }
    }

    // ---- Allies ----

    /// Lets one out, on the nearest free tile to where it was sent.
    fn call(&mut self, who: usize, spot: Cell) {
        if self.mech().is_none() {
            return;
        }
        let Some(cell) = self.room_near(spot) else { return };
        let lions = |b: &Battle| b.units.iter().filter(|u| b.nature(u).tame && !b.nature(u).bait).count();
        if lions(self) >= MOST_ALLIES {
            let first = self.units.iter().position(|u| self.nature(u).tame && !self.nature(u).bait).expect("there are some");
            let gone = self.units.remove(first);
            self.tell(|| Event::Left { unit: gone.id, cell: gone.cell });
        }
        let unit = self.place(who, u8::MAX, cell);
        let facing = self.mech().map_or(Dir::East, |m| m.cell.towards(cell));
        if let Some(u) = self.unit_mut(unit) {
            u.facing = facing;
        }
        self.tell(|| Event::Called { unit, cell });
    }

    /// The nearest free tile to another.
    fn room_near(&self, spot: Cell) -> Option<Cell> {
        let free = |c: &Cell| self.map.has(*c) && self.map.tile(*c).open() && self.unit_at(*c).is_none() && !self.lying(*c, Lying::Mine);
        let near = (-2..=2).flat_map(|x| (-2..=2).map(move |y| Cell::new(spot.x + x, spot.y + y)));
        near.filter(free).filter(|c| c.apart(spot) <= 2).min_by_key(|c| (c.apart(spot), *c))
    }

    /// Every ally goes for whoever it can get at. This is after the threats land, so one
    /// that stands in the way of a shot takes it. With no enemies left, that's the mech.
    fn let_loose(&mut self) {
        for id in self.allies().filter(|u| !self.nature(u).bait).map(|u| u.id).collect::<Vec<_>>() {
            // A mine can take one off the list, and so can another's bite.
            let Some(at) = self.units.iter().position(|u| u.id == id) else { continue };
            let (path, facing, aim) = self.prey(&self.units[at]);
            let me = &mut self.units[at];
            let turned = me.facing != facing;
            (me.stuck, me.slow, me.facing) = (false, false, facing);
            me.cell = *path.last().unwrap_or(&me.cell);
            if path.len() > 1 || turned {
                self.tell(|| Event::Moved { unit: id, path, facing });
            }
            if let (Some(way), Some(attack)) = (aim, self.attack_of(&self.units[at], Source::Own)) {
                self.perform(id, Source::Own, attack, Aim::Way(way));
            }
            if self.mech().is_none() {
                return;
            }
        }
    }

    /// Where an ally goes, which way it ends up facing, and which way it bites.
    fn prey(&self, me: &Unit) -> (Vec<Cell>, Dir, Option<Dir>) {
        let (Some(foe), Some(mech)) = (self.foe_of(me), self.mech()) else { return (vec![me.cell], me.facing, None) };
        let speed = match () {
            () if me.stuck => 0,
            () if me.slow => (foe.speed / 2).max(1),
            () => foe.speed,
        };
        let reach = Reach::of(self, me, speed, true);
        let nasty = |c: Cell| self.lying(c, Lying::Fire) || self.lying(c, Lying::Acid);
        let places = || Self::each_tile(&reach);
        let Some(attack) = foe.attack else { return (vec![me.cell], me.facing, None) };
        let hungry = self.enemies().next().is_none();
        // Whoever it can hurt most, without hurting a friend, and then whoever is nearest.
        let mut best: Option<((i32, i32), Cell, Dir)> = None;
        for (cell, cost) in places() {
            let there = Unit { cell, ..*me };
            for way in Dir::ALL {
                let worth = |s: &Strike| {
                    let Some(hit) = self.hittable(s.cell).filter(|u| u.id != me.id) else { return 0 };
                    if hit.foe.is_none() && !hungry || self.nature(hit).tame {
                        return -1000;
                    }
                    if self.nature(hit).shield && s.way.map(Dir::back) == Some(hit.facing) {
                        return 0;
                    }
                    let left = hit.left_of(self.struck(hit, s.way.map(Dir::back)));
                    let done = attack.rounds * self.softened(hit, attack.kind, attack.pierce, s.damage);
                    if done >= left { left + 50 } else { done }
                };
                let worth: i32 = self.strikes(&there, &attack, Aim::Way(way)).0.iter().map(worth).sum();
                let score = (worth - if nasty(cell) { 15 } else { 0 }, -cost);
                if worth > 0 && best.as_ref().is_none_or(|b| score > b.0) {
                    best = Some((score, cell, way));
                }
            }
        }
        if let Some((_, cell, way)) = best {
            return (Self::way_to(&reach, cell), way, Some(way));
        }
        // Nobody within reach, so get closer to somebody, or stay with the mech.
        let seen: Vec<Cell> = self.enemies().map(|u| u.cell).filter(|c| c.apart(me.cell) <= ALLY_SIGHT).collect();
        let far = self.map.distances(foe.drive, if seen.is_empty() { vec![mech.cell] } else { seen.clone() });
        let value = |c: Cell| {
            let far = i32::from(far[self.map.index(c)]);
            // It leaves the mech room to turn round, unless it's hungry.
            (if seen.is_empty() && !hungry { (far - 2).abs() } else { far }) + if nasty(c) { 20 } else { 0 }
        };
        let (cell, _) = places().min_by_key(|(c, cost)| (value(*c), *cost)).unwrap_or((me.cell, 0));
        let path = Self::way_to(&reach, cell);
        let facing = if path.len() > 1 { path[path.len() - 2].towards(cell) } else { me.facing };
        (path, facing, None)
    }

    /// Every tile within reach once, with the least it costs.
    fn each_tile(reach: &Reach) -> impl Iterator<Item = (Cell, i32)> + '_ {
        reach.places().filter_map(|(c, d)| reach.cheapest(c).filter(|(way, _)| *way == d).map(|(_, cost)| (c, cost)))
    }

    fn way_to(reach: &Reach, cell: Cell) -> Vec<Cell> {
        reach.cheapest(cell).map_or_else(|| vec![cell], |(way, _)| reach.path(cell, way))
    }

    /// Lands every strike of one round at once. Gives who was hit by each.
    fn hit(&mut self, strikes: &[Strike], attack: &Attack, from: Cell) -> Vec<Option<u32>> {
        let hit: Vec<Option<u32>> = strikes.iter().map(|s| self.hittable(s.cell).map(|u| u.id)).collect();
        for (strike, unit) in strikes.iter().zip(&hit) {
            if let Some(before) = strike.jumped {
                self.tell(|| Event::Jumped { from: before, to: strike.cell });
            }
            if self.map.tile(strike.cell).feature == Feature::Tree {
                Arc::make_mut(&mut self.map).change(strike.cell, |t| t.feature = Feature::Scrub);
                let cell = strike.cell;
                self.tell(|| Event::Felled { cell });
            }
            let Some(id) = *unit else { continue };
            let close = if strike.cell.apart(from) == 1 { attack.bayonet } else { 0 };
            let side = strike.way.map(Dir::back).filter(|_| !attack.above);
            if let Some(part) = self.hurt(id, Blow::of(attack, strike.damage + close), side) {
                self.afflict(id, part, attack);
            }
        }
        hit
    }

    /// Shoves and drags whoever was hit.
    fn displace(&mut self, strikes: &[Strike], hit: &[Option<u32>], pull: i32, puller: Cell) {
        for (strike, unit) in strikes.iter().zip(hit) {
            let (Some(id), Some(way)) = (unit, strike.way) else { continue };
            let braced = self.unit(*id).and_then(|u| self.rig_of(u)).map_or(0, |r| r.chassis.braced);
            let pull = pull - braced;
            for _ in 0..strike.push - braced {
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

    /// Leaves acid on one part.
    fn douse(&mut self, id: u32, part: Part, acid: i32) {
        let Some(unit) = self.unit(id).copied() else { return };
        let resist = self.resists(&unit, Damage::Chemical);
        let acid = acid * (100 - resist).max(0) / 100;
        if acid <= 0 {
            return;
        }
        if let Some(u) = self.unit_mut(id) {
            u.acid[part as usize] += acid;
        }
        self.tell(|| Event::Suffers { unit: id, what: Ailment::Acid(acid), cell: unit.cell });
    }

    /// Whatever a hit does besides damage.
    fn afflict(&mut self, id: u32, part: Part, attack: &Attack) {
        let Some(unit) = self.unit(id).copied() else { return };
        if attack.acid > 0 {
            self.douse(id, part, attack.acid);
        }
        let moves = !self.nature(&unit).fixed && !self.rig_of(&unit).is_some_and(|r| r.body.insulated);
        let new = [
            (attack.shock && moves && !unit.stuck, Ailment::Stuck),
            (attack.slow && moves && !unit.slow, Ailment::Slow),
            (attack.mark > unit.mark, Ailment::Marked(attack.mark)),
        ];
        for (_, what) in new.into_iter().filter(|n| n.0) {
            let Some(u) = self.unit_mut(id) else { return };
            match what {
                Ailment::Stuck => u.stuck = true,
                Ailment::Slow => u.slow = true,
                Ailment::Marked(n) => u.mark = n,
                Ailment::Acid(_) | Ailment::Held(_) => {}
            }
            self.tell(|| Event::Suffers { unit: id, what, cell: unit.cell });
        }
    }

    /// A hit from one side of a unit, or from above. Gives the part it struck, or nothing
    /// if a shield stopped it.
    fn hurt(&mut self, id: u32, blow: Blow, from: Option<Dir>) -> Option<Part> {
        let unit = self.unit(id).copied().filter(|u| !self.hidden(u))?;
        if self.nature(&unit).shield && from == Some(unit.facing) {
            self.tell(|| Event::Blocked { unit: id, cell: unit.cell });
            return None;
        }
        if self.nature(&unit).mirror && blow.straight && from == Some(unit.facing) {
            self.returned += blow.amount;
            return None;
        }
        if matches!(blow.how, How::Shot(_)) && self.covered(&unit) {
            self.tell(|| Event::Blocked { unit: id, cell: unit.cell });
            return None;
        }
        if self.pops(id) {
            return None;
        }
        let part = self.struck(&unit, from);
        let blow = self.turned(&unit, part, from, blow);
        self.land_on(id, part, blow);
        Some(part)
    }

    /// What's left of a hit on a mech after whatever its body does about hits from there.
    fn turned(&self, unit: &Unit, part: Part, from: Option<Dir>, blow: Blow) -> Blow {
        let Some(body) = self.rig_of(unit).map(|r| &r.body) else { return blow };
        if blow.how == How::Bumped && body.caged {
            return Blow { amount: 0, ..blow };
        }
        let side = match from {
            Some(d) if d == unit.facing => body.front,
            Some(d) if d == unit.facing.back() => body.rear,
            _ => 0,
        };
        let guards = if matches!(part, Part::Left | Part::Right | Part::Roof) { body.guards } else { 0 };
        let anchored = if unit.id == MECH && self.anchored { DUG_IN } else { 0 };
        let amount = [side, guards, anchored].iter().fold(blow.amount, |n, less| n * (100 - less) / 100);
        Blow { amount, ..blow }
    }

    /// A hit on one part, less whatever its armour takes off.
    fn land_on(&mut self, id: u32, part: Part, blow: Blow) {
        let Some(unit) = self.unit(id).copied().filter(|u| !self.hidden(u)) else { return };
        let mut amount = match blow.how {
            How::Shot(kind) => self.softened(&unit, kind, blow.pierce, blow.amount),
            How::Burnt => self.softened(&unit, Damage::Chemical, i32::MAX / 2, blow.amount),
            _ => blow.amount,
        };
        if id == MECH && part == Part::Body && amount > 0 {
            amount -= std::mem::take(&mut self.plate);
            if amount <= 0 {
                self.tell(|| Event::Blocked { unit: id, cell: unit.cell });
            }
        }
        if id == MECH && self.dome > 0 && amount > 0 {
            let taken = amount.min(self.dome);
            self.dome -= taken;
            amount -= taken;
            if amount <= 0 {
                self.tell(|| Event::Blocked { unit: id, cell: unit.cell });
            }
        }
        if amount > 0 {
            self.damage(id, part, amount, blow.how);
            let wakes = !blow.quiet && !self.nature(&unit).target;
            if let Some(u) = self.unit_mut(id) {
                // Anything that's hurt notices, unless it was done quietly.
                u.awake = unit.awake || wakes;
            }
        }
    }

    fn damage(&mut self, id: u32, part: Part, amount: i32, how: How) {
        let Some(at) = self.units.iter().position(|u| u.id == id) else { return };
        let had = self.units[at].armour[part as usize];
        if had <= 0 {
            return;
        }
        let mut left = (had - amount).max(0);
        let cell = self.units[at].cell;
        let survives = id == MECH && part == Part::Body && left == 0 && self.rig.body.last_stand && !self.survived;
        if survives {
            (left, self.survived) = (1, true);
            self.tell(|| Event::Survived { unit: id, cell });
        }
        self.units[at].armour[part as usize] = left;
        let bursting = self.nature(&self.units[at]).bursts && left == 0;
        if !bursting {
            self.tell(|| Event::Hit { unit: id, part, how, amount: had - left, left, cell });
        }
        if left > 0 {
            return;
        }
        self.units[at].acid[part as usize] = 0;
        if part != Part::Body {
            self.tell(|| Event::Wrecked { unit: id, part });
            return;
        }
        let kind = match how {
            How::Shot(kind) => Some(kind),
            How::Acid | How::Burnt => Some(Damage::Chemical),
            _ => None,
        };
        if let Some(kind) = kind.filter(|_| id != MECH && !self.nature(&self.units[at]).tame) {
            self.learn(kind);
        }
        self.destroy(at, false);
    }

    fn destroy(&mut self, at: usize, drowned: bool) {
        // The body has just gone, but it was working a moment ago.
        let mut unit = self.units[at];
        unit.armour[Part::Body as usize] = unit.armour[Part::Body as usize].max(1);
        // Whatever the storm takes, it keeps.
        let lost = unit.foe.is_some() && self.engulfed(unit.cell) && unit.caught as usize > cloud::BITES.len();
        let dropped: Vec<String> = if lost { Vec::new() } else { self.carried(&unit).into_iter().map(|c| c.id.clone()).collect() };
        self.units.remove(at);
        let (id, cell) = (unit.id, unit.cell);
        let foe = self.foe_of(&unit);
        let scrap = foe.filter(|_| !lost).map_or(0, |f| f.scrap);
        let burst = foe.filter(|f| f.nature.bursts && !drowned).and_then(|f| f.attack);
        self.scrap += scrap;
        if drowned && self.map.tile(cell).gap {
            self.tell(|| Event::Fell { unit: id, cell });
        } else if drowned {
            self.tell(|| Event::Drowned { unit: id, cell });
        }
        self.tell(|| Event::Destroyed { unit: id, cell, scrap });
        self.drops.retain(|d| d.held != Some(id));
        for piece in dropped {
            let at = self.content.components.iter().position(|c| c.id == piece).expect("it was just found");
            self.drops.push(Drop { cell, piece: at as u16, held: None });
            self.tell(|| Event::Dropped { cell, piece });
        }
        if let Some(attack) = burst {
            let strikes: Vec<Strike> =
                Dir::ALL.iter().map(|d| Strike { cell: cell.step(*d), damage: attack.damage, way: Some(*d), push: attack.push, jumped: None }).collect();
            let strikes: Vec<Strike> = strikes.into_iter().filter(|s| self.map.has(s.cell)).collect();
            self.tell(|| Event::Burst { cell, cells: strikes.iter().map(|s| s.cell).collect() });
            let hit = self.hit(&strikes, &attack, cell);
            self.displace(&strikes, &hit, 0, cell);
            self.leave(&attack, [cell].into_iter().chain(strikes.iter().map(|s| s.cell)), false);
        }
        if !drowned {
            self.split(&unit);
        }
    }

    /// Moves a unit one tile by force. Gives false once it can't go any further.
    /// `towards` is who is dragging it, and it stops beside them.
    fn shove(&mut self, id: u32, way: Dir, towards: Option<Cell>) -> bool {
        let Some(unit) = self.unit(id).copied() else { return false };
        let to = unit.cell.step(way);
        if self.nature(&unit).fixed || self.hidden(&unit) || !self.map.has(to) || towards == Some(to) || (id == MECH && self.anchored) {
            return false;
        }
        let (here, there) = (self.map.tile(unit.cell), self.map.tile(to));
        let going = self.going_of(&unit);
        let water = there.ground == Ground::Water && going.floats == 0 || there.gap && going.drive != Drive::Air;
        let heavy = self.rig_of(&unit).is_some();
        let up = there.high && !here.high && !here.ramp && going.drive != Drive::Air;
        let blocked = up || matches!(there.feature, Feature::Tree | Feature::Rock) || (water && heavy);
        let other = self.unit_at(to).map(|u| u.id);
        if blocked || other.is_some() {
            self.tell(|| Event::Collided { unit: id, cell: unit.cell });
            self.hurt(id, Blow::bump(), Some(way));
            if let Some(other) = other {
                self.hurt(other, Blow::bump(), Some(way.back()));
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
        if here.high && !there.high && !there.ramp && going.drive != Drive::Air {
            self.hurt(id, Blow::bump(), None);
        }
        if self.unit(id).is_some() && self.lying(to, Lying::Mine) {
            self.set_off(to);
            return false;
        }
        self.unit(id).is_some()
    }
}

#[path = "cloud.rs"]
mod cloud;
pub use cloud::{CLOUD_FROM, CLOUD_PACE};
#[path = "tricks.rs"]
mod tricks;
#[path = "twist.rs"]
mod twist;

/// Shots in each weapon when it's just been loaded.
fn full_shots(rig: &Rig) -> [i32; SIDES] {
    Side::ALL.map(|s| rig.weapon(s).map_or(0, |w| w.holds))
}

#[cfg(test)]
#[path = "battle_tests.rs"]
mod tests;
