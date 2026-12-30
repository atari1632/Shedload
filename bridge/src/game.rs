//! The whole game, for Godot. Each call hands a choice to the rules and translates the
//! answer. A call that can't be done gives back an empty result, and `last_problem` says
//! why. See docs/bridge.md.

use std::sync::Arc;

use godot::classes::{DirAccess, FileAccess};
use godot::global::Error;
use godot::prelude::*;
use rules::{
    Action, Battle, Bench, Choice, Content, Event, Garage, Item, Kind, MECH, Mission, Offer, Part, Refused, Run, Session, Stage, Tinker, Upgrade,
    garage_text, planner::{CAREFUL, distances, plan}, read_garage, read_run, run_text,
};

use crate::bench::{self, Change};
use crate::{aim, aim_parts, cell, dir, events, point, points, side, views};

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
struct Game {
    content: Option<Arc<Content>>,
    garage: Option<Garage>,
    run: Option<Run>,
    /// A battle that doesn't belong to a run. While there is one, the battle calls are
    /// about it.
    practice: Option<(Session, Mission)>,
    problem: String,
}

/// Every script in a folder, with paths such as "weapons/laser.luau". Godot reads them,
/// because it can also look inside an exported game.
fn read_scripts(folder: &str) -> Result<Vec<(String, String)>, String> {
    if !DirAccess::dir_exists_absolute(folder) {
        return Err(format!("There's no folder called {folder}"));
    }
    let mut scripts = Vec::new();
    let mut waiting = vec![String::new()];
    while let Some(inside) = waiting.pop() {
        let here = format!("{}/{inside}", folder.trim_end_matches('/'));
        waiting.extend(DirAccess::get_directories_at(&here).as_slice().iter().map(|name| format!("{inside}{name}/")));
        for name in DirAccess::get_files_at(&here).as_slice().iter().map(GString::to_string).filter(|n| n.ends_with(".luau")) {
            let source = FileAccess::get_file_as_string(&format!("{here}{name}")).to_string();
            let error = FileAccess::get_open_error();
            if error != Error::OK {
                return Err(format!("{inside}{name}: it can't be read ({})", error.as_str()));
            }
            scripts.push((format!("{inside}{name}"), source));
        }
    }
    if scripts.is_empty() { Err(format!("There are no scripts in {folder}")) } else { Ok(scripts) }
}

impl Game {
    /// Gives an answer, keeping hold of what went wrong with it.
    fn settle<T: Default>(&mut self, answer: Result<T, String>) -> T {
        self.problem.clear();
        answer.unwrap_or_else(|e| {
            self.problem = e;
            T::default()
        })
    }

    /// Answers a question about the battle.
    fn ask<T: Default>(&mut self, call: impl FnOnce(&Session, &Mission) -> Result<T, String>) -> T {
        let answer = match (&self.practice, &self.run) {
            (Some((session, mission)), _) => call(session, mission),
            (None, Some(run)) => run.session().ok_or_else(|| "There's no battle.".into()).and_then(|s| call(s, run.mission(run.map))),
            _ => Err("There's no battle.".into()),
        };
        self.settle(answer)
    }

    fn act(&mut self, action: Action) -> Array<VarDictionary> {
        let happened = match (&mut self.practice, &mut self.run) {
            (Some((session, _)), _) => session.act(action).map_err(Refused::words),
            (None, Some(run)) => run.choose(Choice::Battle(action)),
            _ => Err("There's no battle.".into()),
        };
        self.settle(happened.map(events::all))
    }

    /// Makes a choice between battles. True if it could be done.
    fn choose(&mut self, choice: Choice) -> bool {
        let done = self.run.as_mut().ok_or_else(|| "There's no run.".to_string()).and_then(|r| r.choose(choice));
        self.settle(done.map(|_| true))
    }

    fn content(&self) -> Result<Arc<Content>, String> {
        self.content.clone().ok_or_else(|| "The game's scripts haven't been loaded.".into())
    }

