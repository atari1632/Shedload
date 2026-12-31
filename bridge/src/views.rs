//! How things stand, as dictionaries.

use godot::prelude::*;
use rules::{Attack, Battle, Body, Cell, Chassis, Content, Damage, Ending, GADGETS, Goal, Mission, Offer, PARTS, Part, Refused, Rig, Run, Session, Side, Stage, Unit, Weapon};

use crate::bench;
use crate::{arc_name, damage_name, drive_name, outcome_name, point, points, shape_name};

pub(crate) fn attack(a: &Attack) -> VarDictionary {
    vdict! {
        "shape" => shape_name(a.shape), "damage" => a.damage, "reach" => a.reach, "near" => a.near,
        "falloff" => a.falloff, "splash" => a.splash, "push" => a.push, "pull" => a.pull, "through" => a.through,
        "kind" => damage_name(a.kind), "rounds" => a.rounds, "chain" => a.chain, "pierce" => a.pierce, "bayonet" => a.bayonet,
        "acid" => a.acid, "fire" => a.fire, "pool" => a.pool, "smoke" => a.smoke, "mark" => a.mark, "mines" => a.mines,
        "split" => a.split, "above" => a.above, "shock" => a.shock, "slow" => a.slow, "sees" => a.sees, "quiet" => a.quiet,
        "calls" => a.calls.is_some(),
    }
}

fn chassis(c: &Chassis) -> VarDictionary {
    vdict! {
        "id" => c.id.as_str(), "name" => c.name.as_str(), "look" => c.look.as_str(), "drive" => drive_name(c.drive),
        "speed" => c.speed, "capacity" => c.capacity, "armour" => c.armour, "floats" => c.floats, "climbs" => c.going().climbs,
        "scrub" => c.scrub, "grip" => c.grip, "road" => c.road, "free_turns" => c.free_turns,
    }
}

fn body(b: &Body) -> VarDictionary {
    vdict! {
        "id" => b.id.as_str(), "name" => b.name.as_str(), "look" => b.look.as_str(), "armour" => b.armour,
        "cooling" => b.cooling, "heat_limit" => b.heat_limit, "weight" => b.weight, "supply" => b.supply, "roof" => b.roof,
        "magnet" => b.magnet, "gadgets" => &b.gadgets.iter().flatten().map(|g| g.trick.id().to_godot()).collect::<Array<GString>>(),
    }
}

/// `holds` and `uses` count rounds. It holds 0 if it never runs out.
pub(crate) fn weapon(w: &Weapon) -> VarDictionary {
    let pieces: Array<GString> = w.pieces.iter().map(GString::from).collect();
    vdict! {
        "id" => w.id.as_str(), "name" => w.name.as_str(), "attack" => &attack(&w.attack), "arc" => arc_name(w.arc),
        "holds" => w.holds, "uses" => w.uses, "reload" => w.reload, "pulls" => w.pulls, "heat" => w.heat, "cool_first" => w.cool_first,
        "recoil" => w.recoil, "settles" => w.settles, "draw" => w.draw, "weight" => w.weight, "armour" => w.armour,
        "scrap" => w.scrap, "pieces" => &pieces,
    }
}

pub(crate) fn mission(m: &Mission) -> VarDictionary {
    vdict! { "id" => m.id.as_str(), "name" => m.name.as_str(), "text" => m.text.as_str() }
}

/// A run between battles, or during one.
pub(crate) fn run(r: &Run) -> VarDictionary {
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
                    Offer::Piece(id) => vdict! { "type" => "piece", "piece" => id.as_str() },
                    Offer::Scrap(n) => vdict! { "type" => "scrap", "scrap" => *n },
                });
            }
            "salvage"
        }
        Stage::Workshop { stock: all } => {
            for ware in all {
                stock.push(&vdict! { "piece" => ware.piece.as_str(), "price" => ware.price });
            }
            "workshop"
        }
        Stage::Over { .. } => "over",
    };
    vdict! {
        "chapter" => r.chapter().name.as_str(), "map" => r.map as i64, "maps" => &maps.collect::<Array<VarDictionary>>(),
        "finished" => r.finished as i64, "scrap" => r.scrap, "cores" => r.cores(), "stage" => stage, "ending" => r.over().map_or("", ending_name),
        "offers" => &offers, "picks" => picks, "stock" => &stock, "seed" => r.start().seed as i64,
        "found" => &names(&r.found), "fresh" => &counted(&r.brought()),
    }
}

fn ending_name(e: Ending) -> &'static str {
    match e {
        Ending::Won => "won",
        Ending::Home => "home",
        Ending::Lost => "lost",
    }
}

/// How many there are of each.
pub(crate) fn counted(ids: &[String]) -> VarDictionary {
    let mut all = VarDictionary::new();
    for id in ids {
        let had = all.get(id.as_str()).map_or(0, |n| n.to::<i64>());
        all.set(id.as_str(), had + 1);
    }
    all
}

pub(crate) fn names(ids: &[String]) -> Array<GString> {
    ids.iter().map(GString::from).collect()
}

