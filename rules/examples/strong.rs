//! Takes good mechs, of the kind a person ends up with, through every map of every area. Says
//! how often each wins, what it costs them, and how many enemies never get to do anything.
//!
//! The automatic players build badly, so how often they win says little about somebody who
//! doesn't. This is for finding an area that one mech walks through, or that none can.
//!
//!     cargo run --release --example strong -- [battles for each map] [area] [mech] [expert|careful]

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};

use rules::{Action, Battle, Bench, Content, Event, MECH, PARTS, Rig, planner};

/// A name, then the chassis, the body, the left weapon, the right one and the roof.
type Kit = (&'static str, [&'static str; 5]);

/// Each is good at something, and none at everything.
const KITS: [Kit; 7] = [
    // Two long guns that go through people. Belongs to somebody who found the game too easy.
    (
        "rifles",
        [
            "crawler,rubber_links,tractor,hydraulic_springs",
            "van,bare_frame,fan,car_battery",
            "autocannon,tungsten,twin_light_barrel,40_mm,belt,fixed_mount,sleeve_adapter",
            "long_rifle,armour_piercing,twin_light_barrel,40_mm,long_magazine,fixed_mount,sleeve_adapter",
            "",
        ],
    ),
    // Shells over everything, for crowds.
    (
        "shells",
        [
            "crawler,wide_links,tractor,coil_springs",
            "hauler,welded_plate,big_radiator,car_battery",
            "mortar,cluster,standard_barrel,57_mm,hopper,swivel_mount",
            "mortar,cluster,standard_barrel,57_mm,hopper,fixed_mount",
            "",
        ],
    ),
    // Fire and acid close up, with plenty of armour.
    (
        "sprays",
        [
            "crawler,steel_links,diesel,coil_springs",
            "bulwark,heavy_plate,water_loop,alternator",
            "flamethrower,fuel_gel,fan_nozzle,pressure_tank,fixed_mount",
            "acid_sprayer,strong_acid,long_lance,pressure_tank,swivel_mount",
            "",
        ],
    ),
    // Beams and lightning, and the power for them.
    (
        "beams",
        [
            "four_legs,pads,diesel,coil_springs",
            "hauler,tin_sheet,big_radiator,twin_generator",
            "laser,white_crystal,long_focus,battery,swivel_mount",
            "pulse_gun,red_crystal,plain_lens,battery,fixed_mount",
            "",
        ],
    ),
    // Quick, light, over water, and in everybody's face.
    (
        "hover",
        [
            "hover_skirt,turbine",
            "skeleton,tin_sheet,fan,alternator,jump_jets",
            "rotary_gun,ball,carbine_barrel,20_mm,belt,swivel_mount",
            "scattergun,ball,choked_barrel,40_mm,drum,fixed_mount",
            "",
        ],
    ),
    // Tracks, a saw and something heavy.
    (
        "blades",
        [
            "quad_tracks,wide_links,twin_diesel,coil_springs",
            "hauler,heavy_plate,water_loop,generator,turbo",
            "chainsaw,ripper_chain,motor,swivel_mount",
            "pile_driver,tungsten_spike,motor,fixed_mount",
            "",
        ],
    ),
    // What everybody starts with.
    ("first mech", ["strider", "hauler", "autocannon", "scattergun", ""]),
];

