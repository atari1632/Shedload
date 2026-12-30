//! Tinkering: turning a part's dials, fitting mods, and putting a mech together.
//!
//! A dial turned down pays for another turned up, at the price each part's script sets.
//! So a part can be made different, but never simply better.

use crate::content::Content;
use crate::parts::{Attack, Body, Chassis, Kind, Make, Mod, Part, Rig, Shape, Weapon};

/// How far any dial turns, each way.
pub const MOST: i32 = 3;

/// A stat that can be turned up or down. Up is always better for the mech, so turning
/// [`Dial::Weight`] up makes a part lighter.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Dial {
    Firepower,
    Reload,
    Range,
    Heat,
    Speed,
    Capacity,
    Grip,
    Armour,
    Cooling,
    HeatLimit,
    Weight,
}

impl Dial {
    pub const ALL: [Dial; 11] = [
        Dial::Firepower,
        Dial::Reload,
        Dial::Range,
        Dial::Heat,
        Dial::Speed,
        Dial::Capacity,
        Dial::Grip,
        Dial::Armour,
        Dial::Cooling,
        Dial::HeatLimit,
        Dial::Weight,
    ];

    pub fn id(self) -> &'static str {
        match self {
            Dial::Firepower => "firepower",
            Dial::Reload => "reload",
            Dial::Range => "range",
            Dial::Heat => "heat",
            Dial::Speed => "speed",
            Dial::Capacity => "capacity",
            Dial::Grip => "grip",
            Dial::Armour => "armour",
            Dial::Cooling => "cooling",
            Dial::HeatLimit => "heat_limit",
            Dial::Weight => "weight",
        }
    }

    pub fn find(id: &str) -> Option<Dial> {
        Dial::ALL.into_iter().find(|d| d.id() == id)
    }

    pub(crate) fn fits(self, kind: Kind) -> bool {
        match self {
            Dial::Firepower | Dial::Reload | Dial::Range | Dial::Heat => kind == Kind::Weapon,
            Dial::Speed | Dial::Capacity | Dial::Grip => kind == Kind::Chassis,
            Dial::Cooling | Dial::HeatLimit => kind == Kind::Body,
            Dial::Armour => kind != Kind::Weapon,
            Dial::Weight => kind != Kind::Chassis,
        }
    }

    /// Whether less of it is better.
    pub fn less_is_better(self) -> bool {
        matches!(self, Dial::Reload | Dial::Heat | Dial::Weight)
    }

    /// The least it can come to. A dial can't be turned past it, or the steps beyond
    /// would be paid for and do nothing, or pay for others and cost nothing.
    fn least(self) -> i32 {
        match self {
            Dial::Reload | Dial::Heat | Dial::Weight | Dial::Cooling | Dial::Capacity => 0,
            Dial::Grip => -MOST,
            _ => 1,
        }
    }
}

/// How one dial works on one part.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct DialSpec {
    pub dial: Dial,
    /// What each step changes the stat by.
    pub step: i32,
    /// The points each step up costs, and each step down gives.
    pub price: i32,
    /// How far it turns each way.
    pub up: i32,
    pub down: i32,
}

/// One particular part: how it's tuned, what's fitted to it and how damaged it is.
#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub struct Item {
    pub kind: Kind,
    pub id: String,
    /// In the order of [`Dial::ALL`].
    pub dials: [i8; 11],
    pub mods: Vec<String>,
    /// Points to spend beyond what turning dials down gives.
    pub points: i32,
    pub damage: i32,
    pub wrecked: bool,
}

/// Something that can't be done, in words for the player.
type Done = Result<(), String>;

fn no<T>(words: impl Into<String>) -> Result<T, String> {
    Err(words.into())
}

impl Item {
    pub fn new(kind: Kind, id: &str) -> Item {
        Item { kind, id: id.into(), dials: [0; 11], mods: Vec::new(), points: 0, damage: 0, wrecked: false }
    }

