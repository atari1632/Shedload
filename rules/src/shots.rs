//! How each shape of attack reaches across the map.

use crate::battle::Aim;
use crate::grid::{Cell, Dir};
use crate::map::{Feature, Map};
use crate::parts::{Attack, Shape};

/// One tile that an attack hits.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Strike {
    pub cell: Cell,
    pub damage: i32,
    /// Which way the blow travels, or `None` from above.
    pub way: Option<Dir>,
    pub push: i32,
}

/// What a tile does to a shot arriving at it.
enum Passing {
    /// Never gets there.
    Stopped,
    /// Hits a tree, which falls.
    Tree,
    Through,
}

/// Low ground can't shoot into high ground. High ground shoots over low trees.
fn passing(map: &Map, high: bool, cell: Cell) -> Passing {
    let Some(tile) = map.at(cell) else { return Passing::Stopped };
    if (tile.high && !high) || tile.feature == Feature::Rock {
        return Passing::Stopped;
    }
    if tile.feature == Feature::Tree && (tile.high || !high) { Passing::Tree } else { Passing::Through }
}

/// Everything an attack would hit, and the tiles it passes through or lands on.
/// `taken` says whether anyone but the attacker stands on a tile.
pub fn trace(map: &Map, attack: &Attack, from: Cell, aim: Aim, taken: impl Fn(Cell) -> bool) -> (Vec<Strike>, Vec<Cell>) {
    let high = map.tile(from).high;
    let mut strikes = Vec::new();
    let mut cells = Vec::new();
    match (attack.shape, aim) {
        (Shape::Next | Shape::Line | Shape::Beam | Shape::Cross, Aim::Way(ahead)) => {
            let ways = if attack.shape == Shape::Cross { &Dir::ALL[..] } else { &[ahead][..] };
            for way in ways {
                let mut left = if attack.shape == Shape::Beam { i32::MAX } else { attack.through + 1 };
                for n in 1..=attack.reach {
                    let cell = from.steps(*way, n);
                    let passing = passing(map, high, cell);
                    if matches!(passing, Passing::Stopped) {
                        break;
                    }
                    cells.push(cell);
                    let tree = matches!(passing, Passing::Tree);
                    if tree || taken(cell) || attack.shape == Shape::Next {
                        strikes.push(Strike { cell, damage: attack.damage, way: Some(*way), push: attack.push });
                        left -= 1;
                        if left == 0 {
                            break;
                        }
                    }
                }
            }
        }
        (Shape::Sweep, Aim::Way(way)) => {
            for side in [0, -1, 1] {
                let cell = from.step(way).steps(way.right(), side);
                if !matches!(passing(map, high, cell), Passing::Stopped) {
                    cells.push(cell);
                    strikes.push(Strike { cell, damage: attack.damage, way: Some(way), push: attack.push });
                }
            }
        }
        (Shape::Cone, Aim::Way(way)) => {
            // Three files side by side. The outer two open up from the second tile.
            for side in [0, -1, 1] {
                for n in 1..=attack.reach {
                    if n == 1 && side != 0 {
                        // They fan out from the first tile, so it mustn't be blocked.
                        if !matches!(passing(map, high, from.step(way)), Passing::Through) {
                            break;
                        }
                        continue;
                    }
                    let cell = from.steps(way, n).steps(way.right(), side);
                    let passing = passing(map, high, cell);
                    if matches!(passing, Passing::Stopped) {
                        break;
                    }
                    cells.push(cell);
                    let damage = (attack.damage - attack.falloff * (n - 1)).max(0);
                    strikes.push(Strike { cell, damage, way: Some(way), push: if n == 1 { attack.push } else { 0 } });
                    if matches!(passing, Passing::Tree) {
                        break;
                    }
                }
            }
        }
        (Shape::Lob, Aim::Spot(spot)) => {
            if map.has(spot) {
                cells.push(spot);
                strikes.push(Strike { cell: spot, damage: attack.damage, way: None, push: 0 });
            }
            for way in Dir::ALL {
                let cell = spot.step(way);
                if attack.splash > 0 && map.has(cell) {
                    cells.push(cell);
                    strikes.push(Strike { cell, damage: attack.splash, way: Some(way), push: attack.push });
                }
            }
        }
        (Shape::Burst, _) => {
            for way in Dir::ALL {
                let cell = from.step(way);
                if map.has(cell) {
                    cells.push(cell);
                    strikes.push(Strike { cell, damage: attack.damage, way: Some(way), push: attack.push });
                }
            }
        }
        _ => {}
    }
    (strikes, cells)
}

/// Whether a straight shot from one tile gets to another. Anything in between stops it.
pub fn sees(map: &Map, from: Cell, to: Cell, taken: impl Fn(Cell) -> bool) -> bool {
    let high = map.tile(from).high;
    let (dx, dy) = (to.x - from.x, to.y - from.y);
    let steps = dx.abs().max(dy.abs());
    // Rounded away from nothing, so that a line looks the same in every direction.
    let along = |d: i32, n: i32| d.signum() * ((2 * d.abs() * n + steps) / (2 * steps));
    let clear = |n: i32| {
        let cell = Cell::new(from.x + along(dx, n), from.y + along(dy, n));
        matches!(passing(map, high, cell), Passing::Through) && (n == steps || !taken(cell))
    };
    (1..=steps).all(clear)
}

/// Every tile an attack makes dangerous, and how dangerous. For a shot that stops at the
/// first thing it meets, that's the whole way there.
pub fn covers(map: &Map, attack: &Attack, from: Cell, aim: Aim, taken: impl Fn(Cell) -> bool) -> Vec<(Cell, i32)> {
    if attack.shape == Shape::Track {
        let near = map.cells().filter(|c| (1..=attack.reach).contains(&c.apart(from)) && map.tile(*c).open());
        return near.filter(|c| sees(map, from, *c, &taken)).map(|c| (c, attack.damage)).collect();
    }
    let (strikes, cells) = trace(map, attack, from, aim, taken);
    if matches!(attack.shape, Shape::Line | Shape::Cross | Shape::Beam) {
        cells.into_iter().map(|c| (c, attack.damage)).collect()
    } else {
        strikes.into_iter().map(|s| (s.cell, s.damage)).collect()
    }
}

/// Every aim an attack could take from a tile, towards any of these ways.
pub fn aims(map: &Map, attack: &Attack, from: Cell, ways: &[Dir]) -> Vec<Aim> {
    if attack.shape != Shape::Lob {
        return ways.iter().map(|w| Aim::Way(*w)).collect();
    }
    let mut spots = Vec::new();
    for way in ways {
        // The quarter of the map on that side. Corners belong to both sides.
        for ahead in 1..=attack.reach {
            let wide = ahead.min(attack.reach - ahead);
            for side in -wide..=wide {
                let cell = from.steps(*way, ahead).steps(way.right(), side);
                let aim = Aim::Spot(cell);
                if cell.apart(from) >= attack.near && map.has(cell) && !spots.contains(&aim) {
                    spots.push(aim);
                }
            }
        }
    }
    spots
}
