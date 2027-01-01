use super::*;
use crate::sample::{self, FIXED as CONTENT, REAL};
use crate::map::Tile;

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
    let mut b = Battle::on(&CONTENT, map(rows), sample::rig(rig), start, Vec::new(), &mission, Rng::new(1));
    b.calm = true;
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
    let cost = |drive: Drive, from: (i32, i32), to: (i32, i32)| map(&rows).cost(drive.into(), at(from.0, from.1), at(to.0, to.1));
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
        assert_eq!(m.cost(drive.into(), at(1, 0), at(2, 0)), Some(1));
        assert_eq!(m.cost(drive.into(), at(2, 0), at(1, 0)), Some(1));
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
    let speed = |rig: [&str; 4]| sample::rig(rig).speed();
    assert_eq!(speed(["wheels", "scout", "laser", "harpoon"]), 5, "70 of 80");
    assert_eq!(speed(["wheels", "bulwark", "autocannon", "mortar"]), 1, "170 of 80, and never less than 1");
    assert_eq!(speed(["tracks", "bulwark", "autocannon", "harpoon"]), 3, "150 of 150");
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
    b.hurt(MECH, Blow { amount: 500, ..Blow::bump() }, Some(Dir::North));
    assert_eq!(b.units[0].armour, [140, 80, 0, 0, 0]);
}

#[test]
fn losing_the_body_loses_the_battle() {
    let mut b = battle(&OPEN, ["legs", "scout", "", ""], at(5, 2), &[("sentry_gun", at(9, 2))]);
    b.units[0].armour[0] = 30;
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
    assert_eq!((b.unit(1).unwrap().armour[0], b.unit(2).unwrap().armour[0]), (20, 50));
    b.act(Action::Fire { side: RIGHT, aim: way(Dir::East) }).unwrap();
    assert!(b.unit(1).is_none());
    assert_eq!(b.unit(2).unwrap().armour[0], 20);
}

#[test]
fn a_tree_takes_the_shot_and_falls() {
    let mut b = battle(&["...T..."], ["legs", "scout", "autocannon", ""], at(1, 0), &[("husk_walker", at(5, 0))]);
    let events = b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert!(events.contains(&Event::Felled { cell: at(3, 0) }));
    assert_eq!(b.map.tile(at(3, 0)).feature, Feature::Scrub);
    assert_eq!(b.unit(1).unwrap().armour[0], 50);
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
        u.armour[0] = 200;
        u.facing = Dir::East;
    }
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    let took = |id| 200 - b.unit(id).unwrap().armour[0];
    assert_eq!((took(1), took(2), took(3)), (50, 40, 30));
    assert_eq!(b.unit(1).unwrap().cell, at(4, 2));
    assert_eq!(b.unit(2).unwrap().cell, at(4, 1));
}

#[test]
fn a_mortar_lands_over_cover_but_not_up_close() {
    let rows = [".......", "..R....", "......."];
    let mut b = battle(&rows, ["legs", "scout", "mortar", ""], at(1, 1), &[("shield_hauler", at(4, 1)), ("husk_walker", at(4, 2))]);
    assert_eq!(b.act(Action::Fire { side: LEFT, aim: Aim::Spot(at(2, 1)) }), Err(Refused::OutOfReach));
    b.act(Action::Fire { side: LEFT, aim: Aim::Spot(at(4, 1)) }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 20, "from above, past the shield");
    assert_eq!(b.unit(2).unwrap().armour[0], 30);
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
    assert_eq!(b.unit(1).unwrap().armour[0], 60);
    b.unit_mut(1).unwrap().facing = Dir::South;
    b.fired = [0; SIDES];
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 30);
}

#[test]
fn shoving_things_together_hurts_both_and_mechs_stop_at_water() {
    let foes = [("husk_walker", at(2, 0)), ("husk_walker", at(3, 0))];
    let mut b = battle(&["......"], ["legs", "scout", "shotgun", ""], at(1, 0), &foes);
    b.units[1].armour[0] = 200;
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 140, "50 from the shot and 10 from the bump");
    assert!(b.unit(2).is_none(), "40 from the shot and 10 from the bump");

    let mut b = battle(&["~.."], ["legs", "scout", "", ""], at(1, 0), &[("shield_hauler", at(2, 0))]);
    threaten(&mut b, 1, Source::Own, way(Dir::West));
    b.land_threats();
    assert_eq!(b.mech().unwrap().cell, at(1, 0));
    assert_eq!(b.mech().unwrap().armour, [80, 70, 0, 0, 0], "20 to the body, then 10 to the chassis behind");
}

#[test]
fn a_crab_blows_up_when_its_destroyed_and_sets_off_the_next() {
    let foes = [("mine_crab", at(5, 2)), ("mine_crab", at(6, 2)), ("sentry_gun", at(7, 2))];
    let mut b = battle(&OPEN, ["legs", "scout", "autocannon", ""], at(1, 2), &foes);
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert!(b.unit(1).is_none() && b.unit(2).is_none());
    assert_eq!(b.unit(3).unwrap().armour[0], 10);
}

#[test]
fn heat_past_the_limit_hurts_the_weapon_that_was_fired() {
    let mut b = battle(&OPEN, ["legs", "scout", "laser", "laser"], at(1, 2), &[]);
    b.act(Action::Fire { side: LEFT, aim: way(Dir::East) }).unwrap();
    assert_eq!(b.mech().unwrap().heat, 50);
    let events = b.act(Action::Fire { side: RIGHT, aim: way(Dir::East) }).unwrap();
    assert!(events.contains(&Event::Overheated { part: Part::Right, damage: 20 }));
    assert_eq!(b.mech().unwrap().armour, [100, 80, 40, 20, 0]);
    b.act(Action::EndTurn).unwrap();
    assert_eq!(b.mech().unwrap().heat, 40, "80, less 40 of cooling");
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
    assert_eq!(b.mech().unwrap().armour[0], 100);
    assert_eq!(b.unit(2).unwrap().armour[0], 20);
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
    for seed in 0..count {
        let rig = crate::build::any_mech(&CONTENT, &mut Rng::new(seed)).rig(&CONTENT);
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
            // The last battle may have been left unfinished, and this one started by waiting.
            if let Some(b) = before.take().filter(|last| last.turn <= b.turn) {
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
            assert!(b.going_of(u).stands_on(b.map.tile(u.cell)), "{} is on {:?}", b.name_of(u), b.map.tile(u.cell));
            assert_eq!(b.units.iter().filter(|o| o.cell == u.cell).count(), 1);
            assert!(u.armour[0] > 0);
        }
    });
}

#[test]
fn the_same_choices_always_give_the_same_battle() {
    let mission = CONTENT.find_mission("clear").unwrap();
    let new = || Battle::new(&CONTENT, mission, sample::rig(["legs", "hauler", "shotgun", "laser"]), 11);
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
    let mut s = crate::Session::new(&CONTENT, mission, sample::rig(["tracks", "hauler", "shotgun", "laser"]), 3);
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
                    let mission = &REAL.missions[seed as usize % REAL.missions.len()];
                    let crate::mapgen::Made { map, start, placed, caches } = crate::mapgen::generate(&REAL, mission, &mut Rng::new(seed));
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
    b.units[0].heat = 80;
    for (side, cell) in [(LEFT, at(3, 0)), (RIGHT, at(3, 0))] {
        b.act(Action::Fire { side, aim: way(Dir::East) }).unwrap();
        assert_eq!(b.unit(1).unwrap().cell, cell);
    }
    assert_eq!((b.unit(1).unwrap().armour[0], b.mech().unwrap().heat), (40, 80), "the second was too far away");
    b.act(Action::Move { to: at(2, 0), facing: Dir::East }).unwrap();
    (b.fired, b.actions) = ([0; SIDES], ACTIONS);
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
        [0, 1, 2, 3].map(|i: usize| before[i] - after[i])
    };
    assert_eq!(lost(&b, at(5, 3), Dir::East), [20, 0, 0, 0], "it follows");
    assert_eq!(lost(&b, at(5, 3), Dir::South), [0, 0, 20, 0], "and hits whatever is turned to it");
    assert_eq!(lost(&b, at(5, 3), Dir::West), [0, 20, 0, 0]);
    assert_eq!(lost(&b, at(2, 2), Dir::East), [0; 4], "too far");
    assert_eq!(lost(&b, at(3, 0), Dir::East), [0; 4], "too far, counting both ways");
    assert_eq!(lost(&b, at(5, 0), Dir::East), [20, 0, 0, 0]);
    assert_eq!(lost(&b, at(4, 1), Dir::East), [0; 4], "behind the rock");
    // What it threatens is exactly where it would hit.
    let danger: Vec<Cell> = b.danger(b.unit(1).unwrap()).iter().map(|d| d.0).collect();
    for (to, facing) in b.reach().unwrap().places() {
        assert_eq!(danger.contains(&to), lost(&b, to, facing) != [0; 4], "at {to:?}");
    }
}