    pub fn make<'a>(&self, content: &'a Content) -> &'a Make {
        // Items are only ever made from the content's own ids.
        content.make(self.kind, &self.id).expect("a part that exists").0
    }

    pub fn name<'a>(&self, content: &'a Content) -> &'a str {
        content.make(self.kind, &self.id).expect("a part that exists").1
    }

    /// Points left to spend.
    pub fn spare(&self, content: &Content) -> i32 {
        let spent: i32 = self.make(content).dials.iter().map(|d| d.price * i32::from(self.dials[d.dial as usize])).sum();
        self.points - spent
    }

    /// The part's own number for a dial, before any mods.
    pub fn stat(&self, content: &Content, dial: Dial) -> i32 {
        let base = self.base(content, dial);
        self.at(content, dial, i32::from(self.dials[dial as usize])).unwrap_or(base)
    }

    fn base(&self, content: &Content, dial: Dial) -> i32 {
        let weapon = || content.find_weapon(&self.id).expect("a weapon");
        match (self.kind, dial) {
            (Kind::Weapon, Dial::Firepower) => weapon().attack.damage,
            (Kind::Weapon, Dial::Reload) => weapon().reload,
            (Kind::Weapon, Dial::Range) => weapon().attack.reach,
            (Kind::Weapon, Dial::Heat) => weapon().heat,
            (Kind::Weapon, Dial::Weight) => weapon().weight,
            (Kind::Weapon, _) => weapon().armour,
            (Kind::Chassis, _) => {
                let c = content.find_chassis(&self.id).expect("a chassis");
                match dial {
                    Dial::Speed => c.speed,
                    Dial::Capacity => c.capacity,
                    Dial::Grip => c.grip,
                    _ => c.armour,
                }
            }
            (Kind::Body, _) => {
                let b = content.find_body(&self.id).expect("a body");
                match dial {
                    Dial::Cooling => b.cooling,
                    Dial::HeatLimit => b.heat_limit,
                    Dial::Weight => b.weight,
                    _ => b.armour,
                }
            }
        }
    }

    /// What a dial would come to in one position, if it can be turned there.
    fn at(&self, content: &Content, dial: Dial, position: i32) -> Option<i32> {
        let spec = self.make(content).dials.iter().find(|d| d.dial == dial)?;
        let by = spec.step * position;
        let value = self.base(content, dial) + if dial.less_is_better() { -by } else { by };
        let near = if self.kind == Kind::Weapon { content.find_weapon(&self.id)?.attack.near } else { 0 };
        let least = if dial == Dial::Range { dial.least().max(near + 1) } else { dial.least() };
        ((-spec.down..=spec.up).contains(&position) && value >= least).then_some(value)
    }

    /// Whether a dial can be turned a step, or why not.
    pub fn can_turn(&self, content: &Content, dial: Dial, by: i32) -> Done {
        let mut then = self.clone();
        then.turn(content, dial, by)
    }

    pub fn turn(&mut self, content: &Content, dial: Dial, by: i32) -> Done {
        let Some(spec) = self.make(content).dials.iter().find(|d| d.dial == dial) else { return no("This part has no such dial.") };
        let to = i32::from(self.dials[dial as usize]) + by.signum();
        if self.at(content, dial, to).is_none() {
            return no("It doesn't turn any further.");
        }
        let left = self.spare(content) - spec.price * by.signum();
        if left < 0 {
            return no(format!("That takes {} more point{}. Turn something else down to pay for it.", -left, if left == -1 { "" } else { "s" }));
        }
        self.dials[dial as usize] = to as i8;
        Ok(())
    }

    pub fn can_fit(&self, content: &Content, new: &Mod) -> Done {
        if new.fits != self.kind {
            return no(format!("{} doesn't go on this kind of part.", new.name));
        }
        let shape = content.find_weapon(&self.id).map(|w| w.attack.shape);
        let drive = content.find_chassis(&self.id).map(|c| c.drive);
        let wrong_shape = self.kind == Kind::Weapon && !new.shapes.is_empty() && !shape.is_some_and(|s| new.shapes.contains(&s));
        let wrong_drive = self.kind == Kind::Chassis && !new.drives.is_empty() && !drive.is_some_and(|d| new.drives.contains(&d));
        if wrong_shape || wrong_drive {
            return no(format!("{} doesn't fit {}.", new.name, self.name(content)));
        }
        if self.mods.contains(&new.id) {
            return no(format!("There's already a {} on it.", new.name));
        }
        if self.mods.len() as i32 >= self.make(content).slots {
            return no("Every slot on it is full.");
        }
        Ok(())
    }

    fn mods<'a>(&'a self, content: &'a Content) -> impl Iterator<Item = &'a Mod> {
        self.mods.iter().filter_map(|m| content.find_mod(m))
    }

    /// Armour when it's whole.
    pub fn full(&self, content: &Content) -> i32 {
        if self.kind == Kind::Weapon { self.base(content, Dial::Armour) } else { self.stat(content, Dial::Armour) }
    }

    /// Armour left. Only being wrecked takes the last of it.
    pub fn left(&self, content: &Content) -> i32 {
        if self.wrecked { 0 } else { (self.full(content) - self.damage).max(1) }
    }

    fn sum(&self, content: &Content, of: impl Fn(&Mod) -> i32) -> i32 {
        self.mods(content).map(of).sum()
    }

    pub fn chassis(&self, content: &Content) -> Chassis {
        let made = content.find_chassis(&self.id).expect("a chassis").clone();
        Chassis {
            speed: self.stat(content, Dial::Speed),
            capacity: self.stat(content, Dial::Capacity),
            armour: self.stat(content, Dial::Armour),
            grip: self.stat(content, Dial::Grip) + self.sum(content, |m| m.grip),
            free_turns: self.mods(content).any(|m| m.free_turns),
            spikes: self.sum(content, |m| m.spikes),
            ..made
        }
    }

    pub fn body(&self, content: &Content) -> Body {
        let made = content.find_body(&self.id).expect("a body").clone();
        Body {
            armour: self.stat(content, Dial::Armour),
            cooling: self.stat(content, Dial::Cooling),
            heat_limit: self.stat(content, Dial::HeatLimit),
            weight: self.stat(content, Dial::Weight),
            cool_first: self.mods(content).any(|m| m.cool_first),
            plate: self.sum(content, |m| m.plate),
            ..made
        }
    }

    pub fn weapon(&self, content: &Content) -> Weapon {
        let made = content.find_weapon(&self.id).expect("a weapon").clone();
        let a = made.attack;
        let attack = Attack {
            damage: (self.stat(content, Dial::Firepower) + self.sum(content, |m| m.damage)).max(1),
            reach: if matches!(a.shape, Shape::Next | Shape::Sweep) { a.reach } else { (self.stat(content, Dial::Range) + self.sum(content, |m| m.reach)).max(a.near + 1) },
            push: (a.push + self.sum(content, |m| m.push)).max(0),
            through: (a.through + self.sum(content, |m| m.through)).max(0),
            ..a
        };
        Weapon {
            attack,
            reload: (self.stat(content, Dial::Reload) + self.sum(content, |m| m.reload)).max(0),
            heat: (self.stat(content, Dial::Heat) + self.sum(content, |m| m.heat)).max(0),
            weight: (self.stat(content, Dial::Weight) + self.sum(content, |m| m.weight)).max(0),
            double: self.mods(content).any(|m| m.double),
            swivel: self.mods(content).any(|m| m.swivel),
            ..made
        }
    }
}

