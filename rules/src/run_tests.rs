use super::*;
use crate::sample::FIXED as CONTENT;
use crate::{Garage, Place, planner, read_run, run_text};

fn start(seed: u64) -> Start {
    let bench = Bench::new(&CONTENT, &["strider"], &["hauler"], [&["scattergun"], &["laser"], &[]]).unwrap();
    Start { ticket: 1, chapter: "overgrown_war".into(), seed, bench, scrap: 0 }
}

/// A run whose first map has just been finished, with this much armour lost.
fn salvaging(seed: u64, lost: [i32; PARTS], scrap: i32) -> Run {
    let mut run = Run::new(&CONTENT, Start { scrap, ..start(seed) }).unwrap();
    let full = run.bench.armour(&CONTENT);
    run.bench.take_damage(&CONTENT, std::array::from_fn(|i| (full[i] - lost[i]).max(0)));
    run.finished = 1;
    run.stage = Stage::Salvage { offers: run.salvage(), picks: 1 };
    run
}

fn working(seed: u64, lost: [i32; PARTS], scrap: i32) -> Run {
    let mut run = salvaging(seed, lost, scrap);
    run.choose(Choice::Leave).unwrap();
    run
}

const NOTHING: [i32; PARTS] = [0; PARTS];
const GONE: i32 = 999;

#[test]
fn a_run_is_its_maps_with_salvage_and_a_workshop_between_each_two() {
    let mut seen = Vec::new();
    let mut run = Run::new(&CONTENT, start(5)).unwrap();
    while run.over().is_none() {
        let (stage, choice) = match &mut run.stage {
            Stage::Battle(session) => {
                let mut won = session.battle().clone();
                won.ended = Some(Outcome::Won);
                *session = Box::new(Session::on(won));
                ("battle", Choice::Finish)
            }
            Stage::Salvage { .. } => ("salvage", Choice::Leave),
            Stage::Workshop { .. } => ("workshop", Choice::Leave),
            Stage::Over { .. } => unreachable!(),
        };
        seen.push(stage);
        run.choose(choice).unwrap();
    }
    assert_eq!(seen.join(" "), "battle salvage workshop battle salvage workshop battle salvage workshop battle");
    assert_eq!((run.over(), run.finished, run.cores()), (Some(Ending::Won), 4, 2 + 3 + 4 + 6));
    assert!(run.choose(Choice::Leave).is_err());
}

#[test]
fn damage_lasts_until_its_repaired() {
    let mut run = working(1, [35, 0, GONE, 0, 0], 60);
    let full = run.start().bench.armour(&CONTENT);
    assert!(run.bench.wrecked[Part::Left as usize]);
    run.choose(Choice::Repair(Part::Body)).unwrap();
    assert_eq!((run.bench.armour(&CONTENT)[0], run.scrap), (full[0], 56), "a scrap for every ten, and the odd five");
    run.choose(Choice::Repair(Part::Left)).unwrap();
    assert_eq!((run.bench.armour(&CONTENT)[2], run.scrap), (full[2], 56 - REBUILD - (full[2] + 9) / 10));
    assert!(run.choose(Choice::Repair(Part::Left)).is_err(), "it's whole");
    let left = [90, 40, 30, 20, 0];
    run.bench.take_damage(&CONTENT, left);
    run.choose(Choice::Leave).unwrap();
    assert_eq!(run.battle().unwrap().mech().unwrap().armour, left);
}

#[test]
fn a_little_scrap_repairs_a_little() {
    let lost = [40, GONE, 0, 0, 0];
    let mut run = working(1, lost, REBUILD);
    assert!(run.choose(Choice::Repair(Part::Chassis)).is_err(), "not enough to leave it with any armour");
    run.choose(Choice::Repair(Part::Body)).unwrap();
    assert_eq!((run.bench.damage[0], run.scrap), (0, 0));
    let mut run = working(1, lost, REBUILD + 2);
    run.choose(Choice::Repair(Part::Chassis)).unwrap();
    assert_eq!((run.bench.armour(&CONTENT)[1], run.scrap), (20, 0));
}

#[test]
fn salvage_gives_one_pick_and_then_the_workshop_opens() {
    let count = {
        let Stage::Salvage { offers, .. } = salvaging(3, NOTHING, 0).stage else { panic!() };
        offers.len()
    };
    assert!(count >= 4, "three components and some scrap");
    for at in 0..count {
        let mut run = salvaging(3, NOTHING, 0);
        let Stage::Salvage { offers, .. } = &run.stage else { panic!() };
        let offer = offers[at].clone();
        run.choose(Choice::Take(at)).unwrap();
        assert!(matches!(run.stage, Stage::Workshop { .. }));
        match offer {
            Offer::Piece(id) => assert_eq!((run.brought(), run.bench.bins), (vec![id.clone()], vec![id])),
            Offer::Scrap(n) => assert_eq!(run.scrap, n),
        }
    }
}

