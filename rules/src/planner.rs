//! A player that fights by itself, to test the rules and tune the numbers.
//!
//! It plans one turn at a time from what a person can see: the map, and the threats. For
//! each plan it's keen on, it also works out what the enemies would do next.

use crate::battle::{ACTIONS, Action, Aim, Battle, CLOUD_PACE, Event, Outcome};
use crate::grid::Cell;
use crate::build::{Bench, Tinker};
use crate::content::Content;
use crate::hazards::Lying;
use crate::map::Going;
use crate::parts::{Attack, Goal, PARTS, Part, SIDES, Shape, Side, Trick, Twist, Weapon};
use crate::run::{Choice, Ending, Offer, Run, Stage};

/// How it plays.
#[derive(Clone, Copy, Debug)]
pub struct Player {
    /// How many half-planned turns it keeps at each step of the search.
    pub beam: usize,
    /// Whether it pays attention to what the enemies have shown.
    pub careful: bool,
    /// Every how many turns it forgets to, or 0 for never.
    pub lapses: i32,
    /// Whether it works out what they'll do after that. No person could, every time.
    pub foresees: bool,
}

pub const EXPERT: Player = Player { beam: 8, careful: true, lapses: 0, foresees: true };
/// Always dodges what it's shown, and finds good shots. As good as a person could be.
pub const CAREFUL: Player = Player { beam: 4, careful: true, lapses: 0, foresees: false };
/// The same, but every third turn it misses something. Our guess at an ordinary person, and
/// the one that runs are balanced for.
pub const ORDINARY: Player = Player { lapses: 3, ..CAREFUL };
/// Does whatever looks best next, and doesn't look at the threats.
pub const CLUMSY: Player = Player { beam: 1, careful: false, lapses: 0, foresees: false };

/// Every action it gets.
const LONGEST_PLAN: usize = ACTIONS as usize;
/// What it's worth to burst a bubble.
const POP: f64 = 6.0;
/// A battle still going after this many turns counts as lost.
pub const LONGEST: i32 = 60;

