# Rust rules library with a Godot front end

All the rules are in a Rust library with no knowledge of graphics, and Godot does the drawing, animation and clicks, joined by the godot-rust bindings.

This matters because a tinkerer's game stands or falls on whether every component is worth choosing, and the only way to check thousands of builds is to have an automatic player fight with them.

## Consequences

- Godot never decides a rule. It sends a choice, gets back an ordered list of what happened, and shows it.
- The versions are fixed: Godot 4.7.2 and godot-rust 0.5.6. Upgrade both together.
- We assume a Linux desktop first.
