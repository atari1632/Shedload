use super::*;
use crate::rng::Rng;
use crate::sample::{FIXED as CONTENT, REAL};
use crate::save::seal;
use crate::{Choice, Part, Place, Stage, garage_text, read_garage};

fn fit(g: &mut Garage, part: Part, piece: &str) {
    g.tinker(&CONTENT, &Tinker::Fit { part, piece: piece.into() }).unwrap();
}

#[test]
fn building_costs_cores() {
    let mut g = Garage::new(&CONTENT);
    assert!(g.build(Upgrade::Stores).is_err());
    g.cores = 500;
    while g.cost(Upgrade::Stores).is_some() {
        g.build(Upgrade::Stores).unwrap();
    }
    assert_eq!((g.level(Upgrade::Stores), g.cores), (3, 500 - 3 - 5 - 8));
    let run = g.set_out(&CONTENT, "overgrown_war", 1).unwrap();
    assert_eq!((run.scrap, run.bench.bins.len()), (30, 0), "the bins stay at home");
}

#[test]
fn a_new_garage_has_a_few_things_to_play_with() {
    let mut g = Garage::new(&CONTENT);
    assert!((30..60).contains(&g.bench.bins.len()));
    // Something for every place that has more than what's plain.
    let places: std::collections::HashSet<Place> = g.bench.bins.iter().map(|id| CONTENT.component(id).unwrap().place).collect();
    assert!(places.len() >= 20, "{places:?}");
    g.stock_up(&CONTENT);
    assert!(CONTENT.components.iter().filter(|c| !c.plain).all(|c| g.bench.spare(&CONTENT, &c.id) == Some(2)));
}

#[test]
fn the_van_takes_only_so_much_and_only_what_there_is() {
    let mut g = Garage::new(&CONTENT);
    g.stock_up(&CONTENT);
    assert!(g.pack("ball").is_err(), "there's no end of it anyway");
    g.pack("drum").unwrap();
    g.pack("drum").unwrap();
    assert!(g.pack("drum").is_err());
    fit(&mut g, Part::Left, "drum");
    assert_eq!(g.van(), ["drum"], "one of them is on the mech now");
    let run = g.set_out(&CONTENT, "overgrown_war", 1).unwrap();
    assert_eq!(run.bench.bins, ["drum"]);
    g.unpack("drum").unwrap();
    assert!(g.unpack("drum").is_err());
    let all: Vec<String> = g.bench.bins.iter().step_by(2).take(15).cloned().collect();
    assert_eq!(all.iter().filter(|id| g.pack(id).is_ok()).count(), 10);
    g.levels[Upgrade::Van as usize] = 1;
    assert_eq!(all[10..].iter().filter(|id| g.pack(id).is_ok()).count(), 4);
}

#[test]
fn a_lathe_copies_whatever_you_have() {
    let mut g = Garage::new(&CONTENT);
    g.cores = 50;
    assert!(g.copy(&CONTENT, "drum").is_err(), "without one");
    g.build(Upgrade::Lathe).unwrap();
    let had = g.cores;
    g.copy(&CONTENT, "drum").unwrap();
    assert!(g.cores < had && g.bench.spare(&CONTENT, "drum") == Some(2));
    for id in ["ball", "reactor", "piano"] {
        g.bench.give(&CONTENT, "piano");
        assert!(g.copy(&CONTENT, id).is_err(), "{id}: plain, not here, and rare");
    }
    g.cores = 0;
    assert!(g.copy(&CONTENT, "drum").is_err());
}

#[test]
fn blueprints_bring_a_mech_back() {
    let mut g = Garage::new(&CONTENT);
    fit(&mut g, Part::Left, "swivel_mount");
    g.tinker(&CONTENT, &Tinker::Name { part: Part::Left, name: "Doris".into() }).unwrap();
    g.keep("  Glass  ").unwrap();
    let kept = g.bench.clone();
    fit(&mut g, Part::Chassis, "crawler");
    g.tinker(&CONTENT, &Tinker::Swap).unwrap();
    g.tinker(&CONTENT, &Tinker::Strip { part: Part::Right }).unwrap();
    g.keep("Tank").unwrap();
    g.follow(&CONTENT, 0).unwrap();
    assert_eq!(g.bench, kept);
    assert_eq!(g.blueprints[0].name, "Glass");
    g.keep("Tank").unwrap();
    assert_eq!((g.blueprints.len(), &g.blueprints[1].bench), (2, &kept.bare()));
    g.discard(0).unwrap();
    assert!(g.follow(&CONTENT, 1).is_err());
    assert!(g.keep(" ").is_err());
}

#[test]
fn a_run_comes_home_once() {
    let mut g = Garage::new(&CONTENT);
    let mut run = g.set_out(&CONTENT, "overgrown_war", 4).unwrap();
    assert_eq!(g.welcome(&CONTENT, &run), Homecoming::default(), "it isn't over");
    run.finished = 2;
    run.bench.give(&CONTENT, "drum");
    run.choose(Choice::GiveUp).unwrap();
    let home = g.welcome(&CONTENT, &run);
    assert_eq!((home.cores, home.pieces, home.lost), (5, vec!["drum".to_string()], Vec::new()));
    assert_eq!((g.cores, g.runs, g.won, g.bench.spare(&CONTENT, "drum")), (5, 1, 0, Some(2)));
    assert_eq!(g.welcome(&CONTENT, &run), Homecoming::default());
    assert_eq!(g.cores, 5);
}

