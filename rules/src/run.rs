//! One run: a chapter's maps in order, with salvage and a workshop between each two.
//!
//! A run is its start and the choices made since, and nothing else. So it's saved as
//! those, and loaded by making them all again.

use std::sync::Arc;

use crate::battle::{Action, Battle, Event, Outcome};
use crate::content::Content;
use crate::parts::{Chapter, Kind, Mission, Part};
use crate::rng::Rng;
use crate::session::Session;
use crate::tuning::{Bench, Item, Tinker};

/// The points one part can be given in workshops, on top of what the garage gives it.
pub const MOST_HONED: i32 = 3;
/// What it takes to get a wrecked part working, before repairing its armour.
pub const REBUILD: i32 = 4;
/// Parts for sale in each workshop.
const STOCK: usize = 3;

/// Everything decided before the first map.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Start {
    /// The garage's number for this run, so that it only counts once.
    pub ticket: u32,
    pub chapter: String,
    pub seed: u64,
    pub bench: Bench,
    pub scrap: i32,
    /// Points to spend that every part has, wherever it's from.
    pub points: i32,
}

/// Something that can be taken from the salvage.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Offer {
    Part(Item),
    Mod(String),
    Scrap(i32),
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Ware {
    pub item: Item,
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
    /// Sells something from the stash.
    Sell(usize),
    /// Buys a fitted part one more point to spend on its dials.
    Hone(Part),
    Tinker(Tinker),
    GiveUp,
}

pub enum Stage {
    Battle(Box<Session>),
    Salvage { offers: Vec<Offer>, picks: i32 },
    Workshop { stock: Vec<Ware> },
    Over { won: bool },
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
    /// Weapons left working on the enemy mechs beaten on the last map, by id.
    pub trophies: Vec<String>,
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
            stage: Stage::Over { won: false },
            trophies: Vec::new(),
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

