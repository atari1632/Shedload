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
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Drive {
    Wheels,
    Tracks,
    #[default]
    Legs,
    /// Over water and mud alike, but not up a ledge.
    Hover,
    /// Over everything it could stand on. Only for enemies.
    Air,
}

/// How a machine gets about.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Going {
    pub drive: Drive,
    /// Makes rough ground this much cheaper.
    pub grip: i32,
    /// 0 sinks, 1 floats and 2 goes as fast on water as on land.
    pub floats: i32,
    pub climbs: bool,
    /// Whether it can cross scrub at all.
    pub scrub: bool,
    /// Whether it stops where it means to on ice.
    pub sure: bool,
    /// Moves it takes to leap a gap from the edge, or 0 if it can't.
    pub leap: i32,
}

impl From<Drive> for Going {
    fn from(drive: Drive) -> Self {
        let (hovers, flies) = (drive == Drive::Hover, drive == Drive::Air);
        Going { drive, grip: 0, floats: if hovers || flies { 2 } else { 0 }, climbs: flies || drive == Drive::Legs, scrub: drive != Drive::Wheels, sure: true, leap: 0 }
    }
}

impl Going {
    /// Whether it can stand on a tile, once it's there.
    pub fn stands_on(&self, tile: Tile) -> bool {
        if tile.gap {
            return self.drive == Drive::Air;
        }
        tile.open() || (tile.ground == Ground::Water && self.floats > 0 && !matches!(tile.feature, Feature::Tree | Feature::Rock))
    }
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
    /// There's nothing there. Shots and whatever flies go over it.
    pub gap: bool,
    /// There's a wire over it.
    pub wire: bool,
}

impl Tile {
    pub const GRASS: Tile = Tile { ground: Ground::Grass, feature: Feature::Clear, high: false, ramp: false, smoke: false, gap: false, wire: false };

    pub fn on(ground: Ground) -> Tile {
        Tile { ground, ..Tile::GRASS }
    }

    /// Whether anything can stand here, even if it can't swim.
    pub fn open(self) -> bool {
        self.ground != Ground::Water && !self.gap && !matches!(self.feature, Feature::Tree | Feature::Rock)
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Map {
    pub length: i32,
    pub width: i32,
    /// Tiles on either side of a gap that something quick enough can jump between.
    pub leaps: Vec<(Cell, Cell)>,
    tiles: Vec<Tile>,
}

/// Tiles across a gap.
pub const GAP: i32 = 2;

impl Map {
    pub fn new(length: i32, width: i32) -> Self {
        Map { length, width, leaps: Vec::new(), tiles: vec![Tile::GRASS; (length * width) as usize] }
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
    /// Doesn't look at who is standing there.
    pub fn cost(&self, how: Going, from: Cell, to: Cell) -> Option<i32> {
        let (Some(a), Some(b)) = (self.at(from), self.at(to)) else { return None };
        if !how.stands_on(b) {
            return None;
        }
        let rough = (2 - how.grip).max(1);
        let mut cost = match (b.ground, how.drive) {
            (Ground::Water, _) => (3 - how.floats).max(1),
            (Ground::Mud, Drive::Wheels) => (3 - how.grip).max(1),
            (Ground::Mud, Drive::Legs) => rough,
            _ => 1,
        };
        if b.feature == Feature::Scrub && !matches!(how.drive, Drive::Tracks | Drive::Air) {
            if !how.scrub {
                return None;
            }
            cost = cost.max(rough);
        }
        if a.high != b.high && !a.ramp && !b.ramp {
            if !how.climbs {
                return None;
            }
            if b.high && how.drive != Drive::Air {
                cost = cost.max(rough);
            }
        }
        Some(cost)
    }

    /// Where something could leap to from a tile.
    pub fn leaps_from(&self, c: Cell) -> impl Iterator<Item = Cell> + '_ {
        self.leaps.iter().filter_map(move |(a, b)| if *a == c { Some(*b) } else if *b == c { Some(*a) } else { None })
    }

    /// The fewest moves from every tile to any of `goals`, or `u16::MAX`. Ignores who is
    /// standing where.
    pub fn distances(&self, how: impl Into<Going>, goals: impl IntoIterator<Item = Cell>) -> Vec<u16> {
        let how = how.into();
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
                // Backwards: from the neighbour to here.
                let beside = crate::grid::Dir::ALL.into_iter().map(|way| c.step(way)).filter_map(|from| Some((from, self.cost(how, from, c)?)));
                let over = self.leaps_from(c).filter(|_| how.leap > 0).map(|from| (from, how.leap));
                for (from, cost) in beside.chain(over) {
                    let total = now + cost as usize;
                    let i = self.index(from);
                    if how.stands_on(self.tile(from)) && total < far[i] as usize {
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