// ---- What components make possible ----

/// The same, with a mech changed first.
fn changed(rows: &[&str], rig: [&str; 4], start: Cell, foes: &[(&str, Cell)], change: impl FnOnce(&mut Rig)) -> Battle {
    let mut b = battle(rows, rig, start, foes);
    let mut made = sample::rig(rig);
    change(&mut made);
    b.units[0].shots = full_shots(&made);
    b.rig = Arc::new(made);
    b.start_turn();
    b
}

fn left(rig: &mut Rig) -> &mut Weapon {
    rig.weapons[0].as_mut().expect("a weapon")
}

fn fire(b: &mut Battle, side: Side, d: Dir) -> Result<Vec<Event>, Refused> {
    b.act(Action::Fire { side, aim: way(d) })
}

const GUNS: [&str; 4] = ["legs", "hauler", "autocannon", "laser"];

#[test]
fn a_magazine_empties_then_reloads_and_tops_up_when_its_left_alone() {
    let mut b = changed(&OPEN, GUNS, at(1, 2), &[("sentry_gun", at(11, 4))], |r| (left(r).holds, left(r).reload) = (3, 2));
    let shots = |b: &Battle| b.mech().unwrap().shots[0];
    for wanted in [2, 1] {
        fire(&mut b, LEFT, Dir::East).unwrap();
        assert_eq!(shots(&b), wanted);
        b.act(Action::EndTurn).unwrap();
    }
    let mut idle = b.clone();
    fire(&mut b, LEFT, Dir::East).unwrap();
    for turns in [2, 1] {
        b.act(Action::EndTurn).unwrap();
        assert_eq!(b.ready(LEFT), Err(Refused::Reloading(turns)));
    }
    b.act(Action::EndTurn).unwrap();
    assert_eq!((b.ready(LEFT).is_ok(), shots(&b)), (true, 3));
    idle.act(Action::EndTurn).unwrap();
    assert_eq!(shots(&idle), 1);
    idle.act(Action::EndTurn).unwrap();
    assert_eq!(shots(&idle), 3, "two turns to itself");
}

#[test]
fn a_twin_barrel_uses_two_and_the_last_shot_can_be_short() {
    let mut b = changed(&OPEN, GUNS, at(1, 2), &[("sentry_gun", at(8, 2))], |r| {
        let w = left(r);
        (w.holds, w.uses, w.reload, w.attack.rounds, w.attack.damage, w.pulls) = (3, 2, 1, 2, 5, 2);
    });
    fire(&mut b, LEFT, Dir::East).unwrap();
    assert_eq!((b.unit(1).unwrap().armour[0], b.mech().unwrap().heat), (40, 20));
    fire(&mut b, LEFT, Dir::East).unwrap();
    assert_eq!((b.unit(1).unwrap().armour[0], b.mech().unwrap().heat), (35, 30), "one barrel, and half the heat");
    assert!(fire(&mut b, LEFT, Dir::East).is_err());
}

#[test]
fn rounds_land_one_after_another() {
    let foes = [("husk_walker", at(3, 2)), ("husk_walker", at(5, 2))];
    let mut b = changed(&OPEN, GUNS, at(1, 2), &foes, |r| left(r).attack.rounds = 3);
    fire(&mut b, LEFT, Dir::East).unwrap();
    assert!(b.unit(1).is_none(), "two were enough");
    assert_eq!(b.unit(2).unwrap().armour[0], 20, "so the third went on");
}

#[test]
fn going_through_and_the_arcs() {
    let foes = [("husk_walker", at(3, 2)), ("husk_walker", at(5, 2)), ("husk_walker", at(6, 2))];
    let hits = |through: i32| {
        let mut b = changed(&OPEN, GUNS, at(1, 2), &foes, |r| left(r).attack.through = through);
        fire(&mut b, LEFT, Dir::East).unwrap().iter().filter(|e| matches!(e, Event::Hit { .. })).count()
    };
    assert_eq!((hits(0), hits(1)), (1, 2));
    use crate::parts::Arc::{Ahead, Every, Side as Own, Wide};
    for (arc, ways) in [(Ahead, vec![Dir::East]), (Own, vec![Dir::East, Dir::North]), (Wide, vec![Dir::East, Dir::North, Dir::South]), (Every, Dir::ALL.to_vec())] {
        let b = changed(&OPEN, GUNS, at(4, 2), &[], |r| left(r).arc = arc);
        assert_eq!(b.aims(LEFT), ways.into_iter().map(way).collect::<Vec<_>>());
    }
}

#[test]
fn plating_and_resistance_change_what_a_round_does() {
    let hit = |plating: i32, resist: i32, pierce: i32| {
        let mut content = (**CONTENT).clone();
        let foe = content.foes.iter_mut().find(|f| f.id == "husk_walker").unwrap();
        (foe.plating, foe.resist) = (plating, [resist, 0, 0, 0]);
        let mut b = changed(&OPEN, GUNS, at(1, 2), &[("husk_walker", at(4, 2))], |r| left(r).attack.pierce = pierce);
        b.content = Arc::new(content);
        fire(&mut b, LEFT, Dir::East).unwrap();
        50 - b.unit(1).map_or(0, |u| u.armour[0])
    };
    assert_eq!([hit(0, 0, 0), hit(8, 0, 0), hit(8, 0, 5), hit(0, 50, 0), hit(0, -50, 0), hit(99, 0, 0)], [30, 22, 27, 15, 45, 1]);
    assert_eq!([hit(0, 0, -10), hit(8, 0, -10)], [30, 12], "soft rounds only mind plating that's there");
}

#[test]
fn acid_eats_then_halves() {
    let mut b = changed(&OPEN, GUNS, at(1, 2), &[("sentry_gun", at(6, 2))], |r| (left(r).attack.damage, left(r).attack.acid) = (1, 16));
    fire(&mut b, LEFT, Dir::East).unwrap();
    let mut left = vec![b.unit(1).unwrap().armour[0]];
    for _ in 0..3 {
        b.act(Action::EndTurn).unwrap();
        left.push(b.unit(1).unwrap().armour[0]);
    }
    assert_eq!(left, [49, 33, 25, 21]);
}

#[test]
fn shock_and_foam_hold_things_back_for_one_turn() {
    let moved = |shock: bool, slow: bool| {
        let mut b = changed(&OPEN, GUNS, at(1, 2), &[("husk_walker", at(8, 2))], |r| (left(r).attack.damage, left(r).attack.shock, left(r).attack.slow) = (1, shock, slow));
        fire(&mut b, LEFT, Dir::East).unwrap();
        let first = b.unit(1).unwrap().cell;
        b.act(Action::EndTurn).unwrap();
        let second = b.unit(1).unwrap().cell;
        b.act(Action::EndTurn).unwrap();
        (first.apart(second), second.apart(b.unit(1).unwrap().cell))
    };
    assert_eq!(moved(false, false), (3, 3));
    assert_eq!(moved(true, false), (0, 3));
    assert_eq!(moved(false, true), (1, 3));
}

#[test]
fn flames_burn_whoever_stands_in_them_and_go_out() {
    let mut b = changed(&OPEN, GUNS, at(1, 2), &[("sentry_gun", at(5, 2))], |r| (left(r).attack.damage, left(r).attack.fire) = (1, 2));
    let laid = fire(&mut b, LEFT, Dir::East).unwrap();
    assert!(laid.contains(&Event::Laid { cell: at(5, 2), what: Lying::Fire, turns: 2 }));
    let mut left = Vec::new();
    for _ in 0..3 {
        b.act(Action::EndTurn).unwrap();
        left.push(b.unit(1).unwrap().armour[0]);
    }
    assert_eq!(left, [37, 25, 25]);
    // The mech too, from below, and it warms up.
    b.lay(Hazard { cell: at(1, 2), what: Lying::Fire, turns: 1, ours: true, attack: Attack::default() });
    let after = b.forecast().0;
    assert_eq!((after.mech().unwrap().armour[1], b.mech().unwrap().armour[1]), (80 - crate::hazards::FIRE, 80));
}

