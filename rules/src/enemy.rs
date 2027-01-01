//! How enemies decide where to go and what to threaten.
//!
//! If every enemy aimed at the mech, stepping aside would dodge them all. So each aims
//! at the tiles the mech would most like to be on next turn, and counts one that somebody
//! already covers for much less. There's no chance in it.

use crate::battle::{Aim, Battle, Source, Threat, Unit};
use crate::grid::{Cell, Dir};
use crate::hazards::Lying;
use crate::parts::{Attack, SIDES, Shape, Side};
use crate::reach::Reach;
use crate::shots;

pub(crate) struct Plan {
    pub cell: Cell,
    pub facing: Dir,
    pub path: Vec<Cell>,
    pub threats: [Option<Threat>; SIDES],
}

/// The damage already coming to each tile.
pub(crate) struct Covered(Vec<i32>);

impl Covered {
    pub(crate) fn nothing(battle: &Battle) -> Self {
        Covered(vec![0; battle.map.size()])
    }
}

/// How much the mech is likely to want each tile, by how far it is from it.
const WANTED: [i32; 5] = [12, 4, 3, 2, 1];
/// What hitting a friend is worth, against [`WANTED`].
const FRIEND: i32 = -14;
/// What it's worth to be at the right distance, for each tile.
const DISTANCE: i32 = 50;
/// What it's like to stand in something nasty.
const NASTY: i32 = -300;

struct Mind<'a> {
    battle: &'a Battle,
    me: Unit,
    mech: Cell,
    /// Where the other enemies are. `mech` is whatever this one is after.
    friends: Vec<bool>,
}

impl Mind<'_> {
    fn wanted(&self, cell: Cell, covered: &Covered) -> i32 {
        let far = cell.apart(self.mech) as usize;
        let Some(wanted) = WANTED.get(far) else { return 0 };
        if !self.battle.map.tile(cell).open() {
            return 0;
        }
        // The far edge is where it's going.
        let wanted = wanted + i32::from(far > 0 && cell.x > self.mech.x);
        if covered.0[self.battle.map.index(cell)] > 0 { wanted / 4 } else { wanted }
    }

    /// What an attack from a tile is worth, and the tiles it covers.
    fn worth(&self, attack: &Attack, from: Cell, aim: Aim, covered: &Covered) -> (i32, Vec<(Cell, i32)>) {
        let map = &self.battle.map;
        // As if the mech weren't there, because it may well not be.
        let hits = shots::covers(map, attack, from, aim, |c| self.friends[map.index(c)]);
        let worth = hits.iter().map(|(c, damage)| {
            let each = if self.friends[map.index(*c)] { FRIEND } else { self.wanted(*c, covered) };
            each * damage.max(&1)
        });
        (worth.sum(), hits)
    }

    /// The best thing to do with one attack from a tile.
    fn best(&self, attack: &Attack, from: Cell, ways: &[Dir], covered: &Covered) -> Option<(i32, Aim, Vec<(Cell, i32)>)> {
        if attack.shape == Shape::Track {
            // It follows the mech, so all that matters is seeing it. Nobody else need keep clear.
            let seen = self.mech.apart(from) <= attack.reach && shots::sees(&self.battle.map, attack, from, self.mech, |c| self.friends[self.battle.map.index(c)]);
            let lured = self.battle.mech().is_some_and(|m| m.cell != self.mech);
            let aim = if lured { Aim::Spot(self.mech) } else { Aim::Way(from.towards(self.mech)) };
            return seen.then(|| (WANTED[0] * attack.damage, aim, Vec::new()));
        }
        let aims = match attack.shape {
            Shape::Burst | Shape::Cross => vec![Aim::Way(ways[0])],
            // Only near the mech, or there'd be far too many to try.
            Shape::Lob => {
                let near = |c: Cell| (attack.near..=attack.reach).contains(&c.apart(from)) && self.battle.map.has(c);
                let ours = |c: Cell| ways.len() == 4 || ways.contains(&from.towards(c));
                let around = (-2..=2).flat_map(|x| (-2i32..=2).map(move |y| (x, y))).filter(|(x, y)| x + y <= 3);
                around.map(|(x, y)| Cell::new(self.mech.x + x, self.mech.y + y)).filter(|c| near(*c) && ours(*c) && !(attack.mines && self.battle.lying(*c, Lying::Mine))).map(Aim::Spot).collect()
            }
            _ => ways.iter().map(|w| Aim::Way(*w)).collect(),
        };
        let mut best: Option<(i32, Aim, Vec<(Cell, i32)>)> = None;
        for aim in aims {
            let (worth, hits) = self.worth(attack, from, aim, covered);
            if worth > 0 && best.as_ref().is_none_or(|b| worth > b.0) {
                best = Some((worth, aim, hits));
            }
        }
        best
    }

    /// What it's like to stand on a tile, whatever is done from there.
    fn standing(&self, cell: Cell, keeps: i32, covered: &Covered) -> i32 {
        let nasty = nasty(self.battle, &self.me, cell);
        -DISTANCE * (cell.apart(self.mech) - keeps).abs() + FRIEND * covered.0[self.battle.map.index(cell)] + if nasty { NASTY } else { 0 }
    }
}

/// Whether something on a tile, or over it, would hurt whoever ended the turn there. Something
/// that leaves acid wherever it bites would never get near anybody if it minded that.
fn nasty(battle: &Battle, me: &Unit, cell: Cell) -> bool {
    let wades = battle.foe_of(me).and_then(|f| f.attack).is_some_and(|a| a.pool > 0 && a.shape == Shape::Next);
    battle.lying(cell, Lying::Fire) || !wades && battle.lying(cell, Lying::Acid) || battle.live(cell) || battle.rocks.contains(&cell) || battle.engulfed(cell)
}

