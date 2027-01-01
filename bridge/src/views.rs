//! How things stand, as dictionaries.

use godot::prelude::*;
use rules::{
    ACTIONS, CLOUD_FROM, Area, Attack, Battle, Body, Cell, Chassis, Content, Damage, Ending, Foe, GADGETS, Garage, Goal, Mission, Offer, PARTS, Part, Refused, Rig, Run, SIGHT, Session, Side, Stage,
    Twist, Unit, Weapon,
};

use crate::bench;
use crate::{arc_name, damage_name, drive_name, outcome_name, point, points, shape_name};

pub(crate) fn attack(a: &Attack) -> VarDictionary {
    vdict! {
        "shape" => shape_name(a.shape), "damage" => a.damage, "reach" => a.reach, "near" => a.near,
        "falloff" => a.falloff, "splash" => a.splash, "push" => a.push, "pull" => a.pull, "through" => a.through,
        "kind" => damage_name(a.kind), "rounds" => a.rounds, "chain" => a.chain, "pierce" => a.pierce, "bayonet" => a.bayonet,
        "acid" => a.acid, "fire" => a.fire, "pool" => a.pool, "smoke" => a.smoke, "mark" => a.mark, "mines" => a.mines,
        "split" => a.split, "above" => a.above, "shock" => a.shock, "slow" => a.slow, "sees" => a.sees, "quiet" => a.quiet,
        "calls" => a.calls.is_some(), "web" => a.web, "tether" => a.tether,
    }
}

