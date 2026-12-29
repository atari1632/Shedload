//! How things stand, as dictionaries.

use godot::prelude::*;
use rules::{Attack, Battle, Body, Cell, Chassis, Content, Goal, Mission, Part, Refused, Rig, Session, Side, Unit, Weapon};

use crate::{drive_name, outcome_name, part_name, point, shape_name};

pub(crate) fn attack(a: &Attack) -> VarDictionary {
    vdict! {
        "shape" => shape_name(a.shape), "damage" => a.damage, "reach" => a.reach, "near" => a.near,
        "falloff" => a.falloff, "splash" => a.splash, "push" => a.push, "pull" => a.pull,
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
        "reload" => w.reload, "heat" => w.heat, "weight" => w.weight, "armour" => w.armour,
    }
}

fn mission(m: &Mission) -> VarDictionary {
    vdict! { "id" => m.id.as_str(), "name" => m.name.as_str(), "text" => m.text.as_str() }
}

/// Everything there is to build with and to do.
pub(crate) fn content(c: &Content) -> VarDictionary {
    vdict! {
        "chassis" => &c.chassis.iter().map(chassis).collect::<Array<VarDictionary>>(),
        "bodies" => &c.bodies.iter().map(body).collect::<Array<VarDictionary>>(),
        "weapons" => &c.weapons.iter().map(weapon).collect::<Array<VarDictionary>>(),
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
        all.set(part_name(part), armour[part as usize]);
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
    let full = rigged.map_or_else(|| [foe.map_or(0, |f| f.armour), 0, 0, 0], Rig::armour);
    vdict! {
        "id" => u.id, "kind" => foe.map_or("mech", |f| f.id.as_str()), "name" => b.name_of(u),
        "text" => foe.map_or("", |f| f.text.as_str()), "cell" => point(u.cell), "facing" => u.facing as i64,
        "armour" => &parts(u.armour), "full" => &parts(full), "awake" => u.awake,
        "shield" => foe.is_some_and(|f| f.nature.shield), "rig" => &rigged.map(rig).unwrap_or_default(),
        "danger" => &danger(&b.danger(u)),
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
        Goal::Clear => "clear",
    };
    let (heat, limit, cooling) = b.mech().and_then(|m| Some((m.heat, b.rig_of(m)?))).map_or((0, 1, 0), |(h, r)| (h, r.body.heat_limit, r.body.cooling));
    vdict! {
        "mission" => mission.name.as_str(), "goal_text" => mission.text.as_str(), "goal" => goal, "turn" => b.turn, "alarm" => b.alarm,
        "moves" => b.moves, "full_moves" => b.full_moves, "scrap" => b.scrap, "ended" => b.ended.map_or("", outcome_name),
        "can_undo" => s.can_undo(), "heat" => heat, "heat_limit" => limit, "cooling" => cooling,
        "arms" => &Side::BOTH.iter().map(|side| arm(b, *side)).collect::<Array<VarDictionary>>(),
        "units" => &b.units.iter().map(|u| unit(b, u)).collect::<Array<VarDictionary>>(),
        "enemies" => b.enemies().count() as i64,
    }
}
