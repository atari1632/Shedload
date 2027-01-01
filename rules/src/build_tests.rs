use super::*;
use crate::Rng;
use crate::components::Good;
use crate::sample::REAL as CONTENT;

fn item(pieces: &[&str]) -> Item {
    Item::of(&CONTENT, pieces).unwrap()
}

fn types() -> impl Iterator<Item = &'static Component> {
    CONTENT.parts(Place::Type)
}

/// Every weapon that differs from the plainest of its type by one component.
fn swaps(main: &Component) -> Vec<(Item, &'static Component)> {
    let plain = Item::new(&CONTENT, &main.id).unwrap();
    let rest = CONTENT.components.iter().filter(|c| c.place != Place::Type && plain.can_fit(&CONTENT, c).is_ok());
    rest.map(|c| {
        let mut with = plain.clone();
        with.put(&CONTENT, c);
        (with, c)
    })
    .collect()
}

#[test]
fn every_type_can_be_built_from_plain_pieces() {
    for main in types() {
        let plain = Item::new(&CONTENT, &main.id).unwrap();
        assert!(plain.whole(&CONTENT), "{} has a place that nothing plain fits: {:?}", main.id, plain.pieces);
        let w = plain.weapon(&CONTENT);
        assert!(w.attack.damage > 0 && w.weight > 0 && w.armour > 0, "{w:?}");
        assert!(w.name.len() <= 40, "{} is a lot to fit on a button", w.name);
    }
}

#[test]
fn every_component_goes_on_something() {
    for c in CONTENT.components.iter().filter(|c| c.place.kind() == Kind::Weapon) {
        let fits = types().filter(|t| *t == c || (t.takes.contains(&c.place) && c.suits(t) && c.too_big(t.size()) == 0)).count();
        assert!(fits > 0, "{} fits nothing without an adapter", c.id);
    }
}

#[test]
fn every_component_changes_something() {
    let mut idle: Vec<&str> = CONTENT.components.iter().filter(|c| c.place.kind() == Kind::Weapon && c.place != Place::Type && !c.plain).map(|c| c.id.as_str()).collect();
    for main in types() {
        let plain = Item::new(&CONTENT, &main.id).unwrap().weapon(&CONTENT);
        for (with, c) in swaps(main) {
            let made = with.weapon(&CONTENT);
            let same = Weapon { pieces: Vec::new(), name: String::new(), ..made } == Weapon { pieces: Vec::new(), name: String::new(), ..plain.clone() };
            // An adapter only lets something else fit.
            if !same || c.tags.iter().any(|t| t == "sleeve" || t == "collar") {
                idle.retain(|id| *id != c.id);
            }
        }
    }
    assert!(idle.is_empty(), "these do nothing: {idle:?}");
}

#[test]
fn every_part_of_a_chassis_and_a_body_changes_something() {
    let bare = |mut c: Chassis| {
        c.name.clear();
        c
    };
    for kind in [Kind::Chassis, Kind::Body] {
        let of_kind = |c: &&Component| c.place.kind() == kind;
        let mut idle: Vec<&str> = CONTENT.components.iter().filter(of_kind).filter(|c| c.place != Place::main(kind) && !c.plain).map(|c| c.id.as_str()).collect();
        for main in CONTENT.parts(Place::main(kind)) {
            let plain = Item::new(&CONTENT, &main.id).unwrap();
            assert!(plain.whole(&CONTENT), "{} has a place that nothing plain fits: {:?}", main.id, plain.pieces);
            for c in CONTENT.components.iter().filter(of_kind).filter(|c| c.place != main.place && plain.can_fit(&CONTENT, c).is_ok()) {
                let mut with = plain.clone();
                with.put(&CONTENT, c);
                let differs = if kind == Kind::Chassis {
                    bare(with.chassis(&CONTENT)) != bare(plain.chassis(&CONTENT))
                } else {
                    with.body(&CONTENT) != plain.body(&CONTENT) || with.shared(&CONTENT) != plain.shared(&CONTENT)
                };
                if differs {
                    idle.retain(|id| *id != c.id);
                }
            }
        }
        assert!(idle.is_empty(), "these do nothing: {idle:?}");
    }
}

#[test]
fn a_roof_gun_needs_a_roof_and_has_to_be_light() {
    let light = &CONTENT.parts(Place::Type).find(|c| c.size() == Size::Light).unwrap().id;
    assert!(Bench::new(&CONTENT, &["strider"], &["hauler"], [&[], &[], &[light]]).is_err());
    let mut b = Bench::new(&CONTENT, &["strider"], &["gunship"], [&["autocannon"], &["laser"], &[]]).unwrap();
    for id in ["mortar", light, "scout"] {
        b.give(&CONTENT, id);
        b.give(&CONTENT, id);
    }
    let fit = |piece: &str| Tinker::Fit { part: Part::Roof, piece: piece.into() };
    assert!(b.tinker(&CONTENT, &fit("mortar")).is_err());
    b.tinker(&CONTENT, &fit(light)).unwrap();
    assert_eq!(b.rig(&CONTENT).weapon(Side::Roof).unwrap().arc, Arc::Every);
    // Another body has nowhere for it, so it goes back in the bins.
    let had = b.everything(&CONTENT);
    b.tinker(&CONTENT, &Tinker::Fit { part: Part::Body, piece: "scout".into() }).unwrap();
    assert!(b.item(Part::Roof).is_none());
    assert_eq!(b.everything(&CONTENT), had.into_iter().collect::<Vec<_>>());
}

