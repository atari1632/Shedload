//! Home. What's in the bins, what's been built, and the mech for the next run.

use std::collections::BTreeMap;
use std::sync::Arc;

use crate::build::{Bench, Tinker, tidy};
use crate::content::Content;
use crate::parts::Area;
use crate::run::{Ending, Run, Start, without};

pub const MOST_BLUEPRINTS: usize = 8;
/// Scrap that a run starts with for each level of stores.
const STORES: i32 = 10;
/// Spares that go along on a run, and how many more for each level of the van.
const VAN: usize = 10;
const ROOM: usize = 4;
/// Every this much of a component's price is a core to copy it, on top of the first.
const COPYING: i32 = 8;
/// How many of everything there are, for trying it all out.
const EACH: usize = 2;

/// Something built once, that helps in every run afterwards.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Upgrade {
    Stores,
    Van,
    Lathe,
}

impl Upgrade {
    pub const ALL: [Upgrade; 3] = [Upgrade::Stores, Upgrade::Van, Upgrade::Lathe];

    pub fn id(self) -> &'static str {
        ["stores", "van", "lathe"][self as usize]
    }

    pub fn find(id: &str) -> Option<Upgrade> {
        Upgrade::ALL.into_iter().find(|u| u.id() == id)
    }

    pub fn name(self) -> &'static str {
        ["Stores", "Bigger van", "Lathe"][self as usize]
    }

    /// What each level adds.
    pub fn text(self) -> &'static str {
        ["Start each run with 10 more scrap.", "Take 4 more spares on each run.", "Copy any component you own, for a few cores."][self as usize]
    }

    /// What each level costs, in cores.
    pub fn costs(self) -> &'static [i32] {
        match self {
            Upgrade::Stores => &[3, 5, 8],
            Upgrade::Van => &[3, 5, 8],
            Upgrade::Lathe => &[6],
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
    /// New components, and those that went down with the mech, by id.
    pub pieces: Vec<String>,
    pub lost: Vec<String>,
    /// Areas that can be driven to now and couldn't before, by id.
    pub opened: Vec<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Garage {
    pub cores: i32,
    /// Runs that have ended, and how many of them were won.
    pub runs: u32,
    pub won: u32,
    pub(crate) levels: [i32; Upgrade::ALL.len()],
    /// The mech being built, and every component that isn't on it.
    pub bench: Bench,
    pub blueprints: Vec<Blueprint>,
    /// What's meant to go along on the next run, by id.
    pub(crate) spares: Vec<String>,
    /// Areas that have been cleared, by id, and how many times.
    pub(crate) cleared: BTreeMap<String, u32>,
    /// The area the van is parked in, by id. Nothing means the first.
    pub(crate) here: String,
    /// What colour the mech is painted. The screens know what each one looks like.
    pub paint: String,
}

fn no<T>(words: impl Into<String>) -> Result<T, String> {
    Err(words.into())
}

impl Garage {
    pub fn new(content: &Content) -> Garage {
        let bench = Bench::new(content, &["strider"], &["hauler"], [&["scattergun"], &["laser"], &[]]).expect("the parts a game starts with");
        let mut garage = Garage { cores: 0, runs: 0, won: 0, levels: [0; Upgrade::ALL.len()], bench, blueprints: Vec::new(), spares: Vec::new(), cleared: BTreeMap::new(), here: String::new(), paint: String::new() };
        content.starters.iter().for_each(|id| garage.bench.give(content, id));
        garage
    }

    /// Makes sure there's enough of everything to try it all.
    pub fn stock_up(&mut self, content: &Content) {
        let have = self.bench.everything(content);
        for c in content.components.iter().filter(|c| !c.plain) {
            for _ in have.iter().filter(|h| **h == c.id).count()..EACH {
                self.bench.give(content, &c.id);
            }
        }
    }

    /// Paints the mech, by the name of a colour. Nothing else changes.
    pub fn repaint(&mut self, colour: &str) -> Result<(), String> {
        if colour.len() > 24 || !colour.chars().all(|c| c.is_ascii_lowercase() || c == '_') {
            return no("There's no such paint.");
        }
        self.paint = colour.into();
        Ok(())
    }

    pub fn level(&self, upgrade: Upgrade) -> i32 {
        self.levels[upgrade as usize]
    }

    /// What the next level costs, or `None` if there isn't one.
    pub fn cost(&self, upgrade: Upgrade) -> Option<i32> {
        upgrade.costs().get(self.level(upgrade) as usize).copied()
    }

    pub fn build(&mut self, upgrade: Upgrade) -> Result<(), String> {
        let cost = self.cost(upgrade).ok_or("There's nothing more to build there.")?;
        if cost > self.cores {
            return no(format!("That takes {} more cores.", cost - self.cores));
        }
        self.cores -= cost;
        self.levels[upgrade as usize] += 1;
        Ok(())
    }

    pub fn tinker(&mut self, content: &Content, what: &Tinker) -> Result<(), String> {
        self.bench.tinker(content, what)
    }

    // ---- The van ----

    /// How many spares go along on a run.
    pub fn van_holds(&self) -> usize {
        VAN + ROOM * self.level(Upgrade::Van) as usize
    }

    /// The spares that will go along, as far as they're still in the bins.
    pub fn van(&self) -> Vec<String> {
        let mut bins = self.bench.bins.clone();
        let mut van = self.spares.clone();
        van.retain(|id| bins.iter().position(|b| b == id).map(|at| bins.remove(at)).is_some());
        van
    }

    /// Puts a component from the bins in the van.
    pub fn pack(&mut self, id: &str) -> Result<(), String> {
        self.spares = self.van();
        if self.spares.len() >= self.van_holds() {
            return no(format!("The van only holds {}.", self.van_holds()));
        }
        let count = |all: &[String]| all.iter().filter(|b| *b == id).count();
        if count(&self.bench.bins) <= count(&self.spares) {
            return no("There isn't one in the bins.");
        }
        self.spares.push(id.into());
        self.spares.sort();
        Ok(())
    }

    /// Takes one out again.
    pub fn unpack(&mut self, id: &str) -> Result<(), String> {
        self.spares = self.van();
        let at = self.spares.iter().position(|s| s == id).ok_or("There isn't one in the van.")?;
        self.spares.remove(at);
        Ok(())
    }

    // ---- The lathe ----

    /// What it takes to copy a component, in cores, or why it can't be done.
    pub fn copying(&self, content: &Content, id: &str) -> Result<i32, String> {
        let c = content.component(id).ok_or("There's no such component.")?;
        match () {
            () if self.level(Upgrade::Lathe) == 0 => no("That takes a lathe."),
            () if c.plain => no("There's no end of those."),
            () if c.rare => no("Nobody knows how that was made."),
            () if !self.bench.everything(content).iter().any(|e| e == id) => no("There isn't one here to copy."),
            () => Ok(1 + c.price / COPYING),
        }
    }

    pub fn copy(&mut self, content: &Content, id: &str) -> Result<(), String> {
        let cost = self.copying(content, id)?;
        if cost > self.cores {
            return no(format!("That takes {} more cores.", cost - self.cores));
        }
        self.cores -= cost;
        self.bench.give(content, id);
        Ok(())
    }

    // ---- Blueprints ----

    /// Keeps the mech as it is now. The same name again replaces the old one.
    pub fn keep(&mut self, name: &str) -> Result<(), String> {
        let name = tidy(name);
        if name.is_empty() {
            return no("It needs a name.");
        }
        let bench = self.bench.bare();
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

    /// Rebuilds the mech from a blueprint, with something plain for whatever is missing.
    pub fn follow(&mut self, content: &Content, at: usize) -> Result<(), String> {
        let plan = &self.blueprints.get(at).ok_or("There's no such blueprint.")?.bench;
        self.bench.follow(content, plan);
        Ok(())
    }

    pub fn discard(&mut self, at: usize) -> Result<(), String> {
        if at >= self.blueprints.len() {
            return no("There's no such blueprint.");
        }
        self.blueprints.remove(at);
        Ok(())
    }

    // ---- The world map ----

    /// How many times an area has been cleared.
    pub fn cleared(&self, area: &str) -> u32 {
        self.cleared.get(area).copied().unwrap_or(0)
    }

    /// Whether the van can drive to an area: one of the roads to it has been cleared, and
    /// enough of the country has.
    pub fn open(&self, content: &Content, area: &Area) -> bool {
        let done = |a: &Area| self.cleared(&a.id) > 0;
        done(area) || (area.from.is_empty() || area.from.iter().any(|f| done(&content.areas[*f]))) && self.left_to_clear(content, area) == 0
    }

    /// How many more areas have to be cleared, anywhere, before this one can open.
    pub fn left_to_clear(&self, content: &Content, area: &Area) -> usize {
        area.needs.saturating_sub(content.areas.iter().filter(|a| self.cleared(&a.id) > 0).count())
    }

    /// Where the van is parked.
    pub fn here<'a>(&self, content: &'a Content) -> Option<&'a Area> {
        content.find_area(&self.here).or(content.areas.first())
    }

    /// Drives the van to another area.
    pub fn travel(&mut self, content: &Content, area: &str) -> Result<(), String> {
        let to = content.find_area(area).ok_or("There's no such area.")?;
        if !self.open(content, to) {
            return no("There's no way there yet.");
        }
        self.here = to.id.clone();
        Ok(())
    }

    /// Opens every road, for trying it all out.
    pub fn open_up(&mut self, content: &Content) {
        for area in &content.areas {
            self.cleared.entry(area.id.clone()).or_insert(1);
        }
    }

    // ---- Runs ----

    pub fn set_out(&self, content: &Arc<Content>, area: &str, seed: u64) -> Result<Run, String> {
        if content.find_area(area).is_some_and(|a| !self.open(content, a)) {
            return no("There's no way there yet.");
        }
        let mut bench = self.bench.bare();
        bench.bins = self.van();
        Run::new(content, Start {
            ticket: self.runs + 1,
            area: area.into(),
            seed,
            bench,
            scrap: STORES * self.level(Upgrade::Stores),
            van: self.van_holds(),
        })
    }

    /// Whether a run is the one this garage is waiting for.
    pub fn expects(&self, run: &Run) -> bool {
        run.start().ticket == self.runs + 1
    }

    /// Takes in what a finished run earned, and lets go of what it lost. Does nothing the
    /// second time.
    pub fn welcome(&mut self, content: &Content, run: &Run) -> Homecoming {
        let Some(ending) = run.over().filter(|_| self.expects(run)) else { return Homecoming::default() };
        self.runs += 1;
        self.won += u32::from(ending == Ending::Won);
        let shut: Vec<&Area> = content.areas.iter().filter(|a| !self.open(content, a)).collect();
        if ending == Ending::Won {
            *self.cleared.entry(run.start().area.clone()).or_default() += 1;
        }
        let opened = shut.into_iter().filter(|a| self.open(content, a)).map(|a| a.id.clone()).collect();
        let home = Homecoming { cores: run.cores(), pieces: run.brought(), lost: run.lost(), opened };
        self.cores += home.cores;
        // Whatever set out isn't here any more, but for what has just come back.
        let mut all = without(self.bench.everything(content), &run.start().bench.everything(content));
        all.extend(run.saved());
        // The mech as it came back, or the last one built, from whatever is left.
        let plan = if ending == Ending::Lost { self.bench.bare() } else { run.bench.bare() };
        self.bench.remake(content, &plan, all);
        home
    }
}

#[cfg(test)]
#[path = "garage_tests.rs"]
mod tests;
