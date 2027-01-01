//! Saved games as text: a title, a line for each thing, and a last line that shows
//! whether any of it was damaged.
//!
//! A run is saved as its start and every choice since. The garage is saved as it stands.

use std::fmt::Write;
use std::str::FromStr;
use std::sync::Arc;

use crate::battle::{Action, Aim};
use crate::build::{Bench, Item, Tinker, mended};
use crate::components::Place;
use crate::content::Content;
use crate::garage::{Blueprint, Garage, MOST_BLUEPRINTS, Upgrade};
use crate::grid::{Cell, Dir};
use crate::parts::{Part, Side};
use crate::run::{Choice, Run, Start};

/// The first word of every save.
const GAME: &str = "shedload";
/// The same, from before the game had a proper name. Those saves still count.
const WORKING_TITLE: &str = "mechgame";
/// Change this whenever old saved runs would no longer play out the same way.
const RUN_VERSION: u32 = 10;
const GARAGE_VERSION: u32 = 5;
/// The last garage from when there was only one area. It's the same but for the world map.
const ONE_AREA: u32 = 4;
/// The last garage with a van to pack.
const PACKED: u32 = 3;
/// The last garage that had two of everything. Its mech and blueprints still count.
const STOCKED: u32 = 2;
/// The last garage that was made of ready-made parts. Its cores and upgrades still count.
const READY_MADE: u32 = 1;
/// Upgrades that are gone, and what each of their levels cost. The cores are given back.
const GONE: [(&str, &[i32]); 3] = [("tool_bench", &[8, 16]), ("mod_rack", &[5, 10]), ("van", &[3, 5, 8])];
/// The longest text worth reading.
const LONGEST: usize = 2 << 20;
const DAMAGED: &str = "This save is damaged.";

fn damaged<T>() -> Result<T, String> {
    Err(DAMAGED.into())
}

/// FNV-1a. Finds accidents, not cheats.
fn hash(text: &str) -> u64 {
    text.bytes().fold(0xcbf2_9ce4_8422_2325, |h, b| (h ^ u64::from(b)).wrapping_mul(0x0000_0100_0000_01b3))
}

pub(crate) fn seal(title: &str, version: u32, body: &str) -> String {
    let mut text = format!("{GAME} {title} {version}\n{body}");
    let check = hash(&text);
    let _ = writeln!(text, "check {check:016x}");
    text
}

/// The lines of a save after its title, if it's whole and the right kind.
fn unseal<'a>(text: &'a str, title: &str, version: u32) -> Result<Vec<&'a str>, String> {
    if text.len() > LONGEST {
        return damaged();
    }
    let mut lines: Vec<&str> = text.lines().collect();
    let first = lines.first().copied().unwrap_or_default();
    let Some(found) = [GAME, WORKING_TITLE].iter().find_map(|game| first.strip_prefix(&format!("{game} {title} "))) else {
        return Err(format!("This isn't a saved {title}."));
    };
    match found.parse::<u32>() {
        Ok(v) if v == version => {}
        Ok(v) if v > version => return Err("This was saved by a newer version of the game.".into()),
        Ok(_) => return Err("This was saved by an older version of the game.".into()),
        Err(_) => return damaged(),
    }
    let check = lines.pop().and_then(|l| l.strip_prefix("check "));
    let mut whole = lines.join("\n");
    whole.push('\n');
    if check != Some(format!("{:016x}", hash(&whole)).as_str()) {
        return damaged();
    }
    Ok(lines.split_off(1))
}

fn split(line: &str) -> (&str, &str) {
    line.split_once(' ').unwrap_or((line, ""))
}

fn number<T: FromStr>(word: &str) -> Result<T, String> {
    word.parse().or_else(|_| damaged())
}

fn part(word: &str) -> Result<Part, String> {
    Part::find(word).ok_or(DAMAGED.into())
}

fn dir(word: &str) -> Result<Dir, String> {
    Dir::ALL.get(number::<usize>(word)?).copied().ok_or(DAMAGED.into())
}

// ---- Choices ----