#[test]
fn a_mine_hops_at_whoever_moves_beside_it() {
    let mut b = changed(&["............"], ["legs", "hauler", "mortar", ""], at(1, 0), &[("husk_walker", at(6, 0))], |r| {
        let a = &mut left(r).attack;
        (a.mines, a.near, a.reach, a.splash) = (true, 1, 4, 0);
    });
    b.act(Action::Fire { side: LEFT, aim: Aim::Spot(at(4, 0)) }).unwrap();
    assert!(b.lying(at(4, 0), Lying::Mine));
    let events = b.act(Action::EndTurn).unwrap();
    assert!(events.contains(&Event::Burst { cell: at(5, 0), cells: Vec::new() }) && events.contains(&Event::Cleared { cell: at(4, 0), what: Lying::Mine }));
    let husk = b.unit(1).unwrap();
    assert_eq!((husk.cell, husk.armour[0], husk.threats), (at(5, 0), 10, [None; SIDES]));
    assert!(b.hazards.is_empty());
    // One that starts beside it doesn't get anywhere at all, but is safe if it stays put.
    assert_eq!(b.hopped_at(&mut vec![at(5, 0)]), None);
    b.lay(Hazard { cell: at(4, 0), what: Lying::Mine, turns: 1, ours: true, attack: Attack::default() });
    let mut path = vec![at(5, 0), at(6, 0)];
    assert_eq!((b.hopped_at(&mut vec![at(5, 0)]), b.hopped_at(&mut path), path.len()), (None, Some(at(4, 0)), 1));
    // One of theirs only goes off under them.
    b.hazards[0].ours = false;
    let mut path = vec![at(6, 0), at(5, 0), at(4, 0), at(3, 0)];
    assert_eq!((b.hopped_at(&mut path), path.len()), (Some(at(4, 0)), 3));
    b.hazards.clear();
    // Tossed under somebody, it goes off there and then.
    let mut b = changed(&["............"], ["legs", "hauler", "mortar", ""], at(1, 0), &[("husk_walker", at(4, 0))], |r| {
        let a = &mut left(r).attack;
        (a.mines, a.near, a.reach, a.splash) = (true, 1, 4, 0);
    });
    b.act(Action::Fire { side: LEFT, aim: Aim::Spot(at(4, 0)) }).unwrap();
    assert_eq!((b.unit(1).unwrap().armour[0], b.hazards.len()), (10, 0));
    // You have to step right on one, but then it doesn't care whose foot it is.
    b.lay(Hazard { cell: at(2, 0), what: Lying::Mine, turns: 1, ours: true, attack: Attack { damage: 40, ..Attack::default() } });
    b.act(Action::Move { to: at(2, 0), facing: Dir::East }).unwrap();
    assert_eq!((b.mech().unwrap().cell, b.mech().unwrap().armour[1]), (at(2, 0), 40));
}

#[test]
fn smoke_stops_a_shot_unless_its_right_there() {
    let mut b = battle(&OPEN, GUNS, at(1, 2), &[("husk_walker", at(4, 2))]);
    b.lay(Hazard { cell: at(4, 2), what: Lying::Smoke, turns: 2, ours: true, attack: Attack::default() });
    let hits = |b: &Battle, sees: bool| {
        let attack = Attack { sees, ..b.ready(LEFT).unwrap() };
        b.strikes(b.mech().unwrap(), &attack, way(Dir::East)).0.len()
    };
    assert_eq!((hits(&b, false), hits(&b, true)), (0, 1));
    b.units[0].cell = at(3, 2);
    assert_eq!(hits(&b, false), 1);
    b.units[1].awake = false;
    b.act(Action::EndTurn).unwrap();
    b.act(Action::EndTurn).unwrap();
    assert!(!b.map.tile(at(4, 2)).smoke && b.hazards.is_empty());
}

#[test]
fn lightning_jumps_to_the_nearest() {
    let foes = [("husk_walker", at(4, 2)), ("husk_walker", at(5, 3)), ("husk_walker", at(7, 3)), ("husk_walker", at(10, 1))];
    let mut b = changed(&OPEN, GUNS, at(1, 2), &foes, |r| left(r).attack.chain = 2);
    fire(&mut b, LEFT, Dir::East).unwrap();
    assert_eq!([1, 2, 3, 4].map(|id| 50 - b.unit(id).unwrap().armour[0]), [30, 21, 14, 0]);
}

#[test]
fn a_bent_barrel_fires_round_a_corner() {
    let rows = [".......", "..R....", "......."];
    let mut b = changed(&rows, GUNS, at(0, 0), &[("husk_walker", at(3, 1))], |r| (left(r).attack.shape, left(r).attack.reach) = (Shape::Corner, 5));
    let aims = b.aims(LEFT);
    assert!(aims.contains(&Aim::Spot(at(3, 1))) && !aims.contains(&Aim::Spot(at(2, 1))), "rock is still rock");
    b.act(Action::Fire { side: LEFT, aim: Aim::Spot(at(3, 1)) }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 20);
}

#[test]
fn a_shell_bursts_on_what_it_meets() {
    let foes = [("husk_walker", at(4, 2)), ("husk_walker", at(4, 3)), ("husk_walker", at(5, 2))];
    let mut b = changed(&OPEN, GUNS, at(1, 2), &foes, |r| left(r).attack.splash = 15);
    fire(&mut b, LEFT, Dir::East).unwrap();
    assert_eq!([1, 2, 3].map(|id| 50 - b.unit(id).unwrap().armour[0]), [30, 15, 15]);
}

#[test]
fn a_big_gun_kicks_the_mech_back() {
    let kicked = |rows: &[&str]| {
        let mut b = changed(rows, GUNS, at(2, 0), &[], |r| left(r).recoil = 2);
        fire(&mut b, LEFT, Dir::East).unwrap();
        (b.mech().unwrap().cell, b.mech().unwrap().armour[1])
    };
    assert_eq!(kicked(&["......"]), (at(0, 0), 80));
    assert_eq!(kicked(&["R....."]), (at(1, 0), 70), "into a rock");
}

#[test]
fn one_that_settles_cant_fire_after_moving() {
    let mut b = changed(&OPEN, GUNS, at(2, 2), &[("sentry_gun", at(11, 4))], |r| left(r).settles = true);
    b.act(Action::Move { to: at(2, 2), facing: Dir::North }).unwrap();
    assert!(b.ready(LEFT).is_ok(), "turning round is fine");
    b.act(Action::Move { to: at(3, 2), facing: Dir::East }).unwrap();
    assert_eq!(b.ready(LEFT), Err(Refused::Unsettled));
    b.act(Action::EndTurn).unwrap();
    assert!(b.ready(LEFT).is_ok());
}

#[test]
fn a_spotlight_helps_the_next_shot() {
    let mut b = changed(&OPEN, GUNS, at(1, 2), &[("husk_walker", at(5, 2))], |r| (left(r).attack.damage, left(r).attack.mark) = (10, 50));
    fire(&mut b, LEFT, Dir::East).unwrap();
    fire(&mut b, RIGHT, Dir::East).unwrap();
    assert!(b.unit(1).is_none(), "10, then 30 and half as much again");
}

#[test]
fn drawing_too_much_power_makes_heat() {
    let mut b = changed(&OPEN, GUNS, at(1, 2), &[], |r| (r.body.supply, left(r).draw) = (10, 55));
    b.act(Action::EndTurn).unwrap();
    assert_eq!(b.mech().unwrap().heat, 15, "45 too much, less 30 of cooling");
}

#[test]
fn a_heat_sink_lets_off_one_shot_a_turn() {
    let mut b = changed(&OPEN, ["legs", "hauler", "laser", "laser"], at(1, 2), &[("sentry_gun", at(11, 4))], |r| r.body.cool_first = true);
    fire(&mut b, LEFT, Dir::East).unwrap();
    assert_eq!(b.mech().unwrap().heat, 0);
    fire(&mut b, RIGHT, Dir::East).unwrap();
    assert_eq!(b.mech().unwrap().heat, 50);
    b.act(Action::EndTurn).unwrap();
    let heat = b.mech().unwrap().heat;
    fire(&mut b, LEFT, Dir::East).unwrap();
    assert_eq!(b.mech().unwrap().heat, heat);
}

#[test]
fn a_shock_plate_takes_the_edge_off_one_hit() {
    let foes = [("gun_hound", at(5, 2)), ("gun_hound", at(4, 1)), ("gun_hound", at(3, 4))];
    let lost = |plate: i32| {
        let mut b = changed(&OPEN, ["legs", "hauler", "chainsaw", "chainsaw"], at(1, 2), &foes, |r| r.body.plate = plate);
        for id in 1..4 {
            threaten(&mut b, id, Source::Own, way(Dir::West));
        }
        140 - b.forecast().0.mech().unwrap().armour[0]
    };
    let plain = lost(0);
    assert!(plain >= 40);
    assert_eq!(lost(15), plain - 15);
}

