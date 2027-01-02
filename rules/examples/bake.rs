//! Writes what the content scripts hand over as text, for a game that has no Luau in it.
//! `package-web.sh` uses it. See docs/adr/0004.
//!
//!     cargo run --release --example bake -- game/content.baked

use std::path::Path;

use rules::{Content, read_scripts};

fn main() -> Result<(), String> {
    let to = std::env::args().nth(1).ok_or("Say which file to write.")?;
    let text = Content::bake(&read_scripts(Path::new("game/content"))?)?;
    std::fs::write(&to, text).map_err(|e| e.to_string())
}