/// A mech in pieces: what's fitted, and what's lying beside it.
#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub struct Bench {
    pub chassis: Item,
    pub body: Item,
    pub left: Option<Item>,
    pub right: Option<Item>,
    /// Parts that aren't fitted.
    pub stash: Vec<Item>,
    /// Mods that aren't fitted.
    pub mods: Vec<String>,
}

/// One thing done to a mech at a bench. All of them are free, and can be undone by hand.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Tinker {
    /// One step, up or down.
    Turn { part: Part, dial: Dial, by: i32 },
    /// Every dial on a part back to the middle.
    Reset { part: Part },
    /// Swaps in a part from the stash.
    Fit { part: Part, from: usize },
    /// Takes a weapon off.
    Strip { part: Part },
    /// Swaps the two weapons over.
    Swap,
    /// Puts a loose mod on a part.
    AddMod { part: Part, from: usize },
    /// Takes a mod off again, by its place on the part.
    TakeMod { part: Part, at: usize },
}

impl Bench {
    /// A plain mech from the ids of its parts. An empty weapon id leaves that side bare.
    pub fn new(chassis: &str, body: &str, left: &str, right: &str) -> Bench {
        let weapon = |id: &str| (!id.is_empty()).then(|| Item::new(Kind::Weapon, id));
        Bench {
            chassis: Item::new(Kind::Chassis, chassis),
            body: Item::new(Kind::Body, body),
            left: weapon(left),
            right: weapon(right),
            stash: Vec::new(),
            mods: Vec::new(),
        }
    }

