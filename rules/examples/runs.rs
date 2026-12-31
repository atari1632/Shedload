//! Plays many whole runs automatically, and says how far they get.
//!
//!     cargo run --release --example runs -- <how many> [expert|careful|clumsy] [all] [rich] [area=<id>]
//!
//! They're in the first area, unless another is named.
//! Each starts with a random mech made of plain components, or of any at all with `all`.
//! `rich` starts with everything built in the garage.

use std::path::Path;
use std::sync::{Arc, Mutex};

use rules::{Bench, Content, Part, Place, Rng, Run, Start, any_mech, planner};

#[derive(Default)]
struct Tally {
    runs: f64,
    won: f64,
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let count: u64 = args.first().and_then(|a| a.parse().ok()).unwrap_or(400);
    let has = |word: &str| args.iter().any(|a| a == word);
    let player = if has("clumsy") { planner::CLUMSY } else if has("expert") { planner::EXPERT } else if has("careful") { planner::CAREFUL } else { planner::ORDINARY };
    let scrap = if has("rich") { 30 } else { 0 };
    let all = has("all");
    let loaded = Content::load(Path::new("game/content")).expect("good scripts");
    let area = args.iter().find_map(|a| a.strip_prefix("area=")).map_or_else(|| loaded.areas[0].id.clone(), String::from);
    let results = Mutex::new(Vec::new());
    let threads = std::thread::available_parallelism().map_or(4, |n| (n.get() - 2).max(1)) as u64;
    let began = std::time::Instant::now();
    std::thread::scope(|scope| {
        for t in 0..threads {
            let (loaded, results, area) = (&loaded, &results, &area);
            scope.spawn(move || {
                let content = Arc::new(loaded.clone());
                for seed in (t..count).step_by(threads as usize) {
                    let mut dice = Rng::new(seed ^ 0xBEEF);
                    let mut any = |place: Place| {
                        let ids: Vec<&str> = content.parts(place).filter(|c| c.plain).map(|c| c.id.as_str()).collect();
                        ids[dice.below(ids.len())].to_string()
                    };
                    let ids = [any(Place::Chassis), any(Place::Body), any(Place::Type), any(Place::Type)];
                    let mut bench = Bench::new(&content, &[&ids[0]], &[&ids[1]], [&[&ids[2]], &[&ids[3]], &[]]).expect("good parts");
                    if all {
                        bench = any_mech(&content, &mut dice);
                    }
                    let ids = [Part::Chassis, Part::Body, Part::Left, Part::Right].map(|p| bench.item(p).expect("all but the roof").main(&content).id.clone());
                    let start = Start { ticket: 1, area: area.clone(), seed, bench, scrap, van: 10 };
                    let mut run = Run::new(&content, start).expect("a good start");
                    let report = planner::play_run(&mut run, player, |_| {});
                    results.lock().expect("no panics").push((ids, report));
                }
            });
        }
    });
    let results = results.into_inner().expect("no panics");
    let percent = |n: f64, of: f64| 100.0 * n / of.max(1.0);
    println!("{} runs, {:.0}% won, {:.1} s", results.len(), percent(results.iter().filter(|r| r.1.won).count() as f64, results.len() as f64), began.elapsed().as_secs_f64());
    println!("{:<6}{:>9}{:>8}{:>8}{:>12}{:>14}{:>10}{:>12}", "map", "reached", "won", "turns", "body lost", "others lost", "scrap in", "scrap left");
    for map in 0..4 {
        let there: Vec<_> = results.iter().filter_map(|r| r.1.maps.get(map)).collect();
        let n = there.len() as f64;
        let mean = |f: &dyn Fn(&planner::Report) -> i32| there.iter().map(|r| f64::from(f(r))).sum::<f64>() / n;
        let shops: Vec<_> = results.iter().filter_map(|r| r.1.scrap.get(map)).collect();
        let shop = |f: &dyn Fn(&(i32, i32)) -> i32| shops.iter().map(|s| f64::from(f(s))).sum::<f64>() / (shops.len() as f64).max(1.0);
        println!(
            "{:<6}{n:>9}{:>7.0}%{:>8.1}{:>12.1}{:>14.1}{:>10.0}{:>12.0}",
            map + 1, percent(there.iter().filter(|r| r.won).count() as f64, n), mean(&|r| r.turns), mean(&|r| r.lost[0]),
            mean(&|r| r.lost[1..].iter().sum()), shop(&|s| s.0), shop(&|s| s.1)
        );
    }
    let mut parts: std::collections::BTreeMap<String, Tally> = std::collections::BTreeMap::new();
    for (ids, report) in &results {
        let mut names: Vec<String> = vec![format!("1 {}", ids[0]), format!("2 {}", ids[1]), format!("3 {}", ids[2])];
        if ids[2] != ids[3] {
            names.push(format!("3 {}", ids[3]));
        }
        for name in names {
            let tally = parts.entry(name).or_default();
            tally.runs += 1.0;
            tally.won += f64::from(u8::from(report.won));
        }
    }
    println!("\nstarting with");
    for (name, t) in parts {
        println!("  {:<18}{:>5} runs{:>6.0}% won", &name[2..], t.runs, percent(t.won, t.runs));
    }
}
