//! What happened, as dictionaries.

use godot::prelude::*;
use rules::{Event, Source};

use crate::{aim_parts, outcome_name, point, points, shape_name};

pub(crate) fn all(happened: Vec<Event>) -> Array<VarDictionary> {
    happened.into_iter().map(event).collect()
}

fn event(e: Event) -> VarDictionary {
    match e {
        Event::TurnStarted { turn } => vdict! { "type" => "turn_started", "turn" => turn },
        Event::Moved { unit, path, facing } => {
            vdict! { "type" => "moved", "unit" => unit, "path" => &points(&path), "facing" => facing as i64 }
        }
        Event::Crushed { cell } => vdict! { "type" => "crushed", "cell" => point(cell) },
        Event::Fired { unit, source, shape, from, aim, cells } => {
            let (way, spot) = aim_parts(aim);
            // Which side it came from: 0 left, 1 right, or -1 for an ordinary enemy.
            let side = match source {
                Source::Own => -1,
                Source::Arm(side) => side as i64,
            };
            vdict! {
                "type" => "fired", "unit" => unit, "side" => side, "shape" => shape_name(shape),
                "from" => point(from), "way" => way, "spot" => spot, "cells" => &points(&cells),
            }
        }
        Event::Hit { unit, part, amount, left, cell } => vdict! {
            "type" => "hit", "unit" => unit, "part" => part.id(), "amount" => amount, "left" => left, "cell" => point(cell),
        },
        Event::Blocked { unit, cell } => vdict! { "type" => "blocked", "unit" => unit, "cell" => point(cell) },
        Event::Wrecked { unit, part } => vdict! { "type" => "wrecked", "unit" => unit, "part" => part.id() },
        Event::Overheated { side, damage } => vdict! { "type" => "overheated", "side" => side as i64, "damage" => damage },
        Event::Felled { cell } => vdict! { "type" => "felled", "cell" => point(cell) },
        Event::Shoved { unit, from, to } => vdict! { "type" => "shoved", "unit" => unit, "from" => point(from), "to" => point(to) },
        Event::Collided { unit, cell } => vdict! { "type" => "collided", "unit" => unit, "cell" => point(cell) },
        Event::Drowned { unit, cell } => vdict! { "type" => "drowned", "unit" => unit, "cell" => point(cell) },
        Event::Destroyed { unit, cell, scrap } => vdict! { "type" => "destroyed", "unit" => unit, "cell" => point(cell), "scrap" => scrap },
        Event::Burst { cell, cells } => vdict! { "type" => "burst", "cell" => point(cell), "cells" => &points(&cells) },
        Event::Opened { cell, scrap } => vdict! { "type" => "opened", "cell" => point(cell), "scrap" => scrap },
        Event::Woke { unit } => vdict! { "type" => "woke", "unit" => unit },
        Event::Threatened { unit } => vdict! { "type" => "threatened", "unit" => unit },
        Event::Arrived { unit, cell } => vdict! { "type" => "arrived", "unit" => unit, "cell" => point(cell) },
        Event::Ended(o) => vdict! { "type" => "ended", "outcome" => outcome_name(o) },
    }
}
