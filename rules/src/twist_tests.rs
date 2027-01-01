//! What each area does that no other does, and what the enemies do that isn't a shot.

use super::super::*;
use super::{OPEN, at, map, press, way};
use crate::map::Map;
use crate::parts::Twist;
use crate::sample::{self, REAL};

const LEFT: Side = Side::Left;
const WIDE: [&str; 7] = ["............"; 7];

/// A battle with the real enemies, all awake, somewhere that does this.
fn somewhere(twist: Twist, rows: &[&str], rig: [&str; 4], start: Cell, foes: &[(&str, Cell)]) -> Battle {
    let mut content = (**REAL).clone();
    for a in &mut content.areas {
        a.twist = twist;
    }
    let mission = Mission { goal: Goal::Cross, alarm: 999, ..REAL.missions[0].clone() };
    let placed = foes.iter().map(|(id, c)| (REAL.foe(id).expect("an enemy"), 0, *c)).collect();
    let mut b = Battle::on(&Arc::new(content), map(rows), sample::rig(rig), start, placed, &mission, Rng::new(3));
    // They've had a turn already, so put them back.
    for (u, (_, cell)) in b.units[1..].iter_mut().zip(foes) {
        (u.cell, u.awake, u.age, u.threats) = (*cell, true, 0, [None; SIDES]);
    }
    b.hazards.clear();
    b.calm = true;
    b
}

fn nowhere(rows: &[&str], rig: [&str; 4], start: Cell, foes: &[(&str, Cell)]) -> Battle {
    somewhere(Twist::None, rows, rig, start, foes)
}

fn total(b: &Battle) -> i32 {
    b.mech().unwrap().armour.iter().sum()
}

fn fire(b: &mut Battle, aim: Aim) -> Vec<Event> {
    b.act(Action::Fire { side: LEFT, aim }).unwrap()
}

/// How many tiles the left gun's shot covers.
fn covers(b: &Battle, aim: Aim) -> usize {
    let mech = b.mech().unwrap();
    b.strikes(mech, &b.attack_of(mech, Source::Arm(LEFT)).unwrap(), aim).1.len()
}

fn end(b: &mut Battle) -> Vec<Event> {
    b.act(Action::EndTurn).unwrap()
}

const AUTO: [&str; 4] = ["legs", "hauler", "autocannon", ""];
const BARE: [&str; 4] = ["legs", "hauler", "", ""];
const WHEELS: [&str; 4] = ["wheels", "scout", "", ""];

// ---- What the enemies do ----

#[test]
fn a_bubble_takes_one_whole_shot_and_then_grows_back() {
    let mut b = nowhere(&OPEN, AUTO, at(1, 2), &[("prototype", at(5, 2))]);
    b.rig = Arc::new({
        let mut rig = (*b.rig).clone();
        rig.weapons[0].as_mut().unwrap().attack.rounds = 4;
        rig
    });
    let full = b.unit(1).unwrap().armour[0];
    let events = fire(&mut b, way(Dir::East));
    // Every round of the same shot is lost on it.
    assert_eq!(events.iter().filter(|e| matches!(e, Event::Popped { .. })).count(), 1);
    assert_eq!(b.unit(1).unwrap().armour[0], full);
    assert!(!b.bubbled(b.unit(1).unwrap()));
    let wait = b.nature(b.unit(1).unwrap()).bubble;
    for turn in 0..wait {
        assert!(!b.bubbled(b.unit(1).unwrap()), "after {turn}");
        b.units[0].armour = [500; PARTS];
        end(&mut b);
    }
    assert!(b.bubbled(b.unit(1).unwrap()));
    // And without one it's like anybody else.
    b.units[1].bubble = 2;
    b.hurt(1, Blow::plain(10, How::Acid), None);
    assert!(b.unit(1).unwrap().armour[0] < full);
}

#[test]
fn something_quick_hops_out_of_the_way_once_a_turn() {
    let mut b = nowhere(&OPEN, ["legs", "hauler", "autocannon", "autocannon"], at(1, 2), &[("tumbleweed", at(5, 2))]);
    let full = b.unit(1).unwrap().armour[0];
    let events = fire(&mut b, way(Dir::East));
    let to = b.unit(1).unwrap().cell;
    assert!(events.contains(&Event::Dodged { unit: 1, from: at(5, 2), to }) && to != at(5, 2));
    assert_eq!(b.unit(1).unwrap().armour[0], full);
    // It's back in the line, and has used up its hop.
    b.units[1].cell = at(5, 2);
    b.act(Action::Fire { side: Side::Right, aim: way(Dir::East) }).unwrap();
    assert!(b.unit(1).is_none_or(|u| u.armour[0] < full));
}

