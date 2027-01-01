//! A mech in pieces: its components, what else would fit, and the sums.

use godot::prelude::*;
use rules::{Bench, Body, Chassis, Component, Content, Damage, Drive, Good, Item, Part, Place, Tinker, Weapon, repair_cost};

use crate::{damage_name, shape_name};

/// Reads one change from Godot, such as `{"do": "fit", "part": "left", "piece": "drum"}`.
pub(crate) fn change(d: &VarDictionary) -> Result<Tinker, String> {
    let word = |key: &str| d.get(key).and_then(|v| v.try_to::<GString>().ok()).map(|s| s.to_string()).unwrap_or_default();
    let part = || Part::find(&word("part")).ok_or_else(|| "There's no such part.".to_string());
    Ok(match word("do").as_str() {
        "fit" => Tinker::Fit { part: part()?, piece: word("piece") },
        "drop" => Tinker::Drop { part: part()?, place: Place::find(&word("place")).ok_or("There's no such place.")? },
        "strip" => Tinker::Strip { part: part()? },
        "swap" => Tinker::Swap,
        "name" => Tinker::Name { part: part()?, name: word("name") },
        other => return Err(format!("Nothing is called \"{other}\".")),
    })
}

/// Everything about a component by itself.
pub(crate) fn component(c: &Component) -> VarDictionary {
    let adds = c.adds.each().map(|(stat, n)| {
        let good = match stat.good() {
            Good::More => 1,
            Good::Less => -1,
            Good::Either => 0,
        };
        // Above 0 if this much of it is welcome, and below if it isn't.
        vdict! { "id" => stat.id(), "name" => stat.name(), "value" => n, "unit" => stat.unit(), "good" => good * n.signum() }
    });
    let sizes: Array<GString> = c.sizes.iter().map(|s| GString::from(s.id())).collect();
    vdict! {
        "id" => c.id.as_str(), "name" => c.name.as_str(), "text" => c.text.as_str(), "place" => c.place.id(), "place_name" => c.place.name(),
        "kind" => c.place.kind().id(), "sizes" => &sizes, "plain" => c.plain, "rare" => c.rare, "price" => c.price, "worth" => (c.price / 2).max(1),
        "adds" => &adds.collect::<Array<VarDictionary>>(), "look" => c.look.as_str(),
        "shape" => c.shape.map_or("", shape_name), "damage" => c.kind.map_or("", damage_name), "arc" => c.arc.map_or("", crate::arc_name),
        "drive" => c.drive.map_or("", crate::drive_name), "does" => c.does.map_or("", rules::Trick::id),
        "takes" => &c.takes.iter().map(|p| GString::from(p.id())).collect::<Array<GString>>(),
    }
}

/// One part: each place on it, with what's there.
fn item(c: &Content, b: &Bench, part: Part, i: &Item) -> VarDictionary {
    let main = i.main(c);
    let adapted = i.adapted(c).map(|a| a.place);
    let places = std::iter::once(main.place).chain(main.takes.iter().copied()).map(|place| {
        let on = i.at(c, place);
        vdict! {
            "place" => place.id(), "name" => place.name(), "piece" => on.map_or("", |p| p.id.as_str()), "adapted" => adapted == Some(place),
            "drops" => place != main.place && on.is_some_and(|p| !p.plain || place.spare()),
        }
    });
    vdict! {
        "kind" => i.kind.id(), "id" => main.id.as_str(), "name" => i.called(c), "plain_name" => i.plain_name(c), "painted" => i.name.as_str(),
        "text" => main.text.as_str(), "size" => i.size(c).id(), "places" => &places.collect::<Array<VarDictionary>>(),
        "armour" => b.armour(c)[part as usize], "full" => i.full(c), "wrecked" => b.wrecked[part as usize], "repair" => repair_cost(c, b, part),
    }
}

/// `more` is whether more of it is better.
fn fact(id: &str, name: &str, value: f64, more: bool) -> VarDictionary {
    let words = if value.fract() == 0.0 { format!("{value:.0}") } else { format!("{value:.1}") };
    said(id, name, value, more, &words)
}

fn said(id: &str, name: &str, value: f64, more: bool, words: &str) -> VarDictionary {
    vdict! { "id" => id, "name" => name, "value" => value, "words" => words, "more" => more }
}

fn weapon(w: &Weapon) -> Array<VarDictionary> {
    let a = &w.attack;
    let shot = a.damage * a.rounds;
    let words = if a.rounds > 1 { format!("{} x {}", a.damage, a.rounds) } else { a.damage.to_string() };
    let holds = if w.holds == 0 { "No end".to_string() } else { (w.holds / w.uses).to_string() };
    [
        said("damage", "Damage a shot", shot.into(), true, &words),
        // To one thing, on average, with time for reloading.
        said("each_turn", "Damage a turn", w.rate() * f64::from(shot), true, &format!("{:.0}", w.rate() * f64::from(shot))),
        fact("reach", "Reach", a.reach.into(), true),
        said("holds", "Shots before a reload", if w.holds == 0 { 999.0 } else { f64::from(w.holds / w.uses) }, true, &holds),
        fact("reload", "Turns to reload", w.reload.into(), false),
        fact("heat", "Heat a shot", w.heat.into(), false),
        fact("draw", "Power it draws", w.draw.into(), false),
        fact("weight", "Weight", w.weight.into(), false),
        fact("armour", "Armour", w.armour.into(), true),
    ]
    .into_iter()
    .collect()
}

fn yes(id: &str, name: &str, on: bool) -> VarDictionary {
    said(id, name, f64::from(on), true, if on { "Yes" } else { "No" })
}

