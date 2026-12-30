//! Tries many mechs, tuned and modded at random, and says what each part, mod and step of
//! a dial is worth. Flags whatever seems always or never worth having.
//!
//!     cargo run --release --example builds -- <how many> [clumsy]
//!
//! A battle's score is 100 for winning, less 2 for each point of armour lost. What a step
//! is worth comes from a straight-line fit over every mech with that part, so it's how
//! much the score changes with everything else the same.

use std::path::Path;
use std::sync::{Arc, Mutex};

use rules::{Battle, Bench, Content, Dial, Item, Kind, Part, Rng, Tinker, planner};

/// Solves for the weights that best explain the scores, with a little pull towards 0.
fn fit(rows: &[(Vec<f64>, f64)]) -> (Vec<f64>, Vec<f64>) {
    let n = rows[0].0.len();
    let mut a = vec![vec![0.0; 2 * n]; n];
    let mut b = vec![0.0; n];
    for (x, y) in rows {
        for i in 0..n {
            b[i] += x[i] * y;
            for j in 0..n {
                a[i][j] += x[i] * x[j];
            }
        }
    }
    for i in 0..n {
        a[i][i] += 0.5;
        a[i][n + i] = 1.0;
    }
    // Turns the left half into nothing but ones down the middle, and the right into its inverse.
    for i in 0..n {
        let by = a[i][i];
        a[i].iter_mut().for_each(|v| *v /= by);
        for j in (0..n).filter(|j| *j != i) {
            let times = a[j][i];
            let row = a[i].clone();
            a[j].iter_mut().zip(row).for_each(|(v, r)| *v -= times * r);
        }
    }
    let weights: Vec<f64> = (0..n).map(|i| (0..n).map(|j| a[i][n + j] * b[j]).sum()).collect();
    let left: f64 = rows.iter().map(|(x, y)| (y - x.iter().zip(&weights).map(|(x, w)| x * w).sum::<f64>()).powi(2)).sum();
    let spread = left / (rows.len() - n) as f64;
    let errors = (0..n).map(|i| (spread * a[i][n + i]).sqrt()).collect();
    (weights, errors)
}

struct Tried {
    bench: Bench,
    score: f64,
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let count: u64 = args.first().and_then(|a| a.parse().ok()).unwrap_or(6000);
    let player = if args.iter().any(|a| a == "clumsy") { planner::CLUMSY } else { planner::ORDINARY };
    let loaded = Content::load(Path::new("game/content")).expect("good scripts");
    let tried = Mutex::new(Vec::new());
    let threads = std::thread::available_parallelism().map_or(4, |n| (n.get() - 2).max(1)) as u64;
    std::thread::scope(|scope| {
        for t in 0..threads {
            let (loaded, tried) = (&loaded, &tried);
            scope.spawn(move || {
                let content = Arc::new(loaded.clone());
                for seed in (t..count).step_by(threads as usize) {
                    let mut dice = Rng::new(seed ^ 0xD1A1);
                    let mut any = |kind| {
                        let ids = content.ids(kind);
                        ids[dice.below(ids.len())].to_string()
                    };
                    let mut bench = Bench::new(&any(Kind::Chassis), &any(Kind::Body), &any(Kind::Weapon), &any(Kind::Weapon));
                    for part in Part::ALL {
                        // Down before up, so there's something to spend.
                        let item = bench.item_mut(part).expect("all four are there");
                        for (by, tries) in [(-1, dice.below(5)), (1, 12)] {
                            for _ in 0..tries {
                                let _ = item.turn(&content, Dial::ALL[dice.below(11)], by);
                            }
                        }
                        if dice.below(2) == 0 {
                            bench.mods = vec![content.mods[dice.below(content.mods.len())].id.clone()];
                            let _ = bench.tinker(&content, Tinker::AddMod { part, from: 0 });
                        }
                    }
                    let mission = &content.missions[seed as usize % content.missions.len()];
                    let report = planner::play(Battle::new(&content, mission, bench.rig(&content), seed), player, |_, _, _| {});
                    let score = if report.won { 100.0 } else { 0.0 } - 2.0 * f64::from(report.lost.iter().sum::<i32>());
                    tried.lock().expect("no panics").push(Tried { bench, score });
                }
            });
        }
    });
    let mut tried = tried.into_inner().expect("no panics");
    tried.sort_by_key(|t| format!("{:?}", t.bench));
    let mean = tried.iter().map(|t| t.score).sum::<f64>() / tried.len() as f64;
    println!("{} battles, scoring {mean:.0} on average. ! marks what seems too good or too bad.\n", tried.len());
    println!("{:<12}{:>6}{:>8}   a step up in each dial, with its price in points", "part", "tried", "score");
    for kind in Kind::ALL {
        for id in loaded.ids(kind) {
            let make = loaded.make(kind, id).expect("it's there").0;
            let mut rows = Vec::new();
            for t in &tried {
                for part in Part::ALL {
                    let Some(item) = t.bench.item(part).filter(|i| i.kind == kind && i.id == id) else { continue };
                    let mut x = vec![1.0];
                    x.extend(make.dials.iter().map(|d| f64::from(item.dials[d.dial as usize])));
                    rows.push((x, t.score));
                }
            }
            if rows.len() < 50 {
                continue;
            }
            let score = rows.iter().map(|r| r.1).sum::<f64>() / rows.len() as f64;
            let (weights, errors) = fit(&rows);
            // Per point: what a fair dial would give is the middle of the part's own.
            let each: Vec<(Dial, i32, f64, f64)> =
                make.dials.iter().enumerate().map(|(i, d)| (d.dial, d.price, weights[i + 1] / f64::from(d.price), errors[i + 1] / f64::from(d.price))).collect();
            let mut worth: Vec<f64> = each.iter().map(|e| e.2).collect();
            worth.sort_by(f64::total_cmp);
            let middle = worth[worth.len() / 2];
            let said: Vec<String> = each
                .iter()
                .map(|(dial, price, per, error)| {
                    let odd = (per - middle).abs() > 3.0 && (per - middle).abs() > 2.5 * error;
                    format!("{} {:+.1}±{:.1} ({price}){}", dial.id(), per * f64::from(*price), error * f64::from(*price), if odd { "!" } else { "" })
                })
                .collect();
            println!("{id:<12}{:>6}{score:>8.0}   {}", rows.len(), said.join("  "));
        }
    }
    println!("\n{:<18}{:>6}{:>8}{:>14}", "mod", "tried", "score", "adds");
    for m in &loaded.mods {
        // Against mechs that could have had it there and had nothing.
        let (mut with, mut without) = (Vec::new(), Vec::new());
        for t in &tried {
            for item in Part::ALL.iter().filter_map(|p| t.bench.item(*p)) {
                if item.mods.contains(&m.id) {
                    with.push(t.score);
                } else if item.mods.is_empty() && Item::can_fit(item, &loaded, m).is_ok() {
                    without.push(t.score);
                }
            }
        }
        let mean = |v: &[f64]| v.iter().sum::<f64>() / v.len().max(1) as f64;
        let error = |v: &[f64]| (v.iter().map(|s| (s - mean(v)).powi(2)).sum::<f64>()).sqrt() / v.len().max(1) as f64;
        let (adds, give) = (mean(&with) - mean(&without), error(&with).hypot(error(&without)));
        println!("{:<18}{:>6}{:>8.0}{:>9.1} ±{give:.1}{}", m.id, with.len(), mean(&with), adds, if adds < -1.5 * give { "!" } else { "" });
    }
}