#[test]
fn a_mirror_sends_a_straight_shot_back_but_only_from_the_front() {
    for (facing, back) in [(Dir::West, true), (Dir::East, false), (Dir::North, false)] {
        let mut b = nowhere(&OPEN, AUTO, at(1, 2), &[("obsidian_guard", at(5, 2))]);
        b.units[1].facing = facing;
        let (mine, its) = (total(&b), b.unit(1).unwrap().armour[0]);
        fire(&mut b, way(Dir::East));
        assert_eq!((total(&b) < mine, b.unit(1).unwrap().armour[0] < its), (back, !back), "{facing:?}");
    }
    // Something that comes down on it is no trouble.
    let mut b = nowhere(&OPEN, ["legs", "hauler", "mortar", ""], at(1, 2), &[("obsidian_guard", at(5, 2))]);
    b.units[1].facing = Dir::West;
    let mine = total(&b);
    let aims = b.aims(LEFT);
    assert!(aims.contains(&Aim::Spot(at(5, 2))));
    fire(&mut b, Aim::Spot(at(5, 2)));
    assert!(total(&b) == mine && b.unit(1).unwrap().armour[0] < REAL.foes[REAL.foe("obsidian_guard").unwrap()].armour);
}

#[test]
fn nobody_under_cover_can_be_hurt_until_its_gone() {
    let mut b = nowhere(&OPEN, AUTO, at(1, 2), &[("husk_walker", at(5, 2)), ("igloo", at(6, 3))]);
    let full = b.unit(1).unwrap().armour[0];
    assert!(b.covered(b.unit(1).unwrap()) && !b.covered(b.unit(2).unwrap()));
    fire(&mut b, way(Dir::East));
    assert_eq!(b.unit(1).unwrap().armour[0], full);
    // It can't hide itself.
    b.hurt(2, Blow::plain(1000, How::Shot(Damage::Ballistic)), None);
    assert!(b.unit(2).is_none() && !b.covered(b.unit(1).unwrap()));
    b.hurt(1, Blow::plain(10, How::Shot(Damage::Ballistic)), None);
    assert!(b.unit(1).unwrap().armour[0] < full);
}

#[test]
fn packed_snow_takes_only_so_much_from_each_round() {
    let mut b = nowhere(&OPEN, AUTO, at(1, 2), &[("snow_golem", at(5, 2))]);
    let most = b.nature(b.unit(1).unwrap()).padded;
    let full = b.unit(1).unwrap().armour[0];
    b.hurt(1, Blow::plain(200, How::Shot(Damage::Ballistic)), None);
    assert_eq!(b.unit(1).unwrap().armour[0], full - most);
}

#[test]
fn a_slime_comes_apart_twice() {
    let mut b = nowhere(&WIDE, AUTO, at(1, 3), &[("slime", at(6, 3))]);
    let named = |b: &Battle, name: &str| b.enemies().filter(|u| b.name_of(u) == name).count();
    b.hurt(1, Blow::plain(500, How::Shot(Damage::Energy)), None);
    assert_eq!((named(&b, "Slime"), named(&b, "Slimelet")), (0, 2));
    let small: Vec<u32> = b.enemies().map(|u| u.id).collect();
    for id in small {
        b.hurt(id, Blow::plain(500, How::Shot(Damage::Energy)), None);
    }
    assert_eq!((named(&b, "Slimelet"), named(&b, "Drip")), (0, 4));
    // Nobody is on top of anybody else, and all of them are up and about.
    let cells: std::collections::HashSet<Cell> = b.units.iter().map(|u| u.cell).collect();
    assert!(cells.len() == b.units.len() && b.units.iter().all(|u| u.awake));
}

#[test]
fn spawn_grows_up_if_its_left_alone() {
    let mut b = nowhere(&WIDE, BARE, at(0, 3), &[("frogspawn", at(9, 3))]);
    let turns = REAL.foes[REAL.foe("frogspawn").unwrap()].grown;
    for _ in 0..turns {
        assert_eq!(b.name_of(&b.units[1]), "Frogspawn");
        end(&mut b);
    }
    assert_eq!((b.units.len(), b.name_of(&b.units[1])), (2, "Bog Toad"));
}

