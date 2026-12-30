//! Saved games as text: a title, a line for each thing, and a last line that shows
//! whether any of it was damaged.
//!
//! A run is saved as its start and every choice since. The garage is saved as it stands.

use std::fmt::Write;
use std::str::FromStr;
use std::sync::Arc;

use crate::battle::{Action, Aim};
use crate::content::Content;
use crate::garage::{Blueprint, Garage, MOST_BLUEPRINTS, Upgrade};
use crate::grid::{Cell, Dir};
use crate::parts::{Kind, Part, Side};
use crate::run::{Choice, Run, Start};
use crate::tuning::{Bench, Dial, Item, Tinker};

/// Change this whenever old saved runs would no longer play out the same way.
const RUN_VERSION: u32 = 1;
const GARAGE_VERSION: u32 = 1;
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

fn seal(title: &str, version: u32, body: &str) -> String {
    let mut text = format!("mechgame {title} {version}\n{body}");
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
    let Some(found) = first.strip_prefix(&format!("mechgame {title} ")) else {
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
        Choice::Battle(Action::EndTurn) => "end_turn".into(),
        Choice::Finish => "finish".into(),
        Choice::Take(i) => format!("take {i}"),
        Choice::Leave => "leave".into(),
        Choice::Repair(p) => format!("repair {}", p.id()),
        Choice::Buy(i) => format!("buy {i}"),
        Choice::Sell(i) => format!("sell {i}"),
        Choice::Hone(p) => format!("hone {}", p.id()),
        Choice::GiveUp => "give_up".into(),
        Choice::Tinker(t) => match t {
            Tinker::Turn { part, dial, by } => format!("turn {} {} {by}", part.id(), dial.id()),
            Tinker::Reset { part } => format!("reset {}", part.id()),
            Tinker::Fit { part, from } => format!("fit {} {from}", part.id()),
            Tinker::Strip { part } => format!("strip {}", part.id()),
            Tinker::Swap => "swap".into(),
            Tinker::AddMod { part, from } => format!("add_mod {} {from}", part.id()),
            Tinker::TakeMod { part, at } => format!("take_mod {} {at}", part.id()),
        },
    }
}

fn read_choice(line: &str) -> Result<Choice, String> {
    let words: Vec<&str> = line.split(' ').collect();
    let side = |word: &str| Side::BOTH.into_iter().find(|s| s.part().id() == word).ok_or(DAMAGED);
    Ok(match words[..] {
        ["move", x, y, facing] => Choice::Battle(Action::Move { to: Cell::new(number(x)?, number(y)?), facing: dir(facing)? }),
        ["fire", s, "way", way] => Choice::Battle(Action::Fire { side: side(s)?, aim: Aim::Way(dir(way)?) }),
        ["fire", s, "spot", x, y] => Choice::Battle(Action::Fire { side: side(s)?, aim: Aim::Spot(Cell::new(number(x)?, number(y)?)) }),
        ["end_turn"] => Choice::Battle(Action::EndTurn),
        ["finish"] => Choice::Finish,
        ["take", i] => Choice::Take(number(i)?),
        ["leave"] => Choice::Leave,
        ["repair", p] => Choice::Repair(part(p)?),
        ["buy", i] => Choice::Buy(number(i)?),
        ["sell", i] => Choice::Sell(number(i)?),
        ["hone", p] => Choice::Hone(part(p)?),
        ["give_up"] => Choice::GiveUp,
        ["turn", p, dial, by] => Choice::Tinker(Tinker::Turn { part: part(p)?, dial: Dial::find(dial).ok_or(DAMAGED)?, by: number(by)? }),
        ["reset", p] => Choice::Tinker(Tinker::Reset { part: part(p)? }),
        ["fit", p, from] => Choice::Tinker(Tinker::Fit { part: part(p)?, from: number(from)? }),
        ["strip", p] => Choice::Tinker(Tinker::Strip { part: part(p)? }),
        ["swap"] => Choice::Tinker(Tinker::Swap),
        ["add_mod", p, from] => Choice::Tinker(Tinker::AddMod { part: part(p)?, from: number(from)? }),
        ["take_mod", p, at] => Choice::Tinker(Tinker::TakeMod { part: part(p)?, at: number(at)? }),
        _ => return damaged(),
    })
}

// ---- Parts and mechs ----

/// Such as `weapon laser 1 0,0,-1,0,0,0,0,0,0,0,1 autoloader,swivel_mount`. Only ever
/// written at home, where nothing is damaged.
fn item_text(item: &Item) -> String {
    let dials: Vec<String> = item.dials.iter().map(i8::to_string).collect();
    format!("{} {} {} {} {}", item.kind.id(), item.id, item.points, dials.join(","), item.mods.join(","))
}

