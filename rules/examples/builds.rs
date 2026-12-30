//! Tries many mechs, built at random, and says what each component is worth. Flags whatever
//! seems always or never worth fitting.
//!
//!     cargo run --release --example builds -- <how many> [clumsy]
//!
//! A battle's score is 100 for winning, less 1 for each 5 points of armour lost. What a
//! component is worth comes from a straight-line fit over every mech, so it's how much the
//! score changes with everything else the same, against the middle of those in its place.

use std::path::Path;
use std::sync::{Arc, Mutex};

use rules::{Battle, Bench, Content, Part, Place, Rng, any_mech, planner};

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
    // Every mech has one from each place, so only the differences within a place mean
    // anything. That's what this is the error of.
    let errors = (0..n).map(|i| (spread / rows.iter().map(|r| r.0[i]).sum::<f64>().max(1.0)).sqrt()).collect();
    (weights, errors)
}

struct Tried {
    seed: u64,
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
                    let bench = any_mech(&content, &mut Rng::new(seed ^ 0xD1A1));
                    let mission = &content.missions[seed as usize % content.missions.len()];
                    let report = planner::play(Battle::new(&content, mission, bench.rig(&content), seed), player, |_, _, _| {});
                    let score = if report.won { 100.0 } else { 0.0 } - 0.2 * f64::from(report.lost.iter().sum::<i32>());
                    tried.lock().expect("no panics").push(Tried { seed, bench, score });
                }
            });
        }
    });
    let mut tried = tried.into_inner().expect("no panics");
    tried.sort_by_key(|t| t.seed);
    let mean = tried.iter().map(|t| t.score).sum::<f64>() / tried.len() as f64;
    let all = &loaded.components;
    let rows: Vec<(Vec<f64>, f64)> = tried
        .iter()
        .map(|t| {
            let mut x = vec![0.0; all.len()];
            for id in Part::ALL.iter().filter_map(|p| t.bench.item(*p)).flat_map(|i| i.pieces()) {
                x[all.iter().position(|c| c.id == *id).expect("a component that exists")] += 1.0;
            }
            (x, t.score - mean)
        })
        .collect();
    let (worth, errors) = fit(&rows);
    println!("{} battles, scoring {mean:.0} on average. + marks what seems too good, and - too bad.\n", tried.len());
    for place in Place::ALL {
        let mut here: Vec<usize> = (0..all.len()).filter(|i| all[*i].place == place).collect();
        here.sort_by(|a, b| worth[*b].total_cmp(&worth[*a]));
        let middle = worth[here[here.len() / 2]];
        println!("{}", place.id());
        for i in here {
            let (by, error) = (worth[i] - middle, errors[i]);
            let odd = by.abs() > 10.0 && by.abs() > 2.5 * error;
            let count = rows.iter().filter(|r| r.0[i] > 0.0).count();
            println!("  {:<20}{count:>6}{by:>8.1} ±{error:.1} {}{}", all[i].id, if !odd { "" } else if by > 0.0 { "+" } else { "-" }, if all[i].plain { " (plain)" } else { "" });
        }
    }
}