#[test]
fn a_phoenix_comes_back_out_of_its_ashes() {
    let mut b = nowhere(&WIDE, BARE, at(0, 3), &[("phoenix", at(10, 3))]);
    b.hurt(1, Blow::plain(900, How::Shot(Damage::Ballistic)), None);
    assert_eq!(b.name_of(&b.units[1]), "Ashes");
    let mut burnt = b.clone();
    end(&mut b);
    end(&mut b);
    assert_eq!(b.name_of(&b.units[1]), "Phoenix");
    // Unless somebody sweeps them up.
    let id = burnt.units[1].id;
    burnt.hurt(id, Blow::plain(900, How::Shot(Damage::Ballistic)), None);
    assert_eq!(burnt.units.len(), 1);
}

#[test]
fn a_line_keeps_the_mech_close_until_its_broken() {
    let mut b = nowhere(&WIDE, BARE, at(3, 3), &[("leech", at(4, 3))]);
    b.tie(MECH, 1, 2);
    assert_eq!(b.held_by().map(|(u, line)| (u.id, line)), Some((1, 2)));
    let reach = b.reach().unwrap();
    assert!(reach.places().all(|(c, _)| c.apart(at(4, 3)) <= 2) && reach.cheapest(at(4, 1)).is_some());
    // It lasts as long as whoever is holding it does.
    end(&mut b);
    b.hurt(1, Blow::plain(900, How::Shot(Damage::Ballistic)), None);
    b.snap();
    assert!(b.held_by().is_none());
    assert!(b.reach().unwrap().cheapest(at(1, 3)).is_some());
}

#[test]
fn jumping_breaks_a_line() {
    let mut b = super::with(crate::parts::Trick::Jump, 0, 3, &OPEN, at(1, 2), &[("husk_walker", at(2, 2))]);
    b.tie(MECH, 1, 1);
    press(&mut b, Aim::Spot(at(4, 2)));
    assert!(b.held_by().is_none());
}

#[test]
fn a_web_stops_whoever_walks_into_it() {
    let mut b = nowhere(&WIDE, BARE, at(2, 3), &[]);
    for y in 0..7 {
        b.lay(Hazard { cell: at(4, y), what: Lying::Web, turns: 5, ours: false, attack: Attack::default() });
    }
    let reach = b.reach().unwrap();
    assert!(reach.cheapest(at(4, 3)).is_some() && reach.cheapest(at(5, 3)).is_none());
    b.act(Action::Move { to: at(4, 3), facing: Dir::East }).unwrap();
    assert!(b.reach().unwrap().places().all(|(c, _)| c == at(4, 3)));
    end(&mut b);
    // Getting out takes the whole of the next turn.
    let reach = b.reach().unwrap();
    assert!(reach.cheapest(at(5, 3)).is_some() && reach.cheapest(at(6, 3)).is_none());
    // And fire burns it off.
    b.lay(Hazard { cell: at(4, 3), what: Lying::Fire, turns: 2, ours: false, attack: Attack::default() });
    assert!(!b.lying(at(4, 3), Lying::Web));
}

// ---- What the areas do ----

#[test]
fn the_tide_hurts_whoever_is_down_in_it() {
    let rows = ["^^^^........"; 5];
    let tide = Twist::Tide { every: 3, damage: 20 };
    let lost = |start: Cell, floats: bool| {
        let mut b = somewhere(tide, &rows, BARE, start, &[]);
        if floats {
            let mut rig = (*b.rig).clone();
            rig.chassis.drive = Drive::Hover;
            b.rig = Arc::new(rig);
        }
        let full = total(&b);
        let each: Vec<i32> = (0..6).map(|_| {
            let shown = b.twist_in();
            let had = total(&b);
            end(&mut b);
            assert_eq!(shown == 0, b.turn % 3 == 1);
            had - total(&b)
        }).collect();
        assert_eq!(full - total(&b), each.iter().sum());
        each
    };
    // Its chassis and its body, every third turn.
    assert_eq!(lost(at(7, 2), false), [0, 0, 40, 0, 0, 40]);
    assert_eq!(lost(at(1, 2), false), [0; 6]);
    assert_eq!(lost(at(7, 2), true), [0; 6]);
}

