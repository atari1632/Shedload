use std::path::Path;
use std::sync::LazyLock;

use super::*;
use crate::rng::Rng;
use crate::{Choice, Dial, garage_text, read_garage};

static CONTENT: LazyLock<Arc<Content>> =
    LazyLock::new(|| Arc::new(Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../game/content")).expect("good scripts")));

fn rich() -> Garage {
    let mut g = Garage::new(&CONTENT);
    g.cores = 500;
    g.known = vec!["autoloader".into(), "heat_sink".into(), "sawn_off".into()];
    g.set_loose();
    g
}

#[test]
fn unlocking_and_building_cost_cores() {
    let mut g = Garage::new(&CONTENT);
    assert!(g.fit(&CONTENT, Part::Left, "mortar").is_err(), "not unlocked");
    assert!(g.unlock(&CONTENT, Kind::Weapon, "mortar").is_err(), "no cores");
    let cost = CONTENT.find_weapon("mortar").unwrap().make.unlock;
    g.cores = cost;
    g.unlock(&CONTENT, Kind::Weapon, "mortar").unwrap();
    assert_eq!(g.cores, 0);
    g.fit(&CONTENT, Part::Left, "mortar").unwrap();
    let mut g = rich();
    for upgrade in Upgrade::ALL {
        while g.cost(upgrade).is_some() {
            g.build(upgrade).unwrap();
        }
        assert_eq!(g.level(upgrade) as usize, upgrade.costs().len());
    }
    let run = g.set_out(&CONTENT, "overgrown_war", 1).unwrap();
    assert_eq!((run.scrap, run.bench.body.points), (30, 2));
}

#[test]
fn a_part_remembers_how_it_was_tuned() {
    let mut g = rich();
    g.tinker(&CONTENT, Tinker::Turn { part: Part::Right, dial: Dial::Range, by: -1 }).unwrap();
    let tuned = g.bench.right.clone();
    g.fit(&CONTENT, Part::Right, "chainsaw").unwrap();
    g.fit(&CONTENT, Part::Right, "").unwrap();
    assert!(g.bench.right.is_none());
    g.fit(&CONTENT, Part::Right, "laser").unwrap();
    assert_eq!(g.bench.right, tuned);
    assert!(g.fit(&CONTENT, Part::Body, "").is_err());
}

#[test]
fn the_rack_limits_how_many_mods_set_out() {
    let mut g = rich();
    let add = |g: &mut Garage, part, id: &str| {
        let from = g.bench.mods.iter().position(|m| m == id).unwrap();
        g.tinker(&CONTENT, Tinker::AddMod { part, from })
    };
    assert!(add(&mut g, Part::Body, "heat_sink").is_err());
    g.build(Upgrade::ModRack).unwrap();
    add(&mut g, Part::Body, "heat_sink").unwrap();
    assert!(add(&mut g, Part::Left, "sawn_off").is_err());
    let run = g.set_out(&CONTENT, "overgrown_war", 1).unwrap();
    assert_eq!(run.held_mods(), vec!["heat_sink".to_string()], "the loose ones stay at home");
    g.fit(&CONTENT, Part::Body, "scout").unwrap();
    assert_eq!((g.fitted(), g.bench.mods.len()), (0, 3), "it comes off with the body");
}

#[test]
fn blueprints_bring_a_mech_back() {
    let mut g = rich();
    g.tinker(&CONTENT, Tinker::Turn { part: Part::Body, dial: Dial::Armour, by: -1 }).unwrap();
    g.keep("  Glass  ").unwrap();
    let kept = g.bench.clone();
    g.fit(&CONTENT, Part::Chassis, "tracks").unwrap();
    g.tinker(&CONTENT, Tinker::Swap).unwrap();
    g.keep("Tank").unwrap();
    g.follow(0).unwrap();
    assert_eq!(g.bench, kept);
    assert_eq!(g.blueprints[0].name, "Glass");
    g.keep("Tank").unwrap();
    assert_eq!((g.blueprints.len(), &g.blueprints[1].bench.chassis.id), (2, &"legs".to_string()));
    g.discard(0).unwrap();
    assert!(g.follow(1).is_err());
    assert!(g.keep(" ").is_err());
}

#[test]
fn a_run_comes_home_once() {
    let mut g = Garage::new(&CONTENT);
    let mut run = g.set_out(&CONTENT, "overgrown_war", 4).unwrap();
    assert_eq!(g.welcome(&CONTENT, &run), Homecoming::default(), "it isn't over");
    run.finished = 2;
    run.bench.mods = vec!["autoloader".into()];
    run.trophies = vec!["mortar".into()];
    run.choose(Choice::GiveUp).unwrap();
    let home = g.welcome(&CONTENT, &run);
    assert_eq!((home.cores, home.mods.len(), home.weapons.len()), (5, 1, 0), "trophies are only for winning");
    assert_eq!((g.cores, g.runs, g.won), (5, 1, 0));
    assert_eq!(g.welcome(&CONTENT, &run), Homecoming::default());
    assert_eq!(g.cores, 5);
}

#[test]
fn a_garage_is_saved_whole() {
    let mut rng = Rng::new(11);
    let mut g = rich();
    for round in 0..400 {
        let part = Part::ALL[rng.below(4)];
        let _ = match rng.below(9) {
            0 => {
                let ids = CONTENT.ids(part.kind());
                g.fit(&CONTENT, part, ids[rng.below(ids.len())])
            }
            1 => g.keep(["One", "Two two", "Three"][rng.below(3)]),
            2 if round > 100 => g.build(Upgrade::ALL[rng.below(3)]),
            3 => g.tinker(&CONTENT, Tinker::AddMod { part, from: rng.below(3) }),
            4 => g.unlock(&CONTENT, Kind::Weapon, "mortar"),
            5 if !g.blueprints.is_empty() => g.follow(rng.below(g.blueprints.len())),
            _ => g.tinker(&CONTENT, Tinker::Turn { part, dial: Dial::ALL[rng.below(11)], by: if rng.below(2) == 0 { 1 } else { -1 } }),
        };
        assert_eq!(read_garage(&CONTENT, &garage_text(&g)).unwrap(), g, "round {round}");
        assert!(g.fitted() <= g.rack());
    }
}

/// Someone may edit the scripts between two sessions, and a save mustn't be lost for it.
#[test]
fn a_garage_survives_a_change_of_scripts() {
    let mut g = rich();
    g.build(Upgrade::ModRack).unwrap();
    g.tinker(&CONTENT, Tinker::AddMod { part: Part::Left, from: 0 }).unwrap();
    for _ in 0..3 {
        g.tinker(&CONTENT, Tinker::Turn { part: Part::Right, dial: Dial::Range, by: -1 }).unwrap();
    }
    g.tinker(&CONTENT, Tinker::Turn { part: Part::Right, dial: Dial::Firepower, by: 1 }).unwrap();
    g.keep("Mine").unwrap();
    let text = garage_text(&g);
    let mut changed = (**CONTENT).clone();
    changed.mods.retain(|m| m.id != "autoloader");
    changed.weapons.retain(|w| w.id != "shotgun");
    changed.weapons.iter_mut().filter(|w| w.id == "laser").for_each(|w| w.make.dials.iter_mut().for_each(|d| d.price *= 4));
    let back = read_garage(&changed, &text).unwrap();
    assert_eq!((back.bench.left.as_ref(), back.blueprints.len(), back.cores), (None, 1, g.cores));
    assert_eq!(back.known.len(), 2);
    for item in Part::ALL.iter().filter_map(|p| back.bench.item(*p)) {
        assert!(item.spare(&changed) >= 0);
    }
}
