//! The game's rules, with no knowledge of how anything is drawn.
//!
//! A front end gives the player's choice to a [`Session`] and gets back an ordered list
//! of [`Event`]s to show. Terms follow `CONTEXT.md`.

mod battle;
mod content;
mod enemy;
mod garage;
mod grid;
mod map;
mod mapgen;
mod parts;
pub mod planner;
mod reach;
mod rng;
mod run;
#[cfg(test)]
mod sample;
mod save;
mod script;
mod session;
mod shots;
mod tuning;

pub use battle::{Action, Aim, Battle, Event, MECH, Outcome, Refused, Source, Threat, Unit};
pub use content::{Content, read_scripts};
pub use garage::{Blueprint, Garage, Homecoming, MOST_BLUEPRINTS, Upgrade};
pub use grid::{Cell, Dir};
pub use map::{Drive, Feature, Ground, Map, Tile};
pub use parts::{Attack, Body, Chapter, Chassis, Foe, Goal, Kind, Make, Mission, Mod, Nature, Part, Rig, Shape, Side, Weapon};
pub use reach::Reach;
pub use rng::Rng;
pub use run::{Choice, MOST_HONED, Offer, Run, Stage, Start, Ware, repair_cost};
pub use save::{garage_text, read_garage, read_run, run_text};
pub use session::Session;
pub use shots::Strike;
pub use tuning::{Bench, Dial, DialSpec, Item, Tinker};
