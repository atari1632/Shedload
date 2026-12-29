//! The whole game, for Godot. Each call hands a choice to the rules and translates the
//! answer. A call that can't be done gives back an empty result, and `last_problem` says
//! why. See docs/bridge.md.

use std::sync::Arc;

use godot::classes::{DirAccess, FileAccess};
use godot::global::Error;
use godot::prelude::*;
use rules::{Action, Battle, Content, Event, MECH, Mission, Part, Refused, Session};

use crate::{aim, aim_parts, cell, dir, events, part_name, point, points, side, views};

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
struct Game {
    content: Option<Arc<Content>>,
    playing: Option<(Session, Mission)>,
    problem: String,
}

fn say(refused: Refused) -> String {
    match refused {
        Refused::Over => "The battle is over.".into(),
        Refused::CantReach => "That's too far this turn.".into(),
        Refused::Reloading(1) => "It's ready next turn.".into(),
        Refused::Reloading(n) => format!("It's ready in {n} turns."),
        Refused::OutOfReach => "It can't reach there from this side.".into(),
    }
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
    /// Answers one call, keeping hold of what went wrong with it.
    fn ask<T: Default>(&mut self, call: impl FnOnce(&mut Session, &Mission) -> Result<T, String>) -> T {
        self.problem.clear();
        let answer = match &mut self.playing {
            Some((session, mission)) => call(session, mission),
            None => Err("There's no battle.".into()),
        };
        answer.unwrap_or_else(|e| {
            self.problem = e;
            T::default()
        })
    }

    fn act(&mut self, action: Action) -> Array<VarDictionary> {
        self.ask(|s, _| s.act(action).map(events::all).map_err(say))
    }

    fn content(&mut self) -> Result<Arc<Content>, String> {
        self.content.clone().ok_or_else(|| "The game's scripts haven't been loaded.".into())
    }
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
        all.set(part_name(part), lost[part as usize]);
    }
    all
}

#[godot_api]
impl Game {
    /// Reads every script. False if any is wrong.
    #[func]
    fn load(&mut self, folder: GString) -> bool {
        self.problem.clear();
        match read_scripts(&folder.to_string()).and_then(|s| Content::from_scripts(&s)) {
            Ok(content) => self.content = Some(Arc::new(content)),
            Err(e) => self.problem = e,
        }
        self.problem.is_empty()
    }

    #[func]
    fn last_problem(&self) -> GString {
        GString::from(&self.problem)
    }

    /// Every part and mission.
    #[func]
    fn catalogue(&mut self) -> VarDictionary {
        self.content().map(|c| views::content(&c)).unwrap_or_default()
    }

    /// The sums for a mech made of these parts. An empty weapon leaves that side bare.
    #[func]
    fn sums(&mut self, chassis: GString, body: GString, left: GString, right: GString) -> VarDictionary {
        let rig = self.content().and_then(|c| c.rig(&chassis.to_string(), &body.to_string(), &left.to_string(), &right.to_string()));
        rig.map(|r| views::rig(&r)).unwrap_or_default()
    }

    #[func]
    fn start(&mut self, mission: GString, chassis: GString, body: GString, left: GString, right: GString, seed: i64) -> bool {
        self.problem.clear();
        let new = self.content().and_then(|c| {
            let rig = c.rig(&chassis.to_string(), &body.to_string(), &left.to_string(), &right.to_string())?;
            let mission = c.find_mission(&mission.to_string()).cloned().ok_or_else(|| format!("There's no mission called \"{mission}\"."))?;
            Ok((Session::new(&c, &mission, rig, seed as u64), mission))
        });
        match new {
            Ok(new) => self.playing = Some(new),
            Err(e) => self.problem = e,
        }
        self.problem.is_empty()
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

    /// What it costs to be on a tile facing one way, the way there, and what would be lost
    /// by ending the turn there. Empty if it's out of reach.
    #[func]
    fn look_at_move(&mut self, to: Vector2i, facing: i64) -> VarDictionary {
        self.ask(|s, _| {
            let b = s.battle();
            let (to, facing) = (cell(to), dir(facing));
            let reach = b.reach().ok_or("The battle is over.")?;
            let cost = reach.cost(to, facing).ok_or_else(|| say(Refused::CantReach))?;
            let mut then = b.clone();
            then.act(Action::Move { to, facing }).map_err(say)?;
            Ok(vdict! { "cost" => cost, "path" => &points(&reach.path(to, facing)), "losses" => &losses(&then) })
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
            let attack = b.ready(side(which)).map_err(say)?;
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
            then.act(Action::Fire { side: side(which), aim: aim(way, spot) }).map(events::all).map_err(say)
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
        self.ask(|s, _| Ok(s.undo()))
    }
}