/// Everything there is to build with and to do.
pub(crate) fn content(c: &Content) -> VarDictionary {
    vdict! {
        "components" => &c.components.iter().map(bench::component).collect::<Array<VarDictionary>>(),
        "chapters" => &c.chapters.iter().map(|x| vdict! { "id" => x.id.as_str(), "name" => x.name.as_str(), "text" => x.text.as_str() }).collect::<Array<VarDictionary>>(),
        "missions" => &c.missions.iter().map(mission).collect::<Array<VarDictionary>>(),
    }
}

/// A mech's sums.
pub(crate) fn rig(r: &Rig) -> VarDictionary {
    vdict! {
        "chassis" => &chassis(&r.chassis), "body" => &body(&r.body),
        "left" => &r.weapon(Side::Left).map(weapon).unwrap_or_default(),
        "right" => &r.weapon(Side::Right).map(weapon).unwrap_or_default(),
        "roof" => &r.weapon(Side::Roof).map(weapon).unwrap_or_default(),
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

fn parts(armour: [i32; PARTS]) -> VarDictionary {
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
    let target = foe.is_some_and(|f| f.nature.target);
    let mut resist = VarDictionary::new();
    for kind in Damage::ALL {
        resist.set(damage_name(kind), b.resists(u, kind));
    }
    vdict! {
        "id" => u.id, "kind" => foe.map_or("mech", |f| f.id.as_str()), "name" => b.name_of(u),
        "text" => foe.map_or("", |f| f.text.as_str()), "cell" => point(u.cell), "facing" => u.facing as i64,
        "drive" => rigged.map(|r| r.chassis.drive).or(foe.map(|f| f.drive)).map_or("", drive_name),
        "armour" => &parts(u.armour), "full" => &parts(b.full_armour(u)), "acid" => &parts(u.acid), "awake" => u.awake || target,
        "stuck" => u.stuck, "slow" => u.slow, "mark" => u.mark, "heat" => u.heat, "plating" => b.plating(u), "resist" => &resist,
        "ours" => b.ours(u), "tame" => foe.is_some_and(|f| f.nature.tame), "carries" => &b.carried(u).iter().map(|c| c.id.to_godot()).collect::<Array<GString>>(),
        "target" => target, "hidden" => b.hidden(u), "jams" => foe.map_or(0, |f| f.nature.jams), "shield" => foe.is_some_and(|f| f.nature.shield), "rig" => &rigged.map(rig).unwrap_or_default(),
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
        "why" => b.ready(side).err().map(Refused::words).unwrap_or_default(), "shots" => mech.shots[side as usize], "pulls" => b.pulls_left(side),
    }
}

/// What a gadget could do now. Empty if there's none in that place.
fn gadget(b: &Battle, slot: usize) -> VarDictionary {
    let Some(g) = b.gadget(slot) else { return VarDictionary::new() };
    let ready = b.gadget_ready(slot);
    vdict! {
        "id" => g.id.as_str(), "name" => g.name.as_str(), "trick" => g.trick.id(), "power" => g.power, "reach" => g.reach, "heat" => g.heat,
        "wait" => b.waits[slot], "ready" => ready.is_ok(), "why" => ready.err().map(Refused::words).unwrap_or_default(), "pointed" => g.trick.pointed(),
    }
}

pub(crate) fn battle(s: &Session, mission: &Mission) -> VarDictionary {
    let b = s.battle();
    let goal = match b.goal {
        Goal::Cross => "cross",
        Goal::Find => "find",
        Goal::Clear => "clear",
    };
    let (heat, limit, cooling) = b.mech().and_then(|m| Some((m.heat, b.rig_of(m)?))).map_or((0, 1, 0), |(h, r)| (h, r.body.heat_limit, r.cooling()));
    let hazards = b.hazards.iter().map(|h| vdict! { "cell" => point(h.cell), "what" => h.what.id(), "turns" => h.turns, "ours" => h.ours });
    let loose = b.drops.iter().filter(|d| d.held.is_none());
    let drops = loose.map(|d| vdict! { "cell" => point(d.cell), "piece" => b.content().components[d.piece as usize].id.as_str() });
    vdict! {
        "mission" => mission.name.as_str(), "goal_text" => mission.text.as_str(), "goal" => goal, "turn" => b.turn, "alarm" => b.alarm,
        "moves" => b.moves, "full_moves" => b.full_moves, "scrap" => b.scrap, "ended" => b.ended.map_or("", outcome_name),
        "can_undo" => s.can_undo(), "heat" => heat, "heat_limit" => limit, "cooling" => cooling,
        "arms" => &Side::ALL.iter().map(|side| arm(b, *side)).collect::<Array<VarDictionary>>(),
        "units" => &b.units.iter().map(|u| unit(b, u)).collect::<Array<VarDictionary>>(),
        "strain" => b.mech().and_then(|m| b.rig_of(m)).map_or(0, Rig::strain), "hazards" => &hazards.collect::<Array<VarDictionary>>(),
        "gadgets" => &(0..GADGETS).map(|slot| gadget(b, slot)).collect::<Array<VarDictionary>>(),
        "sprinting" => b.sprinting, "anchored" => b.anchored, "dome" => b.dome, "sight" => b.sight(),
        "drops" => &drops.collect::<Array<VarDictionary>>(), "found" => &names(&b.spoils),
        "caches" => &points(&b.caches), "all_caches" => mission.caches,
        "enemies" => b.enemies().count() as i64,
    }
}