#[test]
fn a_storm_blows_everybody_back_and_shortens_shots() {
    let rows = ["............", "............", ".....T......", "............", "............"];
    let mut b = somewhere(Twist::Storm { every: 2, reach: 3, blows: 2 }, &rows, AUTO, at(4, 2), &[("decoy", at(9, 4))]);
    b.units[1].stuck = true;
    // Along the next row, where there's no tree in the way.
    let far = |b: &Battle| {
        let mut b = b.clone();
        b.units[0].cell = at(4, 1);
        covers(&b, way(Dir::East))
    };
    assert!(far(&b) > 3);
    end(&mut b);
    assert_eq!(far(&b), 3);
    end(&mut b);
    // The tree kept the wind off it.
    assert_eq!(b.units[0].cell, at(4, 2));
    b.units[0].cell = at(4, 1);
    end(&mut b);
    end(&mut b);
    assert_eq!(b.units[0].cell, at(2, 1));
}

#[test]
fn acid_rain_gets_everything_that_isnt_beside_a_tree() {
    let rows = ["............", "....T.......", "............"];
    let acid = |start: Cell| {
        let mut b = somewhere(Twist::Rain { every: 1, acid: 4 }, &rows, AUTO, start, &[]);
        end(&mut b);
        b.units[0].acid
    };
    assert_eq!(acid(at(3, 1)), [0; PARTS]);
    // Everything it has: it has no gun on its right.
    assert_eq!(acid(at(8, 1)).iter().filter(|a| **a > 0).count(), 3);
}

/// A map with a gap two wide, and a road across it.
fn broken(rig: [&str; 4], start: Cell, foes: &[(&str, Cell)]) -> Battle {
    let mut b = somewhere(Twist::Gap { run: 5 }, &WIDE, rig, start, foes);
    for y in 0..6 {
        for x in [5, 6] {
            Arc::make_mut(&mut b.map).change(at(x, y), |t| t.gap = true);
        }
        Arc::make_mut(&mut b.map).leaps.push((at(4, y), at(7, y)));
    }
    b.set_moves();
    b
}

#[test]
fn a_gap_takes_a_run_up_or_jump_jets_or_the_long_way_round() {
    // Five moves are enough, if it's at the edge and facing the right way.
    let b = broken(WHEELS, at(4, 2), &[]);
    assert!(b.leaps() && b.reach().unwrap().cheapest(at(7, 2)).is_some());
    let over = b.reach().unwrap().path(at(7, 2), Dir::East);
    assert_eq!(over, [at(4, 2), at(7, 2)]);
    // Four aren't, so it has to go round by the last row.
    let b = broken(BARE, at(4, 2), &[]);
    assert!(!b.leaps() && b.reach().unwrap().places().all(|(c, _)| c.x < 6));
    let far = b.map.distances(Drive::Legs, [at(7, 2)]);
    assert!(far[b.map.index(at(4, 2))] >= 11);
    // Nothing can stand in it.
    assert!(b.map.cells().filter(|c| b.map.tile(*c).gap).all(|c| !b.going_of(&b.units[0]).stands_on(b.map.tile(c))));
}

#[test]
fn whoever_is_pushed_into_a_gap_is_gone_but_never_the_mech() {
    let mut b = broken(AUTO, at(2, 2), &[("husk_walker", at(4, 2))]);
    b.shove(1, Dir::East, None);
    assert!(b.unit(1).is_none());
    let mut b = broken(AUTO, at(4, 2), &[]);
    b.shove(MECH, Dir::East, None);
    assert_eq!(b.mech().unwrap().cell, at(4, 2));
}

#[test]
fn on_ice_every_move_ends_in_a_slide_of_one_tile_any_way_at_all() {
    let start = somewhere(Twist::Ice, &WIDE, BARE, at(2, 3), &[]);
    let mut seen = std::collections::BTreeSet::new();
    for seed in 0..60 {
        let mut b = start.clone();
        b.rng = Rng::new(seed);
        let events = b.act(Action::Move { to: at(4, 3), facing: Dir::East }).unwrap();
        let slid = events.iter().filter(|e| matches!(e, Event::Slid { from, .. } if *from == at(4, 3))).count();
        let mech = b.mech().unwrap();
        assert_eq!((slid, mech.cell.apart(at(4, 3)), mech.facing), (1, 1, Dir::East));
        // It costs nothing but the move, and turning on the spot isn't one.
        assert_eq!(b.moves, start.moves - 2);
        let cell = mech.cell;
        b.act(Action::Move { to: cell, facing: Dir::West }).unwrap();
        assert_eq!(b.mech().unwrap().cell, cell);
        seen.insert((cell.x, cell.y));
    }
    assert_eq!(seen.len(), 4);
}

