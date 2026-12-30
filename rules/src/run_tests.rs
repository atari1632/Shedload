use std::path::Path;
use std::sync::LazyLock;

use super::*;
use crate::{Dial, Garage, planner, read_run, run_text};

static CONTENT: LazyLock<Arc<Content>> =
    LazyLock::new(|| Arc::new(Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../game/content")).expect("good scripts")));

fn start(seed: u64) -> Start {
    Start { ticket: 1, chapter: "overgrown_war".into(), seed, bench: Bench::new("legs", "hauler", "shotgun", "laser"), scrap: 0, points: 0 }
}

/// A run whose first map has just been finished, with this much armour left.
fn salvaging(seed: u64, left: [i32; 4], scrap: i32) -> Run {
    let mut run = Run::new(&CONTENT, Start { scrap, ..start(seed) }).unwrap();
    run.bench.take_damage(&CONTENT, left);
    run.finished = 1;
    run.stage = Stage::Salvage { offers: run.salvage(), picks: 1 };
    run
}

fn working(seed: u64, left: [i32; 4], scrap: i32) -> Run {
    let mut run = salvaging(seed, left, scrap);
    run.choose(Choice::Leave).unwrap();
    run
}

const WHOLE: [i32; 4] = [14, 8, 7, 4];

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
    assert_eq!((run.over(), run.finished, run.cores()), (Some(true), 4, 2 + 3 + 4 + 6));
    assert!(run.choose(Choice::Leave).is_err());
}

#[test]
fn damage_lasts_until_its_repaired() {
    let mut run = working(1, [10, 8, 0, 4], 30);
    let (item, content) = (run.bench.item(Part::Left).unwrap().clone(), CONTENT.clone());
    assert!(item.wrecked);
    run.choose(Choice::Repair(Part::Body)).unwrap();
    assert_eq!((run.bench.body.left(&content), run.scrap), (14, 26));
    run.choose(Choice::Repair(Part::Left)).unwrap();
    assert_eq!((run.bench.item(Part::Left).unwrap().left(&content), run.scrap), (7, 26 - REBUILD - 7));
    assert!(run.choose(Choice::Repair(Part::Left)).is_err(), "it's whole");
    run.bench.take_damage(&content, [9, 8, 7, 4]);
    run.choose(Choice::Leave).unwrap();
    assert_eq!(run.battle().unwrap().mech().unwrap().armour, [9, 8, 7, 4]);
}

#[test]
fn a_little_scrap_repairs_a_little() {
    let mut run = working(1, [10, 0, 7, 4], REBUILD);
    assert!(run.choose(Choice::Repair(Part::Chassis)).is_err(), "not enough to leave it with any armour");
    run.choose(Choice::Repair(Part::Body)).unwrap();
    assert_eq!((run.bench.armour(&CONTENT)[0], run.scrap), (14, 0));
    let mut run = working(1, [10, 0, 7, 4], REBUILD + 2);
    run.choose(Choice::Repair(Part::Chassis)).unwrap();
    assert_eq!((run.bench.armour(&CONTENT)[1], run.scrap), (2, 0));
}

#[test]
fn salvage_gives_one_pick_and_then_the_workshop_opens() {
    for at in 0..4 {
        let mut run = salvaging(3, WHOLE, 0);
        let Stage::Salvage { offers, .. } = &run.stage else { panic!() };
        assert_eq!(offers.len(), 4, "a part, two mods and some scrap");
        let offer = offers[at].clone();
        run.choose(Choice::Take(at)).unwrap();
        assert!(matches!(run.stage, Stage::Workshop { .. }));
        match offer {
            Offer::Part(item) => assert_eq!(run.bench.stash, vec![item]),
            Offer::Mod(id) => assert_eq!(run.bench.mods, vec![id]),
            Offer::Scrap(n) => assert_eq!(run.scrap, n),
        }
    }
}

#[test]
fn what_an_enemy_mech_was_still_holding_can_be_salvaged() {
    let mut run = Run::new(&CONTENT, start(1)).unwrap();
    run.trophies = vec!["autocannon".into()];
    let offers = run.salvage();
    assert!(matches!(&offers[0], Offer::Part(i) if i.id == "autocannon" && i.damage == 0));
}

#[test]
fn buying_selling_and_honing_cost_what_they_say() {
    let mut run = working(2, WHOLE, 200);
    let Stage::Workshop { stock } = &run.stage else { panic!() };
    let ware = stock[0].clone();
    run.choose(Choice::Buy(0)).unwrap();
    assert_eq!((run.scrap, &run.bench.stash[0]), (200 - ware.price, &ware.item));
    run.choose(Choice::Sell(0)).unwrap();
    assert!(run.scrap < 200, "buying and selling mustn't pay");
    let before = run.scrap;
    assert!(run.choose(Choice::Tinker(Tinker::Turn { part: Part::Body, dial: Dial::HeatLimit, by: 1 })).is_err());
    let mut paid = 0;
    for _ in 0..MOST_HONED {
        paid += run.hone_cost(Part::Body).unwrap();
        run.choose(Choice::Hone(Part::Body)).unwrap();
        run.choose(Choice::Tinker(Tinker::Turn { part: Part::Body, dial: Dial::HeatLimit, by: 1 })).unwrap();
    }
    assert_eq!(run.scrap, before - paid);
    assert!(run.choose(Choice::Hone(Part::Body)).is_err());
}

#[test]
fn nothing_can_be_done_in_the_wrong_place() {
    let mut run = Run::new(&CONTENT, start(1)).unwrap();
    for choice in [Choice::Finish, Choice::Leave, Choice::Take(0), Choice::Repair(Part::Body), Choice::Tinker(Tinker::Swap)] {
        assert!(run.choose(choice).is_err());
    }
    assert!(run.choices().is_empty());
    let mut run = working(1, WHOLE, 0);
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
    let mut run = working(1, WHOLE, 0);
    run.choose(Choice::GiveUp).unwrap();
    assert_eq!((run.over(), run.cores()), (Some(false), 2));
}
