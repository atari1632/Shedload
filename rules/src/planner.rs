//! A player that fights by itself, to test the rules and tune the numbers.
//!
//! It plans one turn at a time from what a person can see: the map, and the threats. For
//! each plan it's keen on, it also works out what the enemies would do next.

use crate::battle::{Action, Aim, Battle, Event, Outcome};
use crate::grid::Cell;
use crate::parts::{Goal, Part, Side};

/// How it plays.
#[derive(Clone, Copy, Debug)]
pub struct Player {
    /// How many half-planned turns it keeps at each step of the search.
    pub beam: usize,
    /// Whether it pays attention to what the enemies have shown.
    pub careful: bool,
    /// Whether it works out what they'll do after that. No person could, every time.
    pub foresees: bool,
}

pub const EXPERT: Player = Player { beam: 8, careful: true, foresees: true };
/// Dodges what it's shown, and finds good shots. The closest to a person who's paying attention.
pub const CAREFUL: Player = Player { beam: 4, careful: true, foresees: false };
/// Does whatever looks best next, and doesn't look at the threats.
pub const CLUMSY: Player = Player { beam: 1, careful: false, foresees: false };

/// Move, two shots, and another move.
const LONGEST_PLAN: usize = 4;
/// A battle still going after this many turns counts as lost.
pub const LONGEST: i32 = 60;

/// How a battle went.
#[derive(Clone, Debug, Default)]
pub struct Report {
    pub won: bool,
    pub turns: i32,
    /// Armour lost, in the order of [`Part::ALL`].
    pub lost: [i32; 4],
    pub wrecked: usize,
    pub scrap: i32,
    /// Shots taken with each weapon, and the damage they did.
    pub shots: [i32; 2],
    pub dealt: [i32; 2],
}

/// Plays until the battle ends.
pub fn play(mut battle: Battle, player: Player, mut see: impl FnMut(&Battle, Action, &[Event])) -> Report {
    battle.recording = true;
    let full = battle.rig.armour();
    let mut report = Report::default();
    // The best it's done so far, and when. Going nowhere makes it bolder.
    let mut best = (i64::MAX, 0);
    while battle.ended.is_none() && battle.turn < LONGEST {
        let far = distances(&battle);
        let near = battle.mech().map_or(0, |m| i64::from(far[battle.map.index(m.cell)]));
        let left = battle.enemies().filter(|u| u.awake).map(|u| i64::from(u.armour.iter().sum::<i32>())).sum::<i64>();
        let to_do = near + 5 * left + 100 * battle.caches.len() as i64;
        if to_do < best.0 {
            best = (to_do, battle.turn);
        }
        let nerve = 1.0 / (1.0 + f64::from((battle.turn - best.1 - 5).max(0)) / 3.0);
        for action in plan(&battle, player, &far, nerve) {
            let Ok(events) = battle.act(action) else { break };
            if let Action::Fire { side, .. } = action {
                let dealt = events.iter().map(|e| match e {
                    Event::Hit { unit, amount, .. } if *unit != crate::MECH => *amount,
                    _ => 0,
                });
                report.shots[side as usize] += 1;
                report.dealt[side as usize] += dealt.sum::<i32>();
            }
            see(&battle, action, &events);
            if battle.ended.is_some() {
                break;
            }
        }
    }
    let left = battle.mech().map_or([0; 4], |m| m.armour);
    report.won = battle.ended == Some(Outcome::Won);
    report.turns = battle.turn;
    report.scrap = battle.scrap;
    report.lost = std::array::from_fn(|i| full[i] - left[i]);
    report.wrecked = (1..4).filter(|i| full[*i] > 0 && left[*i] == 0).count();
    report
}

/// How far every tile is from where the mech wants to be: the nearest cache or enemy, or
/// the far edge.
pub fn distances(battle: &Battle) -> Vec<u16> {
    let map = &battle.map;
    let drive = battle.rig.chassis.drive;
    match battle.goal {
        Goal::Find if !battle.caches.is_empty() => map.distances(drive, battle.caches.iter().copied()),
        Goal::Cross | Goal::Find => map.distances(drive, (0..map.width).map(|y| Cell::new(map.length - 1, y))),
        Goal::Clear => map.distances(drive, battle.enemies().map(|u| u.cell)),
    }
}

/// The choices for this turn, ending with the end of it.
/// `nerve` is how much it minds losing armour, from 1 down to 0.
pub fn plan(battle: &Battle, player: Player, far: &[u16], nerve: f64) -> Vec<Action> {
    let value = |b: &Battle| value(b, far, nerve);
    let mut start = battle.clone();
    start.recording = false;
    let judge = |b: &Battle| match player {
        _ if b.ended.is_some() => value(b),
        Player { foresees: true, .. } => after(b, far, nerve),
        Player { careful: true, .. } => value(&landed(b)),
        _ => value(b),
    };
    let mut best = (judge(&start), vec![Action::EndTurn]);
    let mut beam: Vec<(f64, Battle, Vec<Action>)> = vec![(0.0, start, Vec::new())];
    for _ in 0..LONGEST_PLAN {
        let mut next: Vec<(f64, Battle, Vec<Action>)> = Vec::new();
        for (_, b, done) in &beam {
            for action in choices(b, done.last()) {
                let mut then = b.clone();
                if then.act(action).is_err() {
                    continue;
                }
                let score = promise(&then) + if player.careful { value(&landed(&then)) } else { value(&then) };
                let mut done = done.clone();
                done.push(action);
                next.push((score, then, done));
            }
        }
        // Stable, so that the same battle always goes the same way.
        next.sort_by(|a, b| b.0.total_cmp(&a.0));
        next.truncate(player.beam);
        for (_, b, done) in &next {
            let score = judge(b);
            if score > best.0 + 0.001 {
                let mut done = done.clone();
                if b.ended.is_none() {
                    done.push(Action::EndTurn);
                }
                best = (score, done);
            }
        }
        if next.is_empty() {
            break;
        }
        beam = next;
    }
    best.1
}