/// Losing the mech loses what's on it, and nothing else.
#[test]
fn only_what_was_on_a_lost_mech_is_gone() {
    for (ending, drum, swivel) in [(Ending::Lost, 0, 1), (Ending::Home, 1, 1), (Ending::Won, 1, 1)] {
        let mut g = Garage::new(&CONTENT);
        fit(&mut g, Part::Left, "drum");
        g.pack("swivel_mount").unwrap();
        let before = g.bench.everything(&CONTENT);
        let mut run = g.set_out(&CONTENT, "overgrown_war", 4).unwrap();
        // One found and fitted on the way, and one left in the van.
        for id in ["twin_belt", "thermite"] {
            run.bench.give(&CONTENT, id);
        }
        // Meanwhile, somebody plays with what's at home.
        fit(&mut g, Part::Chassis, "trike");
        run.stage = crate::Stage::Over { ending };
        let home = g.welcome(&CONTENT, &run);
        let all = g.bench.everything(&CONTENT);
        let count = |id: &str| all.iter().filter(|a| *a == id).count();
        assert_eq!((count("drum"), count("swivel_mount"), count("twin_belt"), count("thermite")), (drum, swivel, 1, 1), "{ending:?}");
        assert_eq!(home.pieces, ["thermite", "twin_belt"]);
        assert_eq!(home.lost, if drum == 0 { vec!["drum".to_string()] } else { Vec::new() });
        assert_eq!(all.len() + home.lost.len(), before.len() + 2, "{ending:?}");
        // The mech is still the same shape, with something plain where the drum was.
        let gun = g.bench.item(Part::Left).unwrap();
        assert_eq!(gun.main(&CONTENT).id, "scattergun");
        assert_eq!(gun.at(&CONTENT, Place::Feed).unwrap().id == "drum", drum == 1);
        assert_eq!(g.bench.item(Part::Chassis).unwrap().main(&CONTENT).id, if ending == Ending::Lost { "trike" } else { "strider" });
        assert_eq!(g.bench.damage, [0; 5]);
        assert_eq!(read_garage(&CONTENT, &garage_text(&g)).unwrap(), g);
    }
}

#[test]
fn a_garage_is_saved_whole() {
    let mut rng = Rng::new(11);
    let mut g = Garage::new(&CONTENT);
    g.cores = 500;
    for round in 0..300 {
        let part = Part::ALL[rng.below(5)];
        let what = match rng.below(12) {
            0 => Tinker::Swap,
            1 => Tinker::Strip { part },
            2 => Tinker::Name { part, name: ["", "Doris", "Big  Red 2"][rng.below(3)].into() },
            3 => Tinker::Drop { part, place: Place::ALL[rng.below(12)] },
            _ => Tinker::Fit { part, piece: CONTENT.components[rng.below(CONTENT.components.len())].id.clone() },
        };
        let _ = g.tinker(&CONTENT, &what);
        let id = CONTENT.components[rng.below(CONTENT.components.len())].id.clone();
        let _ = match rng.below(4) {
            0 => g.pack(&id),
            1 => g.copy(&CONTENT, &id),
            _ => Ok(()),
        };
        g.spares = g.van();
        let _ = match rng.below(12) {
            3 => g.repaint(["", "midnight", "army_green"][rng.below(3)]),
            0 => g.keep(["One", "Two two", "Three"][rng.below(3)]),
            1 if round > 100 => g.build(Upgrade::ALL[rng.below(3)]),
            2 if !g.blueprints.is_empty() => g.follow(&CONTENT, rng.below(g.blueprints.len())),
            _ => Ok(()),
        };
        if round % 5 == 0 {
            assert_eq!(read_garage(&CONTENT, &garage_text(&g)).unwrap(), g, "round {round}");
        }
    }
}

/// Someone may edit the scripts between two sessions, and a save mustn't be lost for it.
#[test]
fn a_garage_survives_a_change_of_scripts() {
    let mut g = Garage::new(&CONTENT);
    g.cores = 7;
    fit(&mut g, Part::Left, "swivel_mount");
    g.bench.give(&CONTENT, "cracked_lens");
    fit(&mut g, Part::Right, "cracked_lens");
    g.keep("Mine").unwrap();
    let text = garage_text(&g);
    let mut changed = (**CONTENT).clone();
    changed.components.retain(|c| !["scattergun", "cracked_lens"].contains(&c.id.as_str()));
    // What a garage starts with has to exist.
    changed.components.push(CONTENT.component("scattergun").unwrap().clone());
    let back = read_garage(&changed, &text).unwrap();
    assert_eq!((back.blueprints.len(), back.cores), (1, 7));
    let lens = back.bench.item(Part::Right).unwrap().at(&changed, Place::Lens).unwrap();
    assert!(lens.plain, "something plain in its place");
    assert!(back.bench.spare(&changed, "cracked_lens") == Some(0));
}

