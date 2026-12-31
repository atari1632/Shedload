//! Makes a strip of country that every chassis can cross.
//!
//! A road, broken in places, runs the whole way, and nothing is ever put in its way. That
//! is what guarantees a crossing.

use crate::content::Content;
use crate::grid::{Cell, Dir};
use crate::map::{Drive, Feature, Ground, Map, Tile};
use crate::parts::{Land, Mission};
use crate::rng::Rng;

pub const WIDTH: i32 = 9;
/// Tiles at the start with nobody on them.
const QUIET: i32 = 7;

pub(crate) struct Made {
    pub map: Map,
    /// Where the mech starts.
    pub start: Cell,
    /// Each enemy's place in the content, group and tile.
    pub placed: Vec<(usize, u8, Cell)>,
    pub caches: Vec<Cell>,
}

pub(crate) fn generate(content: &Content, mission: &Mission, rng: &mut Rng) -> Made {
    let mut map = Map::new(mission.length, WIDTH);
    let land = content.areas.get(mission.area).map_or_else(Land::default, |a| a.land);
    let some = |n: i32| mission.length * n / Land::ROWS;
    let route = route(&map, rng);
    let on_route = |c: Cell| route.contains(&c);

    // Ponds and mud first, then high ground over them, then whatever grows.
    for _ in 0..some(land.ponds) {
        let pond = blob(&map, rng, 5, 9);
        for c in pond.into_iter().filter(|c| !on_route(*c) && c.x > 2) {
            map.set(c, Tile::on(Ground::Water));
        }
    }
    if rng.below(3) as i32 >= 3 - land.rivers {
        river(&mut map, &route, rng);
    }
    for _ in 0..some(land.mud) {
        for c in blob(&map, rng, 4, 8) {
            if map.tile(c).ground == Ground::Grass {
                map.change(c, |t| t.ground = Ground::Mud);
            }
        }
    }
    for _ in 0..some(land.hills) {
        hill(&mut map, &route, rng);
    }
    for _ in 0..some(land.walls) {
        wall(&mut map, &route, rng);
    }
    let shares = [(Feature::Tree, land.trees), (Feature::Scrub, land.scrub), (Feature::Rock, land.rocks)];
    let kinds: Vec<Feature> = shares.into_iter().flat_map(|(f, n)| (0..n).map(move |_| f)).collect();
    // To the nearest one, because there are so many.
    for _ in 0..(mission.length * land.growth * 2 + Land::ROWS) / (Land::ROWS * 2) {
        let c = Cell::new(rng.range(2, mission.length - 2), rng.range(0, WIDTH - 1));
        if on_route(c) || map.tile(c).ground == Ground::Water || map.tile(c).ramp {
            continue;
        }
        let feature = kinds[rng.below(kinds.len())];
        map.change(c, |t| t.feature = feature);
        // Trees and scrub grow in clumps.
        let beside = c.step(Dir::ALL[rng.below(4)]);
        if feature != Feature::Rock && !on_route(beside) && map.tile(beside).open() && !map.tile(beside).ramp && beside.x > 1 {
            map.change(beside, |t| t.feature = feature);
        }
    }
    // The road goes down last, in stretches with gaps between them.
    let mut paved = true;
    for (i, c) in route.iter().enumerate() {
        if i % 5 == 0 {
            paved = (rng.below(10) as i32) < land.road;
        }
        let bridge = Dir::ALL.iter().filter(|d| map.tile(c.step(**d)).ground == Ground::Water).count() >= 2;
        if paved || bridge {
            map.change(*c, |t| t.ground = Ground::Road);
        }
    }

    let start = route[0];
    let placed = settle(content, mission, &map, start, rng);
    let caches = hide(mission, &map, &route, &placed, rng);
    Made { map, start, placed, caches }
}

/// Puts each cache on its own stretch, well off the route, where any chassis can get to it.
fn hide(mission: &Mission, map: &Map, route: &[Cell], placed: &[(usize, u8, Cell)], rng: &mut Rng) -> Vec<Cell> {
    let far = everyones(map, route[0]);
    let mut caches = Vec::new();
    for i in 0..mission.caches {
        let long = (map.length - QUIET - 2) / mission.caches;
        let from = QUIET + long * i;
        let free = |c: &Cell| map.tile(*c).feature == Feature::Clear && placed.iter().all(|p| p.2 != *c) && !route.contains(c);
        let mut spots: Vec<Cell> = map.cells().filter(|c| (from + 1..=from + long).contains(&c.x) && far[map.index(*c)] && free(c)).collect();
        rng.shuffle(&mut spots);
        spots.truncate(5);
        // The route is always one way to get there.
        let away = |c: &Cell| route.iter().map(|r| r.apart(*c)).min();
        caches.push(spots.into_iter().max_by_key(away).unwrap_or(*route.iter().find(|c| c.x == from + long).expect("the route goes everywhere")));
    }
    caches
}

/// Whether every kind of chassis could get to each tile.
fn everyones(map: &Map, start: Cell) -> Vec<bool> {
    let far = [Drive::Wheels, Drive::Tracks, Drive::Legs].map(|d| map.distances(d, [start]));
    (0..map.size()).map(|i| far.iter().all(|f| f[i] != u16::MAX)).collect()
}

