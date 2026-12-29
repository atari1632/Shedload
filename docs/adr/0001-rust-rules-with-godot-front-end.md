# Rust rules library with a Godot front end

We use DeckGame's structure: all rules in a Rust library with no knowledge of graphics, and Godot for drawing, animation and clicks, joined by the godot-rust bindings. DeckGame's own record explains the choice between engines, and its reasons hold here too.

It matters more in this game. A tinkerer's game stands or falls on whether every part, dial and mod is worth choosing, and the only way to check thousands of builds is to have an automatic player fight with them.

## Consequences

- Godot never decides a rule. It sends a choice, gets back an ordered list of what happened, and shows it.
- The versions are fixed and match DeckGame's: Godot 4.7.2 and godot-rust 0.5.6. Upgrade both together.
- We assume a Linux desktop first.