fn choice_text(choice: &Choice) -> String {
    match choice {
        Choice::Battle(Action::Move { to, facing }) => format!("move {} {} {}", to.x, to.y, *facing as u8),
        Choice::Battle(Action::Fire { side, aim }) => {
            let side = side.part().id();
            match aim {
                Aim::Way(way) => format!("fire {side} way {}", *way as u8),
                Aim::Spot(c) => format!("fire {side} spot {} {}", c.x, c.y),
            }
        }
        Choice::Battle(Action::Gadget { slot, aim }) => match aim {
            Aim::Way(way) => format!("gadget {slot} way {}", *way as u8),
            Aim::Spot(c) => format!("gadget {slot} spot {} {}", c.x, c.y),
        },
        Choice::Battle(Action::EndTurn) => "end_turn".into(),
        Choice::Finish => "finish".into(),
        Choice::Take(i) => format!("take {i}"),
        Choice::Leave => "leave".into(),
        Choice::Repair(p) => format!("repair {}", p.id()),
        Choice::Buy(i) => format!("buy {i}"),
        Choice::Sell(i) => format!("sell {i}"),
        Choice::GiveUp => "give_up".into(),
        Choice::Tinker(t) => match t {
            Tinker::Fit { part, piece } => format!("fit {} {piece}", part.id()),
            Tinker::Drop { part, place } => format!("drop {} {}", part.id(), place.id()),
            Tinker::Strip { part } => format!("strip {}", part.id()),
            Tinker::Swap => "swap".into(),
            Tinker::Name { part, name } => format!("name {} {name}", part.id()),
        },
    }
}

fn read_choice(line: &str) -> Result<Choice, String> {
    let words: Vec<&str> = line.split(' ').collect();
    let side = |word: &str| Side::ALL.into_iter().find(|s| s.part().id() == word).ok_or(DAMAGED);
    Ok(match words[..] {
        ["move", x, y, facing] => Choice::Battle(Action::Move { to: Cell::new(number(x)?, number(y)?), facing: dir(facing)? }),
        ["fire", s, "way", way] => Choice::Battle(Action::Fire { side: side(s)?, aim: Aim::Way(dir(way)?) }),
        ["fire", s, "spot", x, y] => Choice::Battle(Action::Fire { side: side(s)?, aim: Aim::Spot(Cell::new(number(x)?, number(y)?)) }),
        ["gadget", slot, "way", way] => Choice::Battle(Action::Gadget { slot: number(slot)?, aim: Aim::Way(dir(way)?) }),
        ["gadget", slot, "spot", x, y] => Choice::Battle(Action::Gadget { slot: number(slot)?, aim: Aim::Spot(Cell::new(number(x)?, number(y)?)) }),
        ["end_turn"] => Choice::Battle(Action::EndTurn),
        ["finish"] => Choice::Finish,
        ["take", i] => Choice::Take(number(i)?),
        ["leave"] => Choice::Leave,
        ["repair", p] => Choice::Repair(part(p)?),
        ["buy", i] => Choice::Buy(number(i)?),
        ["sell", i] => Choice::Sell(number(i)?),
        ["give_up"] => Choice::GiveUp,
        ["fit", p, piece] => Choice::Tinker(Tinker::Fit { part: part(p)?, piece: piece.into() }),
        ["drop", p, place] => Choice::Tinker(Tinker::Drop { part: part(p)?, place: Place::find(place).ok_or(DAMAGED)? }),
        ["strip", p] => Choice::Tinker(Tinker::Strip { part: part(p)? }),
        ["swap"] => Choice::Tinker(Tinker::Swap),
        ["name", p, ..] => Choice::Tinker(Tinker::Name { part: part(p)?, name: words[2..].join(" ") }),
        _ => return damaged(),
    })
}

// ---- Parts and mechs ----

/// Such as `left autocannon,ball,twin_barrel The Drainpipe`, a line for each part. Only
/// ever written at home, where nothing is damaged.
fn bench_text(bench: &Bench) -> String {
    let line = |(p, i): (&Part, &Item)| format!("{} {} {}\n", p.id(), i.pieces().join(","), i.name);
    Part::ALL.iter().filter_map(|p| Some((p, bench.item(*p)?))).map(line).collect::<String>() + "built\n"
}

type Lines<'a> = std::vec::IntoIter<&'a str>;