#[test]
fn grip_spikes_and_hovering_all_stop_a_slide() {
    for (grip, spikes, drive, slides) in [(0, 0, Drive::Legs, true), (1, 0, Drive::Legs, false), (0, 5, Drive::Wheels, false), (0, 0, Drive::Hover, false)] {
        let mut b = somewhere(Twist::Ice, &WIDE, BARE, at(2, 3), &[]);
        let mut rig = (*b.rig).clone();
        (rig.chassis.grip, rig.chassis.spikes, rig.chassis.drive) = (grip, spikes, drive);
        b.rig = Arc::new(rig);
        b.act(Action::Move { to: at(3, 3), facing: Dir::East }).unwrap();
        assert_eq!(b.mech().unwrap().cell != at(3, 3), slides, "grip {grip}, spikes {spikes}, {drive:?}");
    }
}

#[test]
fn a_slide_never_goes_into_anything_or_off_a_ledge() {
    // Water, a rock, and somebody, which leaves one way to go.
    let rows = ["............", "....~.......", "...R........", "............"];
    let mut b = somewhere(Twist::Ice, &rows, BARE, at(4, 2), &[("husk_walker", at(5, 2))]);
    assert_eq!(b.slides_to(), [at(4, 3)]);
    // Nor does it take the mech back from the far edge.
    b.units[0].cell = at(11, 2);
    assert!(b.slides_to().is_empty());
    // A web holds it, and so does a line.
    let mut b = somewhere(Twist::Ice, &WIDE, BARE, at(4, 3), &[("husk_walker", at(8, 3))]);
    b.lay(Hazard { cell: at(4, 3), what: Lying::Web, turns: 5, ours: false, attack: Attack::default() });
    assert!(b.slides_to().is_empty());
    b.hazards.clear();
    b.tie(MECH, 1, 4);
    assert_eq!(b.slides_to(), [at(5, 3)]);
    let mut b = somewhere(Twist::Ice, &WIDE, BARE, at(4, 3), &[]);
    Arc::make_mut(&mut b.map).change(at(4, 3), |t| t.high = true);
    assert!(b.slides_to().is_empty());
}

#[test]
fn a_slide_is_a_surprise_until_it_happens_and_then_it_has() {
    let start = somewhere(Twist::Ice, &WIDE, BARE, at(2, 3), &[]);
    let (then, events, slid) = start.look_at_move(at(4, 3), Dir::East).unwrap();
    assert_eq!(then.mech().unwrap().cell, at(4, 3));
    assert!(!events.iter().any(|e| matches!(e, Event::Slid { .. })));
    assert_eq!(slid.len(), 4);
    let mut s = crate::Session::on(start);
    s.act(Action::Move { to: at(2, 3), facing: Dir::North }).unwrap();
    assert!(s.can_undo());
    s.act(Action::Move { to: at(4, 3), facing: Dir::East }).unwrap();
    assert!(!s.can_undo());
    assert!(slid.iter().any(|b| b.mech().unwrap().cell == s.battle().mech().unwrap().cell));
}

#[test]
fn a_slide_onto_a_mine_sets_it_off() {
    // Between two rocks, it can only go on or back.
    let rows = ["............", "......R.....", "............", "......R....."];
    let mut b = somewhere(Twist::Ice, &rows, BARE, at(8, 2), &[]);
    b.lay(Hazard { cell: at(5, 2), what: Lying::Mine, turns: 99, ours: false, attack: Attack { damage: 20, ..Attack::default() } });
    let before = total(&b);
    let after: Vec<i32> = b.look_at_move(at(6, 2), Dir::West).unwrap().2.iter().map(total).collect();
    assert_eq!(after.len(), 2);
    assert_eq!(after.iter().filter(|t| **t < before).count(), 1);
}

