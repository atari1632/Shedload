//! Tiles and the four directions. `x` runs along the strip, from the start to the far
//! edge, and `y` runs across it.

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Cell {
    pub x: i32,
    pub y: i32,
}

impl Cell {
    pub const fn new(x: i32, y: i32) -> Self {
        Cell { x, y }
    }

    pub fn step(self, way: Dir) -> Self {
        self.steps(way, 1)
    }

    pub fn steps(self, way: Dir, n: i32) -> Self {
        let (x, y) = way.delta();
        Cell::new(self.x + x * n, self.y + y * n)
    }

    /// How many moves apart two tiles are, with nothing in the way.
    pub fn apart(self, other: Cell) -> i32 {
        (self.x - other.x).abs() + (self.y - other.y).abs()
    }

    /// Which way another tile mostly lies. Along the strip wins a tie.
    pub fn towards(self, other: Cell) -> Dir {
        let (x, y) = (other.x - self.x, other.y - self.y);
        match (x.abs() >= y.abs(), x >= 0, y >= 0) {
            (true, true, _) => Dir::East,
            (true, false, _) => Dir::West,
            (false, _, true) => Dir::South,
            (false, _, false) => Dir::North,
        }
    }
}

/// East is towards the far edge. In this order, each is a quarter turn right of the last.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Dir {
    East,
    South,
    West,
    North,
}

impl Dir {
    pub const ALL: [Dir; 4] = [Dir::East, Dir::South, Dir::West, Dir::North];

    pub fn delta(self) -> (i32, i32) {
        match self {
            Dir::East => (1, 0),
            Dir::South => (0, 1),
            Dir::West => (-1, 0),
            Dir::North => (0, -1),
        }
    }

    fn turned(self, quarters: usize) -> Dir {
        Dir::ALL[(self as usize + quarters) % 4]
    }

    pub fn right(self) -> Dir {
        self.turned(1)
    }

    pub fn back(self) -> Dir {
        self.turned(2)
    }

    pub fn left(self) -> Dir {
        self.turned(3)
    }
}
