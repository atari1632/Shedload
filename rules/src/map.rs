//! One strip of country, and what it takes to cross each tile of it.

use crate::grid::Cell;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Ground {
    Grass,
    Road,
    Mud,
    Water,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Feature {
    Clear,
    /// Tracks crush it, legs step over it and wheels can't pass.
    Scrub,
    /// Stops a shot, and falls to it.
    Tree,
    /// Stops everything, for good.
    Rock,
}

/// What a chassis moves on.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Drive {
    Wheels,
    Tracks,
    Legs,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Tile {
    pub ground: Ground,
    pub feature: Feature,
    pub high: bool,
    /// A low tile that leads up to the high ones beside it.
    pub ramp: bool,
    /// Hides whatever is on it, for a while.
    pub smoke: bool,
}

impl Tile {
    pub const GRASS: Tile = Tile { ground: Ground::Grass, feature: Feature::Clear, high: false, ramp: false, smoke: false };

    pub fn on(ground: Ground) -> Tile {
        Tile { ground, ..Tile::GRASS }
    }

    /// Whether anything can stand here at all.
    pub fn open(self) -> bool {
        self.ground != Ground::Water && !matches!(self.feature, Feature::Tree | Feature::Rock)
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Map {
    pub length: i32,
    pub width: i32,
    tiles: Vec<Tile>,
}

impl Map {
    pub fn new(length: i32, width: i32) -> Self {
        Map { length, width, tiles: vec![Tile::GRASS; (length * width) as usize] }
    }

    pub fn has(&self, c: Cell) -> bool {
        (0..self.length).contains(&c.x) && (0..self.width).contains(&c.y)
    }

    /// A tile's place in a list of them all.
    pub fn index(&self, c: Cell) -> usize {
        (c.y * self.length + c.x) as usize
    }

    pub fn cell(&self, index: usize) -> Cell {
        Cell::new(index as i32 % self.length, index as i32 / self.length)
    }

    pub fn size(&self) -> usize {
        self.tiles.len()
    }

    pub fn at(&self, c: Cell) -> Option<Tile> {
        self.has(c).then(|| self.tiles[self.index(c)])
    }

    /// Off the map, it's as good as rock.
    pub fn tile(&self, c: Cell) -> Tile {
        self.at(c).unwrap_or(Tile { feature: Feature::Rock, ..Tile::GRASS })
    }

    pub fn set(&mut self, c: Cell, tile: Tile) {
        if self.has(c) {
            let i = self.index(c);
            self.tiles[i] = tile;
        }
    }

    pub fn change(&mut self, c: Cell, change: impl FnOnce(&mut Tile)) {
        if self.has(c) {
            let i = self.index(c);
            change(&mut self.tiles[i]);
        }
    }

    pub fn cells(&self) -> impl Iterator<Item = Cell> + use<> {
        let (length, width) = (self.length, self.width);
        (0..width).flat_map(move |y| (0..length).map(move |x| Cell::new(x, y)))
    }

    /// Moves needed to go from one tile to the next, or `None` if it can't be done.
    /// Doesn't look at who is standing there. `grip` makes rough ground cheaper.
    pub fn cost(&self, drive: Drive, grip: i32, from: Cell, to: Cell) -> Option<i32> {
        let (Some(a), Some(b)) = (self.at(from), self.at(to)) else { return None };
        if !b.open() {
            return None;
        }
        let mut cost = match (b.ground, drive) {
            (Ground::Mud, Drive::Wheels) => (3 - grip).max(1),
            (Ground::Mud, Drive::Legs) => (2 - grip).max(1),
            _ => 1,
        };
        match (b.feature, drive) {
            (Feature::Scrub, Drive::Wheels) => return None,
            (Feature::Scrub, Drive::Legs) => cost = cost.max((2 - grip).max(1)),
            _ => {}
        }
        if a.high != b.high && !a.ramp && !b.ramp {
            if drive != Drive::Legs {
                return None;
            }
            if b.high {
                cost = cost.max((2 - grip).max(1));
            }
        }
        Some(cost)
    }

    /// The fewest moves from every tile to any of `goals`, or `u16::MAX`. Ignores who is
    /// standing where.
    pub fn distances(&self, drive: Drive, goals: impl IntoIterator<Item = Cell>) -> Vec<u16> {
        let mut far = vec![u16::MAX; self.size()];
        let mut edge: Vec<Vec<Cell>> = vec![goals.into_iter().filter(|c| self.has(*c)).collect()];
        for c in &edge[0] {
            far[self.index(*c)] = 0;
        }
        let mut now = 0;
        while now < edge.len() {
            for c in std::mem::take(&mut edge[now]) {
                if (far[self.index(c)] as usize) < now {
                    continue;
                }
                for way in crate::grid::Dir::ALL {
                    // Backwards: from the neighbour to here.
                    let from = c.step(way);
                    let Some(cost) = self.cost(drive, 0, from, c) else { continue };
                    let total = now + cost as usize;
                    let i = self.index(from);
                    if self.tile(from).open() && total < far[i] as usize {
                        far[i] = total as u16;
                        if edge.len() <= total {
                            edge.resize(total + 1, Vec::new());
                        }
                        edge[total].push(from);
                    }
                }
            }
            now += 1;
        }
        far
    }
}