#[test]
fn salvage_always_has_something_that_fits() {
    for seed in 0..60 {
        let run = salvaging(seed, NOTHING, 0);
        let Stage::Salvage { offers, .. } = &run.stage else { panic!() };
        let fits = |o: &Offer| match o {
            Offer::Piece(id) => Part::ALL.iter().any(|p| run.bench.can_fit(&CONTENT, *p, CONTENT.component(id).unwrap()).is_ok()),
            Offer::Scrap(_) => false,
        };
        assert!(offers.iter().filter(|o| fits(o)).count() >= 2, "seed {seed}");
    }
}

/// Whatever happens to the mech, what's been picked up gets home.
#[test]
fn what_was_picked_up_gets_home() {
    for (outcome, leaves, ending) in [
        (Outcome::Won, Choice::Finish, None),
        (Outcome::Lost, Choice::Finish, Some(Ending::Lost)),
        (Outcome::Lost, Choice::GiveUp, Some(Ending::Lost)),
    ] {
        let mut run = Run::new(&CONTENT, start(1)).unwrap();
        let Stage::Battle(session) = &mut run.stage else { panic!() };
        let mut fought = session.battle().clone();
        fought.spoils = vec!["drum".into(), "belt".into()];
        fought.ended = Some(outcome);
        *session = Box::new(Session::on(fought));
        run.choose(leaves).unwrap();
        assert_eq!(run.over(), ending);
        assert_eq!(run.bench.bins, ["belt", "drum"]);
        assert_eq!((run.brought().len(), run.lost()), (2, Vec::new()), "the rest was plain");
    }
}

/// With everything unlocked, there's nothing left that isn't owned already.
#[test]
fn somebody_with_everything_still_finds_something() {
    let mut run = salvaging(2, NOTHING, 0);
    for c in CONTENT.components.iter().filter(|c| !c.plain) {
        run.bench.give(&CONTENT, &c.id);
    }
    let found = run.find(&mut run.luck(Luck::Stock), STOCK);
    assert_eq!(found.iter().collect::<std::collections::HashSet<_>>().len(), STOCK, "{found:?}");
    assert!(found.iter().all(|id| !CONTENT.component(id).unwrap().rare));
}

/// A run from before a mech went round mines still plays out as it did, and takes more care
/// from there on.
#[test]
fn an_old_run_still_walks_over_its_mines() {
    let mine = |run: &mut Run| {
        let Stage::Battle(session) = &mut run.stage else { panic!() };
        let mut b = session.battle().clone();
        let cell = b.units[0].cell.step(crate::Dir::East);
        b.hazards = vec![crate::hazards::Hazard { cell, what: crate::hazards::Lying::Mine, turns: 1, ours: false, attack: Default::default() }];
        *session = Box::new(Session::on(b));
        run.heed();
        cell
    };
    let mut run = Run::new(&CONTENT, start(1)).unwrap();
    run.heedless = 1;
    let cell = mine(&mut run);
    let beyond = Choice::Battle(Action::Move { to: cell.step(crate::Dir::East), facing: crate::Dir::East });
    run.choose(beyond.clone()).unwrap();
    assert_eq!(run.battle().unwrap().units[0].cell, cell, "it's stopped by the mine");
    assert!(run.undo() && run.heedless == 0);
    let _ = run.choose(beyond);
    assert!(run.battle().unwrap().units[0].cell != cell, "it goes round, or stays where it is");
}

/// The same run, as it was written before.
#[test]
fn a_run_with_a_van_can_be_read() {
    let mut run = Run::new(&CONTENT, start(3)).unwrap();
    run.choose(Choice::Battle(Action::EndTurn)).unwrap();
    let body = run_text(&run).split_once('\n').unwrap().1.rsplit_once("check ").unwrap().0.replace("heedless 0\n", "van 18\n");
    let mut back = read_run(&CONTENT, &crate::save::seal("run", 5, &body)).unwrap();
    assert_eq!((back.heedless, back.choices()), (1, run.choices()));
    back.choose(Choice::Battle(Action::EndTurn)).unwrap();
    let again = read_run(&CONTENT, &run_text(&back)).unwrap();
    assert_eq!((again.heedless, again.battle()), (1, back.battle()));
}

