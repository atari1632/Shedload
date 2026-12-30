//! A mech in pieces: its dials, its mods, what could be fitted instead, and the sums.

use godot::prelude::*;
use rules::{Bench, Content, Dial, Item, Kind, Part, Tinker, Weapon, repair_cost};

/// Something done to a mech on a bench. The garage fits any unlocked part by its id, and a
/// workshop fits one from the stash by its place.
pub(crate) enum Change {
    Tinker(Tinker),
    Fit(Part, String),
}

/// Reads one from Godot, such as `{"do": "turn", "part": "left", "dial": "range", "by": 1}`.
pub(crate) fn change(d: &VarDictionary) -> Result<Change, String> {
    let word = |key: &str| d.get(key).and_then(|v| v.try_to::<GString>().ok()).map(|s| s.to_string()).unwrap_or_default();
    let number = |key: &str| d.get(key).and_then(|v| v.try_to::<i64>().ok()).unwrap_or(-1);
    let part = || Part::find(&word("part")).ok_or_else(|| "There's no such part.".to_string());
    let at = |key| usize::try_from(number(key)).map_err(|_| "There's nothing there.".to_string());
    Ok(Change::Tinker(match word("do").as_str() {
        "turn" => Tinker::Turn { part: part()?, dial: Dial::find(&word("dial")).ok_or("There's no such dial.")?, by: number("by") as i32 },
        "reset" => Tinker::Reset { part: part()? },
        "fit" if d.contains_key("id") => return Ok(Change::Fit(part()?, word("id"))),
        // One that isn't in the stash has no `from`. It can only be tried.
        "fit" if !d.contains_key("from") => Tinker::Fit { part: part()?, from: usize::MAX },
        "fit" => Tinker::Fit { part: part()?, from: at("from")? },
        "strip" => Tinker::Strip { part: part()? },
        "swap" => Tinker::Swap,
        "add_mod" => Tinker::AddMod { part: part()?, from: at("from")? },
        "take_mod" => Tinker::TakeMod { part: part()?, at: at("at")? },
        other => return Err(format!("Nothing is called \"{other}\".")),
    }))
}

pub(crate) fn a_mod(c: &Content, id: &str) -> VarDictionary {
    let Some(m) = c.find_mod(id) else { return VarDictionary::new() };
    vdict! { "id" => m.id.as_str(), "name" => m.name.as_str(), "text" => m.text.as_str(), "fits" => m.fits.id() }
}

fn text_of<'a>(c: &'a Content, item: &Item) -> &'a str {
    match item.kind {
        Kind::Chassis => c.find_chassis(&item.id).map_or("", |x| &x.text),
        Kind::Body => c.find_body(&item.id).map_or("", |x| &x.text),
        Kind::Weapon => c.find_weapon(&item.id).map_or("", |x| &x.text),
    }
}

fn dials(c: &Content, item: &Item) -> Array<VarDictionary> {
    let each = item.make(c).dials.iter().map(|d| {
        let why = |by| item.can_turn(c, d.dial, by).err().unwrap_or_default();
        vdict! {
            "id" => d.dial.id(), "at" => i32::from(item.dials[d.dial as usize]), "value" => item.stat(c, d.dial),
            "price" => d.price, "step" => d.step, "up" => d.up, "down" => d.down,
            "why_not_up" => why(1).as_str(), "why_not_down" => why(-1).as_str(),
        }
    });
    each.collect()
}

/// One particular part.
pub(crate) fn item(c: &Content, i: &Item) -> VarDictionary {
    let mods: Array<VarDictionary> = i.mods.iter().map(|m| a_mod(c, m)).collect();
    vdict! {
        "kind" => i.kind.id(), "id" => i.id.as_str(), "name" => i.name(c), "text" => text_of(c, i),
        "spare" => i.spare(c), "dials" => &dials(c, i), "slots" => i.make(c).slots, "mods" => &mods,
        "armour" => i.left(c), "full" => i.full(c), "wrecked" => i.wrecked, "repair" => repair_cost(i),
        "facts" => &alone(c, i),
    }
}

/// The numbers of a part by itself.
fn alone(c: &Content, i: &Item) -> Array<VarDictionary> {
    let mut all: Array<VarDictionary> = Array::new();
    match i.kind {
        Kind::Chassis => {
            let x = i.chassis(c);
            all.push(&fact("speed", "Moves", x.speed.into(), true));
            all.push(&fact("capacity", "Carries", x.capacity.into(), true));
        }
        Kind::Body => {
            let x = i.body(c);
            all.push(&fact("heat_limit", "Heat limit", x.heat_limit.into(), true));
            all.push(&fact("cooling", "Cools a turn", x.cooling.into(), true));
            all.push(&fact("weight", "Weight", x.weight.into(), false));
        }
        Kind::Weapon => weapon(&mut all, "", &i.weapon(c)),
    }
    all.push(&fact("armour", "Armour", i.full(c).into(), true));
    all
}

