//! Somewhere to try a weapon before it matters.

use std::sync::Arc;

use crate::battle::Battle;
use crate::content::Content;
use crate::grid::Cell;
use crate::map::{Feature, Ground, Map, Tile};
use crate::mapgen::WIDTH;
use crate::parts::{Goal, Mission, Rig};
use crate::rng::Rng;

/// A flat field with targets on it that only stand there: three close together, one that's
/// plated, one round a corner, and one a long way off.
pub fn range(content: &Arc<Content>, rig: Rig) -> (Battle, Mission) {
    let mission = Mission {
        id: "range".into(),
        area: 0,
        name: "Test range".into(),
        text: "Shoot whatever you like. Nothing here shoots back.".into(),
        goal: Goal::Clear,
        length: 16,
        groups: Vec::new(),
        alarm: i32::MAX,
        hunters: vec![vec![0]],
        tough: 0,
        caches: 0,
        pay: 0,
        picks: 0,
    };
    let mut map = Map::new(mission.length, WIDTH);
    for c in map.cells() {
        if c.y == 4 {
            map.set(c, Tile::on(Ground::Road));
        }
    }
    for (x, y) in [(5, 7), (6, 7), (7, 7), (5, 0), (12, 1), (13, 8)] {
        map.set(Cell::new(x, y), Tile { feature: Feature::Rock, ..Tile::GRASS });
    }
    for (x, y) in [(9, 2), (10, 6)] {
        map.set(Cell::new(x, y), Tile { feature: Feature::Tree, ..Tile::GRASS });
    }
    let targets: Vec<usize> = (0..content.foes.len()).filter(|i| content.foes[*i].nature.target).collect();
    let (soft, plated) = (targets.iter().copied().min_by_key(|i| content.foes[*i].plating), targets.iter().copied().max_by_key(|i| content.foes[*i].plating));
    let stand = |who: Option<usize>, all: &[(i32, i32)]| all.iter().filter_map(|c| Some((who?, 0, Cell::new(c.0, c.1)))).collect::<Vec<_>>();
    let mut placed = stand(soft, &[(6, 4), (7, 4), (6, 5), (6, 8), (13, 4)]);
    placed.extend(stand(plated, &[(4, 2), (10, 4)]));
    let mut battle = Battle::on(content, map, rig, Cell::new(2, 4), placed, &mission, Rng::new(1));
    battle.calm = true;
    (battle, mission)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::sample::REAL as CONTENT;
    use crate::{Action, Bench};

    #[test]
    fn nothing_on_the_range_does_anything() {
        let rig = Bench::new(&CONTENT, &["strider"], &["hauler"], [&["mortar"], &["laser"], &[]]).unwrap().rig(&CONTENT);
        let (mut b, _) = range(&CONTENT, rig);
        assert_eq!(b.enemies().count(), 7);
        for _ in 0..6 {
            let aim = b.aims(crate::Side::Right)[0];
            b.act(Action::Fire { side: crate::Side::Right, aim }).unwrap();
            b.act(Action::EndTurn).unwrap();
            assert!(b.enemies().all(|u| !u.awake && u.threats.iter().all(Option::is_none)));
            assert!(b.mech().unwrap().armour == b.rig.armour());
        }
    }
}