/// Every tile of a wandering way from one end to the other.
fn route(map: &Map, rng: &mut Rng) -> Vec<Cell> {
    let mut y = rng.range(2, map.width - 3);
    let mut route = Vec::new();
    let mut straight = 3;
    for x in 0..map.length {
        route.push(Cell::new(x, y));
        straight -= 1;
        if straight <= 0 && x < map.length - 2 && rng.below(3) == 0 {
            let to = (y + [-2, -1, 1, 2][rng.below(4)]).clamp(1, map.width - 2);
            while y != to {
                y += (to - y).signum();
                route.push(Cell::new(x, y));
            }
            straight = 3;
        }
    }
    route
}

/// A lump of tiles that touch each other.
fn blob(map: &Map, rng: &mut Rng, least: i32, most: i32) -> Vec<Cell> {
    let mut lump = vec![Cell::new(rng.range(3, map.length - 3), rng.range(0, map.width - 1))];
    for _ in 1..rng.range(least, most) {
        let c = lump[rng.below(lump.len())].step(Dir::ALL[rng.below(4)]);
        if map.has(c) && !lump.contains(&c) {
            lump.push(c);
        }
    }
    lump
}

/// Water from one side to the other, with the route over it and one muddy ford.
fn river(map: &mut Map, route: &[Cell], rng: &mut Rng) {
    let mut x = rng.range(map.length / 3, map.length * 2 / 3);
    let ford = rng.range(0, map.width - 1);
    for y in 0..map.width {
        if rng.below(3) == 0 {
            x += rng.range(-1, 1);
        }
        for c in [Cell::new(x, y), Cell::new(x + 1, y)] {
            if !route.contains(&c) {
                map.set(c, Tile::on(if y == ford { Ground::Mud } else { Ground::Water }));
            }
        }
    }
}

/// A block of high ground beside the route, with a ramp or two.
fn hill(map: &mut Map, route: &[Cell], rng: &mut Rng) {
    let (long, deep) = (rng.range(2, 5), rng.range(2, 3));
    let corner = Cell::new(rng.range(4, map.length - long - 2), rng.range(0, map.width - deep));
    let cells: Vec<Cell> = (0..long).flat_map(|x| (0..deep).map(move |y| Cell::new(corner.x + x, corner.y + y))).collect();
    // It mustn't touch another hill, or the route.
    let clear = |c: &Cell| {
        let t = map.tile(*c);
        !route.contains(c) && map.has(*c) && t.ground != Ground::Water && !t.high && !t.ramp && Dir::ALL.iter().all(|d| !map.tile(c.step(*d)).high)
    };
    if !cells.iter().all(clear) {
        return;
    }
    for c in &cells {
        map.set(*c, Tile { high: true, ..Tile::GRASS });
    }
    let mut beside: Vec<Cell> = cells.iter().flat_map(|c| Dir::ALL.map(|d| c.step(d))).collect();
    beside.retain(|c| map.has(*c) && !map.tile(*c).high && map.tile(*c).ground != Ground::Water);
    beside.sort();
    beside.dedup();
    for _ in 0..2.min(beside.len()) {
        let c = beside.swap_remove(rng.below(beside.len()));
        map.set(c, Tile { ramp: true, ..Tile::GRASS });
    }
}

/// A straight run of rock, with whatever was there still under it.
fn wall(map: &mut Map, route: &[Cell], rng: &mut Rng) {
    let from = Cell::new(rng.range(4, map.length - 4), rng.range(0, map.width - 1));
    let way = [Dir::East, Dir::South][rng.below(2)];
    for c in (0..rng.range(3, 6)).map(|n| from.steps(way, n)) {
        let t = map.tile(c);
        if map.has(c) && !route.contains(&c) && t.ground != Ground::Water && !t.ramp && c.x < map.length - 2 {
            map.change(c, |t| t.feature = Feature::Rock);
        }
    }
}

/// Puts each group on its own stretch, only on tiles that any chassis could get to, so
/// that nobody is out of everyone's reach.
fn settle(content: &Content, mission: &Mission, map: &Map, start: Cell, rng: &mut Rng) -> Vec<(usize, u8, Cell)> {
    let far = everyones(map, start);
    let mut placed: Vec<(usize, u8, Cell)> = Vec::new();
    let groups = mission.groups.len() as i32;
    for (g, group) in mission.groups.iter().enumerate() {
        let long = (map.length - QUIET - 1) / groups;
        let from = QUIET + long * g as i32;
        let good = |c: &Cell| far[map.index(*c)] && map.tile(*c).feature == Feature::Clear;
        let mut spots: Vec<Cell> = map.cells().filter(|c| (from + 1..=from + long).contains(&c.x) && good(c)).collect();
        let mut met: Vec<usize> = Vec::new();
        for any in group {
            spots.retain(|c| placed.iter().all(|p| p.2 != *c));
            if spots.is_empty() {
                break;
            }
            // No two alike, if there's a choice.
            let fresh: Vec<usize> = any.iter().copied().filter(|f| !met.contains(f)).collect();
            let from = if fresh.is_empty() { any } else { &fresh };
            let foe = &from[if from.len() > 1 { rng.below(from.len()) } else { 0 }];
            met.push(*foe);
            // Guns take the best view of a few places, looking back down the strip.
            let tries: Vec<Cell> = (0..if content.foes[*foe].nature.fixed { 6 } else { 1 }).map(|_| spots[rng.below(spots.len())]).collect();
            let view = |c: &Cell| (1..8).take_while(|n| map.tile(c.steps(Dir::West, *n)).open()).count() + if map.tile(*c).high { 3 } else { 0 };
            let cell = *tries.iter().max_by_key(|c| view(c)).unwrap_or(&spots[0]);
            placed.push((*foe, g as u8, cell));
        }
    }
    placed
}