    pub fn item(&self, part: Part) -> Option<&Item> {
        match part {
            Part::Chassis => Some(&self.chassis),
            Part::Body => Some(&self.body),
            Part::Left => self.left.as_ref(),
            Part::Right => self.right.as_ref(),
        }
    }

    pub fn item_mut(&mut self, part: Part) -> Option<&mut Item> {
        match part {
            Part::Chassis => Some(&mut self.chassis),
            Part::Body => Some(&mut self.body),
            Part::Left => self.left.as_mut(),
            Part::Right => self.right.as_mut(),
        }
    }

    /// Every part, fitted or not.
    pub(crate) fn items_mut(&mut self) -> impl Iterator<Item = &mut Item> {
        [&mut self.chassis, &mut self.body].into_iter().chain(&mut self.left).chain(&mut self.right).chain(&mut self.stash)
    }

    pub fn rig(&self, content: &Content) -> Rig {
        Rig {
            chassis: self.chassis.chassis(content),
            body: self.body.body(content),
            left: self.left.as_ref().map(|w| w.weapon(content)),
            right: self.right.as_ref().map(|w| w.weapon(content)),
        }
    }

    /// Armour left on each part, in the order of [`Part::ALL`].
    pub fn armour(&self, content: &Content) -> [i32; 4] {
        Part::ALL.map(|p| self.item(p).map_or(0, |i| i.left(content)))
    }

    /// Notes what a battle did to it.
    pub(crate) fn take_damage(&mut self, content: &Content, left: [i32; 4]) {
        for part in Part::ALL {
            if let Some(item) = self.item_mut(part) {
                item.wrecked = left[part as usize] <= 0;
                item.damage = (item.full(content) - left[part as usize]).max(0);
            }
        }
    }

    pub fn tinker(&mut self, content: &Content, what: Tinker) -> Done {
        const BARE: &str = "There's nothing on that side.";
        match what {
            Tinker::Turn { part, dial, by } => self.item_mut(part).ok_or(BARE)?.turn(content, dial, by)?,
            Tinker::Reset { part } => self.item_mut(part).ok_or(BARE)?.dials = [0; 11],
            Tinker::Fit { part, from } => {
                let new = self.stash.get(from).ok_or("That isn't in the stash.")?;
                if new.kind != part.kind() {
                    return no("That goes somewhere else.");
                }
                let new = self.stash.remove(from);
                let old = match part {
                    Part::Chassis => Some(std::mem::replace(&mut self.chassis, new)),
                    Part::Body => Some(std::mem::replace(&mut self.body, new)),
                    Part::Left => self.left.replace(new),
                    Part::Right => self.right.replace(new),
                };
                // What came off takes its place, so nothing else in the stash moves.
                if let Some(old) = old {
                    self.stash.insert(from, old);
                }
            }
            Tinker::Strip { part } => {
                let side = match part {
                    Part::Left => &mut self.left,
                    Part::Right => &mut self.right,
                    _ => return no("The mech can't stand without it."),
                };
                self.stash.push(side.take().ok_or(BARE)?);
            }
            Tinker::Swap => std::mem::swap(&mut self.left, &mut self.right),
            Tinker::AddMod { part, from } => {
                let new = self.mods.get(from).and_then(|m| content.find_mod(m)).ok_or("There's no such mod here.")?;
                self.item(part).ok_or(BARE)?.can_fit(content, new)?;
                let new = self.mods.remove(from);
                self.item_mut(part).ok_or(BARE)?.mods.push(new);
            }
            Tinker::TakeMod { part, at } => {
                let item = self.item_mut(part).ok_or(BARE)?;
                if at >= item.mods.len() {
                    return no("That slot is empty.");
                }
                let old = item.mods.remove(at);
                self.mods.push(old);
            }
        }
        Ok(())
    }
}

#[cfg(test)]
#[path = "tuning_tests.rs"]
mod tests;
