//! What the tests play with: the game's own scripts, but with fixed numbers where a test
//! counts on them, so that balancing the game doesn't break the tests.

use std::path::Path;
use std::sync::{Arc, LazyLock};

use crate::Content;
use crate::map::Drive;
use crate::parts::{Attack, Body, Chassis, Damage, Rig, Shape, Weapon};

/// Exactly what's in the scripts.
pub(crate) static REAL: LazyLock<Arc<Content>> =
    LazyLock::new(|| Arc::new(Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../game/content")).expect("good scripts")));

pub(crate) static FIXED: LazyLock<Arc<Content>> = LazyLock::new(|| {
    let mut c = (**REAL).clone();
    // Armour, damage and scrap.
    for (id, n) in [("husk_walker", [50, 40, 3]), ("sentry_gun", [50, 30, 4]), ("mortar_cart", [40, 30, 4]), ("shield_hauler", [60, 20, 5]), ("mine_crab", [20, 40, 2]), ("gun_hound", [40, 20, 4])] {
        let x = c.foes.iter_mut().find(|x| x.id == id).expect(id);
        (x.armour, x.scrap, x.plating, x.resist) = (n[0], n[2], 0, [0; 4]);
        x.attack.as_mut().expect("not a mech").damage = n[1];
    }
    // A few things in the bins of a new garage.
    c.starters = ["crawler", "drum", "swivel_mount", "trike"].map(String::from).to_vec();
    Arc::new(c)
});

/// A mech made of parts that no script can change. An empty name leaves a weapon off.
pub(crate) fn rig(names: [&str; 4]) -> Rig {
    let (drive, [speed, capacity, armour]) = match names[0] {
        "wheels" => (Drive::Wheels, [5, 80, 60]),
        "tracks" => (Drive::Tracks, [3, 150, 120]),
        _ => (Drive::Legs, [4, 110, 80]),
    };
    let named = |name: &str| (name.to_string(), name.to_string(), name.to_string());
    let (id, name, look) = named(names[0]);
    let road = if drive == Drive::Wheels { 2 } else { 0 };
    let chassis = Chassis { id, name, look, drive, speed, capacity, armour, road, ..Chassis::default() };
    let [armour, cooling, heat_limit, weight] = match names[1] {
        "scout" => [100, 40, 80, 20],
        "bulwark" => [200, 20, 80, 70],
        _ => [140, 30, 90, 40],
    };
    let (id, name, look) = named(names[1]);
    let body = Body { id, name, look, armour, cooling, heat_limit, supply: 100, weight, ..Body::default() };
    Rig { chassis, body, weapons: [weapon(names[2]), weapon(names[3]), None] }
}

pub(crate) fn weapon(name: &str) -> Option<Weapon> {
    let a = |shape, kind, damage, reach| Attack { shape, kind, damage, reach, rounds: 1, ..Attack::default() };
    use Damage::{Ballistic, Energy, Explosive};
    // The attack, then the shots it holds, reload, heat, weight and armour.
    let (attack, [holds, reload, heat, weight, armour]) = match name {
        "" => return None,
        "chainsaw" => (a(Shape::Sweep, Ballistic, 50, 1), [0, 0, 10, 30, 80]),
        "shotgun" => (Attack { falloff: 10, push: 1, ..a(Shape::Cone, Ballistic, 50, 3) }, [1, 1, 20, 30, 70]),
        "laser" => (a(Shape::Beam, Energy, 30, 7), [0, 0, 50, 20, 40]),
        "autocannon" => (a(Shape::Line, Ballistic, 30, 8), [0, 0, 20, 50, 70]),
        "mortar" => (Attack { near: 2, splash: 20, ..a(Shape::Lob, Explosive, 40, 6) }, [1, 1, 30, 50, 50]),
        "harpoon" => (Attack { pull: 3, ..a(Shape::Line, Ballistic, 20, 5) }, [0, 0, 10, 30, 60]),
        other => panic!("there's no {other} to test with"),
    };
    Some(Weapon {
        id: name.into(),
        name: name.into(),
        attack,
        arc: Default::default(),
        holds,
        uses: 1,
        reload,
        pulls: 1,
        heat,
        cool_first: false,
        recoil: 0,
        settles: false,
        draw: 0,
        weight,
        armour,
        scrap: 0,
        pieces: Vec::new(),
    })
}
