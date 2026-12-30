use std::path::Path;
use std::sync::{Arc, LazyLock};

use super::*;
use crate::map::Tile;

static CONTENT: LazyLock<Arc<Content>> =
    LazyLock::new(|| Arc::new(Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../game/content")).expect("good scripts")));

/// `.` grass, `=` road, `m` mud, `~` water, `T` tree, `R` rock, `s` scrub, `^` high, `/` ramp.
fn map(rows: &[&str]) -> Map {
    let mut map = Map::new(rows[0].len() as i32, rows.len() as i32);
    for (y, row) in rows.iter().enumerate() {
        for (x, c) in row.chars().enumerate() {
            let feature = |feature| Tile { feature, ..Tile::GRASS };
            let tile = match c {
                '=' => Tile::on(Ground::Road),
                'm' => Tile::on(Ground::Mud),
                '~' => Tile::on(Ground::Water),
                'T' => feature(Feature::Tree),
                'R' => feature(Feature::Rock),
                's' => feature(Feature::Scrub),
                '^' => Tile { high: true, ..Tile::GRASS },
                '/' => Tile { ramp: true, ..Tile::GRASS },
                _ => Tile::GRASS,
            };
            map.set(Cell::new(x as i32, y as i32), tile);
        }
    }
    map
}

fn at(x: i32, y: i32) -> Cell {
    Cell::new(x, y)
}

/// A battle on a drawn map, with enemies who are all awake but have no threats yet.
fn battle(rows: &[&str], rig: [&str; 4], start: Cell, foes: &[(&str, Cell)]) -> Battle {
    let mut mission = CONTENT.find_mission("cross").expect("a mission").clone();
    mission.alarm = 1000;
    let rig = CONTENT.rig(rig[0], rig[1], rig[2], rig[3]).expect("good parts");
    let mut b = Battle::on(&CONTENT, map(rows), rig, start, Vec::new(), &mission, Rng::new(1));
    for (id, cell) in foes {
        let foe = CONTENT.foes.iter().position(|f| f.id == *id).expect("an enemy");
        let id = b.place(foe, 0, *cell);
        b.unit_mut(id).unwrap().awake = true;
    }
    b
}

fn threaten(b: &mut Battle, id: u32, source: Source, aim: Aim) {
    b.unit_mut(id).unwrap().threats[0] = Some(Threat { source, aim });
}

const OPEN: [&str; 5] = ["............"; 5];
const LEFT: Side = Side::Left;
const RIGHT: Side = Side::Right;

fn way(d: Dir) -> Aim {
    Aim::Way(d)
}

// ---- Moving ----

#[test]
fn each_chassis_crosses_ground_its_own_way() {
    let rows = ["...m..s..^..", "............"];
    let cost = |drive, from: (i32, i32), to: (i32, i32)| map(&rows).cost(drive, 0, at(from.0, from.1), at(to.0, to.1));
    for (drive, mud, scrub, climb, drop) in [
        (Drive::Wheels, Some(3), None, None, None),
        (Drive::Tracks, Some(1), Some(1), None, None),
        (Drive::Legs, Some(2), Some(2), Some(2), Some(1)),
    ] {
        assert_eq!(cost(drive, (2, 0), (3, 0)), mud, "{drive:?} in mud");
        assert_eq!(cost(drive, (5, 0), (6, 0)), scrub, "{drive:?} over scrub");
        assert_eq!(cost(drive, (8, 0), (9, 0)), climb, "{drive:?} up a ledge");
        assert_eq!(cost(drive, (9, 0), (10, 0)), drop, "{drive:?} down a ledge");
    }
}

#[test]
fn a_ramp_takes_anything_up() {
    let m = map(&["./^^"]);
    for drive in [Drive::Wheels, Drive::Tracks, Drive::Legs] {
        assert_eq!(m.cost(drive, 0, at(1, 0), at(2, 0)), Some(1));
        assert_eq!(m.cost(drive, 0, at(2, 0), at(1, 0)), Some(1));
    }
}

#[test]
fn tracks_pay_to_turn_and_reverse_for_nothing() {
    let b = battle(&OPEN, ["tracks", "scout", "", ""], at(5, 2), &[]);
    let reach = b.reach().unwrap();
    assert_eq!(reach.cost(at(3, 2), Dir::East), Some(2), "backwards");
    assert_eq!(reach.cost(at(5, 3), Dir::South), Some(2), "turn, then go");
    assert_eq!(reach.cost(at(5, 2), Dir::West), Some(2), "right round");
}

#[test]
fn legs_turn_for_nothing_and_wheels_turn_as_they_go() {
    let legs = battle(&OPEN, ["legs", "scout", "", ""], at(5, 2), &[]).reach().unwrap();
    assert!(Dir::ALL.iter().all(|d| legs.cost(at(6, 2), *d) == Some(1)));
    let wheels = battle(&OPEN, ["wheels", "scout", "", ""], at(5, 2), &[]).reach().unwrap();
    assert_eq!(wheels.cost(at(6, 3), Dir::South), Some(2));
    assert_eq!(wheels.cost(at(4, 2), Dir::West), Some(2), "it can't reverse");
}

#[test]
fn wheels_go_further_from_road() {
    let on = battle(&["=...", "...."], ["wheels", "scout", "", ""], at(0, 0), &[]);
    let off = battle(&["=...", "...."], ["wheels", "scout", "", ""], at(0, 1), &[]);
    assert_eq!((on.moves, off.moves), (7, 5));
}

#[test]
fn weight_costs_speed() {
    let speed = |rig: [&str; 4]| CONTENT.rig(rig[0], rig[1], rig[2], rig[3]).unwrap().speed();
    assert_eq!(speed(["wheels", "scout", "laser", "harpoon"]), 5, "7 of 8");
    assert_eq!(speed(["wheels", "bulwark", "autocannon", "mortar"]), 1, "17 of 8, and never less than 1");
    assert_eq!(speed(["tracks", "bulwark", "autocannon", "harpoon"]), 3, "15 of 15");
}

#[test]
fn a_wrecked_chassis_can_still_crawl_through_mud() {
    let mut b = battle(&[".mm.", "~~~~"], ["wheels", "scout", "", ""], at(0, 0), &[]);
    b.units[0].armour[Part::Chassis as usize] = 0;
    b.act(Action::EndTurn).unwrap();
    assert_eq!(b.moves, 1);
    b.act(Action::Move { to: at(1, 0), facing: Dir::East }).expect("one hard step");
    assert_eq!(b.moves, 0);
}

#[test]
fn tracks_crush_scrub() {
    let mut b = battle(&["..s...."], ["tracks", "scout", "", ""], at(1, 0), &[]);
    let events = b.act(Action::Move { to: at(3, 0), facing: Dir::East }).unwrap();
    assert!(events.contains(&Event::Crushed { cell: at(2, 0) }));
    assert_eq!(b.map.tile(at(2, 0)).feature, Feature::Clear);
}

// ---- What a hit strikes ----

#[test]
fn facing_decides_which_part_is_struck() {
    let b = battle(&OPEN, ["legs", "hauler", "laser", "shotgun"], at(5, 2), &[]);
    let mech = *b.mech().unwrap();
    for (from, part) in [(Dir::East, Part::Body), (Dir::North, Part::Left), (Dir::South, Part::Right), (Dir::West, Part::Chassis)] {
        assert_eq!(b.struck(&mech, Some(from)), part, "from {from:?}");
    }
    assert_eq!(b.struck(&mech, None), Part::Body, "from above");
}

#[test]
fn a_wrecked_or_missing_weapon_is_a_hole_in_the_cover() {
    let mut b = battle(&OPEN, ["legs", "hauler", "laser", ""], at(5, 2), &[]);
    assert_eq!(b.struck(&b.units[0], Some(Dir::South)), Part::Body);
    b.units[0].armour[Part::Left as usize] = 0;
    assert_eq!(b.struck(&b.units[0], Some(Dir::North)), Part::Body);
}

#[test]
fn damage_past_a_parts_armour_is_lost() {
    let mut b = battle(&OPEN, ["legs", "hauler", "laser", ""], at(5, 2), &[]);
    b.hurt(MECH, 50, Some(Dir::North));
    assert_eq!(b.units[0].armour, [14, 8, 0, 0]);
}

#[test]
fn losing_the_body_loses_the_battle() {
    let mut b = battle(&OPEN, ["legs", "scout", "", ""], at(5, 2), &[("sentry_gun", at(9, 2))]);
    b.units[0].armour[0] = 3;
    threaten(&mut b, 1, Source::Own, way(Dir::West));
    let events = b.act(Action::EndTurn).unwrap();
    assert_eq!(b.ended, Some(Outcome::Lost));
    assert_eq!(events.last(), Some(&Event::Ended(Outcome::Lost)));
    assert_eq!(b.act(Action::EndTurn), Err(Refused::Over));
}

// ---- Weapons ----

#[test]
fn a_weapon_reaches_ahead_and_to_its_own_side() {
    let b = battle(&OPEN, ["legs", "scout", "laser", "laser"], at(5, 2), &[]);
    assert_eq!(b.aims(LEFT), vec![way(Dir::East), way(Dir::North)]);
    assert_eq!(b.aims(RIGHT), vec![way(Dir::East), way(Dir::South)]);
}

#[test]
fn a_line_stops_at_the_first_thing_and_a_beam_does_not() {
    let foes = [("husk_walker", at(4, 2)), ("husk_walker", at(6, 2))];
    let mut b = battle(&OPEN, ["legs", "scout", "autocannon", "laser"], at(1, 2), &foes);
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert_eq!((b.unit(1).unwrap().armour[0], b.unit(2).unwrap().armour[0]), (2, 5));
    b.act(Action::Fire { side: RIGHT, aim: way(Dir::East) }).unwrap();
    assert!(b.unit(1).is_none());
    assert_eq!(b.unit(2).unwrap().armour[0], 2);
}

#[test]
fn a_tree_takes_the_shot_and_falls() {
    let mut b = battle(&["...T..."], ["legs", "scout", "autocannon", ""], at(1, 0), &[("husk_walker", at(5, 0))]);
    let events = b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert!(events.contains(&Event::Felled { cell: at(3, 0) }));
    assert_eq!(b.map.tile(at(3, 0)).feature, Feature::Scrub);
    assert_eq!(b.unit(1).unwrap().armour[0], 5);
}

#[test]
fn high_ground_is_out_of_reach_from_below_and_shoots_over_trees() {
    let below = battle(&["...^..."], ["legs", "scout", "autocannon", ""], at(1, 0), &[("husk_walker", at(3, 0))]);
    let (strikes, cells) = below.strikes(below.mech().unwrap(), &below.ready(LEFT).unwrap(), way(Dir::East));
    assert_eq!((strikes.len(), cells), (0, vec![at(2, 0)]));
    let above = battle(&["^..T.."], ["legs", "scout", "autocannon", ""], at(0, 0), &[("husk_walker", at(4, 0))]);
    let (strikes, _) = above.strikes(above.mech().unwrap(), &above.ready(LEFT).unwrap(), way(Dir::East));
    assert_eq!(strikes[0].cell, at(4, 0));
}

#[test]
fn a_shotgun_fans_out_weakens_and_shoves_the_closest() {
    let foes = [("husk_walker", at(3, 2)), ("shield_hauler", at(4, 1)), ("mortar_cart", at(5, 3))];
    let mut b = battle(&OPEN, ["legs", "scout", "shotgun", ""], at(2, 2), &foes);
    // Keep them alive to see what each one took.
    for u in &mut b.units[1..] {
        u.armour[0] = 20;
        u.facing = Dir::East;
    }
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    let took = |id| 20 - b.unit(id).unwrap().armour[0];
    assert_eq!((took(1), took(2), took(3)), (5, 4, 3));
    assert_eq!(b.unit(1).unwrap().cell, at(4, 2));
    assert_eq!(b.unit(2).unwrap().cell, at(4, 1));
}

#[test]
fn a_mortar_lands_over_cover_but_not_up_close() {
    let rows = [".......", "..R....", "......."];
    let mut b = battle(&rows, ["legs", "scout", "mortar", ""], at(1, 1), &[("shield_hauler", at(4, 1)), ("husk_walker", at(4, 2))]);
    assert_eq!(b.act(Action::Fire { side: LEFT, aim: Aim::Spot(at(2, 1)) }), Err(Refused::OutOfReach));
    b.act(Action::Fire { side: LEFT, aim: Aim::Spot(at(4, 1)) }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 2, "from above, past the shield");
    assert_eq!(b.unit(2).unwrap().armour[0], 3);
}

#[test]
fn a_harpoon_drags_things_in_and_into_water() {
    let mut b = battle(&[".......", "......."], ["legs", "scout", "harpoon", ""], at(1, 0), &[("husk_walker", at(5, 0))]);
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert_eq!(b.unit(1).unwrap().cell, at(2, 0));
    let mut b = battle(&["...~..."], ["legs", "scout", "harpoon", ""], at(1, 0), &[("husk_walker", at(5, 0))]);
    let events = b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert!(events.contains(&Event::Drowned { unit: 1, cell: at(3, 0) }));
    assert!(b.unit(1).is_none());
}

#[test]
fn nothing_gets_through_a_shield_from_the_front() {
    let mut b = battle(&OPEN, ["legs", "scout", "autocannon", ""], at(1, 2), &[("shield_hauler", at(4, 2))]);
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 6);
    b.unit_mut(1).unwrap().facing = Dir::South;
    b.units[0].waits = [0; 2];
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 3);
}