    /// Does something to the garage. True if it could be done.
    fn at_home(&mut self, what: impl FnOnce(&mut Garage, &Arc<Content>) -> Result<(), String>) -> bool {
        let done = self.content().and_then(|c| what(self.garage.as_mut().ok_or("There's no garage.")?, &c));
        self.settle(done.map(|()| true))
    }

    /// The mech at home, or the one in the run.
    fn mech(&self, home: bool) -> Result<&Bench, String> {
        let found = if home { self.garage.as_ref().map(|g| &g.bench) } else { self.run.as_ref().map(|r| &r.bench) };
        found.ok_or_else(|| "There's no mech there.".into())
    }
}

fn part_called(name: &GString) -> Result<Part, String> {
    Part::find(&name.to_string()).ok_or_else(|| "There's no such part.".into())
}

/// What the mech would lose if the turn ended now, and whether that's the end of it.
fn losses(battle: &Battle) -> VarDictionary {
    let (after, happened) = battle.forecast();
    let mut lost = [0; 4];
    for e in &happened {
        if let Event::Hit { unit: MECH, part, amount, .. } = e {
            lost[*part as usize] += amount;
        }
    }
    let mut all = vdict! { "dies" => after.mech().is_none() };
    for part in Part::ALL {
        all.set(part.id(), lost[part as usize]);
    }
    all
}

#[godot_api]
impl Game {
    /// Reads every script, and starts a new garage. False if any is wrong.
    #[func]
    fn load(&mut self, folder: GString) -> bool {
        self.problem.clear();
        match read_scripts(&folder.to_string()).and_then(|s| Content::from_scripts(&s)) {
            Ok(content) => {
                self.garage = Some(Garage::new(&content));
                self.content = Some(Arc::new(content));
            }
            Err(e) => self.problem = e,
        }
        self.problem.is_empty()
    }

    #[func]
    fn last_problem(&self) -> GString {
        GString::from(&self.problem)
    }

    /// Every part, mission, mod and chapter.
    #[func]
    fn catalogue(&mut self) -> VarDictionary {
        self.content().map(|c| views::content(&c)).unwrap_or_default()
    }

    // ---- Practice ----

    /// Starts a battle outside a run, with a plain mech made of these parts. An empty
    /// weapon leaves that side bare.
    #[func]
    fn start(&mut self, mission: GString, chassis: GString, body: GString, left: GString, right: GString, seed: i64) -> bool {
        let new = self.content().and_then(|c| {
            let rig = c.rig(&chassis.to_string(), &body.to_string(), &left.to_string(), &right.to_string())?;
            practice(&c, &mission, rig, seed)
        });
        self.practise(new)
    }

    /// The same, with the mech in the garage.
    #[func]
    fn test_drive(&mut self, mission: GString, seed: i64) -> bool {
        let new = self.content().and_then(|c| practice(&c, &mission, self.mech(true)?.rig(&c), seed));
        self.practise(new)
    }

    /// Leaves it.
    #[func]
    fn stop_practice(&mut self) {
        self.practice = None;
    }

    // ---- The garage ----

    /// Everything about home but the mech.
    #[func]
    fn garage(&mut self) -> VarDictionary {
        let Some(g) = &self.garage else { return VarDictionary::new() };
        let upgrades = Upgrade::ALL.iter().map(|u| {
            vdict! {
                "id" => u.id(), "name" => u.name(), "text" => u.text(), "level" => g.level(*u), "most" => u.costs().len() as i64,
                "cost" => g.cost(*u).unwrap_or(-1),
            }
        });
        let blueprints = g.blueprints.iter().map(|b| {
            let names = self.content.as_ref().map(|c| Part::ALL.iter().filter_map(|p| b.bench.item(*p)).map(|i| i.name(c).to_string()).collect::<Vec<_>>());
            vdict! { "name" => b.name.as_str(), "parts" => names.unwrap_or_default().join(", ").as_str() }
        });
        vdict! {
            "cores" => g.cores, "runs" => g.runs, "won" => g.won, "rack" => g.rack(), "fitted" => g.fitted(),
            "upgrades" => &upgrades.collect::<Array<VarDictionary>>(), "blueprints" => &blueprints.collect::<Array<VarDictionary>>(),
        }
    }

