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
    /// Where it jumped from, if it did.
    pub jumped: Option<Cell>,
}

/// What a tile does to a shot arriving at it.
enum Passing {
    /// Never gets there.
    Stopped,
    /// Hits a tree, which falls.
    Tree,
    Through,
}

/// Low ground can't shoot into high ground. High ground shoots over low trees. Smoke hides
/// everything but what's right beside it.
fn passing(map: &Map, attack: &Attack, from: Cell, cell: Cell) -> Passing {
    let high = map.tile(from).high;
    let Some(tile) = map.at(cell) else { return Passing::Stopped };
    if (tile.high && !high) || tile.feature == Feature::Rock || (tile.smoke && !attack.sees && cell.apart(from) > 1) {
        return Passing::Stopped;
    }
    if tile.feature == Feature::Tree && (tile.high || !high) { Passing::Tree } else { Passing::Through }
}

/// Everything an attack would hit, and the tiles it passes through or lands on.
/// `taken` says whether anyone but the attacker stands on a tile.
pub fn trace(map: &Map, attack: &Attack, from: Cell, aim: Aim, taken: impl Fn(Cell) -> bool) -> (Vec<Strike>, Vec<Cell>) {
    let mut strikes = Vec::new();
    let mut cells = Vec::new();
    match (attack.shape, aim) {
        (Shape::Next | Shape::Line | Shape::Beam | Shape::Cross, Aim::Way(ahead)) => {
            let ways = match attack.shape {
                Shape::Cross => Dir::ALL.to_vec(),
                _ if attack.split => vec![ahead, ahead.left(), ahead.right()],
                _ => vec![ahead],
            };
            for way in &ways {
                let mut left = if attack.shape == Shape::Beam { i32::MAX } else { attack.through + 1 };
                for n in 1..=attack.reach {
                    let cell = from.steps(*way, n);
                    let passing = passing(map, attack, from, cell);
                    if matches!(passing, Passing::Stopped) {
                        break;
                    }
                    cells.push(cell);
                    let tree = matches!(passing, Passing::Tree);
                    if tree || taken(cell) || attack.shape == Shape::Next {
                        strikes.push(Strike { cell, damage: attack.damage, way: Some(*way), push: attack.push, jumped: None });
                        left -= 1;
                        if left == 0 {
                            break;
                        }
                    }
                }
            }
        }
        (Shape::Corner, Aim::Spot(spot)) => {
            // Along the longer way first, then across.
            let ahead = from.towards(spot);
            let along = if matches!(ahead, Dir::East | Dir::West) { (spot.x - from.x).abs() } else { (spot.y - from.y).abs() };
            let turn = from.steps(ahead, along);
            let across = if turn == spot { ahead } else { turn.towards(spot) };
            let path = (1..=along).map(|n| (from.steps(ahead, n), ahead)).chain((1..=turn.apart(spot)).map(|n| (turn.steps(across, n), across)));
            for (cell, way) in path {
                let passing = passing(map, attack, from, cell);
                if matches!(passing, Passing::Stopped) {
                    break;
                }
                cells.push(cell);
                if matches!(passing, Passing::Tree) || taken(cell) {
                    strikes.push(Strike { cell, damage: attack.damage, way: Some(way), push: attack.push, jumped: None });
                    break;
                }
            }
        }
        (Shape::Sweep, Aim::Way(way)) => {
            for side in [0, -1, 1] {
                let cell = from.step(way).steps(way.right(), side);
                if !matches!(passing(map, attack, from, cell), Passing::Stopped) {
                    cells.push(cell);
                    strikes.push(Strike { cell, damage: attack.damage, way: Some(way), push: attack.push, jumped: None });
                }
            }
        }
        (Shape::Cone, Aim::Way(way)) => {
            // Three files side by side. The outer two open up from the second tile.
            for side in [0, -1, 1] {
                for n in 1..=attack.reach {
                    if n == 1 && side != 0 {
                        // They fan out from the first tile, so it mustn't be blocked.
                        if !matches!(passing(map, attack, from, from.step(way)), Passing::Through) {
                            break;
                        }
                        continue;
                    }
                    let cell = from.steps(way, n).steps(way.right(), side);
                    let passing = passing(map, attack, from, cell);
                    if matches!(passing, Passing::Stopped) {
                        break;
                    }
                    cells.push(cell);
                    let damage = (attack.damage - attack.falloff * (n - 1)).max(0);
                    strikes.push(Strike { cell, damage, way: Some(way), push: if n == 1 { attack.push } else { 0 }, jumped: None });
                    if matches!(passing, Passing::Tree) {
                        break;
                    }
                }
            }
        }
        (Shape::Lob, Aim::Spot(spot)) => {
            if map.has(spot) {
                cells.push(spot);
                strikes.push(Strike { cell: spot, damage: attack.damage, way: None, push: 0, jumped: None });
            }
            for way in Dir::ALL {
                let cell = spot.step(way);
                if attack.splash > 0 && map.has(cell) {
                    cells.push(cell);
                    strikes.push(Strike { cell, damage: attack.splash, way: Some(way), push: attack.push, jumped: None });
                }
            }
        }
        (Shape::Burst, _) => {
            for way in Dir::ALL {
                let cell = from.step(way);
                if map.has(cell) {
                    cells.push(cell);
                    strikes.push(Strike { cell, damage: attack.damage, way: Some(way), push: attack.push, jumped: None });
                }
            }
        }
        _ => {}
    }
    // A shell bursts on whatever it meets.
    if attack.splash > 0 && attack.shape != Shape::Lob {
        for hit in strikes.clone() {
            for way in Dir::ALL {
                let cell = hit.cell.step(way);
                if map.has(cell) && !strikes.iter().any(|s| s.cell == cell) {
                    strikes.push(Strike { cell, damage: attack.splash, way: Some(way), push: 0, jumped: None });
                }
            }
        }
    }
    (strikes, cells)
}

/// Whether a straight shot from one tile gets to another. Anything in between stops it.
pub fn sees(map: &Map, attack: &Attack, from: Cell, to: Cell, taken: impl Fn(Cell) -> bool) -> bool {
    let (dx, dy) = (to.x - from.x, to.y - from.y);
    let steps = dx.abs().max(dy.abs());
    // Rounded away from nothing, so that a line looks the same in every direction.
    let along = |d: i32, n: i32| d.signum() * ((2 * d.abs() * n + steps) / (2 * steps));
    let clear = |n: i32| {
        let cell = Cell::new(from.x + along(dx, n), from.y + along(dy, n));
        matches!(passing(map, attack, from, cell), Passing::Through) && (n == steps || !taken(cell))
    };
    (1..=steps).all(clear)
}

/// Every tile an attack makes dangerous, and how dangerous. For a shot that stops at the
/// first thing it meets, that's the whole way there.
pub fn covers(map: &Map, attack: &Attack, from: Cell, aim: Aim, taken: impl Fn(Cell) -> bool) -> Vec<(Cell, i32)> {
    if attack.shape == Shape::Track {
        let near = map.cells().filter(|c| (1..=attack.reach).contains(&c.apart(from)) && map.tile(*c).open());
        return near.filter(|c| sees(map, attack, from, *c, &taken)).map(|c| (c, attack.damage)).collect();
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
    if attack.shape == Shape::Cross {
        // It's the same whichever way it's pointed.
        return ways.iter().take(1).map(|w| Aim::Way(*w)).collect();
    }
    if !matches!(attack.shape, Shape::Lob | Shape::Corner) {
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
