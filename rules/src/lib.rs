//! The game's rules, with no knowledge of how anything is drawn.
//!
//! A front end gives the player's choice to a [`Session`] and gets back an ordered list
//! of [`Event`]s to show. Terms follow `CONTEXT.md`.

mod battle;
mod build;
mod components;
mod content;
mod enemy;
mod garage;
mod grid;
mod hazards;
mod map;
mod mapgen;
mod parts;
pub mod planner;
mod range;
mod reach;
mod rng;
mod run;
#[cfg(test)]
mod sample;
mod save;
#[cfg(feature = "luau")]
mod script;
mod session;
mod shots;
mod table;

pub use battle::{CLOUD_FROM, CLOUD_PACE};
pub use battle::{ACTIONS, Action, Ailment, Aim, Battle, Drop, Event, How, MECH, Outcome, Refused, SIGHT, Source, Threat, Unit};
pub use build::{Bench, Item, LONGEST_NAME, Tinker, any_item, any_mech};
pub use components::{Component, Good, Place, Size, Stat, Sums};
pub use content::Content;
#[cfg(feature = "luau")]
pub use content::read_scripts;
pub use garage::{Blueprint, Garage, Homecoming, MOST_BLUEPRINTS, Upgrade};
pub use grid::{Cell, Dir};
pub use hazards::{Hazard, Lying};
pub use map::{Drive, Feature, GAP, Going, Ground, Map, Tile};
pub use parts::{Arc, Area, Attack, Body, Chassis, Damage, Foe, GADGETS, Gadget, Goal, Kind, Mission, Nature, PARTS, Part, Rig, SIDES, Shape, Side, Trick, Twist, Weapon};
pub use reach::Reach;
pub use rng::Rng;
pub use range::range;
pub use run::{Choice, Ending, Offer, Run, Stage, Start, Ware, repair_cost};
pub use save::{garage_text, read_garage, read_run, run_area, run_text};
pub use session::Session;
pub use shots::Strike;
