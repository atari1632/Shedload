//! Home. What's in the bins, what's been built, and the mech for the next run.

use std::sync::Arc;

use crate::build::{Bench, Tinker, tidy};
use crate::content::Content;
use crate::run::{Run, Start};

pub const MOST_BLUEPRINTS: usize = 8;
/// Scrap that a run starts with for each level of stores.
const STORES: i32 = 10;
/// How many of everything there are, until enemies drop components.
const EACH: usize = 2;

/// Something built once, that helps in every run afterwards.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Upgrade {
    Stores,
}

impl Upgrade {
    pub const ALL: [Upgrade; 1] = [Upgrade::Stores];

    pub fn id(self) -> &'static str {
        ["stores"][self as usize]
    }

    pub fn find(id: &str) -> Option<Upgrade> {
        Upgrade::ALL.into_iter().find(|u| u.id() == id)
    }

    pub fn name(self) -> &'static str {
        ["Stores"][self as usize]
    }

    /// What each level adds.
    pub fn text(self) -> &'static str {
        ["Start each run with 10 more scrap."][self as usize]
    }

    /// What each level costs, in cores.
    pub fn costs(self) -> &'static [i32] {
        match self {
            Upgrade::Stores => &[3, 5, 8],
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
    /// Components, by id.
    pub pieces: Vec<String>,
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
}

fn no<T>(words: impl Into<String>) -> Result<T, String> {
    Err(words.into())
}

impl Garage {
    pub fn new(content: &Content) -> Garage {
        let bench = Bench::new(content, &["strider"], &["hauler"], [&["scattergun"], &["laser"], &[]]).expect("the parts a game starts with");
        let mut garage = Garage { cores: 0, runs: 0, won: 0, levels: [0; Upgrade::ALL.len()], bench, blueprints: Vec::new() };
        garage.stock_up(content);
        garage
    }

    /// Makes sure there's enough of everything to try it all.
    pub(crate) fn stock_up(&mut self, content: &Content) {
        let have = self.bench.everything(content);
        for c in content.components.iter().filter(|c| !c.plain) {
            for _ in have.iter().filter(|h| **h == c.id).count()..EACH {
                self.bench.give(content, &c.id);
            }
        }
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

    // ---- Runs ----

    pub fn set_out(&self, content: &Arc<Content>, chapter: &str, seed: u64) -> Result<Run, String> {
        Run::new(content, Start {
            ticket: self.runs + 1,
            chapter: chapter.into(),
            seed,
            bench: self.bench.bare(),
            scrap: STORES * self.level(Upgrade::Stores),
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
        let pieces = run.brought();
        pieces.iter().for_each(|id| self.bench.give(content, id));
        Homecoming { cores, pieces }
    }
}

#[cfg(test)]
#[path = "garage_tests.rs"]
mod tests;