#[test]
fn shoving_things_together_hurts_both_and_mechs_stop_at_water() {
    let foes = [("husk_walker", at(2, 0)), ("husk_walker", at(3, 0))];
    let mut b = battle(&["......"], ["legs", "scout", "shotgun", ""], at(1, 0), &foes);
    b.units[1].armour[0] = 20;
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 14, "5 from the shot and 1 from the bump");
    assert!(b.unit(2).is_none(), "4 from the shot and 1 from the bump");

    let mut b = battle(&["~.."], ["legs", "scout", "", ""], at(1, 0), &[("shield_hauler", at(2, 0))]);
    threaten(&mut b, 1, Source::Own, way(Dir::West));
    b.land_threats();
    assert_eq!(b.mech().unwrap().cell, at(1, 0));
    assert_eq!(b.mech().unwrap().armour, [8, 7, 0, 0], "2 to the body, then 1 to the chassis behind");
}

#[test]
fn a_crab_blows_up_when_its_destroyed_and_sets_off_the_next() {
    let foes = [("mine_crab", at(5, 2)), ("mine_crab", at(6, 2)), ("sentry_gun", at(7, 2))];
    let mut b = battle(&OPEN, ["legs", "scout", "autocannon", ""], at(1, 2), &foes);
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert!(b.unit(1).is_none() && b.unit(2).is_none());
    assert_eq!(b.unit(3).unwrap().armour[0], 1);
}

