//! Lets Godot talk to the rules. Everything here is translation: the rules
//! decide what happens, and Godot shows it.

mod bench;
mod events;
mod game;
mod views;

use godot::prelude::*;
use rules::{Aim, Arc, Cell, Damage, Dir, Drive, Outcome, Shape, Side};

struct Shedload;

#[gdextension]
unsafe impl ExtensionLibrary for Shedload {}

pub(crate) fn point(c: Cell) -> Vector2i {
    Vector2i::new(c.x, c.y)
}

pub(crate) fn cell(v: Vector2i) -> Cell {
    Cell::new(v.x, v.y)
}

pub(crate) fn points(cells: &[Cell]) -> Array<Vector2i> {
    cells.iter().map(|c| point(*c)).collect()
}

/// Directions are 0 east, 1 south, 2 west and 3 north, so adding 1 turns right.
pub(crate) fn dir(way: i64) -> Dir {
    Dir::ALL[way.rem_euclid(4) as usize]
}

pub(crate) fn side(n: i64) -> Side {
    Side::ALL[n.clamp(0, 2) as usize]
}

/// An aim is a direction and a tile. The direction is -1 for a weapon that's aimed at a
/// tile instead, such as a lob.
pub(crate) fn aim(way: i64, spot: Vector2i) -> Aim {
    if way < 0 { Aim::Spot(cell(spot)) } else { Aim::Way(dir(way)) }
}

pub(crate) fn aim_parts(aim: Aim) -> (i64, Vector2i) {
    match aim {
        Aim::Way(d) => (d as i64, Vector2i::ZERO),
        Aim::Spot(c) => (-1, point(c)),
    }
}

pub(crate) fn drive_name(drive: Drive) -> &'static str {
    match drive {
        Drive::Wheels => "wheels",
        Drive::Tracks => "tracks",
        Drive::Legs => "legs",
        Drive::Hover => "hover",
        Drive::Air => "air",
    }
}

pub(crate) fn shape_name(shape: Shape) -> &'static str {
    match shape {
        Shape::Next => "next",
        Shape::Sweep => "sweep",
        Shape::Cone => "cone",
        Shape::Line => "line",
        Shape::Beam => "beam",
        Shape::Cross => "cross",
        Shape::Lob => "lob",
        Shape::Burst => "burst",
        Shape::Track => "track",
        Shape::Corner => "corner",
    }
}

pub(crate) fn damage_name(kind: Damage) -> &'static str {
    match kind {
        Damage::Ballistic => "ballistic",
        Damage::Explosive => "explosive",
        Damage::Energy => "energy",
        Damage::Chemical => "chemical",
    }
}

pub(crate) fn arc_name(arc: Arc) -> &'static str {
    match arc {
        Arc::Ahead => "ahead",
        Arc::Side => "side",
        Arc::Wide => "wide",
        Arc::Every => "every",
    }
}

pub(crate) fn outcome_name(o: Outcome) -> &'static str {
    match o {
        Outcome::Won => "won",
        Outcome::Lost => "lost",
    }
}