/// Percent less, or more if it's below 0.
fn less(id: &str, name: &str, by: i32) -> VarDictionary {
    let words = if by == 0 { "The same".to_string() } else { format!("{}% {}", by.abs(), if by > 0 { "less" } else { "more" }) };
    said(id, name, by.into(), true, &words)
}

/// What a body does about being hit. Whatever is 0 isn't worth showing.
fn guards(b: &Body) -> Array<VarDictionary> {
    let mut all: Vec<VarDictionary> = Damage::ALL.iter().map(|k| less(damage_name(*k), ["Ballistic hits", "Explosions", "Energy", "Acid and fire"][*k as usize], b.resist[*k as usize])).collect();
    all.extend([
        less("front", "From the front", b.front),
        less("rear", "From behind", b.rear),
        less("guards", "To weapons", b.guards),
        fact("plating", "Off every round", b.plating.into(), true),
        fact("plate", "Off the first hit", b.plate.into(), true),
        fact("mends", "Mends a turn", b.mends.into(), true),
        fact("zaps", "Shocks whoever hits it", b.zaps.into(), true),
        fact("unseen", "Closer before they wake", b.unseen.into(), true),
        fact("magnet", "Picks up from further", b.magnet.into(), true),
        less("thrift", "Repairs cost", b.thrift),
        yes("cool_first", "First shot adds no heat", b.cool_first),
        yes("insulated", "Can't be stopped or slowed", b.insulated),
        yes("caged", "Bumps don't hurt", b.caged),
        yes("last_stand", "Survives once a battle", b.last_stand),
        yes("roof", "Room for a roof gun", b.roof),
    ]);
    all.into_iter().collect()
}

/// How a chassis gets about.
fn ways(c: &Chassis) -> Array<VarDictionary> {
    let how = c.going();
    [
        fact("grip", "Grip in mud and scrub", c.grip.into(), true),
        fact("road", "More moves from a road", c.road.into(), true),
        said("floats", "Floats", c.floats.into(), true, ["No", "Slowly", "Well"][c.floats.clamp(0, 2) as usize]),
        yes("climbs", "Climbs ledges", how.climbs),
        yes("free_turns", "Turns for nothing", c.free_turns || matches!(c.drive, Drive::Legs | Drive::Air)),
        fact("spikes", "Rakes whoever it passes", c.spikes.into(), true),
        fact("braced", "Shoved this much less", c.braced.into(), true),
    ]
    .into_iter()
    .collect()
}

/// Every number that matters about a whole mech, in groups, for setting two side by side.
pub(crate) fn facts(c: &Content, bench: &Bench) -> VarDictionary {
    let rig = bench.rig(c);
    let armour = rig.armour();
    let mech: Array<VarDictionary> = [
        fact("speed", "Moves", rig.speed().into(), true),
        fact("weight", "Weight", rig.weight().into(), false),
        fact("capacity", "Carries", rig.chassis.capacity.into(), true),
        fact("draw", "Power needed", rig.draw().into(), false),
        fact("supply", "Power made", rig.body.supply.into(), true),
        fact("heat_limit", "Heat limit", rig.body.heat_limit.into(), true),
        fact("cooling", "Cools a turn", rig.cooling().into(), true),
        fact("body", "Body armour", armour[0].into(), true),
        fact("chassis", "Chassis armour", armour[1].into(), true),
    ]
    .into_iter()
    .collect();
    let mut groups = vdict! { "mech" => &mech, "body" => &guards(&rig.body), "chassis" => &ways(&rig.chassis) };
    for part in [Part::Left, Part::Right, Part::Roof] {
        let made = bench.item(part).map(|i| i.weapon(c));
        groups.set(part.id(), &vdict! {
            "name" => made.as_ref().map_or("Nothing", |w| &w.name), "facts" => &made.as_ref().map(weapon).unwrap_or_default(),
            "weapon" => &made.as_ref().map(crate::views::weapon).unwrap_or_default(),
        });
    }
    groups.set("over", (rig.weight() - rig.chassis.capacity).max(0));
    groups.set("slowed", rig.chassis.speed - rig.speed());
    groups.set("strain", rig.strain());
    groups
}

/// The whole bench: each part, the sums, how many of everything are in the bins, and which plain
/// components go on nothing that's here.
pub(crate) fn bench(c: &Content, b: &Bench) -> VarDictionary {
    let mut parts = VarDictionary::new();
    for part in Part::ALL {
        parts.set(part.id(), &b.item(part).map(|i| item(c, b, part, i)).unwrap_or_default());
    }
    let mut bins = VarDictionary::new();
    for some in b.bins.chunk_by(|x, y| x == y) {
        bins.set(some[0].as_str(), some.len() as i64);
    }
    let no_use: Array<GString> = b.no_use(c).into_iter().map(|p| GString::from(p.id.as_str())).collect();
    vdict! { "parts" => &parts, "facts" => &facts(c, b), "bins" => &bins, "no_use" => &no_use, "rig" => &crate::views::rig(&b.rig(c)) }
}

/// Whether each component of the right kind would go on a part: "" if it would, or why not.
pub(crate) fn fits(c: &Content, b: &Bench, part: Part) -> VarDictionary {
    let mut all = VarDictionary::new();
    for piece in c.components.iter().filter(|p| p.place.kind() == part.kind()) {
        all.set(piece.id.as_str(), b.can_fit(c, part, piece).err().unwrap_or_default().as_str());
    }
    all
}

/// The sums after a change. A component that isn't in the bins can be tried as well.
pub(crate) fn after(c: &Content, bench: &Bench, what: &Tinker) -> Result<VarDictionary, String> {
    let mut then = bench.clone();
    if let Tinker::Fit { piece, .. } = what
        && then.spare(c, piece) == Some(0)
    {
        then.give(c, piece);
    }
    then.tinker(c, what)?;
    Ok(facts(c, &then))
}
