use super::*;
use crate::rng::Rng;
use crate::sample::FIXED as CONTENT;
use crate::{Choice, Part, Place, garage_text, read_garage};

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
fn there_are_two_of_everything_for_now() {
    let g = Garage::new(&CONTENT);
    let rest = CONTENT.components.iter().filter(|c| !c.plain);
    assert!(rest.clone().count() > 100);
    assert!(rest.clone().all(|c| g.bench.spare(&CONTENT, &c.id) == Some(2)));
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
    run.trophies = vec!["belt".into()];
    run.choose(Choice::GiveUp).unwrap();
    let home = g.welcome(&CONTENT, &run);
    assert_eq!((home.cores, home.pieces), (5, vec!["drum".to_string()]), "trophies have to be picked up");
    assert_eq!((g.cores, g.runs, g.won, g.bench.spare(&CONTENT, "drum")), (5, 1, 0, Some(3)));
    assert_eq!(g.welcome(&CONTENT, &run), Homecoming::default());
    assert_eq!(g.cores, 5);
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
        let _ = match rng.below(12) {
            0 => g.keep(["One", "Two two", "Three"][rng.below(3)]),
            1 if round > 100 => g.build(Upgrade::Stores),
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
