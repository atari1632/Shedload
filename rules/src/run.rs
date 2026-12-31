//! One run: a chapter's maps in order, with salvage and a workshop between each two.
//!
//! A run is its start and the choices made since, and nothing else. So it's saved as
//! those, and loaded by making them all again.
//!
//! Everything that was at home comes along, in the bins of its bench, and always gets back
//! there. What's fitted only does if the mech does.

use std::sync::Arc;

use crate::battle::{Action, Battle, Event, Outcome};
use crate::content::Content;
use crate::parts::{Chapter, Mission, PARTS, Part};
use crate::rng::Rng;
use crate::session::Session;
use crate::build::{Bench, Tinker};
use crate::components::Component;

/// What it takes to get a wrecked part working, before repairing its armour.
pub const REBUILD: i32 = 4;
/// Armour that one scrap repairs.
pub const MENDS: i32 = 10;
/// Components for sale in each workshop, and found on each map.
const STOCK: usize = 5;
const FINDS: usize = 3;

/// Everything decided before the first map.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Start {
    /// The garage's number for this run, so that it only counts once.
    pub ticket: u32,
    pub chapter: String,
    pub seed: u64,
    /// What's in its bins comes along.
    pub bench: Bench,
    pub scrap: i32,
}

/// How a run came to an end.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Ending {
    Won,
    /// Drove home before the end, with everything.
    Home,
    /// Without the mech.
    Lost,
}

