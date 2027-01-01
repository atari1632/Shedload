//! One battle as a person plays it: the choices so far, and taking back moves.

use std::sync::Arc;

use crate::battle::{Action, Battle, Event, Refused};
use crate::content::Content;
use crate::parts::{Mission, Rig};

pub struct Session {
    battle: Battle,
    /// How things stood before each move since the last shot.
    before: Vec<Battle>,
    actions: Vec<Action>,
}

impl Session {
    pub fn new(content: &Arc<Content>, mission: &Mission, rig: Rig, seed: u64) -> Self {
        Self::on(Battle::new(content, mission, rig, seed))
    }

    pub fn on(battle: Battle) -> Self {
        Session { battle, before: Vec::new(), actions: Vec::new() }
    }

    pub fn battle(&self) -> &Battle {
        &self.battle
    }

    /// Every choice that still counts, in order.
    pub fn actions(&self) -> &[Action] {
        &self.actions
    }

    pub fn act(&mut self, action: Action) -> Result<Vec<Event>, Refused> {
        let before = self.battle.clone();
        let happened = self.battle.act(action)?;
        self.actions.push(action);
        // Once you've seen where it slides, there's no going back.
        let slid = happened.iter().any(|e| matches!(e, Event::Slid { .. }));
        if matches!(action, Action::Move { .. }) && self.battle.ended.is_none() && !slid {
            self.before.push(before);
        } else {
            self.before.clear();
        }
        Ok(happened)
    }

    pub fn can_undo(&self) -> bool {
        !self.before.is_empty()
    }

    /// Takes back the last move. Nothing can be taken back once a shot is fired, or the mech
    /// has slid somewhere.
    pub fn undo(&mut self) -> bool {
        let Some(before) = self.before.pop() else { return false };
        self.battle = before;
        self.actions.pop();
        true
    }
}
