//! Lets Godot talk to the rules. Everything here is translation: the rules
//! decide what happens, and Godot shows it.

mod events;
mod game;
mod views;

use godot::prelude::*;
use rules::{Aim, Cell, Dir, Drive, Outcome, Part, Shape, Side};

struct MechGame;

#[gdextension]
unsafe impl ExtensionLibrary for MechGame {}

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
    if n == 0 { Side::Left } else { Side::Right }
}

/// An aim is a direction and a tile. The direction is -1 for a lob, which uses the tile.
pub(crate) fn aim(way: i64, spot: Vector2i) -> Aim {
    if way < 0 { Aim::Spot(cell(spot)) } else { Aim::Way(dir(way)) }
}

pub(crate) fn aim_parts(aim: Aim) -> (i64, Vector2i) {
    match aim {
        Aim::Way(d) => (d as i64, Vector2i::ZERO),
        Aim::Spot(c) => (-1, point(c)),
    }
}

pub(crate) fn part_name(part: Part) -> &'static str {
    match part {
        Part::Body => "body",
        Part::Chassis => "chassis",
        Part::Left => "left",
        Part::Right => "right",
    }
}

pub(crate) fn drive_name(drive: Drive) -> &'static str {
    match drive {
        Drive::Wheels => "wheels",
        Drive::Tracks => "tracks",
        Drive::Legs => "legs",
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
    }
}

pub(crate) fn outcome_name(o: Outcome) -> &'static str {
    match o {
        Outcome::Won => "won",
        Outcome::Lost => "lost",
    }
}