/// Moves, unless it just moved, and shots that would hit somebody.
fn choices(battle: &Battle, last: Option<&Action>) -> Vec<Action> {
    let mut found = Vec::new();
    let Some(mech) = battle.mech().filter(|_| battle.ended.is_none()) else { return found };
    if !matches!(last, Some(Action::Move { .. })) {
        if let Some(reach) = battle.reach() {
            let places = reach.places().filter(|p| *p != (mech.cell, mech.facing));
            found.extend(places.map(|(to, facing)| Action::Move { to, facing }));
        }
    }
    for side in Side::BOTH {
        let Ok(attack) = battle.ready(side) else { continue };
        for aim in battle.aims(side) {
            let (strikes, _) = battle.strikes(mech, &attack, aim);
            if strikes.iter().any(|s| battle.unit_at(s.cell).is_some_and(|u| u.foe.is_some())) {
                found.push(Action::Fire { side, aim });
            }
        }
    }
    found
}

/// The battle once the threats have landed.
fn landed(battle: &Battle) -> Battle {
    let mut then = battle.clone();
    if then.ended.is_none() {
        then.land();
    }
    then
}

/// How good things are once the enemies have moved too.
fn after(battle: &Battle, far: &[u16], nerve: f64) -> f64 {
    let mut then = battle.clone();
    let _ = then.act(Action::EndTurn);
    value(&then, far, nerve) + if then.ended.is_none() { exposure(&then) } else { 0.0 }
}

/// Damage already on its way, which might still be dodged.
fn exposure(battle: &Battle) -> f64 {
    let Some(mech) = battle.mech() else { return 0.0 };
    -1.5 * f64::from(threatened(battle, mech.cell))
}

/// The best a ready weapon could do from here.
fn promise(battle: &Battle) -> f64 {
    let Some(mech) = battle.mech().filter(|_| battle.ended.is_none()) else { return 0.0 };
    let mut total = 0.0;
    for side in Side::BOTH {
        let Ok(attack) = battle.ready(side) else { continue };
        let worth = |aim: Aim| {
            let (strikes, _) = battle.strikes(mech, &attack, aim);
            let hits = strikes.iter().filter_map(|s| {
                let u = battle.unit_at(s.cell).filter(|u| u.foe.is_some())?;
                if battle.nature(u).shield && s.way.map(crate::Dir::back) == Some(u.facing) {
                    return None;
                }
                let left = u.left_of(battle.struck(u, s.way.map(crate::Dir::back)));
                Some(3.0 * f64::from(s.damage.min(left)) + if s.damage >= left { 8.0 } else { 0.0 })
            });
            hits.sum::<f64>()
        };
        total += battle.aims(side).into_iter().map(worth).fold(0.0, f64::max);
    }
    total
}

/// How good things are for the mech.
fn value(battle: &Battle, far: &[u16], nerve: f64) -> f64 {
    let Some(mech) = battle.mech() else { return -100_000.0 };
    let [body, chassis, left, right] = mech.armour.map(f64::from);
    let full = battle.rig.armour();
    let mut total = 7.0 * body + 2.0 * chassis + 2.5 * (left + right);
    // The last of the body matters most.
    total -= 12.0 * (6.0 - body).max(0.0);
    for (part, worth) in [(Part::Chassis, 25.0), (Part::Left, 14.0), (Part::Right, 14.0)] {
        if full[part as usize] > 0 && mech.left_of(part) == 0 {
            total -= worth;
        }
    }
    if battle.ended == Some(Outcome::Won) {
        return 100_000.0 + total;
    }
    total *= nerve;
    total -= 0.7 * f64::from(mech.heat) + f64::from(mech.waits.iter().sum::<i32>());
    let armour = |u: &crate::Unit| f64::from(u.armour.iter().sum::<i32>());
    match battle.goal {
        Goal::Cross | Goal::Find => {
            total -= 100.0 * battle.caches.len() as f64;
            total -= 5.0 * f64::from(far[battle.map.index(mech.cell)].min(500));
            // Asleep or not, or it would never dare to wake anyone.
            total -= battle.enemies().map(|u| 1.5 * armour(u) + 4.0).sum::<f64>();
        }
        Goal::Clear => {
            total -= battle.enemies().map(|u| 3.0 * armour(u) + 10.0).sum::<f64>();
            total -= 2.0 * f64::from(far[battle.map.index(mech.cell)].min(500));
        }
    }
    total
}

/// How much damage is aimed at a tile.
pub fn threatened(battle: &Battle, cell: Cell) -> i32 {
    battle.enemies().flat_map(|u| battle.danger(u)).filter(|d| d.0 == cell).map(|d| d.1).sum()
}