#[derive(Default, Clone)]
struct Tally {
    battles: f64,
    won: f64,
    turns: f64,
    /// Armour lost, in percent of what it had.
    lost: f64,
    /// Battles in which nothing touched it.
    clean: f64,
    killed: f64,
    /// Enemies that had all their armour when the shot that finished them was fired.
    one_shot: f64,
    /// Enemies that never got an attack off.
    idle: f64,
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let each: u64 = args.iter().find_map(|a| a.parse().ok()).unwrap_or(40);
    let has = |word: &str| args.iter().any(|a| a == word);
    let player = if has("expert") { planner::EXPERT } else if has("careful") { planner::CAREFUL } else { planner::ORDINARY };
    let content = Arc::new(Content::load(Path::new("game/content")).expect("good scripts"));
    let areas: Vec<usize> = (0..content.areas.len()).filter(|a| !content.areas.iter().any(|a| has(&a.id)) || has(&content.areas[*a].id)).collect();
    let kits: Vec<&Kit> = KITS.iter().filter(|k| !KITS.iter().any(|k| has(k.0)) || has(k.0)).collect();
    let mut jobs = Vec::new();
    for seed in 0..each {
        for area in &areas {
            for map in &content.areas[*area].maps {
                jobs.extend((0..kits.len()).map(|kit| (*area, *map, kit, seed)));
            }
        }
    }
    for (name, parts) in &kits {
        let rig = rig(&content, name, parts);
        println!("{name}: speed {}, {} armour, {}", rig.speed(), rig.armour().iter().sum::<i32>(), format_args!("weighs {} and carries {}, cooling {}", rig.weight(), rig.chassis.capacity, rig.cooling()));
    }
    let tallies: Mutex<BTreeMap<(usize, usize), Tally>> = Mutex::default();
    let next = AtomicUsize::new(0);
    let began = std::time::Instant::now();
    std::thread::scope(|scope| {
        for _ in 0..std::thread::available_parallelism().map_or(4, |n| (n.get() - 2).max(1)) {
            scope.spawn(|| {
                // Each thread has its own, or they'd wait for each other to count copies.
                let content = Arc::new((*content).clone());
                while let Some((area, map, kit, seed)) = jobs.get(next.fetch_add(1, Ordering::Relaxed)).copied() {
                    let battle = Battle::new(&content, &content.missions[map], rig(&content, kits[kit].0, &kits[kit].1), seed * 977 + map as u64);
                    let one = fight(battle, player);
                    let mut all = tallies.lock().expect("no panics");
                    for key in [(area, kit), (area, usize::MAX)] {
                        let t = all.entry(key).or_default();
                        t.battles += one.battles;
                        t.won += one.won;
                        t.turns += one.turns;
                        t.lost += one.lost;
                        t.clean += one.clean;
                        t.killed += one.killed;
                        t.one_shot += one.one_shot;
                        t.idle += one.idle;
                    }
                }
            });
        }
    });
    let all = tallies.into_inner().expect("no panics");
    println!("{:<16}{:<12}{:>6}{:>7}{:>7}{:>11}{:>10}{:>13}", "area", "mech", "won", "turns", "lost", "untouched", "one shot", "never acted");
    for ((area, kit), t) in &all {
        let of = |n: f64, all: f64| 100.0 * n / all.max(1.0);
        println!(
            "{:<16}{:<12}{:>5.0}%{:>7.1}{:>6.0}%{:>10.0}%{:>9.0}%{:>12.0}%",
            content.areas[*area].id,
            kits.get(*kit).map_or("all of them", |k| k.0),
            of(t.won, t.battles),
            t.turns / t.battles,
            t.lost / t.battles,
            of(t.clean, t.battles),
            of(t.one_shot, t.killed),
            of(t.idle, t.killed),
        );
    }
    println!("{:.1} s", began.elapsed().as_secs_f64());
}

fn rig(content: &Content, name: &str, parts: &[&str; 5]) -> Rig {
    let parts = parts.map(|p| p.split(',').filter(|p| !p.is_empty()).collect::<Vec<_>>());
    Bench::new(content, &parts[0], &parts[1], [&parts[2], &parts[3], &parts[4]]).unwrap_or_else(|e| panic!("{name}: {e}")).rig(content)
}

fn fight(battle: Battle, player: planner::Player) -> Tally {
    let full: i32 = battle.mech().map_or(1, |m| m.armour.iter().sum());
    let mut t = Tally { battles: 1.0, ..Tally::default() };
    // Who has done something, and who has been hurt before the choice being looked at.
    let mut acted = BTreeSet::new();
    let mut hurt: BTreeSet<u32> = BTreeSet::new();
    let report = planner::play(battle, player, |_, action, events| {
        let before = hurt.clone();
        for e in events {
            match e {
                Event::Fired { unit, .. } => _ = acted.insert(*unit),
                Event::Hit { unit, .. } | Event::Popped { unit, .. } => _ = hurt.insert(*unit),
                Event::Destroyed { unit, .. } if *unit != MECH => {
                    t.killed += 1.0;
                    t.one_shot += f64::from(u8::from(matches!(action, Action::Fire { .. }) && !before.contains(unit)));
                    t.idle += f64::from(u8::from(!acted.contains(unit)));
                }
                _ => {}
            }
        }
    });
    let lost: i32 = report.lost[..PARTS].iter().sum();
    t.won = f64::from(u8::from(report.won));
    t.turns = f64::from(report.turns);
    t.lost = 100.0 * f64::from(lost) / f64::from(full);
    t.clean = f64::from(u8::from(lost == 0));
    t
}