#[test]
fn what_a_body_does_for_weapons_it_does_for_all_of_them() {
    let of = |body: &[&str]| Bench::new(&CONTENT, &["strider"], body, [&["autocannon"], &["laser"], &[]]).unwrap().rig(&CONTENT);
    let (plain, aimed, crate_) = (of(&["hauler"]), of(&["hauler", "targeting_computer"]), of(&["hauler", "bigger_crate"]));
    for side in [Side::Left, Side::Right] {
        assert_eq!(aimed.weapon(side).unwrap().attack.reach, plain.weapon(side).unwrap().attack.reach + 1);
        assert!(crate_.weapon(side).unwrap().holds >= plain.weapon(side).unwrap().holds);
    }
    // A gadget keeps its reach to itself.
    let winch = of(&["hauler", "winch"]);
    assert_eq!(winch.weapon(Side::Left).unwrap().attack, plain.weapon(Side::Left).unwrap().attack);
    assert_eq!(winch.body.gadgets[0].as_ref().unwrap().reach, 5);
}

/// The heart of tinkering: whatever you fit costs you something.
#[test]
fn no_component_is_simply_better_than_another() {
    let mut found = Vec::new();
    for (i, a) in CONTENT.components.iter().enumerate() {
        for b in CONTENT.components.iter().skip(i + 1).filter(|b| b.place == a.place) {
            for (a, b) in [(a, b), (b, a)] {
                // Only where one could go everywhere that the other does.
                let covers = b.sizes.iter().all(|s| a.sizes.contains(s)) && (a.fits.is_empty() || (!b.fits.is_empty() && b.fits.iter().all(|t| a.fits.contains(t))));
                let same = (a.shape, a.kind, a.arc, a.drive, a.does) == (b.shape, b.kind, b.arc, b.drive, b.does) && a.takes == b.takes && a.tags == b.tags;
                if !covers || !same {
                    continue;
                }
                let better = |x: &Component, y: &Component| {
                    Stat::ALL.into_iter().any(|s| match s.good() {
                        Good::More => x.adds.get(s) > y.adds.get(s),
                        Good::Less => x.adds.get(s) < y.adds.get(s),
                        Good::Either => x.adds.get(s) != y.adds.get(s),
                    })
                };
                if better(a, b) && !better(b, a) {
                    found.push(format!("{} beats {}", a.id, b.id));
                }
            }
        }
    }
    assert!(found.is_empty(), "{found:#?}");
}

#[test]
fn a_barrel_sets_the_reach_and_a_calibre_the_power() {
    let (short, long) = (item(&["autocannon", "short_barrel"]).weapon(&CONTENT), item(&["autocannon", "long_barrel"]).weapon(&CONTENT));
    let plain = item(&["autocannon"]).weapon(&CONTENT);
    assert!(short.attack.reach < plain.attack.reach || short.weight < plain.weight);
    assert!(long.attack.reach > plain.attack.reach && long.weight > plain.weight);
    let sizes: Vec<&Component> = CONTENT.parts(Place::Calibre).filter(|c| item(&["autocannon"]).can_fit(&CONTENT, c).is_ok()).collect();
    assert!(sizes.len() >= 2);
    let mut made: Vec<Weapon> = sizes.iter().map(|c| item(&["autocannon", &c.id]).weapon(&CONTENT)).collect();
    made.sort_by_key(|w| w.attack.damage);
    assert!(made.windows(2).all(|w| w[0].attack.damage < w[1].attack.damage && w[0].weight < w[1].weight && w[0].heat < w[1].heat));
}

#[test]
fn twin_barrels_fire_twice_and_take_longer_to_load() {
    let (one, two) = (item(&["autocannon"]).weapon(&CONTENT), item(&["autocannon", "twin_barrel"]).weapon(&CONTENT));
    assert_eq!((two.attack.rounds, two.uses), (2 * one.attack.rounds, 2 * one.uses));
    assert!(two.reload > one.reload, "{} and {}", two.reload, one.reload);
}

