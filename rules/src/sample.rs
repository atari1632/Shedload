//! What the tests play with: the game's own scripts, but with fixed numbers where a test
//! counts on them, so that balancing the game doesn't break the tests.

use std::path::Path;
use std::sync::{Arc, LazyLock};

use crate::Content;

/// Exactly what's in the scripts.
pub(crate) static REAL: LazyLock<Arc<Content>> =
    LazyLock::new(|| Arc::new(Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../game/content")).expect("good scripts")));

pub(crate) static FIXED: LazyLock<Arc<Content>> = LazyLock::new(|| {
    let mut c = (**REAL).clone();
    // Speed, capacity and armour.
    for (id, n) in [("wheels", [5, 8, 6]), ("tracks", [3, 15, 12]), ("legs", [4, 11, 8])] {
        let x = c.chassis.iter_mut().find(|x| x.id == id).expect(id);
        [x.speed, x.capacity, x.armour] = n;
    }
    // Armour, cooling, heat limit and weight.
    for (id, n) in [("scout", [10, 4, 8, 2]), ("hauler", [14, 3, 9, 4]), ("bulwark", [20, 2, 8, 7])] {
        let x = c.bodies.iter_mut().find(|x| x.id == id).expect(id);
        [x.armour, x.cooling, x.heat_limit, x.weight] = n;
    }
    // Damage, reach, reload, heat, weight and armour.
    let weapons = [
        ("chainsaw", [5, 1, 0, 1, 3, 8]),
        ("shotgun", [5, 3, 1, 2, 3, 7]),
        ("laser", [3, 7, 0, 5, 2, 4]),
        ("autocannon", [3, 8, 0, 2, 5, 7]),
        ("mortar", [4, 6, 1, 3, 5, 5]),
        ("harpoon", [2, 5, 0, 1, 3, 6]),
    ];
    for (id, n) in weapons {
        let x = c.weapons.iter_mut().find(|x| x.id == id).expect(id);
        [x.attack.damage, x.attack.reach, x.reload, x.heat, x.weight, x.armour] = n;
    }
    // Armour, damage and scrap.
    for (id, n) in [("husk_walker", [5, 4, 3]), ("sentry_gun", [5, 3, 4]), ("mortar_cart", [4, 3, 4]), ("shield_hauler", [6, 2, 5]), ("mine_crab", [2, 4, 2]), ("gun_hound", [4, 2, 4])] {
        let x = c.foes.iter_mut().find(|x| x.id == id).expect(id);
        (x.armour, x.scrap) = (n[0], n[2]);
        x.attack.as_mut().expect("not a mech").damage = n[1];
    }
    for m in &mut c.mods {
        match m.id.as_str() {
            "autoloader" => m.reload = 1,
            "sawn_off" => (m.damage, m.reach) = (2, -1),
            "shock_plate" => m.plate = 2,
            "spiked_hubs" => m.spikes = 2,
            _ => {}
        }
    }
    Arc::new(c)
});