    #[func]
    fn unlock(&mut self, kind: GString, id: GString) -> bool {
        self.at_home(|g, c| g.unlock(c, Kind::find(&kind.to_string()).ok_or("There's no such part.")?, &id.to_string()))
    }

    #[func]
    fn build(&mut self, upgrade: GString) -> bool {
        self.at_home(|g, _| g.build(Upgrade::find(&upgrade.to_string()).ok_or("There's nothing called that.")?))
    }

    /// Keeps the mech as a blueprint. The same name again replaces the old one.
    #[func]
    fn keep(&mut self, name: GString) -> bool {
        self.at_home(|g, _| g.keep(&name.to_string()))
    }

    /// Rebuilds the mech from a blueprint.
    #[func]
    fn follow(&mut self, which: i64) -> bool {
        self.at_home(|g, _| g.follow(which as usize))
    }

    #[func]
    fn discard(&mut self, which: i64) -> bool {
        self.at_home(|g, _| g.discard(which as usize))
    }

    // ---- Tinkering, at home or in a workshop ----

    /// The mech in pieces: `parts`, `facts`, loose `mods` and `rig`.
    #[func]
    fn bench(&mut self, home: bool) -> VarDictionary {
        let seen = self.content().and_then(|c| self.mech(home).map(|b| bench::bench(&c, b)));
        self.settle(seen)
    }

    /// What else could go in one place, each with the `change` that puts it there. At
    /// home, that's everything there is. In a workshop, it's the stash.
    #[func]
    fn shelf(&mut self, home: bool, part: GString) -> Array<VarDictionary> {
        let seen = self.content().and_then(|c| {
            let part = part_called(&part)?;
            if home {
                let g = self.garage.as_ref().ok_or("There's no garage.")?;
                let on = g.bench.item(part).map_or("", |i| i.id.as_str());
                let each = c.ids(part.kind()).into_iter().map(|id| {
                    let mut shown = bench::item(&c, &Item::new(part.kind(), id));
                    let locked = !g.has(&c, part.kind(), id);
                    shown.set("cost", if locked { c.make(part.kind(), id).map_or(0, |m| m.0.unlock) } else { 0 });
                    shown.set("fitted", id == on);
                    shown.set("change", &vdict! { "do" => "fit", "part" => part.id(), "id" => id });
                    shown
                });
                return Ok(each.collect());
            }
            let run = self.run.as_ref().ok_or("There's no run.")?;
            let each = run.bench.stash.iter().enumerate().filter(|(_, i)| i.kind == part.kind()).map(|(from, i)| {
                let mut shown = bench::item(&c, i);
                shown.set("from", from as i64);
                shown.set("worth", run.worth(i));
                shown.set("change", &vdict! { "do" => "fit", "part" => part.id(), "from" => from as i64 });
                shown
            });
            Ok(each.collect())
        });
        self.settle(seen)
    }

    /// Does one thing to the mech, such as `{"do": "turn", "part": "left", "dial": "range",
    /// "by": 1}`. The rest are `reset`, `fit`, `strip`, `swap`, `add_mod` and `take_mod`.
    #[func]
    fn tinker(&mut self, home: bool, change: VarDictionary) -> bool {
        match bench::change(&change) {
            Err(e) => self.settle(Err(e)),
            Ok(what) if home => self.at_home(|g, c| alter(g, c, what)),
            Ok(Change::Tinker(what)) => self.choose(Choice::Tinker(what)),
            Ok(Change::Fit(..)) => self.settle(Err("Choose one from the stash.".into())),
        }
    }

