//! Home. What's unlocked, what's been built, and the mech for the next run.

use std::sync::Arc;

use crate::content::Content;
use crate::parts::{Kind, Part};
use crate::run::{Run, Start};
use crate::tuning::{Bench, Item, MOST, Tinker};

pub const MOST_BLUEPRINTS: usize = 8;
/// Scrap that a run starts with for each level of stores.
const STORES: i32 = 10;

/// Something built once, that helps in every run afterwards.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Upgrade {
    Stores,
    ToolBench,
    ModRack,
}

impl Upgrade {
    pub const ALL: [Upgrade; 3] = [Upgrade::Stores, Upgrade::ToolBench, Upgrade::ModRack];

    pub fn id(self) -> &'static str {
        ["stores", "tool_bench", "mod_rack"][self as usize]
    }

    pub fn find(id: &str) -> Option<Upgrade> {
        Upgrade::ALL.into_iter().find(|u| u.id() == id)
    }

    pub fn name(self) -> &'static str {
        ["Stores", "Tool Bench", "Mod Rack"][self as usize]
    }

    /// What each level adds.
    pub fn text(self) -> &'static str {
        [
            "Start each run with 10 more scrap.",
            "Every part has 1 more point for its dials, wherever you find it.",
            "Fit 1 more mod before you set out, from those you've brought home.",
        ][self as usize]
    }

    /// What each level costs, in cores.
    pub fn costs(self) -> &'static [i32] {
        match self {
            Upgrade::Stores => &[3, 5, 8],
            Upgrade::ToolBench => &[8, 16],
            Upgrade::ModRack => &[5, 10],
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Blueprint {
    pub name: String,
    pub bench: Bench,
}

/// What a run brought home.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Homecoming {
    pub cores: i32,
    /// Weapons unlocked by taking them off an enemy mech.
    pub weapons: Vec<String>,
    /// Mods that hadn't been seen at home before.
    pub mods: Vec<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Garage {
    pub cores: i32,
    /// Runs that have ended, and how many of them were won.
    pub runs: u32,
    pub won: u32,
    /// Parts unlocked since the start.
    pub(crate) unlocked: Vec<(Kind, String)>,
    /// Every mod ever brought home.
    pub(crate) known: Vec<String>,
    pub(crate) levels: [i32; 3],
    /// The mech being built. Its loose mods are the known ones that aren't on it.
    pub bench: Bench,
    /// How each part was tuned when it was last taken off, and from where.
    pub(crate) shelf: Vec<(Part, Item)>,
    pub blueprints: Vec<Blueprint>,
}

fn no<T>(words: impl Into<String>) -> Result<T, String> {
    Err(words.into())
}

impl Garage {
    pub fn new(content: &Content) -> Garage {
        let first = |kind, wish: &str| {
            let ids = content.ids(kind);
            ids.iter().find(|id| **id == wish).or(ids.first()).map_or(String::new(), |id| (*id).to_string())
        };
        let gun = |wish| first(Kind::Weapon, wish);
        Garage {
            cores: 0,
            runs: 0,
            won: 0,
            unlocked: Vec::new(),
            known: Vec::new(),
            levels: [0; 3],
            bench: Bench::new(&first(Kind::Chassis, "legs"), &first(Kind::Body, "hauler"), &gun("shotgun"), &gun("laser")),
            shelf: Vec::new(),
            blueprints: Vec::new(),
        }
    }

    pub fn level(&self, upgrade: Upgrade) -> i32 {
        self.levels[upgrade as usize]
    }

    /// What the next level costs, or `None` if there isn't one.
    pub fn cost(&self, upgrade: Upgrade) -> Option<i32> {
        upgrade.costs().get(self.level(upgrade) as usize).copied()
    }

    pub fn has(&self, content: &Content, kind: Kind, id: &str) -> bool {
        content.make(kind, id).is_some_and(|m| m.0.unlock == 0) || self.unlocked.iter().any(|u| u.0 == kind && u.1 == id)
    }

    fn pay(&mut self, cost: i32) -> Result<(), String> {
        if cost > self.cores {
            return no(format!("That takes {} more cores.", cost - self.cores));
        }
        self.cores -= cost;
        Ok(())
    }

    pub fn unlock(&mut self, content: &Content, kind: Kind, id: &str) -> Result<(), String> {
        let make = content.make(kind, id).ok_or("There's no such part.")?.0;
        if self.has(content, kind, id) {
            return no("You already have that.");
        }
        self.pay(make.unlock)?;
        self.unlocked.push((kind, id.into()));
        Ok(())
    }

    pub fn build(&mut self, upgrade: Upgrade) -> Result<(), String> {
        let cost = self.cost(upgrade).ok_or("There's nothing more to build there.")?;
        self.pay(cost)?;
        self.levels[upgrade as usize] += 1;
        self.set_points();
        Ok(())
    }

    /// The points every part has to spend beyond what its dials give.
    pub fn points(&self) -> i32 {
        self.level(Upgrade::ToolBench)
    }

    fn set_points(&mut self) {
        let points = self.points();
        let plans = self.blueprints.iter_mut().map(|b| &mut b.bench).chain([&mut self.bench]);
        for item in plans.flat_map(Bench::items_mut).chain(self.shelf.iter_mut().map(|s| &mut s.1)) {
            item.points = points;
        }
    }

    // ---- The mech ----

    /// Fits a part, tuned as it was when it was last there. An empty id leaves a side bare.
    pub fn fit(&mut self, content: &Content, part: Part, id: &str) -> Result<(), String> {
        let kind = part.kind();
        if id.is_empty() && kind != Kind::Weapon {
            return no("The mech can't stand without it.");
        }
        if !id.is_empty() && !self.has(content, kind, id) {
            return no("That hasn't been unlocked yet.");
        }
        if self.bench.item(part).map_or("", |i| &i.id) == id {
            return Ok(());
        }
        let fresh = Item { points: self.points(), ..Item::new(kind, id) };
        let shelved = self.shelf.iter().position(|s| s.0 == part && s.1.id == id);
        let new = (!id.is_empty()).then(|| shelved.map_or(fresh, |at| self.shelf.remove(at).1));
        let old = match (part, new) {
            (Part::Chassis, Some(new)) => Some(std::mem::replace(&mut self.bench.chassis, new)),
            (Part::Body, Some(new)) => Some(std::mem::replace(&mut self.bench.body, new)),
            (Part::Left, new) => std::mem::replace(&mut self.bench.left, new),
            (_, new) => std::mem::replace(&mut self.bench.right, new),
        };
        if let Some(mut old) = old {
            self.bench.mods.append(&mut old.mods);
            self.shelf.push((part, old));
        }
        self.bench.mods.sort();
        Ok(())
    }

    /// How many mods are on the mech.
    pub fn fitted(&self) -> i32 {
        Part::ALL.iter().filter_map(|p| self.bench.item(*p)).map(|i| i.mods.len() as i32).sum()
    }

    /// How many could be.
    pub fn rack(&self) -> i32 {
        self.level(Upgrade::ModRack)
    }

    pub fn tinker(&mut self, content: &Content, what: Tinker) -> Result<(), String> {
        match what {
            Tinker::Fit { .. } | Tinker::Strip { .. } => return no("Choose a part from the shelf instead."),
            Tinker::AddMod { .. } if self.fitted() >= self.rack() => {
                return no(if self.rack() == 0 { "Build a Mod Rack first.".into() } else { format!("The rack holds {}. Take one off first.", self.rack()) });
            }
            _ => self.bench.tinker(content, what)?,
        }
        self.bench.mods.sort();
        Ok(())
    }

    // ---- Blueprints ----

    /// Keeps the mech as it is now. The same name again replaces the old one.
    pub fn keep(&mut self, name: &str) -> Result<(), String> {
        let name: String = name.trim().chars().filter(|c| !c.is_control()).take(24).collect();
        if name.is_empty() {
            return no("It needs a name.");
        }
        let bench = Bench { mods: Vec::new(), ..self.bench.clone() };
        if let Some(old) = self.blueprints.iter_mut().find(|b| b.name == name) {
            old.bench = bench;
            return Ok(());
        }
        if self.blueprints.len() >= MOST_BLUEPRINTS {
            return no("There's no room for another. Throw one away first.");
        }
        self.blueprints.push(Blueprint { name, bench });
        Ok(())
    }

    /// Rebuilds the mech from a blueprint.
    pub fn follow(&mut self, at: usize) -> Result<(), String> {
        self.bench = self.blueprints.get(at).ok_or("There's no such blueprint.")?.bench.clone();
        self.set_loose();
        Ok(())
    }

    pub fn discard(&mut self, at: usize) -> Result<(), String> {
        if at >= self.blueprints.len() {
            return no("There's no such blueprint.");
        }
        self.blueprints.remove(at);
        Ok(())
    }

    /// Lays out every known mod that isn't on the mech.
    pub(crate) fn set_loose(&mut self) {
        let on: Vec<String> = Part::ALL.iter().filter_map(|p| self.bench.item(*p)).flat_map(|i| i.mods.clone()).collect();
        self.bench.mods = self.known.iter().filter(|m| !on.contains(m)).cloned().collect();
        self.bench.mods.sort();
    }

    // ---- Runs ----

    pub fn set_out(&self, content: &Arc<Content>, chapter: &str, seed: u64) -> Result<Run, String> {
        let bench = Bench { stash: Vec::new(), mods: Vec::new(), ..self.bench.clone() };
        Run::new(content, Start {
            ticket: self.runs + 1,
            chapter: chapter.into(),
            seed,
            bench,
            scrap: STORES * self.level(Upgrade::Stores),
            points: self.points(),
        })
    }

    /// Whether a run is the one this garage is waiting for.
    pub fn expects(&self, run: &Run) -> bool {
        run.start().ticket == self.runs + 1
    }

    /// Takes in what a finished run earned. Does nothing the second time.
    pub fn welcome(&mut self, content: &Content, run: &Run) -> Homecoming {
        let Some(won) = run.over().filter(|_| self.expects(run)) else { return Homecoming::default() };
        self.runs += 1;
        self.won += u32::from(won);
        let cores = run.cores();
        self.cores += cores;
        let mut weapons = Vec::new();
        for id in run.trophies.iter().filter(|_| won) {
            if !self.has(content, Kind::Weapon, id) {
                self.unlocked.push((Kind::Weapon, id.clone()));
                weapons.push(id.clone());
            }
        }
        let mods: Vec<String> = run.held_mods().into_iter().filter(|m| !self.known.contains(m)).collect();
        self.known.extend(mods.iter().cloned());
        self.set_loose();
        Homecoming { cores, weapons, mods }
    }

    /// Puts right anything that the scripts no longer allow.
    pub(crate) fn mend(&mut self, content: &Content) {
        let fresh = Garage::new(content);
        self.unlocked.retain(|u| content.make(u.0, &u.1).is_some());
        self.known.retain(|m| content.find_mod(m).is_some());
        for (level, upgrade) in self.levels.iter_mut().zip(Upgrade::ALL) {
            *level = (*level).clamp(0, upgrade.costs().len() as i32);
        }
        self.set_points();
        let has = |item: &Item, unlocked: &[(Kind, String)]| {
            content.make(item.kind, &item.id).is_some_and(|m| m.0.unlock == 0) || unlocked.iter().any(|u| u.0 == item.kind && u.1 == item.id)
        };
        let rack = self.rack();
        let (unlocked, known) = (self.unlocked.clone(), self.known.clone());
        let mend = |bench: &mut Bench| {
            for (part, plain) in [(Part::Chassis, &fresh.bench.chassis), (Part::Body, &fresh.bench.body)] {
                let item = bench.item_mut(part).expect("always there");
                if item.kind != part.kind() || !has(item, &unlocked) {
                    *item = plain.clone();
                }
            }
            for side in [&mut bench.left, &mut bench.right] {
                *side = side.take().filter(|i| i.kind == Kind::Weapon && has(i, &unlocked));
            }
            let mut left = rack;
            for item in bench.items_mut() {
                item.mend(content);
                item.mods.retain(|m| known.contains(m) && { left -= 1; left >= 0 });
            }
            bench.stash.clear();
        };
        mend(&mut self.bench);
        self.blueprints.iter_mut().for_each(|b| mend(&mut b.bench));
        self.shelf.retain(|s| s.0.kind() == s.1.kind && has(&s.1, &unlocked));
        self.shelf.iter_mut().for_each(|s| s.1.mend(content));
        self.set_points();
        self.set_loose();
    }
}

impl Item {
    /// Undoes any tuning that the scripts no longer allow.
    fn mend(&mut self, content: &Content) {
        (self.damage, self.wrecked) = (0, false);
        let mods = std::mem::take(&mut self.mods);
        for id in mods {
            if content.find_mod(&id).is_some_and(|m| self.can_fit(content, m).is_ok()) {
                self.mods.push(id);
            }
        }
        // Turned back up from nothing, the paying ones first, so it can only be what's allowed.
        let wanted = std::mem::replace(&mut self.dials, [0; 11]);
        for by in [-1, 1] {
            for dial in crate::Dial::ALL {
                for _ in 0..(i32::from(wanted[dial as usize]) * by).clamp(0, MOST) {
                    let _ = self.turn(content, dial, by);
                }
            }
        }
        if self.dials != wanted {
            self.dials = [0; 11];
        }
    }
}

#[cfg(test)]
#[path = "garage_tests.rs"]
mod tests;