/// How a battle went.
#[derive(Clone, Debug, Default)]
pub struct Report {
    pub won: bool,
    pub turns: i32,
    /// Armour lost, in the order of [`Part::ALL`].
    pub lost: [i32; PARTS],
    pub wrecked: usize,
    pub scrap: i32,
    /// Shots taken with each weapon, and the damage they did.
    pub shots: [i32; SIDES],
    pub dealt: [i32; SIDES],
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
        let to_do = near + left / 2 + 100 * battle.caches.len() as i64;
        if to_do < best.0 {
            best = (to_do, battle.turn);
        }
        let nerve = 1.0 / (1.0 + f64::from((battle.turn - best.1 - 5).max(0)) / 3.0);
        let lapse = player.lapses > 0 && battle.turn % player.lapses == 0;
        for action in plan(&battle, if lapse { CLUMSY } else { player }, &far, nerve) {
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
    let left = battle.mech().map_or([0; PARTS], |m| m.armour);
    report.won = battle.ended == Some(Outcome::Won);
    report.turns = battle.turn;
    report.scrap = battle.scrap;
    report.lost = std::array::from_fn(|i| full[i] - left[i]);
    report.wrecked = (1..PARTS).filter(|i| full[*i] > 0 && left[*i] == 0).count();
    report
}

/// How far every tile is from where the mech wants to be: the nearest cache or enemy, or
/// the far edge.
pub fn distances(battle: &Battle) -> Vec<u16> {
    let map = &battle.map;
    let drive = Going { leap: if battle.leaps() { battle.run_up() } else { 0 }, ..battle.rig.chassis.going() };
    match battle.goal {
        Goal::Find if !battle.caches.is_empty() => map.distances(drive, battle.caches.iter().copied()),
        Goal::Cross | Goal::Find => map.distances(drive, (0..map.width).map(|y| Cell::new(map.length - 1, y))),
        // Whatever the storm has, the storm can keep.
        Goal::Clear => map.distances(drive, battle.enemies().map(|u| u.cell).filter(|c| !battle.engulfed(*c))),
    }
}

/// The choices for this turn, ending with the end of it, or with a move that ends in a slide:
/// it has to see where that leaves it before it can plan the rest.
/// `nerve` is how much it minds losing armour, from 1 down to 0.
pub fn plan(battle: &Battle, player: Player, far: &[u16], nerve: f64) -> Vec<Action> {
    let value = |b: &Battle| value(b, far, nerve);
    let mut start = battle.clone();
    start.recording = false;
    start.steady = true;
    let judge = |b: &Battle| match player {
        _ if b.ended.is_some() => value(b),
        Player { foresees: true, .. } => after(b, far, nerve),
        Player { careful: true, .. } => value(&landed(b)),
        _ => value(b),
    };
    let mut best = (judge(&start), vec![Action::EndTurn]);
    let hopes = |b: &Battle| promise(b) + if player.careful { value(&landed(b)) } else { value(b) };
    let mean = |all: &[Battle], of: &dyn Fn(&Battle) -> f64| all.iter().map(of).sum::<f64>() / all.len() as f64;
    // Each with everywhere it might have slid to, if the last thing it did was to move.
    let mut beam: Vec<(f64, Battle, Vec<Battle>, Vec<Action>)> = vec![(0.0, start, Vec::new(), Vec::new())];
    for _ in 0..LONGEST_PLAN {
        let mut next: Vec<(f64, Battle, Vec<Battle>, Vec<Action>)> = Vec::new();
        for (_, b, _, done) in beam.iter().filter(|(_, _, slid, _)| slid.is_empty()) {
            for action in choices(b, done.last()) {
                let (then, slid) = match action {
                    Action::Move { to, facing } if b.slides() => {
                        let Ok((then, _, slid)) = b.look_at_move(to, facing) else { continue };
                        (then, slid)
                    }
                    _ => {
                        let mut then = b.clone();
                        if then.act(action).is_err() {
                            continue;
                        }
                        (then, Vec::new())
                    }
                };
                let score = if slid.is_empty() { hopes(&then) } else { mean(&slid, &hopes) };
                let mut done = done.clone();
                done.push(action);
                next.push((score, then, slid, done));
            }
        }
        // Stable, so that the same battle always goes the same way.
        next.sort_by(|a, b| b.0.total_cmp(&a.0));
        next.truncate(player.beam);
        for (_, b, slid, done) in &next {
            // There'll be time to shoot after a slide.
            let score = if slid.is_empty() { judge(b) } else { mean(slid, &|b| judge(b) + promise(b)) };
            if score > best.0 + 0.001 {
                let mut done = done.clone();
                if b.ended.is_none() && slid.is_empty() {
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
    for side in Side::ALL {
        let Ok(attack) = battle.ready(side) else { continue };
        for aim in battle.aims(side) {
            if attack.mines {
                // Under somebody, beside them, or on their way to the mech.
                let Aim::Spot(spot) = aim else { continue };
                if battle.enemies().any(|u| u.awake && (u.cell == spot || u.cell.apart(spot) <= 3 && spot.apart(mech.cell) < u.cell.apart(mech.cell))) {
                    found.push(Action::Fire { side, aim });
                }
                continue;
            }
            let (strikes, _) = battle.strikes(mech, &attack, aim);
            // An ally lands near somebody, and does the rest itself.
            let close = |spot: Cell| battle.enemies().any(|u| u.awake && u.cell.apart(spot) <= 2);
            let sent = attack.calls.is_some() && matches!(aim, Aim::Spot(spot) if close(spot));
            if sent || strikes.iter().any(|s| battle.unit_at(s.cell).is_some_and(|u| !battle.ours(u))) {
                found.push(Action::Fire { side, aim });
            }
        }
    }
    for slot in 0..crate::parts::GADGETS {
        let Ok(gadget) = battle.gadget_ready(slot) else { continue };
        let close = |c: Cell, far: i32| battle.enemies().any(|u| u.awake && u.cell.apart(c) <= far);
        let worth = |aim: &Aim| match (gadget.trick, *aim) {
            // Only where there's somebody to land on, or a long way on.
            (Trick::Jump, Aim::Spot(spot)) => close(spot, 1) || spot.apart(mech.cell) == gadget.reach,
            (Trick::Mine, Aim::Spot(spot)) => close(spot, 1),
            (Trick::Smoke | Trick::Decoy, Aim::Spot(spot)) => spot.apart(mech.cell) <= 2 && close(mech.cell, 7),
            (Trick::Pulse | Trick::Oil, _) => close(mech.cell, gadget.reach.max(1) + 1),
            (Trick::Dome | Trick::Anchor, _) => threatened(battle, mech.cell) > 0,
            (Trick::Flush, _) => mech.heat * 2 > battle.rig.body.heat_limit,
            _ => true,
        };
        found.extend(battle.gadget_aims(slot).into_iter().filter(worth).map(|aim| Action::Gadget { slot, aim }));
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
    -0.15 * f64::from(threatened(battle, mech.cell))
}

/// The best a ready weapon could do from here.
fn promise(battle: &Battle) -> f64 {
    let Some(mech) = battle.mech().filter(|_| battle.ended.is_none()) else { return 0.0 };
    let mut total = 0.0;
    for side in Side::ALL {
        let Ok(attack) = battle.ready(side) else { continue };
        let worth = |aim: Aim| {
            let (strikes, _) = battle.strikes(mech, &attack, aim);
            let hits = strikes.iter().filter_map(|s| {
                let u = battle.unit_at(s.cell).filter(|u| !battle.ours(u))?;
                let (nature, ahead) = (battle.nature(u), s.way.map(crate::Dir::back) == Some(u.facing));
                if ahead && (nature.shield || nature.mirror && attack.shape.straight()) || battle.covered(u) {
                    return None;
                }
                if battle.bubbled(u) {
                    return Some(POP);
                }
                let left = u.left_of(battle.struck(u, s.way.map(crate::Dir::back)));
                let done = attack.rounds * battle.softened(u, attack.kind, attack.pierce, s.damage) + attack.acid;
                Some(0.3 * f64::from(done.min(left)) + if done >= left { 8.0 } else { 0.0 })
            });
            hits.sum::<f64>()
        };
        total += battle.aims(side).into_iter().map(worth).fold(0.0, f64::max);
    }
    total
}

/// How bad it would be to be caught out by whatever the area does at the end of next turn,
/// from too far away from anywhere safe.
fn caught_out(battle: &Battle, mech: &crate::Unit) -> f64 {
    let worth = match battle.twist() {
        Twist::Tide { damage, .. } => f64::from(damage) * 0.9,
        Twist::Rain { acid, .. } => f64::from(acid) * 1.5,
        _ => return 0.0,
    };
    if battle.ended.is_some() || battle.twist_in() > 1 || battle.safe(mech.cell) {
        return 0.0;
    }
    let near = battle.map.cells().filter(|c| battle.safe(*c) && battle.map.tile(*c).open()).map(|c| c.apart(mech.cell)).min().unwrap_or(99);
    worth * f64::from((near - battle.rig.speed() + 2).clamp(0, 3)) / 3.0
}

/// How bad it is to be close in front of the storm, or so far back that there's no getting
/// out of it next turn.
fn overtaken(battle: &Battle, mech: &crate::Unit) -> f64 {
    let next = battle.cloud_on(battle.turn + 1);
    if battle.ended.is_some() || next == 0 {
        return 0.0;
    }
    let lead = mech.cell.x - next;
    let crowded = 2.0 * f64::from((CLOUD_PACE - lead).clamp(0, 2 * CLOUD_PACE));
    if lead + battle.rig.speed() >= 0 {
        return crowded;
    }
    // The next bite is as good as taken.
    crowded + [25.0, 50.0, 300.0][mech.caught.clamp(0, 2) as usize]
}

/// How good things are for the mech.
fn value(battle: &Battle, far: &[u16], nerve: f64) -> f64 {
    let Some(mech) = battle.mech() else { return -100_000.0 };
    // In tens, less what acid is about to take.
    let left: [f64; PARTS] = std::array::from_fn(|i| f64::from((mech.armour[i] - mech.acid[i]).max(0)) / 10.0);
    let full = battle.rig.armour();
    let mut total = 7.0 * left[0] + 2.0 * left[1] + 2.5 * (left[2] + left[3] + left[4]);
    // The last of the body matters most.
    total -= 12.0 * (6.0 - left[0]).max(0.0);
    for (part, worth) in [(Part::Chassis, 25.0), (Part::Left, 14.0), (Part::Right, 14.0), (Part::Roof, 8.0)] {
        if full[part as usize] > 0 && mech.left_of(part) == 0 {
            total -= worth;
        }
    }
    if battle.ended == Some(Outcome::Won) {
        return 100_000.0 + total;
    }
    total *= nerve;
    total -= 0.07 * f64::from(mech.heat) + f64::from(mech.waits.iter().sum::<i32>());
    total -= caught_out(battle, mech) + overtaken(battle, mech);
    // Whatever keeps it where it is will matter next turn.
    total -= if mech.held.is_some() { 5.0 } else { 0.0 } + if battle.lying(mech.cell, Lying::Web) && !battle.over_webs(mech) { 4.0 } else { 0.0 };
    // An enemy that can't move, or is standing over a mine, is worth something too.
    for u in battle.enemies() {
        total += if u.stuck { 3.0 } else { 0.0 } + if u.slow { 1.5 } else { 0.0 };
        total += if u.bubble > 0 { 1.5 * POP } else { 0.0 };
    }
    // Something to pick up on the way.
    total += 2.0 * battle.spoils.len() as f64;
    // Saving a gadget for when it matters.
    total -= 0.8 * f64::from(battle.waits.iter().sum::<i32>());
    let mines = battle.hazards.iter().filter(|h| h.ours && h.what == Lying::Mine);
    total += mines.filter(|h| battle.enemies().any(|u| u.awake && u.cell.apart(h.cell) <= 2)).map(|h| 0.12 * f64::from(h.attack.damage)).sum::<f64>();
    // So is a friend, and more so when it's well.
    total += battle.allies().map(|u| (3.0 + f64::from(u.left_of(Part::Body)) / 10.0) * if battle.ours(u) { 1.0 } else { -1.0 }).sum::<f64>();
    let armour = |u: &crate::Unit| f64::from((0..PARTS).map(|i| (u.armour[i] - u.acid[i]).max(i32::from(u.armour[i] > 0))).sum::<i32>()) / 10.0;
    // Whatever comes out of it is part of it, or it would never dare to break one open.
    let inside = |u: &crate::Unit, each: f64, flat: f64| {
        let Some(foe) = battle.foe_of(u) else { return 0.0 };
        let young = battle.content.foe(&foe.splits).map_or(0.0, |i| f64::from(battle.content.foes[i].armour) / 10.0);
        f64::from(foe.into) * (each * young + flat) * 1.05
    };
    match battle.goal {
        Goal::Cross | Goal::Find => {
            total -= 100.0 * battle.caches.len() as f64;
            total -= 5.0 * f64::from(far[battle.map.index(mech.cell)].min(500));
            // Asleep or not, or it would never dare to wake anyone.
            total -= battle.enemies().map(|u| 1.5 * armour(u) + 4.0 + inside(u, 1.5, 4.0)).sum::<f64>();
        }
        Goal::Clear => {
            total -= battle.enemies().map(|u| 3.0 * armour(u) + 10.0 + inside(u, 3.0, 10.0)).sum::<f64>();
            total -= 2.0 * f64::from(far[battle.map.index(mech.cell)].min(500));
        }
    }
    total
}

/// How much damage is aimed at a tile.
pub fn threatened(battle: &Battle, cell: Cell) -> i32 {
    battle.enemies().flat_map(|u| battle.danger(u)).filter(|d| d.0 == cell).map(|d| d.1).sum()
}

// ---- Whole runs ----

/// How a run went, map by map.
#[derive(Clone, Debug, Default)]
pub struct RunReport {
    pub won: bool,
    pub maps: Vec<Report>,
    /// Scrap in hand on arriving at each workshop, and on leaving.
    pub scrap: Vec<(i32, i32)>,
}

/// Plays a run to its end, calling `see` after every choice.
pub fn play_run(run: &mut Run, player: Player, mut see: impl FnMut(&Run)) -> RunReport {
    let mut report = RunReport::default();
    loop {
        match &run.stage {
            Stage::Over { ending } => {
                report.won = *ending == Ending::Won;
                return report;
            }
            Stage::Battle(session) => {
                let start = session.battle().clone();
                let mut done = Vec::new();
                let map = play(start, player, |_, action, _| done.push(action));
                for action in done {
                    run.choose(Choice::Battle(action)).expect("it was possible a moment ago");
                    see(run);
                }
                let ended = run.battle().is_some_and(|b| b.ended.is_some());
                run.choose(if ended { Choice::Finish } else { Choice::GiveUp }).expect("it's over");
                report.maps.push(map);
                see(run);
            }
            Stage::Salvage { offers, .. } => {
                let best = (0..offers.len()).max_by_key(|i| (wish(run, &offers[*i]), std::cmp::Reverse(*i))).unwrap_or(0);
                run.choose(Choice::Take(best)).expect("there's something there");
                see(run);
            }
            Stage::Workshop { .. } => {
                let before = run.scrap;
                visit(run, &mut see);
                report.scrap.push((before, run.scrap));
                run.choose(Choice::Leave).expect("nothing stops it leaving");
                see(run);
            }
        }
    }
}

/// How much it wants something from the salvage. Something that makes the mech better comes
/// first.
fn wish(run: &Run, offer: &Offer) -> i32 {
    match offer {
        Offer::Piece(id) => {
            let mut then = run.bench.clone();
            then.give(run.content(), id);
            30 * i32::from(better(run.content(), &then, id).is_some()) + run.worth(id)
        }
        Offer::Scrap(n) => 2 * n,
    }
}

/// Roughly what a weapon is worth: the damage it does in a turn, how far off, and how
/// many it's likely to hit.
fn strength(w: &Weapon) -> f64 {
    let a: &Attack = &w.attack;
    let wide = match a.shape {
        Shape::Next => 0.8,
        Shape::Sweep => 1.15,
        Shape::Cone => 1.2,
        Shape::Line => 1.0 + 0.15 * f64::from(a.through),
        Shape::Beam => 1.35,
        Shape::Cross => 1.15,
        Shape::Corner => 1.3,
        _ => 1.1,
    };
    let each = f64::from(a.damage) + 0.6 * f64::from(a.splash) + 1.2 * f64::from(a.acid) + 0.2 * f64::from(a.bayonet);
    let tricks = 6.0 * f64::from(a.fire + a.pool) + if a.shock { 10.0 } else { 0.0 } + if a.slow { 5.0 } else { 0.0 } + 3.0 * f64::from(a.push);
    let each = (each * wide * (1.0 + 0.4 * f64::from(a.chain)) - if a.pierce > 0 { 0.0 } else { 2.0 }) * f64::from(a.rounds) + tricks;
    let far = 0.75 + 0.05 * f64::from(a.reach.min(9)) - 0.03 * f64::from(a.near);
    w.rate() * each * far * if w.settles { 0.75 } else { 1.0 } * if a.mines { 0.5 } else { 1.0 }
}

/// Roughly what a whole mech is worth in a fight.
pub fn fitness(content: &Content, bench: &Bench) -> f64 {
    let rig = bench.rig(content);
    let weapons: f64 = rig.weapons.iter().flatten().map(strength).sum();
    let heat: f64 = rig.weapons.iter().flatten().map(|w| w.rate() * f64::from(w.heat)).sum::<f64>() + f64::from(rig.body.cooling - rig.cooling());
    let hot = (heat - f64::from(rig.body.cooling)).max(0.0);
    let armour = rig.armour();
    weapons - 0.8 * hot + 9.0 * f64::from(rig.speed().min(6)) + 0.35 * f64::from(armour[0]) + 0.08 * f64::from(armour[1..].iter().sum::<i32>())
}

/// Where a loose component would do the most good, if it would do any.
fn better(content: &Content, bench: &Bench, piece: &str) -> Option<(f64, Part)> {
    let now = fitness(content, bench);
    let tried = [Part::Left, Part::Right, Part::Roof, Part::Body, Part::Chassis].into_iter().filter(|p| bench.item(*p).is_some()).filter_map(|part| {
        let mut then = bench.clone();
        then.tinker(content, &Tinker::Fit { part, piece: piece.into() }).ok()?;
        Some((fitness(content, &then) - now, part))
    });
    tried.filter(|t| t.0 > 1.0).max_by(|a, b| a.0.total_cmp(&b.0))
}

/// Repairs, fits whatever helps, then buys what helps most and fits that. It never builds
/// a weapon round a new idea, so it does worse than a person who does.
fn visit(run: &mut Run, see: &mut impl FnMut(&Run)) {
    let mut wrecks: Vec<Part> = Part::ALL.to_vec();
    wrecks.sort_by_key(|p| (*p != Part::Body, !run.bench.wrecked[*p as usize]));
    for part in wrecks {
        if run.choose(Choice::Repair(part)).is_ok() {
            see(run);
        }
    }
    fit_all(run, see);
    loop {
        let Stage::Workshop { stock } = &run.stage else { return };
        let gain = |id: &str| {
            let mut then = run.bench.clone();
            then.give(run.content(), id);
            better(run.content(), &then, id).map(|b| b.0)
        };
        let can = stock.iter().enumerate().filter(|(_, w)| w.price <= run.scrap);
        let best = can.filter_map(|(i, w)| Some((gain(&w.piece)? / f64::from(w.price), i))).max_by(|a, b| a.0.total_cmp(&b.0));
        let Some((_, at)) = best else { return };
        run.choose(Choice::Buy(at)).expect("there's enough for it");
        see(run);
        fit_all(run, see);
    }
}

fn fit_all(run: &mut Run, see: &mut impl FnMut(&Run)) {
    // Each one fitted can put another in the bins, so it stops after a while.
    for _ in 0..12 {
        let content = run.content().clone();
        let best = run.bench.bins.iter().filter_map(|id| Some((better(&content, &run.bench, id)?, id.clone()))).max_by(|a, b| a.0.0.total_cmp(&b.0.0));
        let Some(((_, part), piece)) = best else { return };
        run.choose(Choice::Tinker(Tinker::Fit { part, piece })).expect("it was just tried");
        see(run);
    }
}
