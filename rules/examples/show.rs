//! Prints one automatic battle, turn by turn.
//! Each part is a list of components, such as `autocannon,twin,belt`.
//!
//!     cargo run --release --example show -- <mission> <seed> <chassis> <body> <left> <right>

use std::path::Path;
use std::sync::Arc;

use rules::{Action, Battle, Bench, Cell, Content, Dir, Feature, Ground, planner};

fn draw(b: &Battle) {
    for y in 0..b.map.width {
        let row: String = (0..b.map.length)
            .map(|x| {
                let c = Cell::new(x, y);
                if let Some(u) = b.unit_at(c) {
                    let name = b.name_of(u).chars().next().unwrap_or('?');
                    return match u.foe {
                        None => ['>', 'v', '<', '^'][Dir::ALL.iter().position(|d| *d == u.facing).unwrap_or(0)],
                        Some(_) if u.awake => name,
                        Some(_) => name.to_ascii_lowercase(),
                    };
                }
                if planner::threatened(b, c) > 0 {
                    return '*';
                }
                let t = b.map.tile(c);
                match (t.feature, t.ground) {
                    (Feature::Tree, _) => 't',
                    (Feature::Rock, _) => 'o',
                    (Feature::Scrub, _) => '"',
                    _ if t.high => '#',
                    _ if t.ramp => '/',
                    (_, Ground::Water) => '~',
                    (_, Ground::Mud) => ',',
                    (_, Ground::Road) => '=',
                    _ => '.',
                }
            })
            .collect();
        println!("  {row}");
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let arg = |i: usize, or: &str| args.get(i).cloned().unwrap_or(or.into());
    let content = Arc::new(Content::load(Path::new("game/content")).expect("good scripts"));
    let parts = [arg(2, "strider"), arg(3, "hauler"), arg(4, "autocannon"), arg(5, "scattergun")];
    let parts: Vec<Vec<&str>> = parts.iter().map(|a| a.split(',').collect()).collect();
    let rig = Bench::new(&content, &parts[0], &parts[1], [&parts[2], &parts[3], &[]]).expect("good parts").rig(&content);
    let mission = content.find_mission(&arg(0, "cross")).expect("a mission");
    let battle = Battle::new(&content, mission, rig, arg(1, "1").parse().expect("a number"));
    draw(&battle);
    let report = planner::play(battle, planner::CAREFUL, |b, action, events| {
        println!("{action:?}");
        for e in events {
            println!("    {e:?}");
        }
        if action == Action::EndTurn || b.ended.is_some() {
            if let Some(m) = b.mech() {
                println!("turn {}  armour {:?}  heat {}  moves {}", b.turn, m.armour, m.heat, b.moves);
            }
            draw(b);
        }
    });
    println!("{report:?}");
}