#[test]
fn heat_past_the_limit_hurts_the_weapon_that_was_fired() {
    let mut b = battle(&OPEN, ["legs", "scout", "laser", "laser"], at(1, 2), &[]);
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert_eq!(b.mech().unwrap().heat, 5);
    let events = b.act(Action::Fire { side: RIGHT, aim: way(Dir::East) }).unwrap();
    assert!(events.contains(&Event::Overheated { side: RIGHT, damage: 2 }));
    assert_eq!(b.mech().unwrap().armour, [10, 8, 4, 2]);
    b.act(Action::EndTurn).unwrap();
    assert_eq!(b.mech().unwrap().heat, 4, "8, less 4 of cooling");
}

#[test]
fn a_weapon_waits_its_reload() {
    let mut b = battle(&OPEN, ["legs", "scout", "shotgun", "autocannon"], at(1, 2), &[]);
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    b.act(Action::Fire { side: RIGHT, aim: way(Dir::East) }).unwrap();
    assert!(b.ready(RIGHT).is_err(), "only once a turn");
    b.act(Action::EndTurn).unwrap();
    assert_eq!((b.ready(LEFT).err(), b.ready(RIGHT).err()), (Some(Refused::Reloading(1)), None));
    b.act(Action::EndTurn).unwrap();
    assert!(b.ready(LEFT).is_ok());
}

