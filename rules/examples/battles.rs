//! Plays many automatic battles with mechs built at random, and says how each frame and type
//! of weapon does.
//!
//!     cargo run --release --example battles -- <how many> [mission] [expert|careful|clumsy] [plain] [more=1] [list]
//!
//! `plain` uses only the types, with nothing but plain components on them. `more` adds that many enemies to every group, copied from the ones in it.

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::{Arc, Mutex};

use rules::{Battle, Bench, Content, Part, Rng, any_mech, planner};

#[derive(Default)]
struct Tally {
    battles: f64,
    won: f64,
    turns: f64,
    body: f64,
    others: f64,
    wrecked: f64,
    late: f64,
    shots: f64,
    dealt: f64,
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let count: u64 = args.first().and_then(|a| a.parse().ok()).unwrap_or(400);
    let has = |word: &str| args.iter().any(|a| a == word);
    let more: usize = args.iter().find_map(|a| a.strip_prefix("more=")).map_or(0, |n| n.parse().expect("a number"));
    let player = if has("clumsy") { planner::CLUMSY } else if has("expert") { planner::EXPERT } else if has("careful") { planner::CAREFUL } else { planner::ORDINARY };
    let mut loaded = Content::load(Path::new("game/content")).expect("good scripts");
    let only = args.iter().skip(1).find(|a| loaded.find_mission(a).is_some()).cloned();
    for group in loaded.missions.iter_mut().flat_map(|m| &mut m.groups) {
        for i in 0..more {
            group.push(group[i].clone());
        }
    }
    let plain = has("plain");
    let tallies: Mutex<BTreeMap<String, Tally>> = Mutex::default();
    let threads = std::thread::available_parallelism().map_or(4, |n| (n.get() - 2).max(1)) as u64;
    let began = std::time::Instant::now();
    std::thread::scope(|scope| {
        for t in 0..threads {
            let (loaded, tallies, only) = (&loaded, &tallies, &only);
            scope.spawn(move || {
                // Each thread has its own, or they'd wait for each other to count copies.
                let content = Arc::new(loaded.clone());
                for seed in (t..count).step_by(threads as usize) {
                    let mut dice = Rng::new(seed ^ 0xBEEF);
                    let mut bench = any_mech(&content, &mut dice);
                    let main = |b: &Bench, p: Part| b.item(p).expect("all but the roof").main(&content).id.clone();
                    let ids = [Part::Chassis, Part::Body, Part::Left, Part::Right].map(|p| main(&bench, p));
                    if plain {
                        bench = Bench::new(&content, &[&ids[0]], &[&ids[1]], [&[&ids[2]], &[&ids[3]], &[]]).expect("good parts");
                    }
                    let missions: Vec<_> = content.missions.iter().filter(|m| only.as_ref().is_none_or(|o| m.id == *o)).collect();
                    let mission = missions[seed as usize % missions.len()];
                    let rig = bench.rig(&content);
                    let speed = rig.speed();
                    let which = format!("{} {seed} {}", mission.id, ids.join(" "));
                    let report = planner::play(Battle::new(&content, mission, rig, seed), player, |_, _, _| {});
                    if !report.won && report.turns >= planner::LONGEST && has("list") {
                        println!("no end: {which}");
                    }
                    let mut keys = vec![
                        ("0 all".to_string(), None),
                        (format!("1 {}", mission.name), None),
                        (format!("2 {}", ids[0]), None),
                        (format!("3 {}", ids[1]), None),
                        (format!("4 {}", ids[2]), Some(0)),
                        (format!("5 speed {speed}"), None),
                    ];
                    if ids[2] != ids[3] {
                        keys.push((format!("4 {}", ids[3]), Some(1)));
                    }
                    let mut all = tallies.lock().expect("no panics");
                    for (key, side) in keys {
                        let tally = all.entry(key).or_default();
                        tally.battles += 1.0;
                        tally.won += f64::from(u8::from(report.won));
                        tally.turns += f64::from(report.turns);
                        tally.body += f64::from(report.lost[0]);
                        tally.others += f64::from(report.lost[1..].iter().sum::<i32>());
                        tally.wrecked += report.wrecked as f64;
                        tally.late += f64::from(u8::from(!report.won && report.turns >= planner::LONGEST));
                        if let Some(side) = side {
                            tally.shots += f64::from(report.shots[side]);
                            tally.dealt += f64::from(report.dealt[side]);
                        }
                    }
                }
            });
        }
    });
    println!("{:<20}{:>8}{:>7}{:>9}{:>7}{:>11}{:>13}{:>9}{:>7}{:>7}", "", "battles", "won", "no end", "turns", "body lost", "others lost", "wrecked", "shots", "dealt");
    for (key, t) in tallies.into_inner().expect("no panics") {
        let each = |n: f64| n / t.battles;
        println!(
            "{:<20}{:>8}{:>6.0}%{:>8.0}%{:>7.1}{:>11.1}{:>13.1}{:>9.2}{:>7.1}{:>7.1}",
            &key[2..], t.battles, 100.0 * each(t.won), 100.0 * each(t.late), each(t.turns), each(t.body), each(t.others), each(t.wrecked), each(t.shots), each(t.dealt),
        );
    }
    println!("{:.1} s", began.elapsed().as_secs_f64());
}