/// Something that can be taken from the salvage.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Offer {
    /// A component, by id.
    Piece(String),
    Scrap(i32),
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Ware {
    pub piece: String,
    pub price: i32,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Choice {
    Battle(Action),
    /// Leaves a battle that's over.
    Finish,
    /// Takes one thing from the salvage.
    Take(usize),
    /// Goes on from the salvage, or from the workshop.
    Leave,
    /// Repairs as much of a fitted part as there's scrap for.
    Repair(Part),
    Buy(usize),
    /// Sells something from the bins.
    Sell(usize),
    Tinker(Tinker),
    /// Goes home. In the middle of a battle, that means leaving the mech there.
    GiveUp,
}

pub enum Stage {
    Battle(Box<Session>),
    Salvage { offers: Vec<Offer>, picks: i32 },
    Workshop { stock: Vec<Ware> },
    Over { ending: Ending },
}

pub struct Run {
    content: Arc<Content>,
    chapter: Chapter,
    start: Start,
    choices: Vec<Choice>,
    pub bench: Bench,
    pub scrap: i32,
    /// The map it's on, or the next one, counting from 0.
    pub map: usize,
    /// How many maps have been finished.
    pub finished: usize,
    pub stage: Stage,
    /// What was picked up on the last map, by id.
    pub found: Vec<String>,
    /// How many of its choices were made when a mech still walked straight over mines. Playing
    /// those again has to end where they did.
    pub(crate) heedless: usize,
}

/// What each part of a run's luck is for, so that one doesn't change another.
#[derive(Clone, Copy)]
enum Luck {
    Map = 1,
    Salvage,
    Stock,
}

fn no<T>(words: impl Into<String>) -> Result<T, String> {
    Err(words.into())
}

impl Run {
    pub fn new(content: &Arc<Content>, start: Start) -> Result<Run, String> {
        let chapter = content.find_chapter(&start.chapter).cloned().ok_or("There's no such chapter.")?;
        let mut run = Run {
            content: content.clone(),
            chapter,
            choices: Vec::new(),
            bench: start.bench.clone(),
            scrap: start.scrap,
            map: 0,
            finished: 0,
            stage: Stage::Over { ending: Ending::Home },
            found: Vec::new(),
            heedless: 0,
            start,
        };
        run.set_out();
        Ok(run)
    }

    pub fn content(&self) -> &Arc<Content> {
        &self.content
    }

    pub fn chapter(&self) -> &Chapter {
        &self.chapter
    }

    pub fn start(&self) -> &Start {
        &self.start
    }

    pub fn choices(&self) -> &[Choice] {
        &self.choices
    }

    /// The mission of one of its maps.
    pub fn mission(&self, map: usize) -> &Mission {
        &self.content.missions[self.chapter.maps[map.min(self.chapter.maps.len() - 1)]]
    }

    pub fn session(&self) -> Option<&Session> {
        match &self.stage {
            Stage::Battle(session) => Some(session),
            _ => None,
        }
    }

    pub fn battle(&self) -> Option<&Battle> {
        self.session().map(Session::battle)
    }

    /// How it ended, if it has.
    pub fn over(&self) -> Option<Ending> {
        match self.stage {
            Stage::Over { ending } => Some(ending),
            _ => None,
        }
    }

    /// Cores earned so far.
    pub fn cores(&self) -> i32 {
        self.chapter.cores.iter().take(self.finished).sum()
    }

    fn luck(&self, luck: Luck) -> Rng {
        let mixed = self.start.seed ^ (self.map as u64 + 1).wrapping_mul(0xA076_1D64_78BD_642F) ^ (luck as u64) << 56;
        Rng::new(Rng::new(mixed).next_u64())
    }

    fn set_out(&mut self) {
        let mission = self.mission(self.map).clone();
        let seed = self.luck(Luck::Map).next_u64();
        let (rig, armour) = (self.bench.rig(&self.content), self.bench.armour(&self.content));
        let battle = Battle::damaged(&self.content, &mission, rig, armour, seed);
        self.stage = Stage::Battle(Box::new(Session::on(battle)));
    }

    // ---- Choosing ----

    /// Makes a choice. Only a battle has anything to show for it. If it can't be done,
    /// says why, and nothing changes.
    pub fn choose(&mut self, choice: Choice) -> Result<Vec<Event>, String> {
        let events = self.carry_out(&choice)?;
        self.choices.push(choice);
        self.heed();
        Ok(events)
    }

    /// Takes back the last move in a battle.
    pub fn undo(&mut self) -> bool {
        let Stage::Battle(session) = &mut self.stage else { return false };
        let undone = session.undo();
        if undone {
            self.choices.pop();
            // Whatever is done instead is done with more care.
            self.heedless = self.heedless.min(self.choices.len());
            self.heed();
        }
        undone
    }

    /// Has the battle treat mines as the next choice should.
    pub(crate) fn heed(&mut self) {
        if let Stage::Battle(session) = &mut self.stage {
            session.heed(self.choices.len() >= self.heedless);
        }
    }

    fn carry_out(&mut self, choice: &Choice) -> Result<Vec<Event>, String> {
        const ELSEWHERE: &str = "That can't be done here.";
        let content = self.content.clone();
        match (choice, &mut self.stage) {
            (_, Stage::Over { .. }) => return no("This run is already over."),
            (Choice::GiveUp, Stage::Battle(session)) if session.battle().ended != Some(Outcome::Won) => {
                let picked = session.battle().spoils.clone();
                picked.iter().for_each(|id| self.bench.give(&content, id));
                self.stage = Stage::Over { ending: Ending::Lost };
            }
            (Choice::GiveUp, _) => self.stage = Stage::Over { ending: Ending::Home },
            (Choice::Battle(action), Stage::Battle(session)) => return session.act(*action).map_err(|r| r.words()),
            (Choice::Finish, Stage::Battle(_)) => self.finish()?,
            (Choice::Take(at), Stage::Salvage { offers, picks }) => {
                if *at >= offers.len() {
                    return no("That isn't there to take.");
                }
                *picks -= 1;
                let (offer, done) = (offers.remove(*at), *picks == 0 || offers.is_empty());
                match offer {
                    Offer::Piece(id) => self.bench.give(&content, &id),
                    Offer::Scrap(n) => self.scrap += n,
                }
                if done {
                    self.open_workshop();
                }
            }
            (Choice::Leave, Stage::Salvage { .. }) => self.open_workshop(),
            (Choice::Leave, Stage::Workshop { .. }) => self.set_out(),
            (Choice::Buy(at), Stage::Workshop { stock }) => {
                let price = stock.get(*at).ok_or("That isn't for sale.")?.price;
                if price > self.scrap {
                    return no(format!("That takes {} more scrap.", price - self.scrap));
                }
                self.scrap -= price;
                self.bench.give(&content, &stock.remove(*at).piece);
            }
            (Choice::Sell(at), Stage::Workshop { .. }) => {
                let piece = self.bench.bins.get(*at).ok_or("That isn't in the bins.")?;
                self.scrap += self.worth(piece);
                self.bench.bins.remove(*at);
            }
            (Choice::Repair(part), Stage::Workshop { .. }) => {
                let cost = repair_cost(&content, &self.bench, *part);
                if cost == 0 {
                    return no("There's nothing to repair.");
                }
                let at = *part as usize;
                let first = if self.bench.wrecked[at] { REBUILD } else { 0 };
                let paid = cost.min(self.scrap);
                if paid <= first && paid < cost {
                    return no("There isn't enough scrap.");
                }
                let mended = if paid == cost { self.bench.damage[at] } else { (paid - first) * mends(&content, &self.bench) };
                self.bench.damage[at] = (self.bench.damage[at] - mended).max(0);
                self.bench.wrecked[at] = false;
                self.scrap -= paid;
            }
            (Choice::Tinker(what), Stage::Workshop { .. }) => self.bench.tinker(&content, what)?,
            _ => return no(ELSEWHERE),
        }
        Ok(Vec::new())
    }

    fn finish(&mut self) -> Result<(), String> {
        let battle = self.battle().ok_or("There's no battle.")?;
        let outcome = battle.ended.ok_or("The battle isn't over yet.")?;
        let (left, scrap, spoils) = (battle.mech().map_or([0; PARTS], |m| m.armour), battle.scrap, battle.spoils.clone());
        let content = self.content.clone();
        self.bench.take_damage(&content, left);
        self.scrap += scrap;
        spoils.iter().for_each(|id| self.bench.give(&content, id));
        self.found = spoils;
        if outcome == Outcome::Lost {
            self.stage = Stage::Over { ending: Ending::Lost };
            return Ok(());
        }
        self.scrap += self.mission(self.map).pay;
        self.finished += 1;
        if self.finished == self.chapter.maps.len() {
            self.stage = Stage::Over { ending: Ending::Won };
            return Ok(());
        }
        let (offers, picks) = (self.salvage(), self.mission(self.map).picks);
        self.stage = Stage::Salvage { offers, picks };
        Ok(())
    }

    // ---- Salvage and workshops ----

    fn open_workshop(&mut self) {
        // The stock is for the map ahead.
        self.map += 1;
        let stock = self.find(&mut self.luck(Luck::Stock), STOCK);
        let price = |id: &str| self.content.component(id).map_or(1, |c| c.price);
        self.stage = Stage::Workshop { stock: stock.into_iter().map(|piece| Ware { price: price(&piece), piece }).collect() };
    }

    fn salvage(&self) -> Vec<Offer> {
        let count = FINDS + usize::from(self.mission(self.map).caches > 0);
        self.find(&mut self.luck(Luck::Salvage), count).into_iter().map(Offer::Piece).chain([Offer::Scrap(10)]).collect()
    }

    /// A few components, none of them rare, and unlike any that are already here for as long as
    /// there are any of those. Two of them go on something the mech has now.
    fn find(&self, luck: &mut Rng, count: usize) -> Vec<String> {
        let held = self.bench.everything(&self.content);
        let mut all: Vec<&Component> = self.content.components.iter().filter(|c| !c.plain && !c.rare && !held.contains(&c.id)).collect();
        luck.shuffle(&mut all);
        let useful = |c: &&Component| c.place != crate::Place::main(c.place.kind()) && Part::ALL.iter().any(|p| self.bench.can_fit(&self.content, *p, c).is_ok());
        let (fits, others): (Vec<&Component>, Vec<&Component>) = all.into_iter().partition(useful);
        let mut fits = fits.into_iter();
        let first: Vec<&Component> = fits.by_ref().take(2).collect();
        let mut rest: Vec<&Component> = fits.chain(others).collect();
        luck.shuffle(&mut rest);
        let mut found: Vec<String> = first.into_iter().chain(rest).map(|c| c.id.clone()).take(count).collect();
        if found.len() < count {
            // Somebody who has nearly everything finds more of the same.
            let mut again: Vec<&Component> = self.content.components.iter().filter(|c| !c.plain && !c.rare && !found.contains(&c.id)).collect();
            luck.shuffle(&mut again);
            found.extend(again.into_iter().map(|c| c.id.clone()).take(count - found.len()));
        }
        found
    }

    /// What selling a component brings in.
    pub fn worth(&self, piece: &str) -> i32 {
        self.content.component(piece).map_or(0, |c| (c.price / 2).max(1))
    }

    /// Everything that gets home if it ends like this.
    pub fn saved(&self) -> Vec<String> {
        if self.over() == Some(Ending::Lost) { self.bench.bins.clone() } else { self.bench.everything(&self.content) }
    }

    /// What it has that it didn't set out with, and still would if it ended like this.
    pub fn brought(&self) -> Vec<String> {
        without(self.saved(), &self.start.bench.everything(&self.content))
    }

    /// What went down with the mech.
    pub fn lost(&self) -> Vec<String> {
        without(self.bench.everything(&self.content), &self.saved())
    }
}

/// One list less another, counting each copy.
pub(crate) fn without(mut all: Vec<String>, less: &[String]) -> Vec<String> {
    let mut less = less.to_vec();
    all.retain(|id| less.iter().position(|l| l == id).map(|at| less.swap_remove(at)).is_none());
    all
}

/// Armour that one scrap repairs. Having the right tools along helps.
pub fn mends(content: &Content, bench: &Bench) -> i32 {
    let thrift = bench.item(Part::Body).map_or(0, |b| b.body(content).thrift);
    MENDS * 100 / (100 - thrift)
}

/// What it costs to make a part as good as new.
pub fn repair_cost(content: &Content, bench: &Bench, part: Part) -> i32 {
    if bench.item(part).is_none() {
        return 0;
    }
    let mends = mends(content, bench);
    (bench.damage[part as usize] + mends - 1) / mends + if bench.wrecked[part as usize] { REBUILD } else { 0 }
}

#[cfg(test)]
#[path = "run_tests.rs"]
mod tests;
