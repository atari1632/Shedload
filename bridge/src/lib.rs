//! Lets Godot talk to the rules. Everything here is translation: the rules
//! decide what happens, and Godot shows it.

use godot::prelude::*;

struct MechGame;

#[gdextension]
unsafe impl ExtensionLibrary for MechGame {}

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
struct Game {}

#[godot_api]
impl Game {
    #[func]
    fn hello(&self) -> GString {
        GString::from(&rules::hello())
    }
}