    /// What `bench(home).facts` would be after a change, without making it. It can also try
    /// a part that isn't yours yet: at home, one that's still locked, and in a run, one
    /// that's for sale (`"ware": 0` instead of `from`) or in the salvage (`"offer": 0`).
    /// A turn of a dial that there aren't the points for is shown too, with why not in
    /// `short`.
    #[func]
    fn try_out(&mut self, home: bool, change: VarDictionary) -> VarDictionary {
        let seen = self.content().and_then(|c| {
            let what = bench::change(&change)?;
            if home {
                let mut g = self.garage.clone().ok_or("There's no garage.")?;
                if let Change::Fit(part, id) = &what
                    && !g.has(&c, part.kind(), id)
                {
                    g.cores = i32::MAX;
                    let _ = g.unlock(&c, part.kind(), id);
                }
                return match what {
                    Change::Tinker(turn @ Tinker::Turn { .. }) => bench::after(&c, &mut g.bench, turn),
                    what => alter(&mut g, &c, what).map(|()| bench::facts(&c, &g.bench)),
                };
            }
            let mut mech = self.mech(false)?.clone();
            let Change::Tinker(mut what) = what else { return Err("Choose one from the stash.".into()) };
            if let (Tinker::Fit { from, .. }, Some(item)) = (&mut what, self.run.as_ref().and_then(|r| not_ours(r, &change))) {
                *from = mech.stash.len();
                mech.stash.push(item);
            }
            bench::after(&c, &mut mech, what)
        });
        self.settle(seen)
    }

    // ---- Runs ----

    /// Sets out with the mech in the garage.
    #[func]
    fn set_out(&mut self, chapter: GString, seed: i64) -> bool {
        if self.run.is_some() {
            return self.settle(Err("There's already a run under way.".into()));
        }
        let new = self.content().and_then(|c| self.garage.as_ref().ok_or("There's no garage.")?.set_out(&c, &chapter.to_string(), seed as u64));
        self.practice = None;
        let new = new.map(|run| self.run = Some(run));
        self.settle(new.map(|()| true))
    }

    /// How the run stands, or nothing if there isn't one. `stage` is `battle`, `salvage`,
    /// `workshop` or `over`.
    #[func]
    fn run(&mut self) -> VarDictionary {
        self.problem.clear();
        self.run.as_ref().map(views::run).unwrap_or_default()
    }

    /// Leaves a battle that's over.
    #[func]
    fn finish(&mut self) -> bool {
        self.choose(Choice::Finish)
    }

    /// Takes something from the salvage.
    #[func]
    fn take(&mut self, which: i64) -> bool {
        self.choose(Choice::Take(which as usize))
    }

    /// Goes on from the salvage, or from the workshop.
    #[func]
    fn go_on(&mut self) -> bool {
        self.choose(Choice::Leave)
    }

    /// Repairs as much of a part as there's scrap for.
    #[func]
    fn repair(&mut self, part: GString) -> bool {
        match part_called(&part) {
            Ok(part) => self.choose(Choice::Repair(part)),
            Err(e) => self.settle(Err(e)),
        }
    }

    /// Buys a part one more point for its dials.
    #[func]
    fn hone(&mut self, part: GString) -> bool {
        match part_called(&part) {
            Ok(part) => self.choose(Choice::Hone(part)),
            Err(e) => self.settle(Err(e)),
        }
    }

    #[func]
    fn buy(&mut self, which: i64) -> bool {
        self.choose(Choice::Buy(which as usize))
    }

    /// Sells something from the stash, by its `from`.
    #[func]
    fn sell(&mut self, which: i64) -> bool {
        self.choose(Choice::Sell(which as usize))
    }

    #[func]
    fn give_up(&mut self) -> bool {
        self.choose(Choice::GiveUp)
    }

