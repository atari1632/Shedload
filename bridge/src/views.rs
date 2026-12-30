//! How things stand, as dictionaries.

use godot::prelude::*;
use rules::{Attack, Battle, Body, Cell, Chassis, Content, Goal, Mission, Offer, Part, Refused, Rig, Run, Session, Side, Stage, Unit, Weapon};

use crate::bench;
use crate::{drive_name, outcome_name, point, points, shape_name};

pub(crate) fn attack(a: &Attack) -> VarDictionary {
    vdict! {
        "shape" => shape_name(a.shape), "damage" => a.damage, "reach" => a.reach, "near" => a.near,
        "falloff" => a.falloff, "splash" => a.splash, "push" => a.push, "pull" => a.pull, "through" => a.through,
    }
}

fn chassis(c: &Chassis) -> VarDictionary {
    vdict! {
        "id" => c.id.as_str(), "name" => c.name.as_str(), "text" => c.text.as_str(), "drive" => drive_name(c.drive),
        "speed" => c.speed, "capacity" => c.capacity, "armour" => c.armour,
    }
}

fn body(b: &Body) -> VarDictionary {
    vdict! {
        "id" => b.id.as_str(), "name" => b.name.as_str(), "text" => b.text.as_str(), "armour" => b.armour,
        "cooling" => b.cooling, "heat_limit" => b.heat_limit, "weight" => b.weight,
    }
}

fn weapon(w: &Weapon) -> VarDictionary {
    vdict! {
        "id" => w.id.as_str(), "name" => w.name.as_str(), "text" => w.text.as_str(), "attack" => &attack(&w.attack),
        "double" => w.double, "swivel" => w.swivel,
        "reload" => w.reload, "heat" => w.heat, "weight" => w.weight, "armour" => w.armour,
    }
}

pub(crate) fn mission(m: &Mission) -> VarDictionary {
    vdict! { "id" => m.id.as_str(), "name" => m.name.as_str(), "text" => m.text.as_str() }
}

/// A run between battles, or during one.
pub(crate) fn run(r: &Run) -> VarDictionary {
    let c = r.content();
    let maps = (0..r.chapter().maps.len()).map(|i| {
        let mut shown = mission(r.mission(i));
        shown.set("done", i < r.finished);
        shown.set("cores", r.chapter().cores[i]);
        shown
    });
    let (mut offers, mut stock, mut picks) = (Array::<VarDictionary>::new(), Array::<VarDictionary>::new(), 0);
    let stage = match &r.stage {
        Stage::Battle(_) => "battle",
        Stage::Salvage { offers: all, picks: left } => {
            picks = *left;
            for offer in all {
                offers.push(&match offer {
                    Offer::Part(i) => vdict! { "type" => "part", "item" => &bench::item(c, i) },
                    Offer::Mod(id) => vdict! { "type" => "mod", "mod" => &bench::a_mod(c, id) },
                    Offer::Scrap(n) => vdict! { "type" => "scrap", "scrap" => *n },
                });
            }
            "salvage"
        }
        Stage::Workshop { stock: all } => {
            for ware in all {
                stock.push(&vdict! { "item" => &bench::item(c, &ware.item), "price" => ware.price });
            }
            "workshop"
        }
        Stage::Over { .. } => "over",
    };
    let mut hone = VarDictionary::new();
    for part in Part::ALL {
        hone.set(part.id(), r.hone_cost(part).unwrap_or(-1));
    }
    vdict! {
        "chapter" => r.chapter().name.as_str(), "map" => r.map as i64, "maps" => &maps.collect::<Array<VarDictionary>>(),
        "finished" => r.finished as i64, "scrap" => r.scrap, "cores" => r.cores(), "stage" => stage, "won" => r.over() == Some(true),
        "offers" => &offers, "picks" => picks, "stock" => &stock, "hone" => &hone, "seed" => r.start().seed as i64,
    }
}

/// Everything there is to build with and to do.
pub(crate) fn content(c: &Content) -> VarDictionary {
    vdict! {
        "chassis" => &c.chassis.iter().map(chassis).collect::<Array<VarDictionary>>(),
        "bodies" => &c.bodies.iter().map(body).collect::<Array<VarDictionary>>(),
        "weapons" => &c.weapons.iter().map(weapon).collect::<Array<VarDictionary>>(),
        "mods" => &c.mods.iter().map(|m| bench::a_mod(c, &m.id)).collect::<Array<VarDictionary>>(),
        "chapters" => &c.chapters.iter().map(|x| vdict! { "id" => x.id.as_str(), "name" => x.name.as_str(), "text" => x.text.as_str() }).collect::<Array<VarDictionary>>(),
        "missions" => &c.missions.iter().map(mission).collect::<Array<VarDictionary>>(),
    }
}