/// Leaves out anything the scripts no longer allow, and puts something plain there.
fn read_bench(content: &Content, lines: &mut Lines) -> Result<Bench, String> {
    let mut bench = Garage::new(content).bench;
    bench.bins.clear();
    for side in Side::ALL {
        bench.replace(side.part(), None);
    }
    loop {
        let (first, rest) = split(lines.next().ok_or(DAMAGED)?);
        if first == "built" {
            bench.check_roof(content);
            bench.bins.clear();
            return Ok(bench);
        }
        let part = part(first)?;
        let (pieces, name) = split(rest);
        if let Some(item) = mended(content, part.kind(), &pieces.split(',').collect::<Vec<_>>(), name) {
            bench.replace(part, Some(item));
        }
    }
}

// ---- Runs ----

/// Shows whether playing a save again led to the same place.
fn standing(run: &Run) -> u64 {
    let battle = run.battle().map(|b| (b.turn, b.moves, b.scrap, b.units.clone(), b.caches.clone(), b.drops.clone()));
    hash(&format!("{} {} {:?} {:?} {:?}", run.map, run.scrap, run.bench, run.over(), battle))
}

fn fingerprint(content: &Content) -> u64 {
    hash(&format!("{content:?}"))
}

pub fn run_text(run: &Run) -> String {
    let start = run.start();
    let mut body = format!(
        "content {:016x}\nticket {}\narea {}\nseed {}\nscrap {}\nspares {}\n{}",
        fingerprint(run.content()), start.ticket, start.area, start.seed, start.scrap, start.bench.bins.join(","), bench_text(&start.bench)
    );
    for choice in run.choices() {
        let _ = writeln!(body, "{}", choice_text(choice));
    }
    let _ = writeln!(body, "standing {:016x}", standing(run));
    seal("run", RUN_VERSION, &body)
}

/// The area a saved run is in, by id, without loading it.
pub fn run_area(text: &str) -> Option<String> {
    let lines = unseal(text, "run", RUN_VERSION).ok()?;
    lines.iter().map(|l| split(l)).find(|l| l.0 == "area").map(|l| l.1.to_string())
}

/// Loads a run by making every choice in it again.
pub fn read_run(content: &Arc<Content>, text: &str) -> Result<Run, String> {
    let mut lines = unseal(text, "run", RUN_VERSION)?.into_iter();
    let mut next = |name: &str| match lines.next().map(split) {
        Some((first, rest)) if first == name => Ok(rest),
        _ => damaged(),
    };
    if next("content")? != format!("{:016x}", fingerprint(content)) {
        return Err("The game's parts, enemies or maps have changed since this was saved.".into());
    }
    let ticket = number(next("ticket")?)?;
    let area = next("area")?.to_string();
    let seed = number(next("seed")?)?;
    let scrap = number(next("scrap")?)?;
    let spares = next("spares")?;
    let mut bench = read_bench(content, &mut lines)?;
    spares.split(',').for_each(|id| bench.give(content, id));
    let mut run = Run::new(content, Start { ticket, area, seed, bench, scrap })?;
    for line in lines.by_ref() {
        if let ("standing", was) = split(line) {
            return if was == format!("{:016x}", standing(&run)) { Ok(run) } else { damaged() };
        }
        run.choose(read_choice(line)?).or_else(|_| damaged())?;
    }
    damaged()
}

// ---- The garage ----

pub fn garage_text(garage: &Garage) -> String {
    let mut body = format!("cores {}\nruns {}\nwon {}\n", garage.cores, garage.runs, garage.won);
    for upgrade in Upgrade::ALL {
        let _ = writeln!(body, "level {} {}", upgrade.id(), garage.level(upgrade));
    }
    if !garage.here.is_empty() {
        let _ = writeln!(body, "here {}", garage.here);
    }
    for (area, times) in &garage.cleared {
        let _ = writeln!(body, "cleared {area} {times}");
    }
    if !garage.paint.is_empty() {
        let _ = writeln!(body, "paint {}", garage.paint);
    }
    let _ = write!(body, "mech\n{}", bench_text(&garage.bench));
    // Each component once, with how many there are.
    for all in garage.bench.bins.chunk_by(|a, b| a == b) {
        let _ = writeln!(body, "bin {} {}", all[0], all.len());
    }
    for id in &garage.fresh {
        let _ = writeln!(body, "fresh {id}");
    }
    for plan in &garage.blueprints {
        let _ = write!(body, "blueprint {}\n{}", plan.name, bench_text(&plan.bench));
    }
    seal("garage", GARAGE_VERSION, &body)
}