// ---- Enemies ----

#[test]
fn a_threat_lands_on_whoever_is_there() {
    let foes = [("sentry_gun", at(9, 2)), ("husk_walker", at(4, 3))];
    let mut b = battle(&OPEN, ["legs", "scout", "harpoon", ""], at(4, 2), &foes);
    threaten(&mut b, 1, Source::Own, way(Dir::West));
    b.act(Action::Move { to: at(4, 1), facing: Dir::East }).unwrap();
    b.unit_mut(2).unwrap().cell = at(4, 2);
    b.land_threats();
    assert_eq!(b.mech().unwrap().armour[0], 10);
    assert_eq!(b.unit(2).unwrap().armour[0], 2);
}

#[test]
fn enemies_dont_all_aim_at_the_same_tile() {
    let foes = [("sentry_gun", at(10, 2)), ("mortar_cart", at(9, 4)), ("mortar_cart", at(9, 0))];
    let mut b = battle(&OPEN, ["legs", "scout", "", ""], at(4, 2), &foes);
    b.wake_and_plan();
    let spots: Vec<Aim> = b.units[2..].iter().filter_map(|u| u.threats[0]).map(|t| t.aim).collect();
    assert_eq!(spots.len(), 2);
    assert_ne!(spots[0], spots[1]);
}

