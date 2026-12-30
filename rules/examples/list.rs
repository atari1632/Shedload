//! Lists every component, with where it goes and what it does. With a list of components,
//! says what they come to.
//!
//!     cargo run --release --example list -- [place | autocannon,twin,belt]

use std::path::Path;

use rules::{Component, Content, Item, Place};

fn line(c: &Component) -> String {
    let sizes: String = c.sizes.iter().map(|s| s.id()[..1].to_uppercase()).collect();
    let adds: Vec<String> = c.adds.each().map(|(s, n)| format!("{} {n:+}", s.id())).collect();
    let say = |w: Option<String>| w.map_or(String::new(), |w| format!(" {w}"));
    let own = say(c.shape.map(|s| format!("{s:?}"))) + &say(c.kind.map(|k| format!("{k:?}"))) + &say(c.arc.map(|a| format!("{a:?}")));
    format!("{}{} {sizes} [{}] ${}{own} {}", c.id, if c.plain { "*" } else { "" }, c.fits.join(" "), c.price, adds.join(", "))
}

fn main() {
    let content = Content::load(Path::new("game/content")).expect("good scripts");
    let what = std::env::args().nth(1).unwrap_or_default();
    if content.component(what.split(',').next().unwrap_or_default()).is_some() {
        let item = Item::of(&content, &what.split(',').collect::<Vec<_>>()).expect("they fit");
        println!("{}\n{:#?}", item.pieces().join(" "), item.weapon(&content));
        return;
    }
    for place in Place::ALL.into_iter().filter(|p| what.is_empty() || p.id() == what) {
        println!("{}", place.id());
        content.parts(place).for_each(|c| println!("  {}", line(c)));
    }
}
