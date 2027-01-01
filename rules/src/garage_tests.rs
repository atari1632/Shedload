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
    assert_eq!((run.scrap, &run.bench.bins), (30, &g.bench.bins), "everything comes along");
}

#[test]
fn a_new_garage_has_four_weapons_and_something_to_carry_them() {
    let g = Garage::new(&REAL);
    assert!(g.bench.bins.is_empty() && g.bench.everything(&REAL).is_empty());
    let plain = |place| REAL.parts(place).filter(|c| c.plain).map(|c| c.id.as_str()).collect::<Vec<_>>();
    assert_eq!(plain(Place::Type), ["autocannon", "scattergun", "chainsaw", "laser"]);
    assert_eq!((plain(Place::Chassis), plain(Place::Body)), (vec!["strider"], vec!["hauler"]));
}

/// There's always another hollow bit, but it's no use to anybody without a drill.
#[test]
fn plain_components_wait_for_something_to_go_on() {
    let mut g = Garage::new(&REAL);
    let waits = |g: &Garage, id: &str| g.bench.no_use(&REAL).iter().any(|c| c.id == id);
    for id in ["hollow_bit", "tank", "solid_tyres", "20_mm", "105_mm"] {
        assert!(waits(&g, id), "{id}");
    }
    for id in ["standard_barrel", "40_mm", "ball", "red_crystal", "carbide_chain", "motor", "pads", "radiator", "strider", "laser"] {
        assert!(!waits(&g, id), "{id}");
    }
    for (found, id) in [("drill", "hollow_bit"), ("crawler", "steel_links"), ("sleeve_adapter", "20_mm"), ("collar_adapter", "105_mm")] {
        assert!(waits(&g, id), "{id} before {found}");
        g.bench.give(&REAL, found);
        assert!(!waits(&g, id), "{id} after {found}");
    }
    // It makes no difference whether it's fitted.
    g.tinker(&REAL, &Tinker::Fit { part: Part::Chassis, piece: "crawler".into() }).unwrap();
    assert!(!waits(&g, "steel_links"));
    g.stock_up(&REAL);
    assert!(g.bench.no_use(&REAL).is_empty());
    assert!(REAL.components.iter().filter(|c| !c.plain).all(|c| g.bench.everything(&REAL).iter().filter(|id| **id == c.id).count() == EACH));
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
        let before = g.bench.everything(&CONTENT);
        let mut run = g.set_out(&CONTENT, "overgrown_war", 4).unwrap();
        // Two found on the way.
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
        assert_eq!(g.fresh, home.pieces);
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
        match rng.below(4) {
            0 => g.fresh = vec![id],
            1 => drop(g.copy(&CONTENT, &id)),
            _ => {}
        }
        let _ = match rng.below(12) {
            3 => g.repaint(["", "midnight", "army_green"][rng.below(3)]),
            0 => g.keep(["One", "Two two", "Three"][rng.below(3)]),
            1 if round > 100 => g.build(Upgrade::ALL[rng.below(Upgrade::ALL.len())]),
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
    let body = "cores 4\nruns 9\nwon 2\nlevel tool_bench 1\nlevel mod_rack 2\nlevel stores 2\nlevel van 1\nknown autoloader\n";
    let g = read_garage(&CONTENT, &crate::save::seal("garage", 1, body)).unwrap();
    assert_eq!((g.cores, g.runs, g.won, g.level(Upgrade::Stores)), (4 + 8 + 5 + 10 + 3, 9, 2, 2));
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

/// Written while there was a van to pack. It gives back what the van cost.
#[test]
fn a_garage_with_a_van_gets_its_cores_back() {
    let g = Garage::new(&CONTENT);
    let body = garage_text(&g).split_once('\n').unwrap().1.rsplit_once("check ").unwrap().0.replace("level lathe 0\n", "level van 2\nlevel lathe 0\n") + "spare drum 1\n";
    let back = read_garage(&CONTENT, &crate::save::seal("garage", 3, &body)).unwrap();
    assert_eq!((back.cores, &back.bench), (8, &g.bench));
}

/// Written before the game was called Shedload, so its first word is another one.
#[test]
fn a_save_from_before_the_name_still_counts() {
    let old = "mechgame garage 4\ncores 4\nruns 9\nwon 1\ncheck 80a3d22c34ae7575\n";
    let g = read_garage(&CONTENT, old).unwrap();
    assert_eq!((g.cores, g.runs, g.won), (4, 9, 1));
    assert!(garage_text(&g).starts_with("shedload garage "));
    assert!(read_garage(&CONTENT, &old.replace("mechgame", "somegame")).is_err());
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
    let old = |won: u32| read_garage(&CONTENT, &seal("garage", 4, &format!("cores 4\nruns 9\nwon {won}\nlevel stores 1\n"))).unwrap();
    assert_eq!((old(2).cleared("overgrown_war"), old(0).cleared("overgrown_war"), old(2).cores), (2, 0, 4));
}