    /// Whether it's over, and if so whether it was won.
    pub fn over(&self) -> Option<bool> {
        match self.stage {
            Stage::Over { won } => Some(won),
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
        Ok(events)
    }

    /// Takes back the last move in a battle.
    pub fn undo(&mut self) -> bool {
        let Stage::Battle(session) = &mut self.stage else { return false };
        let undone = session.undo();
        if undone {
            self.choices.pop();
        }
        undone
    }

    fn carry_out(&mut self, choice: &Choice) -> Result<Vec<Event>, String> {
        const ELSEWHERE: &str = "That can't be done here.";
        match (choice, &mut self.stage) {
            (_, Stage::Over { .. }) => return no("This run is already over."),
            (Choice::GiveUp, _) => self.stage = Stage::Over { won: false },
            (Choice::Battle(action), Stage::Battle(session)) => return session.act(*action).map_err(|r| r.words()),
            (Choice::Finish, Stage::Battle(_)) => self.finish()?,
            (Choice::Take(at), Stage::Salvage { offers, picks }) => {
                if *at >= offers.len() {
                    return no("That isn't there to take.");
                }
                *picks -= 1;
                let (offer, done) = (offers.remove(*at), *picks == 0 || offers.is_empty());
                match offer {
                    Offer::Part(item) => self.bench.stash.push(item),
                    Offer::Mod(id) => self.bench.mods.push(id),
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
                self.bench.stash.push(stock.remove(*at).item);
            }
            (Choice::Sell(at), Stage::Workshop { .. }) => {
                let item = self.bench.stash.get(*at).ok_or("That isn't in the stash.")?;
                self.scrap += self.worth(item);
                let sold = self.bench.stash.remove(*at);
                self.bench.mods.extend(sold.mods);
            }
            (Choice::Repair(part), Stage::Workshop { .. }) => {
                let cost = self.bench.item(*part).map_or(0, repair_cost);
                if cost == 0 {
                    return no("There's nothing to repair.");
                }
                let paid = cost.min(self.scrap);
                let item = self.bench.item_mut(*part).expect("it was just found");
                if paid < if item.wrecked { REBUILD + 1 } else { 1 } {
                    return no("There isn't enough scrap.");
                }
                item.damage -= paid - if item.wrecked { REBUILD } else { 0 };
                item.wrecked = false;
                self.scrap -= paid;
            }
            (Choice::Hone(part), Stage::Workshop { .. }) => {
                let cost = self.hone_cost(*part).ok_or("It can't be made any better.")?;
                if cost > self.scrap {
                    return no(format!("That takes {} more scrap.", cost - self.scrap));
                }
                self.scrap -= cost;
                self.bench.item_mut(*part).expect("it has a price").points += 1;
            }
            (Choice::Tinker(what), Stage::Workshop { .. }) => {
                let content = self.content.clone();
                self.bench.tinker(&content, *what)?;
            }
            _ => return no(ELSEWHERE),
        }
        Ok(Vec::new())
    }

    fn finish(&mut self) -> Result<(), String> {
        let battle = self.battle().ok_or("There's no battle.")?;
        let outcome = battle.ended.ok_or("The battle isn't over yet.")?;
        let (left, scrap, spoils) = (battle.mech().map_or([0; 4], |m| m.armour), battle.scrap, battle.spoils.clone());
        let content = self.content.clone();
        self.bench.take_damage(&content, left);
        self.scrap += scrap;
        if outcome == Outcome::Lost {
            self.stage = Stage::Over { won: false };
            return Ok(());
        }
        self.scrap += self.mission(self.map).pay;
        self.finished += 1;
        self.trophies = spoils;
        if self.finished == self.chapter.maps.len() {
            self.stage = Stage::Over { won: true };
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
        let mut luck = self.luck(Luck::Stock);
        let mut stock: Vec<Ware> = Vec::new();
        for _ in 0..STOCK {
            let sold: Vec<&Item> = stock.iter().map(|w| &w.item).collect();
            let Some(item) = self.find_part(&mut luck, &sold) else { break };
            let price = item.make(&self.content).price;
            stock.push(Ware { item, price });
        }
        self.stage = Stage::Workshop { stock };
    }

    fn salvage(&self) -> Vec<Offer> {
        let mut luck = self.luck(Luck::Salvage);
        let trophies = self.trophies.iter().map(|id| Item { points: self.start.points, ..Item::new(Kind::Weapon, id) });
        let mut offers: Vec<Offer> = trophies.map(Offer::Part).collect();
        if let Some(mut item) = self.find_part(&mut luck, &[]) {
            // It's been lying in a field.
            item.damage = item.full(&self.content) / 3;
            offers.push(Offer::Part(item));
        }
        let held = self.held_mods();
        let mut mods: Vec<&crate::parts::Mod> = self.content.mods.iter().filter(|m| !held.contains(&m.id)).collect();
        luck.shuffle(&mut mods);
        // The first can always be used.
        let bare = |part| self.bench.item(part).map(|i| Item { mods: Vec::new(), ..i.clone() });
        let useful = |m: &&crate::parts::Mod| Part::ALL.iter().filter_map(|p| bare(*p)).any(|i| i.can_fit(&self.content, m).is_ok());
        if let Some(at) = mods.iter().position(useful) {
            mods.swap(0, at);
        }
        let caches = usize::from(self.mission(self.map).caches > 0);
        offers.extend(mods.iter().take(2 + caches).map(|m| Offer::Mod(m.id.clone())));
        offers.push(Offer::Scrap(10));
        offers
    }

    /// Every mod on the mech or beside it, by id.
    pub fn held_mods(&self) -> Vec<String> {
        let items = Part::ALL.iter().filter_map(|p| self.bench.item(*p)).chain(&self.bench.stash);
        items.flat_map(|i| &i.mods).chain(&self.bench.mods).cloned().collect()
    }

    /// A part unlike any that's already here.
    fn find_part(&self, luck: &mut Rng, others: &[&Item]) -> Option<Item> {
        let kind = [Kind::Weapon, Kind::Weapon, Kind::Weapon, Kind::Chassis, Kind::Body][luck.below(5)];
        let here = |id: &&str| {
            let fitted = Part::ALL.iter().filter_map(|p| self.bench.item(*p));
            !fitted.chain(&self.bench.stash).chain(others.iter().copied()).any(|i| i.kind == kind && i.id == *id)
        };
        let ids: Vec<&str> = self.content.ids(kind).into_iter().filter(here).collect();
        (!ids.is_empty()).then(|| Item { points: self.start.points, ..Item::new(kind, ids[luck.below(ids.len())]) })
    }

    /// What selling a part brings in.
    pub fn worth(&self, item: &Item) -> i32 {
        (item.make(&self.content).price / 2 - repair_cost(item)).max(1)
    }

    /// What one more point for a fitted part costs, or `None` if it can't have one.
    pub fn hone_cost(&self, part: Part) -> Option<i32> {
        let honed = self.bench.item(part)?.points - self.start.points;
        (honed < MOST_HONED).then(|| 10 + 8 * honed)
    }
}

/// What it costs to make a part as good as new.
pub fn repair_cost(item: &Item) -> i32 {
    item.damage + if item.wrecked { REBUILD } else { 0 }
}

#[cfg(test)]
#[path = "run_tests.rs"]
mod tests;