fn read_item(line: &str) -> Result<Item, String> {
    let [kind, id, points, dials, mods] = line.split(' ').collect::<Vec<_>>()[..] else { return damaged() };
    let dials: Vec<i8> = dials.split(',').map(number).collect::<Result<_, _>>()?;
    Ok(Item {
        points: number(points)?,
        dials: dials.try_into().or_else(|_| damaged())?,
        mods: mods.split(',').filter(|m| !m.is_empty()).map(String::from).collect(),
        ..Item::new(Kind::find(kind).ok_or(DAMAGED)?, id)
    })
}

fn bench_text(bench: &Bench) -> String {
    let each = Part::ALL.iter().filter_map(|p| bench.item(*p).map(|i| format!("{} {}\n", p.id(), item_text(i))));
    each.collect::<String>() + "built\n"
}

type Lines<'a> = std::vec::IntoIter<&'a str>;

fn read_bench(lines: &mut Lines) -> Result<Bench, String> {
    let mut found: [Option<Item>; 4] = [None, None, None, None];
    loop {
        let (first, rest) = split(lines.next().ok_or(DAMAGED)?);
        if first == "built" {
            break;
        }
        found[part(first)? as usize] = Some(read_item(rest)?);
    }
    let [body, chassis, left, right] = found;
    Ok(Bench { chassis: chassis.ok_or(DAMAGED)?, body: body.ok_or(DAMAGED)?, left, right, stash: Vec::new(), mods: Vec::new() })
}

// ---- Runs ----

/// Shows whether playing a save again led to the same place.
fn standing(run: &Run) -> u64 {
    let battle = run.battle().map(|b| (b.turn, b.moves, b.scrap, b.units.clone(), b.caches.clone()));
    hash(&format!("{} {} {:?} {:?} {:?}", run.map, run.scrap, run.bench, run.over(), battle))
}

fn fingerprint(content: &Content) -> u64 {
    hash(&format!("{content:?}"))
}

pub fn run_text(run: &Run) -> String {
    let start = run.start();
    let mut body = format!(
        "content {:016x}\nticket {}\nchapter {}\nseed {}\nscrap {}\npoints {}\n{}",
        fingerprint(run.content()), start.ticket, start.chapter, start.seed, start.scrap, start.points, bench_text(&start.bench)
    );
    for choice in run.choices() {
        let _ = writeln!(body, "{}", choice_text(choice));
    }
    let _ = writeln!(body, "standing {:016x}", standing(run));
    seal("run", RUN_VERSION, &body)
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
    let chapter = next("chapter")?.to_string();
    let seed = number(next("seed")?)?;
    let (scrap, points) = (number(next("scrap")?)?, number(next("points")?)?);
    let bench = read_bench(&mut lines)?;
    let known = Part::ALL.iter().filter_map(|p| bench.item(*p).map(|i| (p, i)));
    if known.into_iter().any(|(p, i)| p.kind() != i.kind || content.make(i.kind, &i.id).is_none()) {
        return damaged();
    }
    let mut run = Run::new(content, Start { ticket, chapter, seed, bench, scrap, points })?;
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
    for (kind, id) in &garage.unlocked {
        let _ = writeln!(body, "unlocked {} {id}", kind.id());
    }
    for id in &garage.known {
        let _ = writeln!(body, "mod {id}");
    }
    let _ = write!(body, "mech\n{}", bench_text(&garage.bench));
    for (part, item) in &garage.shelf {
        let _ = writeln!(body, "shelf {} {}", part.id(), item_text(item));
    }
    for plan in &garage.blueprints {
        let _ = write!(body, "blueprint {}\n{}", plan.name, bench_text(&plan.bench));
    }
    seal("garage", GARAGE_VERSION, &body)
}

/// Loads a garage, and puts right anything the scripts no longer allow.
pub fn read_garage(content: &Content, text: &str) -> Result<Garage, String> {
    let mut lines = unseal(text, "garage", GARAGE_VERSION)?.into_iter();
    let mut garage = Garage::new(content);
    while let Some(line) = lines.next() {
        let (first, rest) = split(line);
        match first {
            "cores" => garage.cores = number(rest)?,
            "runs" => garage.runs = number(rest)?,
            "won" => garage.won = number(rest)?,
            "level" => {
                let (id, level) = split(rest);
                garage.levels[Upgrade::find(id).ok_or(DAMAGED)? as usize] = number(level)?;
            }
            "unlocked" => {
                let (kind, id) = split(rest);
                garage.unlocked.push((Kind::find(kind).ok_or(DAMAGED)?, id.into()));
            }
            "mod" => garage.known.push(rest.into()),
            "mech" => garage.bench = read_bench(&mut lines)?,
            "shelf" => {
                let (p, item) = split(rest);
                garage.shelf.push((part(p)?, read_item(item)?));
            }
            "blueprint" if garage.blueprints.len() < MOST_BLUEPRINTS => {
                garage.blueprints.push(Blueprint { name: rest.into(), bench: read_bench(&mut lines)? });
            }
            _ => return damaged(),
        }
    }
    garage.mend(content);
    Ok(garage)
}