#[test]
fn spikes_catch_whoever_it_passes_once() {
    let foes = [("husk_walker", at(3, 1)), ("shield_hauler", at(5, 3))];
    let mut b = changed(&OPEN, ["wheels", "hauler", "chainsaw", "chainsaw"], at(1, 2), &foes, |r| r.chassis.spikes = 20);
    b.act(Action::Move { to: at(4, 2), facing: Dir::East }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 30);
    assert_eq!(b.unit(2).unwrap().armour[0], 60, "not beside it yet");
    b.act(Action::Move { to: at(5, 2), facing: Dir::East }).unwrap();
    assert_eq!(b.unit(1).unwrap().armour[0], 30, "once a turn");
    assert_eq!(b.unit(2).unwrap().armour[0], 40, "it faces west, so its side is open");
}

#[test]
fn a_roof_gun_fires_every_way_and_is_hit_from_above() {
    let mut b = changed(&OPEN, GUNS, at(4, 2), &[], |r| r.weapons[2] = sample::weapon("laser").map(|w| Weapon { arc: Reaches::Every, ..w }));
    b.units[0].armour = b.rig.armour();
    assert_eq!(b.aims(Side::Roof).len(), 4);
    assert_eq!((b.struck(&b.units[0], None), b.struck(&b.units[0], Some(Dir::East))), (Part::Roof, Part::Body));
    b.units[0].armour[Part::Roof as usize] = 0;
    assert_eq!(b.struck(&b.units[0], None), Part::Body);
    assert!(b.ready(Side::Roof).is_err(), "nothing up there to ram with");
}

#[test]
fn free_turns_turn_for_nothing() {
    let turn = |free: bool| {
        let b = changed(&OPEN, ["tracks", "hauler", "chainsaw", "chainsaw"], at(4, 2), &[], |r| r.chassis.free_turns = free);
        b.reach().unwrap().cost(at(4, 2), Dir::West)
    };
    assert_eq!((turn(false), turn(true)), (Some(2), Some(0)));
}

// ---- Finding ----