/// A mech's sums.
pub(crate) fn rig(r: &Rig) -> VarDictionary {
    vdict! {
        "chassis" => &chassis(&r.chassis), "body" => &body(&r.body),
        "left" => &r.left.as_ref().map(weapon).unwrap_or_default(),
        "right" => &r.right.as_ref().map(weapon).unwrap_or_default(),
        "weight" => r.weight(), "capacity" => r.chassis.capacity, "speed" => r.speed(),
    }
}

/// Every tile as one number: ground in the lowest 2 bits, then 2 bits for what grows on it,
/// then whether it's high, and whether it's a ramp.
pub(crate) fn tiles(b: &Battle) -> PackedInt32Array {
    let cells = b.map.cells().map(|c| {
        let t = b.map.tile(c);
        t.ground as i32 | (t.feature as i32) << 2 | i32::from(t.high) << 4 | i32::from(t.ramp) << 5
    });
    cells.collect()
}

fn parts(armour: [i32; 4]) -> VarDictionary {
    let mut all = VarDictionary::new();
    for part in Part::ALL {
        all.set(part.id(), armour[part as usize]);
    }
    all
}

/// Tiles and the damage waiting on each.
pub(crate) fn danger(cells: &[(Cell, i32)]) -> Array<VarDictionary> {
    cells.iter().map(|(c, damage)| vdict! { "cell" => point(*c), "damage" => *damage }).collect()
}

fn unit(b: &Battle, u: &Unit) -> VarDictionary {
    let foe = b.foe_of(u);
    let rigged = b.rig_of(u);
    let watched = b.watched(u);
    vdict! {
        "id" => u.id, "kind" => foe.map_or("mech", |f| f.id.as_str()), "name" => b.name_of(u),
        "text" => foe.map_or("", |f| f.text.as_str()), "cell" => point(u.cell), "facing" => u.facing as i64,
        "armour" => &parts(u.armour), "full" => &parts(b.full_armour(u)), "awake" => u.awake,
        "shield" => foe.is_some_and(|f| f.nature.shield), "rig" => &rigged.map(rig).unwrap_or_default(),
        "danger" => &danger(&if watched.is_empty() { b.danger(u) } else { Vec::new() }), "watched" => &danger(&watched),
        "attack" => &foe.and_then(|f| f.attack).map(|a| attack(&a)).unwrap_or_default(),
    }
}

/// What one side of the mech could do now.
fn arm(b: &Battle, side: Side) -> VarDictionary {
    let (Some(mech), wait) = (b.mech(), match b.ready(side) {
        Err(Refused::Reloading(n)) => n,
        _ => 0,
    }) else {
        return VarDictionary::new();
    };
    let working = b.working(mech, side);
    let fitted = b.rig_of(mech).and_then(|r| r.weapon(side));
    let now = b.attack_of(mech, rules::Source::Arm(side));
    vdict! {
        "weapon" => &working.map(weapon).unwrap_or_default(), "wrecked" => fitted.is_some() && working.is_none(),
        "fitted" => fitted.map_or("", |w| w.name.as_str()),
        "attack" => &now.map(|a| attack(&a)).unwrap_or_default(), "wait" => wait, "ready" => b.ready(side).is_ok(),
    }
}

pub(crate) fn battle(s: &Session, mission: &Mission) -> VarDictionary {
    let b = s.battle();
    let goal = match b.goal {
        Goal::Cross => "cross",
        Goal::Find => "find",
        Goal::Clear => "clear",
    };
    let (heat, limit, cooling) = b.mech().and_then(|m| Some((m.heat, b.rig_of(m)?))).map_or((0, 1, 0), |(h, r)| (h, r.body.heat_limit, r.body.cooling));
    vdict! {
        "mission" => mission.name.as_str(), "goal_text" => mission.text.as_str(), "goal" => goal, "turn" => b.turn, "alarm" => b.alarm,
        "moves" => b.moves, "full_moves" => b.full_moves, "scrap" => b.scrap, "ended" => b.ended.map_or("", outcome_name),
        "can_undo" => s.can_undo(), "heat" => heat, "heat_limit" => limit, "cooling" => cooling,
        "arms" => &Side::BOTH.iter().map(|side| arm(b, *side)).collect::<Array<VarDictionary>>(),
        "units" => &b.units.iter().map(|u| unit(b, u)).collect::<Array<VarDictionary>>(),
        "caches" => &points(&b.caches), "all_caches" => mission.caches,
        "enemies" => b.enemies().count() as i64,
    }
}
