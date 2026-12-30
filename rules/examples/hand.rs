//! Plays one battle by hand, in text. Every call starts over and carries out all the
//! choices given, so add to the end of the list and run it again.
//!
//!     cargo run --release --example hand -- <mission> <seed> <chassis> <body> <left> <right> [choices]
//!
//! Each part is a list of components, such as `autocannon,twin,belt`.
//!
//! `m5,3e` moves to a tile and faces east, `m5,3` faces whichever way is cheapest, `le` fires
//! the left weapon east, `r7,2` drops a lob on a tile and `end` ends the turn.

use std::path::Path;
use std::sync::Arc;

use rules::{Action, Aim, Battle, Bench, Cell, Content, Dir, Event, Feature, Ground, MECH, Side, planner};

fn dir(c: &str) -> Option<Dir> {
    "eswn".find(c).filter(|_| c.len() == 1).map(|i| Dir::ALL[i])
}

fn cell(words: &str) -> Option<Cell> {
    let (x, y) = words.split_once(',')?;
    Some(Cell::new(x.parse().ok()?, y.parse().ok()?))
}

fn read(b: &Battle, word: &str) -> Option<Action> {
    if word == "end" {
        return Some(Action::EndTurn);
    }
    let (first, rest) = word.split_at(1);
    if first == "m" {
        let facing = dir(&rest[rest.len() - 1..]);
        let to = cell(if facing.is_some() { &rest[..rest.len() - 1] } else { rest })?;
        return Some(Action::Move { to, facing: facing.or_else(|| Some(b.reach()?.cheapest(to)?.0))? });
    }
    let side = if first == "l" { Side::Left } else { Side::Right };
    Some(Action::Fire { side, aim: dir(rest).map(Aim::Way).or_else(|| cell(rest).map(Aim::Spot))? })
}

fn draw(b: &Battle) {
    let middle = b.mech().map_or(0, |m| m.cell.x);
    let xs = (middle - 7).max(0)..(middle + 14).min(b.map.length);
    println!("     {}", xs.clone().map(|x| format!("{x:<3}")).collect::<String>());
    let reach = b.reach();
    for y in 0..b.map.width {
        let row = xs.clone().map(|x| {
            let c = Cell::new(x, y);
            let t = b.map.tile(c);
            let what = match b.unit_at(c) {
                Some(u) if u.id == MECH => ['>', 'v', '<', '^'][u.facing as usize],
                Some(u) => char::from_digit(u.id, 36).unwrap_or('?'),
                None => match (t.feature, t.ground) {
                    (Feature::Tree, _) => 't',
                    (Feature::Rock, _) => 'o',
                    (Feature::Scrub, _) => '"',
                    _ if t.high => '#',
                    _ if t.ramp => '/',
                    (_, Ground::Water) => '~',
                    (_, Ground::Mud) => ',',
                    (_, Ground::Road) => '=',
                    _ => '.',
                },
            };
            let hit = planner::threatened(b, c);
            let near = reach.as_ref().is_some_and(|r| r.cheapest(c).is_some());
            format!("{what}{}{}", if hit > 0 { hit.to_string() } else { " ".into() }, if near { "'" } else { " " })
        });
        println!("  {y}  {}", row.collect::<String>());
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let content = Arc::new(Content::load(Path::new("game/content")).expect("good scripts"));
    let parts: Vec<Vec<&str>> = args[2..6].iter().map(|a| a.split(',').collect()).collect();
    let rig = Bench::new(&content, &parts[0], &parts[1], [&parts[2], &parts[3], &[]]).expect("good parts").rig(&content);
    let mission = content.find_mission(&args[0]).expect("a mission");
    let mut b = Battle::new(&content, mission, rig, args[1].parse().expect("a number"));
    let mut happened = Vec::new();
    for word in args[6..].iter().flat_map(|a| a.split_whitespace()) {
        let done = read(&b, word).map(|a| b.act(a));
        let Some(Ok(events)) = done else {
            println!("Can't do {word}: {done:?}");
            break;
        };
        if word == "end" {
            happened.clear();
        }
        happened.extend(events);
    }
    for e in &happened {
        if !matches!(e, Event::Moved { .. } | Event::Threatened { .. } | Event::TurnStarted { .. }) {
            println!("    {e:?}");
        }
    }
    draw(&b);
    if let Some(m) = b.mech() {
        println!("turn {}  body, chassis, left, right, roof {:?}  heat {}  moves {}  waits {:?}  shots {:?}", b.turn, m.armour, m.heat, b.moves, m.waits, m.shots);
        let after = b.forecast().0;
        println!("ending now leaves {:?}", after.mech().map(|m| m.armour));
    }
    for u in b.enemies().filter(|u| u.awake) {
        println!("  {} {} at {},{} facing {:?}, armour {:?}", char::from_digit(u.id, 36).unwrap_or('?'), b.name_of(u), u.cell.x, u.cell.y, u.facing, u.armour);
    }
    println!("ended: {:?}", b.ended);
}