#[test]
fn the_mountain_aims_at_the_mech_but_says_so() {
    let mut b = somewhere(Twist::Eruption { every: 2, rocks: 4, damage: 30, fire: 2 }, &WIDE, BARE, at(5, 3), &[]);
    end(&mut b);
    assert!(b.rocks.len() == 4 && b.rocks[0] == at(5, 3));
    let mut stays = b.clone();
    let had = total(&b);
    end(&mut stays);
    assert!(total(&stays) < had && stays.lying(at(5, 3), Lying::Fire) && stays.rocks.is_empty());
    let to = b.reach().unwrap().places().map(|(c, _)| c).find(|c| b.safe(*c)).unwrap();
    b.act(Action::Move { to, facing: Dir::East }).unwrap();
    end(&mut b);
    assert_eq!(total(&b), had);
}

#[test]
fn live_wires_hurt_whoever_is_under_them_and_stop_whoever_isnt_yet() {
    let mut b = somewhere(Twist::Wires { every: 2, lines: 0, damage: 15 }, &WIDE, BARE, at(3, 3), &[]);
    for y in 0..7 {
        Arc::make_mut(&mut b.map).change(at(5, y), |t| t.wire = true);
    }
    assert!(!b.live(at(5, 3)) && b.reach().unwrap().cheapest(at(6, 3)).is_some());
    end(&mut b);
    assert!(b.live(at(5, 3)) && b.reach().unwrap().cheapest(at(6, 3)).is_none());
    b.units[0].cell = at(5, 3);
    let had = total(&b);
    end(&mut b);
    assert!(total(&b) < had && b.moves == 0);
}

#[test]
fn the_dark_shortens_everything_that_cant_see_through_smoke() {
    let row = |b: &Battle| covers(b, way(Dir::East));
    let mut b = somewhere(Twist::Dark { reach: 3 }, &OPEN, AUTO, at(1, 2), &[]);
    assert_eq!(row(&b), 3);
    let mut rig = (*b.rig).clone();
    rig.weapons[0].as_mut().unwrap().attack.sees = true;
    b.rig = Arc::new(rig);
    assert_eq!(row(&b), 8);
}

#[test]
fn the_works_builds_against_whatever_beat_the_last_one() {
    let mut b = somewhere(Twist::Learns { less: 50 }, &OPEN, AUTO, at(1, 2), &[("husk_walker", at(5, 2)), ("husk_walker", at(8, 2))]);
    b.hurt(1, Blow::plain(900, How::Shot(Damage::Ballistic)), None);
    assert_eq!(b.learnt, Some(Damage::Ballistic));
    let had = b.unit(2).unwrap().armour[0];
    b.hurt(2, Blow::plain(20, How::Shot(Damage::Ballistic)), None);
    assert_eq!(b.unit(2).unwrap().armour[0], had - 10);
    b.hurt(2, Blow::plain(20, How::Shot(Damage::Energy)), None);
    assert_eq!(b.unit(2).unwrap().armour[0], had - 30);
}

/// The first area is as it always was, and each of the others does something of its own.
#[test]
fn every_area_but_the_first_does_something_of_its_own() {
    let kinds: Vec<&str> = REAL.areas.iter().map(|a| a.twist.id()).collect();
    assert_eq!(kinds[0], "");
    let others: std::collections::HashSet<&&str> = kinds[1..].iter().collect();
    assert!(others.len() == REAL.areas.len() - 1 && !others.contains(&""), "{kinds:?}");
}

/// Nobody is ever shut out by the ground itself: there's always the long way round.
#[test]
fn a_broken_road_can_always_be_walked_round() {
    let missions: Vec<&Mission> = REAL.missions.iter().filter(|m| matches!(REAL.areas.get(m.area).map(|a| a.twist), Some(Twist::Gap { .. }))).collect();
    assert_eq!(missions.len(), 4);
    for seed in 0..400 {
        let b = Battle::new(&REAL, missions[seed as usize % 4], sample::rig(BARE), seed);
        let m: &Map = &b.map;
        assert!(!m.leaps.is_empty() && m.cells().any(|c| m.tile(c).gap), "seed {seed}");
        for (from, to) in &m.leaps {
            assert!(to.x - from.x == crate::map::GAP + 1 && from.y == to.y);
        }
        for drive in [Drive::Wheels, Drive::Tracks, Drive::Legs] {
            let far = m.distances(drive, m.cells().filter(|c| c.x == m.length - 1 && m.tile(*c).open()));
            assert!(far[m.index(b.units[0].cell)] != u16::MAX, "seed {seed}");
        }
    }
}