/// Reads how far an upgrade has been built, such as `stores 2`.
fn read_level(garage: &mut Garage, words: &str) -> Result<(), String> {
    let (id, level) = split(words);
    let level = number::<usize>(level)?;
    if let Some(u) = Upgrade::find(id) {
        garage.levels[u as usize] = level.min(u.costs().len()) as i32;
        return Ok(());
    }
    let (_, costs) = GONE.iter().find(|g| g.0 == id).ok_or(DAMAGED)?;
    garage.cores += costs.iter().take(level).sum::<i32>();
    Ok(())
}

/// Every run it had won was won in the first area, because there was only that one.
fn one_area(content: &Content, garage: &mut Garage) {
    if let Some(first) = content.areas.first().filter(|_| garage.won > 0) {
        garage.cleared.insert(first.id.clone(), garage.won);
    }
}

/// Loads a garage, and puts right anything the scripts no longer allow.
pub fn read_garage(content: &Content, text: &str) -> Result<Garage, String> {
    let mut garage = Garage::new(content);
    if let Ok(lines) = unseal(text, "garage", READY_MADE) {
        for (first, rest) in lines.into_iter().map(split) {
            match first {
                "cores" => garage.cores = number(rest)?,
                "runs" => garage.runs = number(rest)?,
                "won" => garage.won = number(rest)?,
                "level" => {
                    let _ = read_level(&mut garage, rest);
                }
                _ => {}
            }
        }
        one_area(content, &mut garage);
        return Ok(garage);
    }
    let stocked = unseal(text, "garage", STOCKED);
    let older = stocked.is_ok();
    let before = stocked.or_else(|_| unseal(text, "garage", PACKED)).or_else(|_| unseal(text, "garage", ONE_AREA));
    let (no_map, lines) = (before.is_ok(), before.or_else(|_| unseal(text, "garage", GARAGE_VERSION))?);
    let mut lines = lines.into_iter();
    let starters = std::mem::take(&mut garage.bench.bins);
    let mut bins = Vec::new();
    while let Some(line) = lines.next() {
        let (first, rest) = split(line);
        match first {
            "cores" => garage.cores = number(rest)?,
            "runs" => garage.runs = number(rest)?,
            "won" => garage.won = number(rest)?,
            "level" => read_level(&mut garage, rest)?,
            "here" => garage.here = rest.into(),
            "cleared" => {
                let (id, times) = split(rest);
                garage.cleared.insert(id.into(), number(times)?);
            }
            "paint" => garage.repaint(rest).or_else(|_| damaged())?,
            "mech" => garage.bench = read_bench(content, &mut lines)?,
            "bin" => {
                let (id, count) = split(rest);
                bins.push((id.to_string(), number::<usize>(count)?.min(99)));
            }
            // What was packed in the van is in the bins as well.
            "spare" => {}
            "fresh" if garage.fresh.len() < 999 => garage.fresh.push(rest.into()),
            "blueprint" if garage.blueprints.len() < MOST_BLUEPRINTS => {
                garage.blueprints.push(Blueprint { name: rest.into(), bench: read_bench(content, &mut lines)? });
            }
            _ => return damaged(),
        }
    }
    // An area the scripts no longer have can't be gone back to.
    garage.cleared.retain(|id, _| content.find_area(id).is_some());
    if no_map {
        one_area(content, &mut garage);
    }
    if older {
        // It keeps the mech it was building, and starts collecting from there.
        starters.iter().for_each(|id| garage.bench.give(content, id));
        return Ok(garage);
    }
    for (id, count) in bins {
        (0..count).for_each(|_| garage.bench.give(content, &id));
    }
    garage.fresh.retain(|id| content.component(id).is_some());
    Ok(garage)
}