fn chassis(c: &Chassis) -> VarDictionary {
    vdict! {
        "id" => c.id.as_str(), "name" => c.name.as_str(), "look" => c.look.as_str(), "drive" => drive_name(c.drive),
        "speed" => c.speed, "capacity" => c.capacity, "armour" => c.armour, "floats" => c.floats, "climbs" => c.going().climbs,
        "scrub" => c.scrub, "sure" => c.going().sure, "grip" => c.grip, "road" => c.road, "free_turns" => c.free_turns,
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
    let maps = (0..r.area().maps.len()).map(|i| {
        let mut shown = mission(r.mission(i));
        shown.set("done", i < r.finished);
        shown.set("cores", r.area().cores[i]);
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
        "area" => r.area().name.as_str(), "area_id" => r.area().id.as_str(), "map" => r.map as i64, "maps" => &maps.collect::<Array<VarDictionary>>(),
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
        "areas" => &c.areas.iter().map(|a| area(c, a)).collect::<Array<VarDictionary>>(),
        "missions" => &c.missions.iter().map(mission).collect::<Array<VarDictionary>>(),
    }
}

/// What an area does that no other does, with its numbers by name. Its `kind` is empty if it
/// does nothing.
fn twist(t: Twist) -> VarDictionary {
    let mut shown = vdict! { "kind" => t.id() };
    for (name, n) in t.numbers() {
        shown.set(name, n);
    }
    shown
}

/// The same in a battle, with how things stand. `in` is how many turns there are until it comes
/// round, and 0 means the end of this one. `safe` is where it would leave the mech alone.
fn twist_now(b: &Battle) -> VarDictionary {
    let t = b.twist();
    let mut shown = twist(t);
    // There's nothing to show somebody who's safe everywhere.
    let floats = b.mech().is_some_and(|m| b.going_of(m).floats > 0);
    let cares = matches!(t, Twist::Rain { .. } | Twist::Storm { .. }) || matches!(t, Twist::Tide { .. }) && !floats;
    let safe: Vec<Cell> = b.map.cells().filter(|c| cares && b.safe(*c) && b.map.tile(*c).open()).collect();
    shown.set("in", if t.every() > 0 { b.twist_in() } else { -1 });
    shown.set("rocks", &points(&b.rocks));
    shown.set("safe", &points(&safe));
    shown.set("learnt", b.learnt.map_or("", damage_name));
    shown.set("leaps", b.leaps());
    shown.set("slides", b.slides());
    shown
}

fn area(c: &Content, a: &Area) -> VarDictionary {
    let maps = a.maps.iter().zip(&a.cores).map(|(m, cores)| {
        let mut shown = mission(&c.missions[*m]);
        shown.set("cores", *cores);
        shown
    });
    let from: Vec<String> = a.from.iter().map(|f| c.areas[*f].id.clone()).collect();
    let foe = |f: &Foe| vdict! { "id" => f.id.as_str(), "name" => f.name.as_str(), "text" => f.text.as_str(), "rig" => &f.rig.as_ref().map(rig).unwrap_or_default() };
    // Whoever waits at the end is asked for by name, and nowhere else.
    let last = a.maps.last().into_iter().flat_map(|m| c.missions[*m].groups.iter().flatten());
    let boss = last.filter(|any| any.len() == 1).map(|any| &c.foes[any[0]]).find(|f| f.class.is_none());
    vdict! {
        "id" => a.id.as_str(), "name" => a.name.as_str(), "text" => a.text.as_str(), "biome" => a.biome.as_str(), "danger" => a.danger,
        "at" => Vector2i::new(a.at.0, a.at.1), "from" => &names(&from), "needs" => a.needs as i64, "sight" => a.sight, "usual_sight" => SIGHT,
        "twist" => &twist(a.twist), "cooling" => a.cooling, "maps" => &maps.collect::<Array<VarDictionary>>(), "boss" => &boss.map(foe).unwrap_or_default(),
        "enemies" => &a.roster.iter().map(|f| foe(&c.foes[*f])).collect::<Array<VarDictionary>>(),
    }
}

/// How each area stands, by id: how often it's been cleared, whether the lorry can go there,
/// and how many more areas have to be cleared first.
pub(crate) fn roads(c: &Content, g: &Garage) -> VarDictionary {
    let mut all = VarDictionary::new();
    for a in &c.areas {
        all.set(a.id.as_str(), &vdict! { "cleared" => g.cleared(&a.id), "open" => g.open(c, a), "left" => g.left_to_clear(c, a) as i64 });
    }
    all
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
/// then whether it's high, a ramp, a gap, and under a wire.
pub(crate) fn tiles(b: &Battle) -> PackedInt32Array {
    let cells = b.map.cells().map(|c| {
        let t = b.map.tile(c);
        t.ground as i32 | (t.feature as i32) << 2 | i32::from(t.high) << 4 | i32::from(t.ramp) << 5 | i32::from(t.gap) << 6 | i32::from(t.wire) << 7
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
    let nature = b.nature(u);
    let named = |id: &str| b.content().foe(id).map_or("", |f| b.content().foes[f].name.as_str());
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
        "second" => &foe.and_then(|f| f.second).map(|a| attack(&a)).unwrap_or_default(),
        "hatches" => foe.map_or("", |f| named(&f.hatches)),
        "grows" => foe.map_or("", |f| named(&f.grows)), "grown" => foe.map_or(0, |f| (f.grown - u.age).max(0)),
        "bubble" => nature.bubble, "bubbled" => b.bubbled(u), "bubble_in" => u.bubble, "dodged" => u.dodged,
        "covered" => b.covered(u),
        "held" => u.held.map_or(0, |h| h.1), "held_by" => u.held.map_or(-1, |h| i64::from(h.0)),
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

/// The storm coming up the strip: how many columns it covers, how many it will next turn,
/// where it stops, the turn it comes on, and how many turns running the mech has ended in it.
/// `stops` is 0 where none comes.
fn cloud(b: &Battle) -> VarDictionary {
    vdict! {
        "front" => b.cloud_on(b.turn), "next" => b.cloud_on(b.turn + 1), "stops" => if b.cloud_on(i32::MAX / 8) > 0 { b.cloud_stops() } else { 0 },
        "from" => CLOUD_FROM, "caught" => b.mech().map_or(0, |m| m.caught),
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
    let area = b.content().areas.get(b.area);
    vdict! {
        "area" => area.map_or("", |a| a.name.as_str()), "biome" => area.map_or("", |a| a.biome.as_str()), "weather" => area.map_or(0, |a| a.cooling),
        "twist" => &twist_now(b),
        "mission" => mission.name.as_str(), "goal_text" => mission.text.as_str(), "goal" => goal, "turn" => b.turn, "alarm" => b.alarm,
        "actions" => b.actions, "full_actions" => ACTIONS, "cloud" => &cloud(b),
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
