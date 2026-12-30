use std::path::Path;
use std::sync::LazyLock;

use super::*;
use crate::rng::Rng;

static CONTENT: LazyLock<Content> = LazyLock::new(|| Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../game/content")).expect("good scripts"));

fn every_part() -> Vec<Item> {
    Kind::ALL.into_iter().flat_map(|k| CONTENT.ids(k).into_iter().map(move |id| Item::new(k, id))).collect()
}

#[test]
fn turning_one_dial_down_pays_for_another_up() {
    let mut gun = Item::new(Kind::Weapon, "autocannon");
    assert!(gun.turn(&CONTENT, Dial::Firepower, 1).is_err(), "nothing to pay with");
    for _ in 0..3 {
        gun.turn(&CONTENT, Dial::Range, -1).unwrap();
    }
    assert_eq!(gun.spare(&CONTENT), 3);
    assert!(gun.turn(&CONTENT, Dial::Range, -1).is_err(), "3 steps is the most");
    gun.turn(&CONTENT, Dial::Firepower, 1).unwrap();
    assert_eq!(gun.spare(&CONTENT), 0);
    let (made, plain) = (gun.weapon(&CONTENT), CONTENT.find_weapon("autocannon").unwrap());
    assert_eq!((made.attack.damage, made.attack.reach), (plain.attack.damage + 1, plain.attack.reach - 3));
    assert!(gun.turn(&CONTENT, Dial::Range, 1).is_err(), "it's been spent");
}

#[test]
fn up_is_better_even_when_less_is() {
    let mut gun = Item::new(Kind::Weapon, "laser");
    gun.points = 20;
    let plain = gun.weapon(&CONTENT);
    for dial in [Dial::Heat, Dial::Weight] {
        gun.turn(&CONTENT, dial, 1).unwrap();
    }
    let made = gun.weapon(&CONTENT);
    assert_eq!((made.heat, made.weight), (plain.heat - 1, plain.weight - 1));
    assert!(gun.turn(&CONTENT, Dial::Reload, 1).is_err(), "it already fires every turn");
}

/// However the dials are turned, nothing ends up overspent, or past what a dial allows,
/// and no step is paid for that does nothing.
#[test]
fn no_tuning_beats_its_budget() {
    let mut rng = Rng::new(7);
    for plain in every_part() {
        for points in [0, 0, 1, 3] {
            let mut item = Item { points, ..plain.clone() };
            for _ in 0..3000 {
                let dial = Dial::ALL[rng.below(11)];
                let before = item.stat(&CONTENT, dial);
                let by = if rng.below(2) == 0 { 1 } else { -1 };
                let was = item.clone();
                if item.turn(&CONTENT, dial, by).is_ok() {
                    let after = item.stat(&CONTENT, dial);
                    assert!((after - before) * if dial.less_is_better() { -by } else { by } > 0, "{dial:?} on {}", item.id);
                } else {
                    assert_eq!(item, was);
                }
                assert!(item.spare(&CONTENT) >= 0);
                assert!(item.dials.iter().all(|d| i32::from(*d).abs() <= MOST));
                assert!(item.full(&CONTENT) > 0);
            }
        }
    }
}

#[test]
fn every_dial_can_be_turned_both_ways_or_says_why() {
    for plain in every_part() {
        let make = plain.make(&CONTENT);
        assert!(make.dials.len() >= 3, "{} has too little to tinker with", plain.id);
        for spec in &make.dials {
            let mut item = Item { points: 100, ..plain.clone() };
            let ways = [1, -1].map(|by| item.turn(&CONTENT, spec.dial, by).is_ok());
            assert!(ways.contains(&true), "{:?} on {} doesn't turn at all", spec.dial, plain.id);
        }
    }
}

#[test]
fn mods_only_go_where_they_fit() {
    let mut bench = Bench::new("legs", "hauler", "shotgun", "laser");
    bench.mods = ["sawn_off", "spiked_hubs", "heat_sink", "shock_plate", "autoloader", "swivel_mount"].map(String::from).to_vec();
    let add = |bench: &mut Bench, part, id: &str| {
        let from = bench.mods.iter().position(|m| m == id).unwrap();
        bench.tinker(&CONTENT, Tinker::AddMod { part, from })
    };
    assert!(add(&mut bench, Part::Right, "sawn_off").is_err(), "a laser isn't a cone");
    assert!(add(&mut bench, Part::Chassis, "spiked_hubs").is_err(), "legs have no hubs");
    assert!(add(&mut bench, Part::Left, "heat_sink").is_err());
    add(&mut bench, Part::Left, "sawn_off").unwrap();
    add(&mut bench, Part::Left, "autoloader").unwrap();
    assert!(add(&mut bench, Part::Left, "swivel_mount").is_err(), "both slots are full");
    let (made, plain) = (bench.rig(&CONTENT).left.unwrap(), CONTENT.find_weapon("shotgun").unwrap().clone());
    assert_eq!((made.attack.damage, made.attack.reach, made.reload), (plain.attack.damage + 2, plain.attack.reach - 1, plain.reload + 1));
    assert!(made.double);
    bench.tinker(&CONTENT, Tinker::TakeMod { part: Part::Left, at: 0 }).unwrap();
    assert!(bench.mods.contains(&"sawn_off".to_string()));
}

#[test]
fn swapping_parts_loses_nothing() {
    let mut bench = Bench::new("legs", "hauler", "shotgun", "laser");
    bench.stash = vec![Item::new(Kind::Weapon, "chainsaw"), Item::new(Kind::Chassis, "tracks")];
    bench.mods = vec!["autoloader".into()];
    let mut rng = Rng::new(3);
    let count = |b: &Bench| {
        let fitted = Part::ALL.iter().filter_map(|p| b.item(*p));
        let all: Vec<&Item> = fitted.chain(&b.stash).collect();
        let mut ids: Vec<&str> = all.iter().map(|i| i.id.as_str()).collect();
        ids.sort_unstable();
        (ids.join(" "), b.mods.len() + all.iter().map(|i| i.mods.len()).sum::<usize>())
    };
    let before = count(&bench);
    for _ in 0..3000 {
        let part = Part::ALL[rng.below(4)];
        let _ = bench.tinker(&CONTENT, match rng.below(6) {
            0 => Tinker::Fit { part, from: rng.below(5) },
            1 => Tinker::Strip { part },
            2 => Tinker::Swap,
            3 => Tinker::AddMod { part, from: rng.below(2) },
            4 => Tinker::TakeMod { part, at: rng.below(2) },
            _ => Tinker::Turn { part, dial: Dial::ALL[rng.below(11)], by: if rng.below(2) == 0 { 1 } else { -1 } },
        });
        assert_eq!(count(&bench), before);
    }
}

#[test]
fn tuning_a_damaged_part_never_wrecks_or_repairs_it() {
    let mut body = Item { damage: 13, ..Item::new(Kind::Body, "hauler") };
    assert_eq!(body.left(&CONTENT), 1);
    body.turn(&CONTENT, Dial::Armour, -1).unwrap();
    assert_eq!(body.left(&CONTENT), 1);
    body.wrecked = true;
    assert_eq!(body.left(&CONTENT), 0);
}