    /// Takes in what a run that's over has earned, and forgets the run.
    #[func]
    fn come_home(&mut self) -> VarDictionary {
        let home = self.content().and_then(|c| {
            let run = self.run.take_if(|r| r.over().is_some()).ok_or("The run isn't over.")?;
            let got = self.garage.as_mut().ok_or("There's no garage.")?.welcome(&c, &run);
            let weapons: Array<GString> = got.weapons.iter().filter_map(|id| c.find_weapon(id)).map(|w| GString::from(&w.name)).collect();
            let mods: Array<GString> = got.mods.iter().filter_map(|id| c.find_mod(id)).map(|m| GString::from(&m.name)).collect();
            Ok(vdict! { "cores" => got.cores, "weapons" => &weapons, "mods" => &mods })
        });
        self.settle(home)
    }

    // ---- For tests ----

    /// What a careful player would do with the rest of this turn, so that a test can play
    /// a whole run through the screens. Less `nerve`, from 1 down to 0, is less careful.
    #[func]
    fn suggest(&mut self, nerve: f64) -> Array<VarDictionary> {
        self.ask(|s, _| {
            let b = s.battle();
            let steps = plan(b, CAREFUL, &distances(b), nerve).into_iter().map(|a| match a {
                Action::Move { to, facing } => vdict! { "do" => "move", "to" => point(to), "facing" => facing as i32 },
                Action::Fire { side, aim } => {
                    let (way, spot) = aim_parts(aim);
                    vdict! { "do" => "fire", "side" => side as i32, "way" => way, "spot" => spot }
                }
                Action::EndTurn => vdict! { "do" => "end" },
            });
            Ok(steps.collect())
        })
    }

    // ---- Saving ----

    #[func]
    fn garage_text(&self) -> GString {
        self.garage.as_ref().map(|g| GString::from(&garage_text(g))).unwrap_or_default()
    }

    /// The run as text, or "" if there isn't one.
    #[func]
    fn run_text(&self) -> GString {
        self.run.as_ref().map(|r| GString::from(&run_text(r))).unwrap_or_default()
    }

    #[func]
    fn load_garage(&mut self, text: GString) -> bool {
        let read = self.content().and_then(|c| read_garage(&c, &text.to_string()));
        let read = read.map(|g| self.garage = Some(g));
        self.settle(read.map(|()| true))
    }

    /// Load the garage first, because it knows which run it's waiting for.
    #[func]
    fn load_run(&mut self, text: GString) -> bool {
        let read = self.content().and_then(|c| read_run(&c, &text.to_string()));
        let read = read.and_then(|run| {
            if !self.garage.as_ref().is_some_and(|g| g.expects(&run)) {
                return Err("This run is already over.".into());
            }
            self.run = Some(run);
            Ok(true)
        });
        self.settle(read)
    }

    // ---- Looking ----

    #[func]
    fn map_size(&mut self) -> Vector2i {
        self.ask(|s, _| Ok(Vector2i::new(s.battle().map.length, s.battle().map.width)))
    }

    #[func]
    fn tiles(&mut self) -> PackedInt32Array {
        self.ask(|s, _| Ok(views::tiles(s.battle())))
    }

    #[func]
    fn view(&mut self) -> VarDictionary {
        self.ask(|s, m| Ok(views::battle(s, m)))
    }

    /// Every tile the mech can get to: the facing that's cheapest there, and what it costs.
    #[func]
    fn reach(&mut self) -> Array<VarDictionary> {
        self.ask(|s, _| {
            let b = s.battle();
            let Some(reach) = b.reach() else { return Ok(Array::new()) };
            let places = b.map.cells().filter_map(|c| reach.cheapest(c).map(|(facing, cost)| (c, facing, cost)));
            Ok(places.map(|(c, facing, cost)| vdict! { "cell" => point(c), "facing" => facing as i64, "cost" => cost }).collect())
        })
    }