/// `more` is whether more of it is better.
fn fact(id: &str, name: &str, value: f64, more: bool) -> VarDictionary {
    let words = if value.fract() == 0.0 { format!("{value:.0}") } else { format!("{value:.1}") };
    vdict! { "id" => id, "name" => name, "value" => value, "words" => words.as_str(), "more" => more }
}

fn weapon(all: &mut Array<VarDictionary>, side: &str, w: &Weapon) {
    let a = &w.attack;
    let mut add = |id: &str, name: &str, value: f64, more| all.push(&fact(&format!("{side}{id}"), name, value, more));
    add("damage", "Damage", a.damage.into(), true);
    add("reach", "Reach", a.reach.into(), true);
    add("reload", "Reload", w.reload.into(), false);
    add("heat", "Heat a shot", w.heat.into(), false);
    add("each_turn", "Damage a turn", w.rate() * f64::from(a.damage), true);
    add("heat_each_turn", "Heat a turn", w.rate() * f64::from(w.heat), false);
    add("weight", "Weight", w.weight.into(), false);
}

/// Every number that matters about a whole mech, in groups, for setting two side by side.
pub(crate) fn facts(c: &Content, bench: &Bench) -> VarDictionary {
    let rig = bench.rig(c);
    let armour = rig.armour();
    let mut mech = Array::<VarDictionary>::new();
    mech.push(&fact("speed", "Moves", rig.speed().into(), true));
    mech.push(&fact("grip", "Grip", rig.chassis.grip.into(), true));
    mech.push(&fact("weight", "Weight", rig.weight().into(), false));
    mech.push(&fact("capacity", "Carries", rig.chassis.capacity.into(), true));
    mech.push(&fact("heat_limit", "Heat limit", rig.body.heat_limit.into(), true));
    mech.push(&fact("cooling", "Cools a turn", rig.body.cooling.into(), true));
    mech.push(&fact("body", "Body armour", armour[0].into(), true));
    mech.push(&fact("chassis", "Chassis armour", armour[1].into(), true));
    let mut groups = vdict! { "mech" => &mech };
    for (part, w) in [(Part::Left, &rig.left), (Part::Right, &rig.right)] {
        let mut all: Array<VarDictionary> = Array::new();
        if let Some(w) = w {
            weapon(&mut all, "", w);
            all.push(&fact("armour", "Armour", w.armour.into(), true));
        }
        groups.set(part.id(), &vdict! { "name" => w.as_ref().map_or("Nothing", |w| &w.name), "facts" => &all });
    }
    let over = rig.weight() - rig.chassis.capacity;
    groups.set("over", over.max(0));
    groups.set("slowed", rig.chassis.speed - rig.speed());
    groups
}

/// The same after a change. If only the points for it are missing, `short` says so.
pub(crate) fn after(c: &Content, bench: &mut Bench, what: Tinker) -> Result<VarDictionary, String> {
    let Err(why) = bench.tinker(c, what) else { return Ok(facts(c, bench)) };
    let Tinker::Turn { part, .. } = what else { return Err(why) };
    bench.item_mut(part).ok_or(why.clone())?.points += 99;
    bench.tinker(c, what)?;
    let mut then = facts(c, bench);
    then.set("short", why.as_str());
    Ok(then)
}

/// The whole bench: each part, the sums, and the loose mods with whether each fits where.
pub(crate) fn bench(c: &Content, b: &Bench) -> VarDictionary {
    let mut parts = VarDictionary::new();
    for part in Part::ALL {
        parts.set(part.id(), &b.item(part).map(|i| item(c, i)).unwrap_or_default());
    }
    let mods = b.mods.iter().map(|id| {
        let mut shown = a_mod(c, id);
        for part in Part::ALL {
            let why = match (b.item(part), c.find_mod(id)) {
                (Some(i), Some(m)) => i.can_fit(c, m).err().unwrap_or_default(),
                _ => "There's nothing on that side.".into(),
            };
            shown.set(part.id(), why.as_str());
        }
        shown
    });
    vdict! { "parts" => &parts, "facts" => &facts(c, b), "mods" => &mods.collect::<Array<VarDictionary>>(), "rig" => &crate::views::rig(&b.rig(c)) }
}