pub(crate) fn plan(battle: &Battle, at: usize, covered: &mut Covered) -> Plan {
    let me = battle.units[at];
    let stay = Plan { cell: me.cell, facing: me.facing, path: vec![me.cell], threats: [None; SIDES] };
    let (Some((prey, keeps)), Some(foe)) = (battle.errand(&me), battle.foe_of(&me)) else { return stay };
    let rig = battle.rig_of(&me);
    let mut friends = vec![false; battle.map.size()];
    for u in battle.enemies().filter(|u| u.id != me.id) {
        friends[battle.map.index(u.cell)] = true;
    }
    let mind = Mind { battle, me, mech: prey, friends };
    let speed = match (foe.nature.fixed, rig) {
        (true, _) => 0,
        (_, None) => foe.speed,
        (_, Some(rig)) if me.left_of(crate::parts::Part::Chassis) > 0 => rig.speed(),
        _ => 1,
    };
    let speed = match () {
        () if me.stuck => 0,
        () if me.slow => (speed / 2).max(1).min(speed),
        () => speed,
    };
    let reach = Reach::of(battle, &me, speed, true);

    // One with two attacks takes turns with them, and uses the other if that can't reach.
    let mut own: Vec<Option<(Attack, Source)>> = [foe.attack.map(|a| Some((a, Source::Own))), foe.second.map(|a| Some((a, Source::Second)))].into_iter().flatten().collect();
    if battle.turn % 2 == 1 {
        own.reverse();
    }
    if own.is_empty() {
        own.push(None);
    }

    // The best place to attack from.
    let mut best: Option<(i32, Cell, Dir, [Option<(Threat, Vec<(Cell, i32)>)>; SIDES])> = None;
    for own in &own {
        if best.is_some() {
            break;
        }
        for (cell, facing) in reach.places() {
            let standing = mind.standing(cell, keeps, covered) - 10 * reach.cost(cell, facing).unwrap_or(0);
            let (worth, facing, threats) = match (own, rig) {
                (Some((attack, source)), _) => {
                    // It can turn as it likes, so one facing is enough to look at.
                    if facing != reach.cheapest(cell).map_or(facing, |c| c.0) {
                        continue;
                    }
                    let Some((worth, aim, hits)) = mind.best(attack, cell, &Dir::ALL, covered) else { continue };
                    let facing = match aim {
                        _ if matches!(attack.shape, Shape::Burst | Shape::Cross) => facing,
                        Aim::Way(way) => way,
                        Aim::Spot(spot) => cell.towards(spot),
                    };
                    (worth, facing, [Some((Threat { source: *source, aim }, hits)), None, None])
                }
                (None, Some(_)) => {
                    let mut worth = 0;
                    let mut threats = [None, None, None];
                    for side in Side::ALL {
                        if side == Side::Roof && battle.working(&me, side).is_none() {
                            continue;
                        }
                        let source = Source::Arm(side);
                        let Some(attack) = battle.attack_of(&mind.me, source).filter(|_| me.waits[side as usize] == 0) else { continue };
                        if let Some((w, aim, hits)) = mind.best(&attack, cell, &battle.ways(&me, facing, side), covered) {
                            worth += w;
                            threats[side as usize] = Some((Threat { source, aim }, hits));
                        }
                    }
                    if worth == 0 {
                        continue;
                    }
                    (worth, facing, threats)
                }
                _ => continue,
            };
            let total = worth + standing;
            if best.as_ref().is_none_or(|b| total > b.0) {
                best = Some((total, cell, facing, threats));
            }
        }
    }

    // A chance worth less than this is worse than getting closer.
    if let Some((_, cell, facing, threats)) = best {
        for (c, damage) in threats.iter().flatten().flat_map(|t| &t.1) {
            covered.0[battle.map.index(*c)] += damage;
        }
        let threats = threats.map(|t| t.map(|t| t.0));
        let arrives = Dir::ALL.iter().filter(|d| reach.cost(cell, **d).is_some()).min_by_key(|d| reach.cost(cell, **d));
        let path = arrives.map_or_else(|| vec![me.cell], |d| reach.path(cell, *d));
        return Plan { cell, facing, path, threats };
    }

    // Nothing in range, so get closer without walking into anyone's fire.
    let far = battle.map.distances(battle.going_of(&me), [prey]);
    let value = |c: Cell| {
        let far = far[battle.map.index(c)];
        let away = if far == u16::MAX { 200 + c.apart(prey) } else { (i32::from(far) - keeps).abs() };
        let nasty = nasty(battle, &me, c);
        -away * 40 + if nasty { NASTY } else { 0 } + FRIEND * covered.0[battle.map.index(c)]
    };
    let mut goal = (value(me.cell), me.cell, me.facing);
    for (cell, facing) in reach.places() {
        if value(cell) > goal.0 {
            goal = (value(cell), cell, facing);
        }
    }
    let (_, cell, facing) = goal;
    let facing = if rig.is_none() { cell.towards(prey) } else { facing };
    let arrives = Dir::ALL.iter().filter(|d| reach.cost(cell, **d).is_some()).min_by_key(|d| reach.cost(cell, **d));
    let path = arrives.map_or_else(|| vec![me.cell], |d| reach.path(cell, *d));
    Plan { cell, facing, path, threats: [None; SIDES] }
}