#[test]
fn every_cache_must_be_opened_before_leaving() {
    let mission = CONTENT.find_mission("find").unwrap();
    let rig = sample::rig(["legs", "hauler", "shotgun", "laser"]);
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

// ---- Allies, and what enemies carry ----

/// Whoever is on the mech's side, put on a tile.
fn lion(b: &mut Battle, cell: Cell) -> u32 {
    let foe = CONTENT.foes.iter().position(|f| f.nature.tame && !f.nature.bait).expect("an ally");
    b.place(foe, u8::MAX, cell)
}

#[test]
fn a_lion_cannon_lets_out_a_lion_that_goes_for_somebody() {
    let lion = CONTENT.foes.iter().position(|f| f.nature.tame && !f.nature.bait).expect("an ally") as u8;
    let send = |rig: &mut Rig| {
        let w = left(rig);
        (w.attack.shape, w.attack.near, w.attack.reach, w.attack.damage, w.attack.calls) = (Shape::Lob, 2, 5, 10, Some(lion));
        (w.holds, w.arc) = (0, Reaches::Every);
    };
    let mut b = changed(&OPEN, ["legs", "hauler", "autocannon", ""], at(1, 2), &[("sentry_gun", at(8, 2))], send);
    let events = b.act(Action::Fire { side: LEFT, aim: Aim::Spot(at(4, 2)) }).unwrap();
    let (id, cell) = events.iter().find_map(|e| if let Event::Called { unit, cell } = e { Some((*unit, *cell)) } else { None }).expect("a lion");
    assert_eq!(cell, at(4, 2));
    assert!(b.ours(b.unit(id).unwrap()) && b.enemies().count() == 1);
    // It bites at the end of the turn, exactly as forecast.
    let (after, shown) = b.forecast();
    assert!(shown.iter().any(|e| matches!(e, Event::Hit { unit: 1, .. })), "{shown:?}");
    let events = b.act(Action::EndTurn).unwrap();
    assert_eq!(b.unit(1).unwrap().armour, after.unit(1).unwrap().armour);
    assert!(events.iter().any(|e| matches!(e, Event::Moved { unit, .. } if *unit == id)));
    assert_eq!(b.unit(id).unwrap().cell.apart(at(8, 2)), 1);
    // One sent on top of somebody hurts them, and lands beside them.
    let had = b.unit(1).unwrap().armour[0];
    b.units[0].cell = at(4, 2);
    let events = b.act(Action::Fire { side: LEFT, aim: Aim::Spot(at(8, 2)) }).unwrap();
    assert!(b.unit(1).unwrap().armour[0] < had);
    assert!(events.iter().any(|e| matches!(e, Event::Called { cell, .. } if cell.apart(at(8, 2)) == 1)));
}

#[test]
fn only_so_many_lions_stay_out() {
    let mut b = battle(&OPEN, ["legs", "hauler", "", ""], at(1, 2), &[]);
    let kind = CONTENT.foes.iter().position(|f| f.nature.tame && !f.nature.bait).unwrap();
    for n in 0..5 {
        b.call(kind, at(4 + n, 1));
    }
    assert_eq!(b.allies().map(|u| u.cell.x).collect::<Vec<_>>(), [6, 7, 8]);
    assert_eq!(b.events.iter().filter(|e| matches!(e, Event::Left { .. })).count(), 2);
}

#[test]
fn a_lion_never_bites_a_friend_and_takes_a_shot_thats_meant_for_you() {
    let mut b = battle(&OPEN, ["legs", "hauler", "", ""], at(1, 2), &[("sentry_gun", at(6, 2))]);
    let (one, two) = (lion(&mut b, at(3, 2)), lion(&mut b, at(2, 2)));
    threaten(&mut b, 1, Source::Own, way(Dir::West));
    let (mech, friend) = (b.mech().unwrap().armour, b.unit(two).unwrap().armour);
    b.act(Action::EndTurn).unwrap();
    assert_eq!(b.mech().unwrap().armour, mech);
    assert_eq!(b.unit(two).unwrap().armour, friend);
    assert!(b.unit(one).is_none_or(|u| u.armour[0] < 45));
    assert!(b.unit(1).is_none_or(|u| u.armour[0] < 50));
    // With nobody near enough to bite, they stay with the mech, but out of its way.
    b.units.retain(|u| u.id != 1);
    b.units[0].cell = at(10, 2);
    for (u, y) in b.units[1..].iter_mut().zip([0, 4]) {
        u.cell = at(11, y);
    }
    b.place(CONTENT.foes.iter().position(|f| f.id == "sentry_gun").unwrap(), 0, at(0, 2));
    for _ in 0..4 {
        b.let_loose();
    }
    assert!(b.allies().count() > 0 && b.allies().all(|u| (1..=3).contains(&u.cell.apart(at(10, 2)))));
    assert_eq!(b.mech().unwrap().armour, mech);
}

#[test]
fn a_lion_with_nobody_left_to_bite_comes_for_you() {
    let mut b = battle(&OPEN, ["legs", "hauler", "", ""], at(1, 2), &[("sentry_gun", at(6, 0))]);
    let one = lion(&mut b, at(9, 4));
    assert!(b.ours(b.unit(one).unwrap()));
    b.damage(1, Part::Body, 10_000, How::Acid);
    // It changes its mind at once, and what it'll do is there to be seen.
    let events = b.act(Action::Move { to: at(2, 2), facing: Dir::East }).unwrap();
    assert!(events.contains(&Event::Turned { unit: one, cell: at(9, 4) }));
    assert!(!b.ours(b.unit(one).unwrap()));
    let full: i32 = b.mech().unwrap().armour.iter().sum();
    for _ in 0..2 {
        let (after, _) = b.forecast();
        b.act(Action::EndTurn).unwrap();
        assert_eq!(b.mech().unwrap().armour, after.mech().unwrap().armour);
    }
    assert!(b.mech().unwrap().armour.iter().sum::<i32>() < full, "it's had a bite");
    // Somebody else turns up, and all is forgiven.
    b.place(CONTENT.foes.iter().position(|f| f.id == "sentry_gun").unwrap(), 0, at(0, 4));
    assert!(b.ours(b.unit(one).unwrap()));
}

#[test]
fn a_battle_is_won_whatever_the_lions_do() {
    let mut b = battle(&OPEN, ["legs", "hauler", "", ""], at(1, 2), &[]);
    lion(&mut b, at(4, 2));
    b.goal = Goal::Clear;
    b.act(Action::EndTurn).unwrap();
    assert_eq!(b.ended, Some(Outcome::Won));
}

/// About one in [`CARRIES`] has something, and one in [`RARE`] something rare. It's always the
/// same ones, and what you see on them is what they drop.
#[test]
fn some_enemies_carry_components() {
    let (mut met, mut carrying, mut rare) = (0, 0, 0);
    for mission in REAL.missions.iter().filter(|m| !m.groups.is_empty()) {
        for seed in 0..150 {
            let rig = sample::rig(["legs", "hauler", "autocannon", "laser"]);
            let mut b = Battle::new(&REAL, mission, rig.clone(), seed);
            assert!(b == Battle::new(&REAL, mission, rig, seed));
            for id in b.enemies().map(|u| u.id).collect::<Vec<_>>() {
                let Some(unit) = b.unit(id).copied().filter(|u| b.rig_of(u).is_none()) else { continue };
                let foe = b.foe_of(&unit).unwrap().clone();
                let carried: Vec<crate::Component> = b.carried(&unit).into_iter().cloned().collect();
                met += 1;
                carrying += usize::from(!carried.is_empty());
                assert!(carried.len() <= 1);
                for piece in &carried {
                    assert!(!piece.plain && (piece.rare || foe.drops.is_empty() || foe.drops.contains(&piece.place)), "{} on a {}", piece.name, foe.name);
                    rare += usize::from(piece.rare);
                }
                b.drops.clear();
                b.damage(id, Part::Body, 10_000, How::Acid);
                let dropped: Vec<&str> = b.drops.iter().filter(|d| d.cell == unit.cell).map(|d| REAL.components[d.piece as usize].id.as_str()).collect();
                assert_eq!(dropped, carried.iter().map(|c| c.id.as_str()).collect::<Vec<_>>());
            }
        }
    }
    let one_in = |n: usize| met as f64 / n as f64;
    assert!((0.7 * CARRIES as f64..1.3 * CARRIES as f64).contains(&one_in(carrying)), "one in {}", one_in(carrying));
    assert!((0.6 * RARE as f64..1.6 * RARE as f64).contains(&one_in(rare)), "one in {}", one_in(rare));
}

/// Puts down a component as if an enemy had dropped it.
fn drop(b: &mut Battle, piece: &str, cell: Cell) {
    let piece = REAL.components.iter().position(|c| c.id == piece).unwrap() as u16;
    b.drops.push(Drop { cell, piece, held: None });
}

#[test]
fn whatever_is_dropped_is_picked_up_in_passing() {
    for (magnet, y, takes) in [(0, 3, true), (0, 4, false), (2, 4, true)] {
        let mut b = changed(&OPEN, RIG, at(0, 2), &[("husk_walker", at(9, 0))], |r| r.body.magnet = magnet);
        drop(&mut b, "drum", at(2, y));
        b.act(Action::Move { to: at(4, 2), facing: Dir::East }).unwrap();
        assert_eq!((b.spoils == ["drum"], b.drops.is_empty()), (takes, takes), "{magnet} {y}");
    }
    // What falls right beside it needs no trip.
    let mut b = changed(&OPEN, RIG, at(4, 2), &[("husk_walker", at(9, 0))], |_| {});
    drop(&mut b, "drum", at(4, 3));
    b.act(Action::Fire { side: Side::Left, aim: way(Dir::East) }).unwrap();
    assert_eq!(b.spoils, ["drum"]);
}

#[test]
fn a_cleared_map_gives_up_everything_on_it() {
    let mut b = changed(&OPEN, RIG, at(0, 2), &[("husk_walker", at(9, 0))], |_| {});
    b.goal = Goal::Clear;
    drop(&mut b, "drum", at(9, 4));
    let id = b.enemies().next().unwrap().id;
    b.damage(id, Part::Body, 10_000, How::Acid);
    b.act(Action::EndTurn).unwrap();
    assert_eq!((b.ended, b.spoils.as_slice()), (Some(Outcome::Won), ["drum".to_string()].as_slice()));
}

// ---- What each enemy gets up to ----

/// One of the game's own enemies, awake, on open ground with the mech.
fn meet(rows: &[&str], who: &str, mech: Cell, cell: Cell) -> (Battle, u32) {
    let rig = sample::rig(RIG);
    let mission = Mission { goal: Goal::Cross, alarm: 999, hunters: vec![vec![REAL.foe("mine_crab").unwrap()]], tough: 0, ..REAL.missions[0].clone() };
    let mut b = Battle::on(&REAL, crate::battle::tests::map(rows), rig, mech, vec![(REAL.foe(who).unwrap(), 0, cell)], &mission, Rng::new(3));
    b.units[1].awake = true;
    b.calm = true;
    let id = b.units[1].id;
    (b, id)
}

#[test]
fn a_burrower_can_only_be_hit_when_its_about_to_strike() {
    let (mut b, id) = meet(&OPEN, "burrower", at(0, 2), at(8, 2));
    b.units[1].threats = [None; SIDES];
    let hit = |b: &mut Battle| {
        let had = b.unit(id).unwrap().armour[0];
        b.perform(MECH, Source::Arm(Side::Right), Attack { shape: Shape::Beam, damage: 20, reach: 12, rounds: 1, ..RAM }, way(Dir::East));
        had - b.unit(id).unwrap().armour[0]
    };
    assert_eq!(hit(&mut b), 0);
    b.units[1].threats[0] = Some(Threat { source: Source::Own, aim: way(Dir::West) });
    assert!(hit(&mut b) > 0);
}

#[test]
fn a_thief_makes_off_with_what_was_dropped() {
    let (mut b, id) = meet(&OPEN, "magpie", at(0, 2), at(9, 2));
    let own = b.carried(b.unit(id).unwrap()).len();
    assert_eq!(own, 1, "it's never empty-handed");
    drop(&mut b, "drum", at(7, 2));
    b.act(Action::EndTurn).unwrap();
    assert_eq!(b.drops[0].held, Some(id));
    assert_eq!(b.carried(b.unit(id).unwrap()).len(), 2);
    b.act(Action::Move { to: at(4, 2), facing: Dir::East }).unwrap();
    assert!(b.spoils.is_empty(), "it isn't lying there any more");
    b.damage(id, Part::Body, 10_000, How::Acid);
    assert!(b.drops.len() == 2 && b.drops.iter().all(|d| d.held.is_none()));
}

#[test]
fn a_jammer_stops_gadgets_until_its_gone() {
    let (mut b, id) = meet(&OPEN, "jammer", at(0, 2), at(5, 2));
    let decoy = REAL.component("decoy").unwrap();
    Arc::make_mut(&mut b.rig).body.gadgets[2] =
        Some(crate::Gadget { id: decoy.id.clone(), name: decoy.name.clone(), trick: Trick::Decoy, power: 0, reach: 3, heat: 0, wait: 3 });
    let far = b.unit(id).unwrap().cell.apart(at(0, 2));
    assert!(far <= 5 && b.gadget_ready(2) == Err(Refused::Jammed), "{far}");
    b.damage(id, Part::Body, 10_000, How::Acid);
    assert!(b.gadget_ready(2).is_ok());
}

#[test]
fn a_repair_drone_goes_to_whoever_is_worst_hurt() {
    let (mut b, _) = meet(&OPEN, "repair_drone", at(0, 2), at(9, 0));
    let husk = b.place(REAL.foe("sentry_gun").unwrap(), 0, at(6, 3));
    let at_husk = b.units.iter().position(|u| u.id == husk).unwrap();
    b.units[at_husk].awake = true;
    b.units[at_husk].armour[0] = 10;
    // Two turns to get there, and it mends at the end of the next.
    for _ in 0..3 {
        b.act(Action::EndTurn).unwrap();
    }
    assert_eq!(b.unit(husk).unwrap().armour[0], 30);
}

#[test]
fn a_carrier_never_has_more_than_a_few_mites_out() {
    let (mut b, _) = meet(&["...............", "...............", "..............."], "carrier", at(0, 1), at(14, 1));
    Arc::make_mut(&mut b.rig).body.plating = 1000;
    let mut most = 0;
    for _ in 0..12 {
        b.act(Action::EndTurn).unwrap();
        let mites = b.enemies().filter(|u| b.name_of(u) == "Mite").count();
        assert!(b.enemies().filter(|u| b.name_of(u) == "Mite").all(|u| b.carried(u).is_empty()));
        most = most.max(mites);
    }
    assert_eq!(most, BROOD);
}

#[test]
fn a_mine_under_the_mech_goes_off_at_once() {
    let (mut b, id) = meet(&OPEN, "minelayer", at(2, 2), at(6, 2));
    b.units[1].threats[0] = Some(Threat { source: Source::Own, aim: Aim::Spot(at(2, 2)) });
    let had = b.units[0].armour[1];
    b.land_threats();
    assert!(b.units[0].armour[1] < had && b.hazards.is_empty());
    b.unit_mut(id).unwrap().threats[0] = Some(Threat { source: Source::Own, aim: Aim::Spot(at(3, 2)) });
    b.land_threats();
    assert!(b.lying(at(3, 2), Lying::Mine));
}

#[test]
fn rival_mechs_are_all_different_and_drop_what_still_works() {
    let mut seen = std::collections::HashSet::new();
    for seed in 0..80 {
        let rig = sample::rig(RIG);
        let mission = &REAL.missions[0];
        let mut b = Battle::on(&REAL, map(&OPEN), rig, at(0, 2), vec![(REAL.foe("rival").unwrap(), 0, at(8, 2))], mission, Rng::new(seed));
        let me = b.units[1];
        let rival = b.rig_of(&me).unwrap().clone();
        let pieces: Vec<&String> = rival.weapons.iter().flatten().flat_map(|w| &w.pieces).chain(&rival.chassis.pieces).chain(&rival.body.pieces).collect();
        assert!(pieces.iter().all(|p| !REAL.component(p).unwrap().rare));
        assert_eq!(b.full_armour(&me), me.armour);
        seen.insert(format!("{rival:?}"));
        let whole = b.carried(&me).len();
        assert!((1..=5).contains(&whole));
        // Whatever is shot off it is gone.
        let left = rival.weapon(Side::Left).unwrap().pieces.iter().any(|p| !REAL.component(p).unwrap().plain);
        b.damage(me.id, Part::Left, 10_000, How::Acid);
        assert_eq!(b.carried(b.unit(me.id).unwrap()).len(), whole - usize::from(left));
        b.damage(me.id, Part::Body, 10_000, How::Acid);
        assert_eq!(b.drops.len(), whole - usize::from(left));
    }
    assert!(seen.len() > 75, "{}", seen.len());
}

/// Every enemy, on its own with the mech for a while, gets round to doing something.
#[test]
fn every_enemy_does_something() {
    for foe in REAL.foes.iter().filter(|f| !f.nature.tame && !f.nature.target) {
        let mut lost = 0;
        for seed in 0..3 {
            let rows = ["............"; 7];
            let mission = &REAL.missions[0];
            let mut b = Battle::on(&REAL, map(&rows), sample::rig(RIG), at(0, 3), vec![(REAL.foe(&foe.id).unwrap(), 0, at(4, 3))], mission, Rng::new(seed));
            (b.alarm, b.calm) = (999, true);
            let full: i32 = b.units[0].armour.iter().sum();
            for _ in 0..8 {
                let _ = b.act(Action::EndTurn);
            }
            lost += full - b.mech().map_or(0, |m| m.armour.iter().sum::<i32>());
        }
        let helps = foe.attack.is_none() && foe.rig.is_none() && !foe.scavenged && foe.hatches.is_empty() && foe.grows.is_empty();
        assert_eq!(lost > 0, !helps, "{}", foe.name);
    }
}

/// Each area has its own people, and somebody at the end that nobody else has.
#[test]
fn every_area_has_its_own_look_enemies_and_boss() {
    let mut met: Vec<&str> = Vec::new();
    let mut biomes: Vec<&str> = Vec::new();
    for area in &REAL.areas {
        assert_eq!((area.maps.len(), area.maps.iter().map(|m| REAL.missions[*m].goal).collect::<Vec<_>>()), (4, vec![Goal::Cross, Goal::Find, Goal::Clear, Goal::Clear]), "{}", area.name);
        let new = area.roster.iter().map(|f| REAL.foes[*f].id.as_str()).filter(|f| !met.contains(f)).collect::<Vec<_>>();
        assert!(new.len() >= 4, "{} has only {new:?} to itself", area.name);
        met.extend(new);
        let last = &REAL.missions[*area.maps.last().unwrap()];
        let boss = last.groups.iter().flatten().filter(|any| any.len() == 1).map(|any| &REAL.foes[any[0]]).find(|f| f.class.is_none());
        let boss = boss.unwrap_or_else(|| panic!("{} has no boss", area.name));
        assert!(!met.contains(&boss.id.as_str()) && boss.armour >= 190, "{}", boss.name);
        met.push(&boss.id);
        assert!(!biomes.contains(&area.biome.as_str()));
        biomes.push(&area.biome);
    }
    // And everybody turns up somewhere.
    let nowhere = REAL.foes.iter().filter(|f| f.class.is_some() && !met.contains(&f.id.as_str()) && !f.scavenged);
    assert_eq!(nowhere.map(|f| f.name.as_str()).collect::<Vec<_>>(), Vec::<&str>::new());
}

#[test]
fn a_boss_takes_turns_with_its_two_attacks() {
    let rows = ["............"; 7];
    let (mut b, id) = meet(&rows, "landship", at(2, 3), at(7, 3));
    let mut used = Vec::new();
    for _ in 0..6 {
        b.units[0].armour = [500; PARTS];
        b.act(Action::EndTurn).unwrap();
        used.extend(b.unit(id).unwrap().threats[0].map(|t| t.source));
    }
    assert!(used.windows(2).all(|w| w[0] != w[1]) && used.len() == 6, "{used:?}");
    // From where only one of them can reach, it uses that one.
    let (mut b, id) = meet(&rows, "kraken", at(0, 3), at(10, 3));
    b.units[1].stuck = true;
    b.turn = 1;
    b.wake_and_plan();
    assert_eq!(b.unit(id).unwrap().threats[0].map(|t| t.source), Some(Source::Own), "its arms, because it's too far off for the rest");
}

#[test]
fn an_area_can_be_hot_or_cold_or_hard_to_see_in() {
    let there = |id: &str| {
        let area = REAL.find_area(id).unwrap();
        let b = Battle::new(&REAL, &REAL.missions[area.maps[0]], sample::rig(RIG), 5);
        (b.rig.body.cooling, b.sight())
    };
    let usual = there("overgrown_war");
    assert_eq!(usual, (30, SIGHT));
    assert!(there("cinder_peak").0 < usual.0 && there("whiteout").0 > usual.0);
    assert!(there("lights_out").1 < usual.1);
}

// ---- What bodies and chassis do ----

const RIG: [&str; 4] = ["legs", "hauler", "autocannon", "laser"];

#[test]
fn armour_can_favour_a_side_or_a_kind_of_damage() {
    let hurt = |change: &dyn Fn(&mut Rig), from: Option<Dir>, kind: Damage| {
        let mut b = changed(&OPEN, RIG, at(4, 2), &[], |r| change(r));
        let full = b.rig.armour();
        b.hurt(MECH, Blow::plain(40, How::Shot(kind)), from);
        full.iter().sum::<i32>() - b.mech().unwrap().armour.iter().sum::<i32>()
    };
    let (ahead, behind, left) = (Some(Dir::East), Some(Dir::West), Some(Dir::North));
    assert_eq!(hurt(&|_| {}, ahead, Damage::Ballistic), 40);
    assert_eq!(hurt(&|r| r.body.front = 25, ahead, Damage::Ballistic), 30);
    assert_eq!(hurt(&|r| r.body.front = 25, behind, Damage::Ballistic), 40);
    assert_eq!(hurt(&|r| r.body.rear = 50, behind, Damage::Ballistic), 20);
    assert_eq!(hurt(&|r| r.body.guards = 50, left, Damage::Ballistic), 20);
    assert_eq!(hurt(&|r| r.body.resist = [0, 50, 0, -50], ahead, Damage::Explosive), 20);
    assert_eq!(hurt(&|r| r.body.resist = [0, 50, 0, -50], ahead, Damage::Chemical), 60);
    assert_eq!(hurt(&|r| r.body.plating = 6, behind, Damage::Energy), 34);
}

#[test]
fn a_kill_switch_works_once() {
    let mut b = changed(&OPEN, RIG, at(4, 2), &[], |r| r.body.last_stand = true);
    b.damage(MECH, Part::Body, 10_000, How::Overheated);
    assert_eq!(b.mech().unwrap().armour[0], 1);
    b.damage(MECH, Part::Body, 10_000, How::Overheated);
    assert!(b.mech().is_none());
}

#[test]
fn something_that_floats_crosses_water_and_never_drowns() {
    let rows = [".~~~......", ".~~~......", ".~~~......"];
    let mut b = changed(&rows, RIG, at(0, 1), &[], |r| r.chassis.floats = 1);
    // Water costs two moves a tile, and the mech has four.
    let reach = b.reach().unwrap();
    assert_eq!((reach.cheapest(at(2, 1)).map(|c| c.1), reach.cheapest(at(3, 1))), (Some(4), None));
    b.act(Action::Move { to: at(1, 1), facing: Dir::East }).unwrap();
    assert!(b.shove(MECH, Dir::East, None) && b.mech().unwrap().cell == at(2, 1));
    let mut sinks = battle(&rows, RIG, at(0, 1), &[]);
    assert!(sinks.reach().unwrap().cheapest(at(1, 1)).is_none() && !sinks.shove(MECH, Dir::East, None));
}

#[test]
fn a_brace_takes_the_shove_out_of_a_shove() {
    for (braced, x) in [(0, 6), (1, 5), (3, 4)] {
        let mut b = changed(&OPEN, RIG, at(4, 2), &[], |r| r.chassis.braced = braced);
        let strikes = [Strike { cell: at(4, 2), damage: 0, way: Some(Dir::East), push: 2, jumped: None }];
        b.displace(&strikes, &[Some(MECH)], 0, at(3, 2));
        assert_eq!(b.mech().unwrap().cell.x, x);
    }
}

#[test]
fn a_shock_plate_answers_whoever_is_close() {
    let mut b = changed(&OPEN, RIG, at(4, 2), &[("husk_walker", at(5, 2))], |r| r.body.zaps = 15);
    threaten(&mut b, 1, Source::Own, way(Dir::West));
    b.land();
    assert_eq!(b.unit(1).unwrap().armour[0], 35);
}

// ---- Gadgets ----

/// A battle with one gadget on the mech's nose, and one use of it.
fn with(trick: Trick, power: i32, reach: i32, rows: &[&str], start: Cell, foes: &[(&str, Cell)]) -> Battle {
    changed(rows, RIG, start, foes, |r| {
        r.body.gadgets[0] = Some(crate::parts::Gadget { id: String::new(), name: String::new(), trick, power, reach, heat: 0, wait: 2 });
    })
}

fn press(b: &mut Battle, aim: Aim) -> Vec<Event> {
    b.act(Action::Gadget { slot: 0, aim }).unwrap()
}

#[test]
fn a_turbo_sprints_but_cant_shoot() {
    let mut b = with(Trick::Turbo, 4, 0, &OPEN, at(1, 2), &[]);
    let had = b.moves;
    press(&mut b, way(Dir::East));
    assert_eq!((b.moves, b.ready(LEFT)), (had + 4, Err(Refused::Sprinting)));
    assert_eq!(b.gadget_ready(0), Err(Refused::Reloading(3)));
    b.act(Action::EndTurn).unwrap();
    assert!(b.ready(LEFT).is_ok() && b.moves == had && b.gadget_ready(0) == Err(Refused::Reloading(2)));
    b.act(Action::EndTurn).unwrap();
    b.act(Action::EndTurn).unwrap();
    let aim = b.aims(LEFT)[0];
    b.act(Action::Fire { side: LEFT, aim }).unwrap();
    assert_eq!(b.gadget_ready(0), Err(Refused::Fired));
}

#[test]
fn jump_jets_go_over_anything_and_land_hard() {
    let rows = ["..R.......", "..R.......", "..R......."];
    let mut b = with(Trick::Jump, 15, 4, &rows, at(1, 1), &[("husk_walker", at(5, 1))]);
    assert!(b.reach().unwrap().cheapest(at(4, 1)).is_none());
    assert!(!b.gadget_aims(0).contains(&Aim::Spot(at(5, 1))) && !b.gadget_aims(0).contains(&Aim::Spot(at(2, 1))));
    let events = press(&mut b, Aim::Spot(at(4, 1)));
    assert!(events.contains(&Event::Flew { unit: MECH, from: at(1, 1), to: at(4, 1), facing: Dir::East }));
    let husk = b.unit(1).unwrap();
    assert_eq!((b.mech().unwrap().cell, husk.cell, husk.armour[0]), (at(4, 1), at(6, 1), 35));
}

#[test]
fn a_ram_hits_harder_the_further_it_comes() {
    let damage = |x: i32| {
        let mut b = with(Trick::Ram, 20, 4, &OPEN, at(1, 2), &[("gun_hound", at(x, 2))]);
        b.unit_mut(1).unwrap().armour[0] = 1000;
        press(&mut b, way(Dir::East));
        assert_eq!(b.mech().unwrap().cell, at(x - 1, 2));
        1000 - b.unit(1).unwrap().armour[0]
    };
    assert_eq!((damage(2), damage(4)), (20, 40));
}

#[test]
fn a_winch_moves_whichever_isnt_fixed() {
    let mut b = with(Trick::Winch, 0, 5, &OPEN, at(1, 2), &[("husk_walker", at(5, 2))]);
    press(&mut b, way(Dir::East));
    assert_eq!(b.unit(1).unwrap().cell, at(2, 2));
    let mut b = with(Trick::Winch, 0, 5, &OPEN, at(1, 2), &[("sentry_gun", at(5, 2))]);
    press(&mut b, way(Dir::East));
    assert_eq!((b.unit(1).unwrap().cell, b.mech().unwrap().cell), (at(5, 2), at(4, 2)));
}

#[test]
fn a_pulse_switches_off_whoever_is_close() {
    let mut b = with(Trick::Pulse, 10, 1, &OPEN, at(4, 2), &[("husk_walker", at(5, 2))]);
    threaten(&mut b, 1, Source::Own, way(Dir::West));
    press(&mut b, way(Dir::East));
    let husk = b.unit(1).unwrap();
    assert!(husk.stuck && husk.threats.iter().all(Option::is_none) && husk.armour[0] == 40);
}

#[test]
fn a_dome_an_anchor_and_a_repair_arm_keep_it_standing() {
    let blow = Blow::plain(50, How::Shot(Damage::Ballistic));
    let mut b = with(Trick::Dome, 40, 0, &OPEN, at(4, 2), &[]);
    let full = b.mech().unwrap().armour[0];
    press(&mut b, way(Dir::East));
    b.hurt(MECH, blow, Some(Dir::East));
    assert_eq!(b.mech().unwrap().armour[0], full - 10);
    let mut b = with(Trick::Anchor, 0, 0, &OPEN, at(4, 2), &[]);
    press(&mut b, way(Dir::East));
    b.hurt(MECH, blow, Some(Dir::East));
    assert_eq!((b.mech().unwrap().armour[0], b.moves, b.shove(MECH, Dir::East, None)), (full - 35, 0, false));
    let mut b = with(Trick::Mend, 25, 0, &OPEN, at(4, 2), &[]);
    assert_eq!(b.gadget_ready(0), Err(Refused::Pointless));
    b.hurt(MECH, blow, Some(Dir::East));
    press(&mut b, way(Dir::East));
    assert_eq!(b.mech().unwrap().armour[0], full - 25);
}

#[test]
fn an_overdrive_loads_everything_and_a_flush_cools_it() {
    let mut b = with(Trick::Overdrive, 0, 0, &OPEN, at(1, 2), &[]);
    assert_eq!(b.gadget_ready(0), Err(Refused::Pointless));
    let aim = b.aims(LEFT)[0];
    b.act(Action::Fire { side: LEFT, aim }).unwrap();
    assert!(b.ready(LEFT).is_err());
    press(&mut b, way(Dir::East));
    assert!(b.ready(LEFT).is_ok());
    let mut b = with(Trick::Flush, 0, 0, &OPEN, at(1, 2), &[]);
    b.units[0].heat = 60;
    press(&mut b, way(Dir::East));
    assert_eq!(b.mech().unwrap().heat, 0);
}

#[test]
fn oil_stops_whoever_follows_and_burns_all_at_once() {
    let mut b = with(Trick::Oil, 4, 1, &OPEN, at(6, 2), &[]);
    press(&mut b, way(Dir::East));
    assert_eq!(b.hazards.iter().filter(|h| h.what == Lying::Oil).count(), 5);
    let mut path = vec![at(9, 2), at(8, 2), at(7, 2), at(6, 2)];
    assert!(b.slip(&mut path) && path.last() == Some(&at(7, 2)));
    assert!(b.reach().unwrap().path(at(4, 2), Dir::West).len() == 3, "you know where you left it");
    b.lay(Hazard { cell: at(7, 2), what: Lying::Fire, turns: 2, ours: true, attack: Attack::default() });
    assert_eq!(b.hazards.iter().filter(|h| h.what == Lying::Fire).count(), 5);
    assert!(!b.hazards.iter().any(|h| h.what == Lying::Oil));
}

#[test]
fn a_decoy_draws_fire_and_runs_down() {
    let mut b = with(Trick::Decoy, 0, 3, &OPEN, at(1, 2), &[("gun_hound", at(8, 2))]);
    b.unit_mut(1).unwrap().awake = true;
    press(&mut b, Aim::Spot(at(4, 2)));
    let (mech, decoy) = (b.mech().unwrap().armour, b.allies().next().unwrap().id);
    b.act(Action::EndTurn).unwrap();
    b.act(Action::EndTurn).unwrap();
    assert_eq!(b.mech().unwrap().armour, mech);
    assert!(b.unit(decoy).is_none_or(|u| u.armour[0] < 25), "it's been shot at");
    for _ in 0..3 {
        b.act(Action::EndTurn).unwrap();
    }
    assert!(b.unit(decoy).is_none());
}

#[test]
fn a_mine_and_smoke_go_where_theyre_put() {
    let mut b = with(Trick::Mine, 40, 1, &OPEN, at(4, 2), &[]);
    press(&mut b, Aim::Spot(at(5, 2)));
    assert!(b.lying(at(5, 2), Lying::Mine));
    let mut b = with(Trick::Smoke, 3, 4, &OPEN, at(4, 2), &[]);
    press(&mut b, Aim::Spot(at(7, 2)));
    assert!(b.map.tile(at(7, 1)).smoke && b.map.tile(at(8, 2)).smoke);
}

/// The mech goes round a mine, however far that is. It only treads on one it's sent to.
#[test]
fn the_mech_goes_round_a_mine() {
    let mut b = battle(&OPEN, GUNS, at(1, 1), &[]);
    b.lay(Hazard { cell: at(2, 1), what: Lying::Mine, turns: 1, ours: false, attack: Attack { damage: 20, ..Attack::default() } });
    let reach = b.reach().unwrap();
    assert_eq!(reach.cost(at(3, 1), Dir::East), Some(4), "round it");
    assert!(!reach.path(at(3, 1), Dir::East).contains(&at(2, 1)));
    assert_eq!(reach.cost(at(2, 1), Dir::East), Some(1), "onto it");
    b.act(Action::Move { to: at(3, 1), facing: Dir::East }).unwrap();
    assert!(b.units[0].cell == at(3, 1) && b.lying(at(2, 1), Lying::Mine));
    // In a passage one tile wide there's no way past.
    let mut b = battle(&["#######", ".......", "#######"], GUNS, at(1, 1), &[]);
    b.lay(Hazard { cell: at(3, 1), what: Lying::Mine, turns: 1, ours: false, attack: Attack::default() });
    let reach = b.reach().unwrap();
    assert!(reach.cost(at(3, 1), Dir::East).is_some() && reach.cost(at(4, 1), Dir::East).is_none());
}

#[path = "twist_tests.rs"]
mod twists;

// ---- Actions ----

#[test]
fn a_turn_is_three_actions_whatever_they_are() {
    let mut b = battle(&OPEN, ["legs", "hauler", "laser", "shotgun"], at(1, 2), &[]);
    let go = |b: &mut Battle, x: i32, facing: Dir| b.act(Action::Move { to: at(x, 2), facing }).map(|_| ());
    assert_eq!(b.actions, ACTIONS);
    // Being told to stay as it is takes nothing.
    go(&mut b, 1, Dir::East).unwrap();
    assert_eq!(b.actions, 3);
    go(&mut b, 2, Dir::East).unwrap();
    fire(&mut b, LEFT, Dir::East).unwrap();
    fire(&mut b, RIGHT, Dir::East).unwrap();
    assert_eq!(b.actions, 0);
    // There are moves left, but nothing left to spend on them.
    assert!(b.moves > 0 && b.reach().is_none());
    assert_eq!(go(&mut b, 3, Dir::East), Err(Refused::Spent));
    assert_eq!(b.ready(LEFT).map(|_| ()), Err(Refused::Spent));
    b.act(Action::EndTurn).unwrap();
    assert_eq!(b.actions, ACTIONS);
    // A turn on the spot is an action, even where it costs no moves.
    go(&mut b, 2, Dir::South).unwrap();
    assert_eq!((b.actions, b.moves), (2, b.full_moves));
}

#[test]
fn a_gadget_takes_an_action_too() {
    let mut b = battle(&OPEN, ["legs", "scout", "laser", ""], at(1, 2), &[]);
    b.rig = Arc::new({
        let mut rig = (*b.rig).clone();
        rig.body.gadgets[0] = Some(crate::Gadget { id: "turbo".into(), name: "Turbo".into(), trick: Trick::Turbo, power: 4, reach: 0, heat: 0, wait: 1 });
        rig
    });
    b.act(Action::Gadget { slot: 0, aim: way(Dir::East) }).unwrap();
    assert_eq!(b.actions, 2);
    b.actions = 0;
    assert_eq!(b.gadget_ready(0), Err(Refused::Spent));
}

// ---- The storm ----

const LONG: [&str; 3] = ["........................"; 3];

/// A battle with a storm on the way, and nobody else about.
fn stormy(start: i32) -> Battle {
    let mut b = battle(&LONG, ["legs", "scout", "", ""], at(start, 1), &[]);
    b.calm = false;
    b
}

fn body(b: &Battle) -> i32 {
    b.mech().map_or(0, |m| m.armour[Part::Body as usize])
}

#[test]
fn the_storm_shows_up_on_turn_three_and_takes_three_columns_a_turn() {
    let mut b = stormy(20);
    assert_eq!([1, 2, 3, 4, 5].map(|turn| b.cloud_on(turn)), [0, 0, 0, 3, 6]);
    assert_eq!(b.cloud_on(i32::MAX), 24, "the whole strip, on a map to cross");
    b.goal = Goal::Clear;
    assert_eq!(b.cloud_on(99), 24 - b.map.width, "but it leaves somewhere to fight");
    b.goal = Goal::Cross;
    b.act(Action::EndTurn).unwrap();
    assert!(b.act(Action::EndTurn).unwrap().contains(&Event::Swept { front: 0, next: 3 }));
    assert!(b.act(Action::EndTurn).unwrap().contains(&Event::Swept { front: 3, next: 6 }));
}

#[test]
fn three_turns_in_the_storm_is_the_end() {
    let mut b = stormy(0);
    let full = body(&b);
    for _ in 0..3 {
        b.act(Action::EndTurn).unwrap();
    }
    assert_eq!((b.turn, body(&b)), (4, full), "it bites when a turn ends, not when it comes");
    assert_eq!(b.forecast().0.mech().unwrap().armour[0], full - (full + 3) / 4);
    b.act(Action::EndTurn).unwrap();
    assert_eq!(body(&b), full - (full + 3) / 4);
    b.act(Action::EndTurn).unwrap();
    assert_eq!(body(&b), full - (full + 3) / 4 - (full + 1) / 2);
    b.act(Action::EndTurn).unwrap();
    assert_eq!((b.mech(), b.ended), (None, Some(Outcome::Lost)));
}

#[test]
fn getting_out_of_the_storm_starts_the_count_again() {
    let mut b = stormy(2);
    let full = body(&b);
    for _ in 0..4 {
        b.act(Action::EndTurn).unwrap();
    }
    assert_eq!((b.mech().unwrap().caught, body(&b)), (1, full - (full + 3) / 4));
    // Out in front of it, and then caught again.
    b.units[0].cell = at(8, 1);
    b.act(Action::EndTurn).unwrap();
    assert_eq!(b.mech().unwrap().caught, 0);
    b.act(Action::EndTurn).unwrap();
    assert_eq!((b.mech().unwrap().caught, body(&b)), (1, full - 2 * ((full + 3) / 4)));
}

#[test]
fn the_storm_takes_enemies_and_leaves_nothing_behind() {
    let mut b = battle(&LONG, ["legs", "scout", "", ""], at(20, 1), &[("sentry_gun", at(1, 1))]);
    b.calm = false;
    (b.goal, b.units[1].carries) = (Goal::Clear, Some(0));
    for _ in 0..5 {
        b.act(Action::EndTurn).unwrap();
        assert!(b.unit(1).is_some() && b.ended.is_none());
    }
    b.act(Action::EndTurn).unwrap();
    assert_eq!((b.unit(1), b.scrap, b.drops.len(), b.ended), (None, 0, 0, Some(Outcome::Won)));
}