#[test]
fn hunters_arrive_after_the_alarm() {
    let mut b = battle(&OPEN, ["legs", "bulwark", "", ""], at(9, 2), &[]);
    b.alarm = 2;
    let arrived = |events: Vec<Event>| events.iter().filter(|e| matches!(e, Event::Arrived { .. })).count();
    let each: Vec<usize> = (0..5).map(|_| arrived(b.act(Action::EndTurn).unwrap())).collect();
    assert_eq!(each, [1, 0, 0, 1, 0]);
}

#[test]
fn a_gun_thats_bolted_down_never_moves() {
    let mut b = battle(&OPEN, ["legs", "bulwark", "", ""], at(3, 2), &[("sentry_gun", at(8, 3))]);
    for _ in 0..4 {
        b.act(Action::EndTurn).unwrap();
        assert_eq!(b.unit(1).unwrap().cell, at(8, 3));
    }
}

// ---- Whole battles ----

/// Plays `count` battles with every kind of mech, looking at each choice.
fn many(count: u64, mut see: impl FnMut(&Battle, Action, &[Event])) {
    let weapons = ["chainsaw", "shotgun", "laser", "autocannon", "mortar", "harpoon"];
    for seed in 0..count {
        let pick = |list: &[&'static str], n: u64| list[(seed / n) as usize % list.len()];
        let rig = CONTENT.rig(pick(&["wheels", "tracks", "legs"], 1), pick(&["scout", "hauler", "bulwark"], 3), pick(&weapons, 1), pick(&weapons, 5)).unwrap();
        let mission = &CONTENT.missions[seed as usize % CONTENT.missions.len()];
        crate::planner::play(Battle::new(&CONTENT, mission, rig, seed), crate::planner::CLUMSY, &mut see);
    }
}

#[test]
fn enemies_do_exactly_what_they_showed() {
    let mut before: Option<Battle> = None;
    let mut looked = 0;
    many(60, |b, action, events| {
        if action == Action::EndTurn {
            if let Some(b) = before.take() {
                let (_, shown) = b.forecast();
                assert_eq!(events[..shown.len()], shown[..]);
                looked += usize::from(!shown.is_empty());
            }
        }
        before = Some(b.clone());
    });
    assert!(looked > 100, "only {looked} turns had anything in them");
}

#[test]
fn nobody_ever_stands_where_they_cant() {
    many(60, |b, _, _| {
        for u in &b.units {
            assert!(b.map.tile(u.cell).open(), "{} is on {:?}", b.name_of(u), b.map.tile(u.cell));
            assert_eq!(b.units.iter().filter(|o| o.cell == u.cell).count(), 1);
            assert!(u.armour[0] > 0);
        }
    });
}

#[test]
fn the_same_choices_always_give_the_same_battle() {
    let mission = CONTENT.find_mission("clear").unwrap();
    let new = || Battle::new(&CONTENT, mission, CONTENT.rig("legs", "hauler", "shotgun", "laser").unwrap(), 11);
    let mut actions = Vec::new();
    let mut last = new();
    crate::planner::play(new(), crate::planner::CLUMSY, |b, a, _| {
        actions.push(a);
        last = b.clone();
    });
    let mut again = new();
    for a in actions {
        again.act(a).unwrap();
    }
    assert!(again == last);
}

#[test]
fn undo_puts_everything_back() {
    let mission = CONTENT.find_mission("cross").unwrap();
    let mut s = crate::Session::new(&CONTENT, mission, CONTENT.rig("tracks", "hauler", "shotgun", "laser").unwrap(), 3);
    let before = s.battle().clone();
    let (to, facing) = s.battle().reach().unwrap().places().last().unwrap();
    s.act(Action::Move { to, facing }).unwrap();
    assert!(*s.battle() != before);
    assert!(s.undo() && *s.battle() == before && s.actions().is_empty() && !s.can_undo());
    s.act(Action::Move { to, facing }).unwrap();
    s.act(Action::EndTurn).unwrap();
    assert!(!s.undo(), "a turn can't be taken back");
}

/// Splits the seeds between threads, so this many finish in seconds.
#[test]
fn every_chassis_can_cross_and_reach_everyone_on_ten_thousand_maps() {
    let seeds = 10_000;
    let threads = std::thread::available_parallelism().map_or(4, |n| n.get().min(8)) as u64;
    std::thread::scope(|scope| {
        for t in 0..threads {
            scope.spawn(move || {
                for seed in (t..seeds).step_by(threads as usize) {
                    let mission = &CONTENT.missions[seed as usize % CONTENT.missions.len()];
                    let crate::mapgen::Made { map, start, placed, caches } = crate::mapgen::generate(&CONTENT, mission, &mut Rng::new(seed));
                    assert!(caches.len() as i32 == mission.caches && caches.iter().all(|c| placed.iter().all(|p| p.2 != *c)), "seed {seed}");
                    assert_eq!(placed.len(), mission.groups.iter().map(Vec::len).sum::<usize>(), "seed {seed}");
                    for drive in [Drive::Wheels, Drive::Tracks, Drive::Legs] {
                        let far = map.distances(drive, [start]);
                        assert!((0..map.width).any(|y| far[map.index(at(map.length - 1, y))] != u16::MAX), "{drive:?} can't cross map {seed}");
                        assert!(placed.iter().all(|p| far[map.index(p.2)] != u16::MAX), "{drive:?} can't reach everyone on map {seed}");
                        assert!(caches.iter().all(|c| far[map.index(*c)] != u16::MAX), "{drive:?} can't reach every cache on map {seed}");
                    }
                }
            });
        }
    });
}

#[test]
fn a_sentry_covers_every_lane_and_a_husk_its_whole_front() {
    let b = battle(&OPEN, ["legs", "scout", "", ""], at(2, 2), &[("sentry_gun", at(6, 2)), ("husk_walker", at(3, 3))]);
    let hit = |id: u32, aim: Aim| {
        let u = b.unit(id).unwrap();
        b.strikes(u, &b.attack_of(u, Source::Own).unwrap(), aim).0.iter().map(|s| s.cell).collect::<Vec<_>>()
    };
    assert_eq!(hit(1, way(Dir::East)), vec![at(2, 2)], "the mech, down its western lane");
    assert_eq!(hit(2, way(Dir::West)), vec![at(2, 3), at(2, 4), at(2, 2)]);
}

#[test]
fn a_side_with_no_working_weapon_rams() {
    let mut b = battle(&["....~"], ["legs", "scout", "laser", ""], at(1, 0), &[("husk_walker", at(2, 0))]);
    b.units[0].armour[Part::Left as usize] = 0;
    b.units[0].heat = 8;
    for (side, cell) in [(LEFT, at(3, 0)), (RIGHT, at(3, 0))] {
        b.act(Action::Fire { side, aim: way(Dir::East) }).unwrap();
        assert_eq!(b.unit(1).unwrap().cell, cell);
    }
    assert_eq!((b.unit(1).unwrap().armour[0], b.mech().unwrap().heat), (4, 8), "the second was too far away");
    b.act(Action::Move { to: at(2, 0), facing: Dir::East }).unwrap();
    b.units[0].waits = [0; 2];
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert!(b.unit(1).is_none(), "into the water");
}

#[test]
fn a_gun_hound_follows_the_mech_until_something_is_in_the_way() {
    let rows = ["............", "......R.....", "............", "........^...", "............"];
    let mut b = battle(&rows, ["legs", "hauler", "shotgun", "laser"], at(5, 2), &[("gun_hound", at(9, 2)), ("mine_crab", at(9, 4))]);
    threaten(&mut b, 1, Source::Own, way(Dir::West));
    let lost = |b: &Battle, to: Cell, facing: Dir| {
        let mut then = b.clone();
        then.act(Action::Move { to, facing }).unwrap();
        let (before, after) = (then.mech().unwrap().armour, then.forecast().0.mech().unwrap().armour);
        [0, 1, 2, 3].map(|i| before[i] - after[i])
    };
    assert_eq!(lost(&b, at(5, 3), Dir::East), [2, 0, 0, 0], "it follows");
    assert_eq!(lost(&b, at(5, 3), Dir::South), [0, 0, 2, 0], "and hits whatever is turned to it");
    assert_eq!(lost(&b, at(5, 3), Dir::West), [0, 2, 0, 0]);
    assert_eq!(lost(&b, at(2, 2), Dir::East), [0; 4], "too far");
    assert_eq!(lost(&b, at(3, 0), Dir::East), [0; 4], "too far, counting both ways");
    assert_eq!(lost(&b, at(5, 0), Dir::East), [2, 0, 0, 0]);
    assert_eq!(lost(&b, at(4, 1), Dir::East), [0; 4], "behind the rock");
    // What it threatens is exactly where it would hit.
    let danger: Vec<Cell> = b.danger(b.unit(1).unwrap()).iter().map(|d| d.0).collect();
    for (to, facing) in b.reach().unwrap().places() {
        assert_eq!(danger.contains(&to), lost(&b, to, facing) != [0; 4], "at {to:?}");
    }
}

// ---- Mods ----

/// The same, with a mech tinkered with first.
fn tinkered(rows: &[&str], rig: [&str; 4], mods: &[(Part, &str)], start: Cell, foes: &[(&str, Cell)]) -> Battle {
    let mut bench = crate::Bench::new(rig[0], rig[1], rig[2], rig[3]);
    for (part, id) in mods {
        bench.mods = vec![(*id).into()];
        bench.tinker(&CONTENT, crate::Tinker::AddMod { part: *part, from: 0 }).expect("it fits");
    }
    let mut b = battle(rows, rig, start, foes);
    b.rig = Arc::new(bench.rig(&CONTENT));
    b.start_turn();
    b
}

fn fire(b: &mut Battle, side: Side, d: Dir) -> Result<Vec<Event>, Refused> {
    b.act(Action::Fire { side, aim: way(d) })
}

#[test]
fn an_autoloader_fires_twice_and_then_waits_longer() {
    let mut b = tinkered(&OPEN, ["legs", "hauler", "autocannon", "laser"], &[(Part::Left, "autoloader")], at(1, 2), &[("sentry_gun", at(11, 4))]);
    let mut once = b.clone();
    fire(&mut b, LEFT, Dir::East).unwrap();
    fire(&mut b, LEFT, Dir::East).unwrap();
    assert!(fire(&mut b, LEFT, Dir::East).is_err());
    fire(&mut once, LEFT, Dir::East).unwrap();
    for b in [&mut b, &mut once] {
        b.act(Action::EndTurn).unwrap();
        assert_eq!(b.ready(LEFT), Err(Refused::Reloading(1)), "a plain one would be ready");
        b.act(Action::EndTurn).unwrap();
        assert!(b.ready(LEFT).is_ok());
    }
}

#[test]
fn piercing_rounds_go_through_one_thing() {
    let foes = [("husk_walker", at(3, 2)), ("husk_walker", at(5, 2)), ("husk_walker", at(6, 2))];
    let hits = |mods: &[(Part, &str)]| {
        let mut b = tinkered(&OPEN, ["legs", "hauler", "autocannon", "laser"], mods, at(1, 2), &foes);
        fire(&mut b, LEFT, Dir::East).unwrap().iter().filter(|e| matches!(e, Event::Hit { .. })).count()
    };
    assert_eq!((hits(&[]), hits(&[(Part::Left, "piercing_rounds")])), (1, 2));
}

#[test]
fn a_swivel_mount_fires_every_way() {
    let mut b = tinkered(&OPEN, ["legs", "hauler", "autocannon", "laser"], &[(Part::Left, "swivel_mount")], at(4, 2), &[]);
    for d in Dir::ALL {
        assert!(fire(&mut b.clone(), LEFT, d).is_ok(), "{d:?}");
    }
    assert!(fire(&mut b, RIGHT, Dir::North).is_err());
}

#[test]
fn a_heat_sink_lets_off_one_shot_a_turn() {
    let mut b = tinkered(&OPEN, ["legs", "hauler", "laser", "laser"], &[(Part::Body, "heat_sink")], at(1, 2), &[("sentry_gun", at(11, 4))]);
    fire(&mut b, LEFT, Dir::East).unwrap();
    assert_eq!(b.mech().unwrap().heat, 0);
    fire(&mut b, RIGHT, Dir::East).unwrap();
    assert_eq!(b.mech().unwrap().heat, 5);
    b.act(Action::EndTurn).unwrap();
    let heat = b.mech().unwrap().heat;
    fire(&mut b, LEFT, Dir::East).unwrap();
    assert_eq!(b.mech().unwrap().heat, heat);
}

#[test]
fn a_shock_plate_takes_the_edge_off_one_hit() {
    let foes = [("gun_hound", at(5, 2)), ("gun_hound", at(4, 1)), ("gun_hound", at(3, 4))];
    let lost = |mods: &[(Part, &str)]| {
        let mut b = tinkered(&OPEN, ["legs", "hauler", "chainsaw", "chainsaw"], mods, at(1, 2), &foes);
        for id in 1..4 {
            threaten(&mut b, id, Source::Own, way(Dir::West));
        }
        14 - b.forecast().0.mech().unwrap().armour[0]
    };
    let plain = lost(&[]);
    assert!(plain >= 4);
    assert_eq!(lost(&[(Part::Body, "shock_plate")]), plain - 2);
}

#[test]
fn spiked_hubs_catch_whoever_it_passes_once() {
    let mut b = tinkered(&OPEN, ["wheels", "hauler", "chainsaw", "chainsaw"], &[(Part::Chassis, "spiked_hubs")], at(1, 2), &[("husk_walker", at(3, 1)), ("shield_hauler", at(5, 3))]);
    b.act(Action::Move { to: at(4, 2), facing: Dir::East }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 3);
    assert_eq!(b.unit(2).unwrap().armour[0], 6, "not beside it yet");
    b.act(Action::Move { to: at(5, 2), facing: Dir::East }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 3, "once a turn");
    assert_eq!(b.unit(2).unwrap().armour[0], 4, "it faces west, so its side is open");
    // And taking a move back takes back what it did.
    assert_eq!(tinkered(&OPEN, ["legs", "hauler", "chainsaw", "chainsaw"], &[], at(1, 2), &[]).rig.chassis.spikes, 0);
}

#[test]
fn a_gimbal_turns_for_nothing() {
    let turn = |mods: &[(Part, &str)]| {
        let b = tinkered(&OPEN, ["tracks", "hauler", "chainsaw", "chainsaw"], mods, at(4, 2), &[]);
        b.reach().unwrap().cost(at(4, 2), Dir::West)
    };
    assert_eq!((turn(&[]), turn(&[(Part::Chassis, "gimbal_drive")])), (Some(2), Some(0)));
}

// ---- Finding ----

#[test]
fn every_cache_must_be_opened_before_leaving() {
    let mission = CONTENT.find_mission("find").unwrap();
    let rig = CONTENT.rig("legs", "hauler", "shotgun", "laser").unwrap();
    let mut b = Battle::on(&CONTENT, map(&OPEN), rig, at(8, 2), Vec::new(), mission, Rng::new(1));
    b.alarm = 1000;
    b.caches = vec![at(9, 2), at(10, 0)];
    let happened = b.act(Action::Move { to: at(11, 2), facing: Dir::East }).unwrap();
    assert!(happened.contains(&Event::Opened { cell: at(9, 2), scrap: CACHE_SCRAP }), "it only has to pass over it");
    assert_eq!(b.ended, None);
    b.act(Action::EndTurn).unwrap();
    b.act(Action::Move { to: at(10, 0), facing: Dir::North }).unwrap();
    assert_eq!(b.ended, None);
    b.act(Action::Move { to: at(11, 0), facing: Dir::East }).unwrap();
    assert_eq!(b.ended, Some(Outcome::Won));
    assert_eq!(b.scrap, 2 * CACHE_SCRAP);
}