#[test]
fn buying_and_selling_cost_what_they_say() {
    let mut run = working(2, NOTHING, 200);
    let Stage::Workshop { stock } = &run.stage else { panic!() };
    let ware = stock[0].clone();
    run.choose(Choice::Buy(0)).unwrap();
    assert_eq!((run.scrap, &run.bench.bins), (200 - ware.price, &vec![ware.piece.clone()]));
    run.choose(Choice::Sell(0)).unwrap();
    assert!(run.scrap < 200, "buying and selling mustn't pay");
    assert!(run.bench.bins.is_empty() && run.choose(Choice::Sell(0)).is_err());
}

#[test]
fn a_mech_can_be_rebuilt_in_a_workshop() {
    let mut run = working(2, NOTHING, 0);
    run.bench.give(&CONTENT, "quick_release");
    run.choose(Choice::Tinker(Tinker::Fit { part: Part::Left, piece: "quick_release".into() })).unwrap();
    assert_eq!(run.bench.item(Part::Left).unwrap().at(&CONTENT, Place::Mount).unwrap().id, "quick_release");
    let rig = run.bench.rig(&CONTENT);
    run.choose(Choice::Leave).unwrap();
    assert!(*run.battle().unwrap().rig == rig);
}

#[test]
fn nothing_can_be_done_in_the_wrong_place() {
    let mut run = Run::new(&CONTENT, start(1)).unwrap();
    for choice in [Choice::Finish, Choice::Leave, Choice::Take(0), Choice::Repair(Part::Body), Choice::Tinker(Tinker::Swap)] {
        assert!(run.choose(choice).is_err());
    }
    assert!(run.choices().is_empty());
    let mut run = working(1, NOTHING, 0);
    for choice in [Choice::Battle(Action::EndTurn), Choice::Finish, Choice::Take(0), Choice::Buy(0), Choice::Sell(9)] {
        assert!(run.choose(choice).is_err());
    }
}

/// Plays whole runs, and saves and loads each after every stage and some turns.
#[test]
fn a_saved_run_comes_back_exactly_as_it_was() {
    std::thread::scope(|scope| {
        for seed in 0..6 {
            scope.spawn(move || {
                let mut run = Run::new(&CONTENT, start(seed)).unwrap();
                planner::play_run(&mut run, planner::CLUMSY, |run| {
                    if run.choices().len() % 7 != 0 && run.battle().is_some_and(|b| b.ended.is_none()) {
                        return;
                    }
                    let text = run_text(run);
                    let back = read_run(&CONTENT, &text).unwrap();
                    assert_eq!(run_text(&back), text);
                    assert_eq!((back.scrap, &back.bench, back.over()), (run.scrap, &run.bench, run.over()));
                    assert!(back.battle() == run.battle());
                });
                assert!(run.over().is_some());
            });
        }
    });
}

#[test]
fn a_damaged_save_is_refused() {
    let mut run = Run::new(&CONTENT, start(1)).unwrap();
    run.choose(Choice::Battle(Action::EndTurn)).unwrap();
    let text = run_text(&run);
    assert!(read_run(&CONTENT, &text).is_ok());
    assert!(read_run(&CONTENT, &text.replace("end_turn", "end_turn\nend_turn")).is_err());
    assert!(read_run(&CONTENT, &text[..text.len() / 2]).is_err());
    assert!(read_run(&CONTENT, "").is_err());
    assert!(read_run(&CONTENT, &crate::garage_text(&Garage::new(&CONTENT))).is_err());
}

#[test]
fn giving_up_keeps_what_was_earned() {
    let mut run = working(1, NOTHING, 0);
    run.choose(Choice::GiveUp).unwrap();
    assert_eq!((run.over(), run.cores()), (Some(Ending::Home), 2), "nobody shoots at it on the way back");
    let mut run = Run::new(&CONTENT, start(1)).unwrap();
    run.choose(Choice::GiveUp).unwrap();
    assert_eq!((run.over(), run.cores()), (Some(Ending::Lost), 0));
}

#[test]
fn nothing_rare_is_ever_for_sale() {
    for seed in 0..60 {
        let Stage::Workshop { stock } = working(seed, [0; PARTS], 0).stage else { panic!("a workshop") };
        assert!(stock.iter().all(|w| !CONTENT.component(&w.piece).unwrap().rare));
        let Stage::Salvage { offers, .. } = salvaging(seed, [0; PARTS], 0).stage else { panic!("salvage") };
        assert!(offers.iter().all(|o| !matches!(o, Offer::Piece(p) if CONTENT.component(p).unwrap().rare)));
    }
}