/// Written before anything was put together from components.
#[test]
fn an_old_garage_keeps_its_cores_and_upgrades() {
    let body = "cores 4\nruns 9\nwon 2\nlevel tool_bench 1\nlevel mod_rack 2\nlevel stores 2\nknown autoloader\n";
    let g = read_garage(&CONTENT, &crate::save::seal("garage", 1, body)).unwrap();
    assert_eq!((g.cores, g.runs, g.won, g.level(Upgrade::Stores)), (4 + 8 + 5 + 10, 9, 2, 2));
}

/// Written while there were two of everything.
#[test]
fn a_garage_with_everything_keeps_its_mech_and_starts_collecting() {
    let mut old = Garage::new(&CONTENT);
    old.stock_up(&CONTENT);
    old.cores = 6;
    fit(&mut old, Part::Left, "drum");
    old.keep("Mine").unwrap();
    let text = garage_text(&old);
    let body = text.split_once('\n').unwrap().1.rsplit_once("check ").unwrap().0;
    let g = read_garage(&CONTENT, &crate::save::seal("garage", 2, body)).unwrap();
    assert_eq!((g.cores, &g.blueprints), (6, &old.blueprints));
    assert_eq!(g.bench.item(Part::Left), old.bench.item(Part::Left));
    assert_eq!(g.bench.bins, Garage::new(&CONTENT).bench.bins);
}

// ---- The world map ----

/// Everything in the game can be got to, a road at a time.
#[test]
fn clearing_areas_opens_the_whole_map() {
    let mut g = Garage::new(&REAL);
    let open = |g: &Garage| REAL.areas.iter().filter(|a| g.open(&REAL, a)).map(|a| a.id.clone()).collect::<Vec<_>>();
    assert_eq!((REAL.areas.len(), open(&g), g.here(&REAL).unwrap().id.as_str()), (10, vec!["overgrown_war".to_string()], "overgrown_war"));
    assert!(g.travel(&REAL, "the_works").is_err() && g.set_out(&REAL, "the_works", 1).is_err() && g.travel(&REAL, "nowhere").is_err());
    for left in (0..REAL.areas.len()).rev() {
        let next = open(&g).into_iter().find(|a| g.cleared(a) == 0).expect("there's always somewhere new to go");
        g.travel(&REAL, &next).unwrap();
        assert_eq!(g.here(&REAL).unwrap().id, next);
        g.cleared.insert(next, 1);
        assert_eq!(REAL.areas.iter().filter(|a| g.cleared(&a.id) == 0).count(), left);
    }
}

#[test]
fn the_last_area_waits_for_most_of_the_others() {
    let mut g = Garage::new(&REAL);
    let last = REAL.areas.last().unwrap();
    for area in &REAL.areas[..6] {
        g.cleared.insert(area.id.clone(), 2);
    }
    assert!(REAL.areas[..6].iter().all(|a| a.id != "high_wires"));
    assert_eq!((g.open(&REAL, last), g.left_to_clear(&REAL, last)), (false, 1));
    g.cleared.insert("high_wires".into(), 1);
    assert!(g.open(&REAL, last));
}

#[test]
fn winning_a_run_clears_its_area_and_says_what_that_opens() {
    let mut g = Garage::new(&CONTENT);
    let mut run = g.set_out(&CONTENT, "overgrown_war", 3).unwrap();
    run.stage = Stage::Over { ending: Ending::Won };
    let home = g.welcome(&CONTENT, &run);
    assert_eq!((home.opened.as_slice(), g.cleared("overgrown_war"), g.won), (["low_tide".to_string(), "the_long_dry".to_string()].as_slice(), 1, 1));
    // The same again opens nothing new, and a run that was lost clears nothing.
    for (ending, times) in [(Ending::Won, 2), (Ending::Lost, 2)] {
        let mut run = g.set_out(&CONTENT, "overgrown_war", 4).unwrap();
        run.stage = Stage::Over { ending };
        assert!(g.welcome(&CONTENT, &run).opened.is_empty());
        assert_eq!(g.cleared("overgrown_war"), times);
    }
}

#[test]
fn the_map_is_saved_with_the_garage() {
    let mut g = Garage::new(&CONTENT);
    g.cleared.insert("overgrown_war".into(), 3);
    g.travel(&CONTENT, "low_tide").unwrap();
    let text = garage_text(&g);
    assert_eq!(read_garage(&CONTENT, &text).unwrap(), g);
    // From when there was one area, and every win was there.
    let old = |won: u32| read_garage(&CONTENT, &seal("garage", 3, &format!("cores 4\nruns 9\nwon {won}\nlevel stores 1\n"))).unwrap();
    assert_eq!((old(2).cleared("overgrown_war"), old(0).cleared("overgrown_war"), old(2).cores), (2, 0, 4));
}
