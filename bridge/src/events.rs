//! What happened, as dictionaries.

use godot::prelude::*;
use rules::{Ailment, Event, How, MECH, Source};

use crate::{aim_parts, damage_name, outcome_name, point, points, shape_name};

pub(crate) fn all(happened: Vec<Event>) -> Array<VarDictionary> {
    happened.into_iter().map(event).collect()
}

fn event(e: Event) -> VarDictionary {
    match e {
        Event::TurnStarted { turn } => vdict! { "type" => "turn_started", "turn" => turn },
        Event::Swept { front, next } => vdict! { "type" => "swept", "front" => front, "next" => next },
        Event::Moved { unit, path, facing } => {
            vdict! { "type" => "moved", "unit" => unit, "path" => &points(&path), "facing" => facing as i64 }
        }
        Event::Crushed { cell } => vdict! { "type" => "crushed", "cell" => point(cell) },
        Event::Fired { unit, source, shape, kind, round, from, aim, cells } => {
            let (way, spot) = aim_parts(aim);
            // Which side it came from: 0 left, 1 right, 2 the roof, or -1 for an ordinary enemy.
            let side = match source {
                Source::Own | Source::Second => -1,
                Source::Arm(side) => side as i64,
            };
            vdict! {
                "type" => "fired", "unit" => unit, "side" => side, "shape" => shape_name(shape), "kind" => damage_name(kind), "round" => round,
                "from" => point(from), "way" => way, "spot" => spot, "cells" => &points(&cells),
            }
        }
        Event::Jumped { from, to } => vdict! { "type" => "jumped", "from" => point(from), "to" => point(to) },
        Event::Suffers { unit, what, cell } => {
            let (what, amount) = match what {
                Ailment::Acid(n) => ("acid", n),
                Ailment::Stuck => ("stuck", 1),
                Ailment::Slow => ("slow", 1),
                Ailment::Marked(n) => ("mark", n),
                Ailment::Held(n) => ("held", n),
            };
            vdict! { "type" => "suffers", "unit" => unit, "what" => what, "amount" => amount, "cell" => point(cell) }
        }
        Event::Laid { cell, what, turns } => vdict! { "type" => "laid", "cell" => point(cell), "what" => what.id(), "turns" => turns },
        Event::Cleared { cell, what } => vdict! { "type" => "cleared", "cell" => point(cell), "what" => what.id() },
        Event::Hit { unit, part, how, amount, left, cell } => vdict! {
            "type" => "hit", "unit" => unit, "part" => part.id(), "how" => how_name(how), "amount" => amount, "left" => left, "cell" => point(cell),
        },
        Event::Blocked { unit, cell } => vdict! { "type" => "blocked", "unit" => unit, "cell" => point(cell) },
        Event::Wrecked { unit, part } => vdict! { "type" => "wrecked", "unit" => unit, "part" => part.id() },
        Event::Overheated { part, damage } => vdict! { "type" => "overheated", "part" => part.id(), "damage" => damage },
        Event::Felled { cell } => vdict! { "type" => "felled", "cell" => point(cell) },
        Event::Slid { from, to } => vdict! { "type" => "slid", "unit" => MECH, "from" => point(from), "to" => point(to) },
        Event::Shoved { unit, from, to } => vdict! { "type" => "shoved", "unit" => unit, "from" => point(from), "to" => point(to) },
        Event::Collided { unit, cell } => vdict! { "type" => "collided", "unit" => unit, "cell" => point(cell) },
        Event::Drowned { unit, cell } => vdict! { "type" => "drowned", "unit" => unit, "cell" => point(cell) },
        Event::Fell { unit, cell } => vdict! { "type" => "fell", "unit" => unit, "cell" => point(cell) },
        Event::Destroyed { unit, cell, scrap } => vdict! { "type" => "destroyed", "unit" => unit, "cell" => point(cell), "scrap" => scrap },
        Event::Burst { cell, cells } => vdict! { "type" => "burst", "cell" => point(cell), "cells" => &points(&cells) },
        Event::Opened { cell, scrap } => vdict! { "type" => "opened", "cell" => point(cell), "scrap" => scrap },
        Event::Woke { unit } => vdict! { "type" => "woke", "unit" => unit },
        Event::Threatened { unit } => vdict! { "type" => "threatened", "unit" => unit },
        Event::Arrived { unit, cell } => vdict! { "type" => "arrived", "unit" => unit, "cell" => point(cell) },
        Event::Called { unit, cell } => vdict! { "type" => "called", "unit" => unit, "cell" => point(cell) },
        Event::Left { unit, cell } => vdict! { "type" => "left", "unit" => unit, "cell" => point(cell) },
        Event::Turned { unit, cell } => vdict! { "type" => "turned", "unit" => unit, "cell" => point(cell) },
        Event::Dropped { cell, piece } => vdict! { "type" => "dropped", "cell" => point(cell), "piece" => piece.as_str() },
        Event::Took { cell, piece } => vdict! { "type" => "took", "cell" => point(cell), "piece" => piece.as_str() },
        Event::Stole { unit, cell, piece } => vdict! { "type" => "stole", "unit" => unit, "cell" => point(cell), "piece" => piece.as_str() },
        Event::Hatched { unit, cell } => vdict! { "type" => "hatched", "unit" => unit, "cell" => point(cell) },
        Event::Grew { unit, into, cell } => vdict! { "type" => "grew", "unit" => unit, "into" => into, "cell" => point(cell) },
        Event::Popped { unit, cell } => vdict! { "type" => "popped", "unit" => unit, "cell" => point(cell) },
        Event::Bubbled { unit, cell } => vdict! { "type" => "bubbled", "unit" => unit, "cell" => point(cell) },
        Event::Dodged { unit, from, to } => vdict! { "type" => "dodged", "unit" => unit, "from" => point(from), "to" => point(to) },
        Event::Returned { unit, from, to } => vdict! { "type" => "returned", "unit" => unit, "from" => point(from), "to" => point(to) },
        Event::Freed { unit, cell } => vdict! { "type" => "freed", "unit" => unit, "cell" => point(cell) },
        Event::CameRound { twist, cells } => vdict! { "type" => "came_round", "what" => twist.id(), "cells" => &points(&cells) },
        Event::Learnt { kind } => vdict! { "type" => "learnt", "kind" => damage_name(kind) },
        Event::Used { slot, trick, cell, cells } => {
            vdict! { "type" => "used", "slot" => slot as i64, "trick" => trick.id(), "cell" => point(cell), "cells" => &points(&cells) }
        }
        Event::Flew { unit, from, to, facing } => {
            vdict! { "type" => "flew", "unit" => unit, "from" => point(from), "to" => point(to), "facing" => facing as i64 }
        }
        Event::Mended { unit, part, amount, left, cell } => {
            vdict! { "type" => "mended", "unit" => unit, "part" => part.id(), "amount" => amount, "left" => left, "cell" => point(cell) }
        }
        Event::Survived { unit, cell } => vdict! { "type" => "survived", "unit" => unit, "cell" => point(cell) },
        Event::Ended(o) => vdict! { "type" => "ended", "outcome" => outcome_name(o) },
    }
}

/// What did it: a kind of damage, or `acid`, `burnt`, `bumped`, `overheated`, `soaked` or `cloud`.
fn how_name(how: How) -> &'static str {
    match how {
        How::Shot(kind) => damage_name(kind),
        How::Acid => "acid",
        How::Burnt => "burnt",
        How::Bumped => "bumped",
        How::Overheated => "overheated",
        How::Soaked => "soaked",
        How::Engulfed => "cloud",
    }
}
