//! The game's rules, with no knowledge of how anything is drawn.

mod rng;
pub use rng::Rng;

pub fn hello() -> String {
    format!("The rules are loaded. A roll of the dice: {}", Rng::new(7).range(1, 6))
}