    /// What it costs to be on a tile facing one way, the way there, what would happen on
    /// the way, and what would be lost by ending the turn there. Empty if it's out of reach.
    #[func]
    fn look_at_move(&mut self, to: Vector2i, facing: i64) -> VarDictionary {
        self.ask(|s, _| {
            let b = s.battle();
            let (to, facing) = (cell(to), dir(facing));
            let reach = b.reach().ok_or("The battle is over.")?;
            let cost = reach.cost(to, facing).ok_or_else(|| Refused::CantReach.words())?;
            let mut then = b.clone();
            let happens = then.act(Action::Move { to, facing }).map_err(Refused::words)?;
            Ok(vdict! { "cost" => cost, "path" => &points(&reach.path(to, facing)), "losses" => &losses(&then), "happens" => &events::all(happens) })
        })
    }

    /// What would be lost by ending the turn now.
    #[func]
    fn forecast(&mut self) -> VarDictionary {
        self.ask(|s, _| Ok(losses(s.battle())))
    }

    /// Everywhere a weapon could be pointed: `way` or `spot`, and the tiles it would cover.
    #[func]
    fn aims(&mut self, which: i64) -> Array<VarDictionary> {
        self.ask(|s, _| {
            let b = s.battle();
            let attack = b.ready(side(which)).map_err(Refused::words)?;
            let Some(mech) = b.mech() else { return Ok(Array::new()) };
            let each = b.aims(side(which)).into_iter().map(|a| {
                let (way, spot) = aim_parts(a);
                vdict! { "way" => way, "spot" => spot, "cells" => &points(&b.strikes(mech, &attack, a).1) }
            });
            Ok(each.collect())
        })
    }

    /// Everything a shot would do, without doing it.
    #[func]
    fn look_at_shot(&mut self, which: i64, way: i64, spot: Vector2i) -> Array<VarDictionary> {
        self.ask(|s, _| {
            let mut then = s.battle().clone();
            then.act(Action::Fire { side: side(which), aim: aim(way, spot) }).map(events::all).map_err(Refused::words)
        })
    }

    // ---- Doing ----

    #[func]
    fn move_to(&mut self, to: Vector2i, facing: i64) -> Array<VarDictionary> {
        self.act(Action::Move { to: cell(to), facing: dir(facing) })
    }

    #[func]
    fn fire(&mut self, which: i64, way: i64, spot: Vector2i) -> Array<VarDictionary> {
        self.act(Action::Fire { side: side(which), aim: aim(way, spot) })
    }

    #[func]
    fn end_turn(&mut self) -> Array<VarDictionary> {
        self.act(Action::EndTurn)
    }

    /// Takes back the last move, if nothing has been fired since.
    #[func]
    fn undo(&mut self) -> bool {
        self.problem.clear();
        match (&mut self.practice, &mut self.run) {
            (Some((session, _)), _) => session.undo(),
            (None, Some(run)) => run.undo(),
            _ => false,
        }
    }
}

impl Game {
    fn practise(&mut self, new: Result<(Session, Mission), String>) -> bool {
        let new = new.map(|new| self.practice = Some(new));
        self.settle(new.map(|()| true))
    }
}

fn practice(c: &Arc<Content>, mission: &GString, rig: rules::Rig, seed: i64) -> Result<(Session, Mission), String> {
    let mission = c.find_mission(&mission.to_string()).cloned().ok_or_else(|| format!("There's no mission called \"{mission}\"."))?;
    Ok((Session::new(c, &mission, rig, seed as u64), mission))
}

/// A part that's for sale, or in the salvage.
fn not_ours(run: &Run, change: &VarDictionary) -> Option<Item> {
    let at = |key: &str| change.get(key).and_then(|v| v.try_to::<i64>().ok()).map(|n| n as usize);
    match &run.stage {
        Stage::Workshop { stock } => stock.get(at("ware")?).map(|w| w.item.clone()),
        Stage::Salvage { offers, .. } => match offers.get(at("offer")?)? {
            Offer::Part(item) => Some(item.clone()),
            _ => None,
        },
        _ => None,
    }
}

fn alter(g: &mut Garage, c: &Content, what: Change) -> Result<(), String> {
    match what {
        Change::Tinker(what) => g.tinker(c, what),
        Change::Fit(part, id) => g.fit(c, part, &id),
    }
}