#[test]
fn only_matching_sizes_fit_unless_something_adapts_them() {
    let mut b = Bench::new(&CONTENT, &["strider"], &["hauler"], [&["autocannon"], &[], &[]]).unwrap();
    let heavy = CONTENT.parts(Place::Barrel).find(|c| c.sizes == [Size::Heavy] && !c.plain && c.suits(CONTENT.component("autocannon").unwrap())).unwrap();
    let light = CONTENT.parts(Place::Barrel).find(|c| c.sizes == [Size::Light] && !c.plain && c.suits(CONTENT.component("autocannon").unwrap())).unwrap();
    for id in [&heavy.id, &light.id, "collar_adapter", "sleeve_adapter"] {
        b.give(&CONTENT, id);
    }
    let fit = |piece: &str| Tinker::Fit { part: Part::Left, piece: piece.into() };
    let refused = b.tinker(&CONTENT, &fit(&heavy.id)).unwrap_err();
    assert!(refused.contains("Collar Adapter"), "{refused}");
    b.tinker(&CONTENT, &fit("collar_adapter")).unwrap();
    b.tinker(&CONTENT, &fit(&heavy.id)).unwrap();
    assert_eq!(b.item(Part::Left).unwrap().adapted(&CONTENT).unwrap().id, heavy.id);
    // It only goes the one way, and taking it off takes the barrel off too.
    assert!(b.tinker(&CONTENT, &fit(&light.id)).is_err());
    b.tinker(&CONTENT, &fit("sleeve_adapter")).unwrap();
    assert!(b.item(Part::Left).unwrap().at(&CONTENT, Place::Barrel).unwrap().plain);
    assert_eq!((b.spare(&CONTENT, &heavy.id), b.spare(&CONTENT, "collar_adapter")), (Some(1), Some(1)));
}

#[test]
fn nothing_is_lost_or_made_by_tinkering() {
    let mut luck = Rng::new(5);
    let mut b = any_mech(&CONTENT, &mut luck);
    for c in &CONTENT.components {
        b.give(&CONTENT, &c.id);
    }
    let had = b.everything(&CONTENT);
    let mut fitted = 0;
    for _ in 0..4000 {
        let part = Part::ALL[luck.below(PARTS)];
        let what = match luck.below(20) {
            0 => Tinker::Swap,
            1 => Tinker::Strip { part },
            2 | 3 => Tinker::Drop { part, place: Place::ALL[luck.below(Place::ALL.len())] },
            _ => Tinker::Fit { part, piece: CONTENT.components[luck.below(CONTENT.components.len())].id.clone() },
        };
        let before = b.clone();
        match b.tinker(&CONTENT, &what) {
            Ok(()) => fitted += 1,
            Err(_) => assert_eq!(b, before, "refusing changes nothing"),
        }
        assert_eq!(b.everything(&CONTENT), had, "{what:?}");
        assert!(Part::ALL.iter().filter_map(|p| b.item(*p)).all(|i| i.whole(&CONTENT)));
    }
    assert!(fitted > 500, "{fitted}");
}

#[test]
fn damage_stays_with_a_part_that_is_rebuilt() {
    let mut b = Bench::new(&CONTENT, &["strider"], &["hauler"], [&["autocannon"], &["laser"], &[]]).unwrap();
    let full = b.armour(&CONTENT);
    b.take_damage(&CONTENT, [full[0], full[1], full[2] - 20, 0, 0]);
    b.give(&CONTENT, "shielded_mount");
    b.tinker(&CONTENT, &Tinker::Fit { part: Part::Left, piece: "shielded_mount".into() }).unwrap();
    assert_eq!(b.full(&CONTENT, Part::Left) - b.armour(&CONTENT)[2], 20);
    b.tinker(&CONTENT, &Tinker::Swap).unwrap();
    assert_eq!((b.armour(&CONTENT)[2], b.wrecked), (0, [false, false, true, false, false]));
}

#[test]
fn a_name_is_made_from_the_pieces() {
    let b = item(&["autocannon", "twin_barrel", "belt"]);
    let name = b.plain_name(&CONTENT);
    assert!(name.contains("Twin") && name.contains("Belt") && name.ends_with("Autocannon"), "{name}");
    assert_eq!(tidy("  Old\nFaithful  "), "OldFaithful");
}

/// Anything at all can be built, fought with, and does what was shown first.
#[test]
fn any_mech_works() {
    std::thread::scope(|scope| {
        for thread in 0..8u64 {
            scope.spawn(move || {
                for seed in 0..400 {
                    let mut luck = Rng::new(thread * 1000 + seed);
                    let rig = any_mech(&CONTENT, &mut luck).rig(&CONTENT);
                    for w in rig.weapons.iter().flatten() {
                        let a = &w.attack;
                        assert!(a.damage >= 1 && a.rounds >= 1 && a.reach >= 1 && a.near < a.reach.max(1), "{w:?}");
                        assert!(w.pulls >= 1 && w.uses >= 1 && (w.holds == 0 || w.holds >= w.uses), "{w:?}");
                        assert!(w.rate() > 0.0 && w.rate() <= f64::from(w.pulls), "{w:?}");
                    }
                    assert!(rig.speed() >= 1);
                }
            });
        }
    });
}
