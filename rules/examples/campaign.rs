//! Plays whole games automatically, from the first area to the last, and says how each area
//! went. The mech, the spares and the cores carry over from one run to the next, as they do
//! in the garage.
//!
//!     cargo run --release --example campaign -- <how many> [expert|careful|clumsy]

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::{Arc, Mutex};

use rules::{Content, Garage, Upgrade, planner};

/// Runs in one game before giving up on it.
const PATIENCE: usize = 60;

#[derive(Default, Clone)]
struct Tally {
    tries: u32,
    won: u32,
    /// Tries it took to clear it the first time.
    first: Vec<u32>,
    reached: [u32; 4],
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let count: u64 = args.first().and_then(|a| a.parse().ok()).unwrap_or(24);
    let has = |word: &str| args.iter().any(|a| a == word);
    let player = if has("clumsy") { planner::CLUMSY } else if has("expert") { planner::EXPERT } else if has("careful") { planner::CAREFUL } else { planner::ORDINARY };
    let content = Arc::new(Content::load(Path::new("game/content")).expect("good scripts"));
    let all = Mutex::new((BTreeMap::<String, Tally>::new(), Vec::new()));
    let threads = std::thread::available_parallelism().map_or(4, |n| (n.get() - 2).max(1)) as u64;
    let began = std::time::Instant::now();
    std::thread::scope(|scope| {
        for t in 0..threads {
            let (content, all) = (&content, &all);
            scope.spawn(move || {
                for game in (t..count).step_by(threads as usize) {
                    let (seen, runs, done) = play(content, game, player);
                    let mut all = all.lock().expect("no panics");
                    all.1.push((runs, done));
                    for (id, t) in seen {
                        let sum = all.0.entry(id).or_default();
                        sum.tries += t.tries;
                        sum.won += t.won;
                        sum.first.extend(t.first);
                        (0..4).for_each(|i| sum.reached[i] += t.reached[i]);
                    }
                }
            });
        }
    });
    let (seen, games) = all.into_inner().expect("no panics");
    let finished = games.iter().filter(|g| g.1).count();
    let runs = games.iter().map(|g| g.0).sum::<usize>() as f64 / games.len() as f64;
    println!("{} games, {finished} finished, {runs:.0} runs each, {:.1} s", games.len(), began.elapsed().as_secs_f64());
    println!("{:<16}{:>7}{:>7}{:>12}{:>14}   maps reached", "area", "danger", "tries", "won", "tries to win");
    for area in &content.areas {
        let Some(t) = seen.get(&area.id) else { continue };
        let first = t.first.iter().sum::<u32>() as f64 / (t.first.len() as f64).max(1.0);
        let reached = t.reached.map(|n| format!("{:>4.0}%", 100.0 * f64::from(n) / f64::from(t.tries))).join(" ");
        println!("{:<16}{:>7}{:>7}{:>11.0}%{first:>14.1}   {reached}", area.id, area.danger, t.tries, 100.0 * f64::from(t.won) / f64::from(t.tries));
    }
}

/// One game: the least dangerous area that's open and hasn't been cleared, over and over.
fn play(content: &Arc<Content>, game: u64, player: planner::Player) -> (BTreeMap<String, Tally>, usize, bool) {
    let mut garage = Garage::new(content);
    let mut seen = BTreeMap::<String, Tally>::new();
    for run in 0..PATIENCE {
        let left = content.areas.iter().filter(|a| garage.cleared(&a.id) == 0 && garage.open(content, a));
        // Three failures in a row, and it goes and does something else for a while.
        let stuck = |id: &str| seen.get(id).map_or(0, |t| t.tries / 3);
        let Some(area) = left.min_by_key(|a| (stuck(&a.id), a.danger)) else { return (seen, run, true) };
        for upgrade in [Upgrade::Stores, Upgrade::Van, Upgrade::Lathe] {
            let _ = garage.build(upgrade);
        }
        let mut going = garage.set_out(content, &area.id, game * 1000 + run as u64).expect("the mech is whole");
        let report = planner::play_run(&mut going, player, |_| {});
        garage.welcome(content, &going);
        let t = seen.entry(area.id.clone()).or_default();
        t.tries += 1;
        report.maps.iter().enumerate().for_each(|(i, _)| t.reached[i] += 1);
        if report.won {
            t.won += 1;
            t.first.push(t.tries);
        }
    }
    (seen, PATIENCE, false)
}
